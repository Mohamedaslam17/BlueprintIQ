"""
BlueprintIQ SSA Real Query Execution Engine
Executes deterministic read-only Source System Analysis SQL queries against external customer PostgreSQL databases.
Records exact executed SQL statements, timing, metrics, and results into persistent QueryExecution platform records.
"""
import os
import re
import time
import uuid
import datetime
import logging
from decimal import Decimal
from typing import Dict, List, Any, Optional
from pathlib import Path
from sqlalchemy import text

from database import SessionLocal
from models.db_models import DBAnalysisRun, DBQueryExecution, DBAuditEvent
from models.source_connection import SourceConnectionConfig
from services.source_adapters.postgres_adapter import (
    PostgreSQLSourceAdapter, sanitize_error, DISALLOWED_PATTERNS
)
from services.source_adapters import get_source_adapter
from services.project_service import get_project

logger = logging.getLogger("blueprintiq.ssa_execution_service")

SQL_DIR = Path(__file__).resolve().parent / "source_analysis" / "sql"

# Validated candidate/expected demo grains for Star Air source tables.
# SEMANTIC PRINCIPLE:
# Evaluating candidate grain uniqueness proves whether a combination of columns uniquely identifies observed rows.
# Uniqueness alone does NOT prove business meaning (e.g. "one row represents one flight departure instance").
# Business semantics must be separately corroborated via source documentation, metadata, column semantics, and user governance.
STAR_AIR_CANDIDATE_GRAINS: Dict[str, List[str]] = {
    "carrier": ["carrier_code"],
    "airport": ["airport_code"],
    "bookingclass": ["rbd_code"],
    "agentsl": ["agent_code"],
    "flightmaster": ["flight_no", "flight_date"],
    "exchangerate": ["from_currency", "to_currency", "rate_type", "effective_date_from"],
    "ticketmaster": ["ticket_number"],
    "sales": ["ticket_number", "coupon_number"],
    "inward": ["ticket_number", "coupon_number"],
    "ccd_settlement": ["ticket_number", "invoice_number"],
}


def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def _load_sql_file(filename: str) -> str:
    file_path = SQL_DIR / filename
    if not file_path.exists():
        raise FileNotFoundError(f"SSA SQL template not found: {file_path}")
    return file_path.read_text(encoding="utf-8").strip()

def _clean_sql(sql_str: str) -> str:
    """Removes SQL comments and excess whitespace while preserving semantic text."""
    lines = []
    for line in sql_str.splitlines():
        trimmed = line.strip()
        if trimmed.startswith("--") or not trimmed:
            continue
        lines.append(line)
    return "\n".join(lines).strip()

def _format_sql_with_params(sql_template: str, params: Dict[str, Any]) -> str:
    """
    Interpolates parameterized expressions (:schema_name, :table_name) into exact executable SQL
    with proper identifier/literal quoting for transparent logging and execution.
    """
    formatted = sql_template
    for key, val in params.items():
        if val is None:
            # Replace expressions like (:schema_name IS NULL OR ... = :schema_name) with constant
            formatted = re.sub(rf":{key}\s+IS\s+NULL", "TRUE", formatted, flags=re.IGNORECASE)
            formatted = re.sub(rf":{key}", "NULL", formatted)
        else:
            safe_val = str(val).replace("'", "''")
            literal_val = f"'{safe_val}'"
            formatted = re.sub(rf":{key}\s+IS\s+NULL", "FALSE", formatted, flags=re.IGNORECASE)
            formatted = re.sub(rf":{key}", literal_val, formatted)
    return formatted.strip()

def get_analysis_run_executions(project_id: str, run_id: str) -> Dict[str, Any]:
    """Retrieves all persisted QueryExecution records for an AnalysisRun in deterministic order."""
    with SessionLocal() as db:
        run = db.query(DBAnalysisRun).filter(
            DBAnalysisRun.project_id == project_id,
            DBAnalysisRun.id == run_id
        ).first()
        if not run:
            raise ValueError(f"Analysis run '{run_id}' not found for project '{project_id}'.")

        executions = db.query(DBQueryExecution).filter(
            DBQueryExecution.run_id == run_id,
            DBQueryExecution.project_id == project_id
        ).order_by(DBQueryExecution.execution_order.asc()).all()

        succeeded = sum(1 for e in executions if e.status == "COMPLETED")
        failed = sum(1 for e in executions if e.status == "FAILED")
        total_duration = sum(e.duration_ms or 0.0 for e in executions)

        serialized = [
            {
                "query_execution_id": e.id,
                "run_id": e.run_id,
                "execution_order": e.execution_order,
                "query_type": e.query_type,
                "schema_name": e.schema_name,
                "table_name": e.table_name,
                "sql_text": e.sql_text,
                "status": e.status,
                "started_at": e.started_at,
                "completed_at": e.completed_at,
                "duration_ms": e.duration_ms,
                "rows_returned": e.rows_returned,
                "result_preview": e.result_preview_json,
                "error_message": e.error_message,
                "created_at": e.created_at
            }
            for e in executions
        ]

        return {
            "run_id": run.id,
            "project_id": project_id,
            "schema_name": run.schema_name or "public",
            "status": run.status,
            "total_queries": len(executions),
            "succeeded_queries": succeeded,
            "failed_queries": failed,
            "total_duration_ms": round(total_duration, 2),
            "executions": serialized
        }

def execute_source_system_analysis_run(
    project_id: str,
    run_id: str,
    config: SourceConnectionConfig,
    schema_name: str = "public",
    selected_tables: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    PHASE 2: Real Source System Analysis Query Execution Engine
    1. Validates project access and ensures AnalysisRun exists.
    2. Updates AnalysisRun status to RUNNING.
    3. Builds the deterministic sequence of 10 query categories:
       01. SCHEMA DISCOVERY
       02. TABLE DISCOVERY
       03. COLUMN DISCOVERY
       04. PRIMARY KEY ANALYSIS
       05. FOREIGN KEY ANALYSIS
       06. UNIQUE KEY ANALYSIS
       07. RELATIONSHIP ANALYSIS
       08. TABLE METADATA
       09. DUPLICATE ANALYSIS
       10. GRANULARITY ANALYSIS
    4. Connects to the customer's separate Source System Analysis PostgreSQL database in read-only mode.
    5. Executes each query sequentially, measuring exact duration, rows returned, and recording exact executed SQL.
    6. Handles non-critical query failures gracefully (marking individual query FAILED and continuing).
    7. Updates AnalysisRun final status: COMPLETED (all succeeded), PARTIAL (some failed), or FAILED.
    8. Persists all DBQueryExecution records in the Platform database.
    """
    # 1. Validate project access
    project = get_project(project_id)
    if not project:
        raise ValueError(f"Project '{project_id}' not found.")

    if not selected_tables or len(selected_tables) == 0:
        raise ValueError("No source tables were selected for analysis. Please select at least one table.")

    target_schema = (schema_name or "public").strip()
    run_start_time = _get_utc_now()

    # 2. Update AnalysisRun to RUNNING
    with SessionLocal() as db:
        run = db.query(DBAnalysisRun).filter(
            DBAnalysisRun.project_id == project_id,
            DBAnalysisRun.id == run_id
        ).first()
        if not run:
            # Auto-create if not already present
            run = DBAnalysisRun(
                id=run_id,
                project_id=project_id,
                source_connection_id=getattr(config, "connection_id", None) or None,
                schema_name=target_schema,
                status="RUNNING",
                started_at=run_start_time,
                engine_version="1.0.0",
                created_at=run_start_time,
                phase="SOURCE_SYSTEM_ANALYSIS",
                provider="DETERMINISTIC"
            )
            db.add(run)
        else:
            run.status = "RUNNING"
            run.started_at = run_start_time
            run.error_message = None
        db.commit()

    # 3. Formulate the deterministic query execution plan
    query_plan: List[Dict[str, Any]] = []

    # Category 01: SCHEMA DISCOVERY
    schemas_sql_raw = _load_sql_file("schemas.sql")
    schemas_sql = _format_sql_with_params(schemas_sql_raw, {})
    query_plan.append({
        "category": "01. SCHEMA DISCOVERY",
        "schema_name": target_schema,
        "table_name": None,
        "sql_text": schemas_sql
    })

    # Category 02: TABLE DISCOVERY
    tables_sql_raw = _load_sql_file("tables.sql")
    tables_sql = _format_sql_with_params(tables_sql_raw, {"schema_name": target_schema})
    query_plan.append({
        "category": "02. TABLE DISCOVERY",
        "schema_name": target_schema,
        "table_name": None,
        "sql_text": tables_sql
    })

    # Category 03: COLUMN DISCOVERY (for each selected table)
    cols_sql_raw = _load_sql_file("columns.sql")
    for tbl in selected_tables:
        cols_sql = _format_sql_with_params(cols_sql_raw, {"schema_name": target_schema, "table_name": tbl})
        query_plan.append({
            "category": "03. COLUMN DISCOVERY",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": cols_sql
        })

    # Category 04: PRIMARY KEY ANALYSIS (for each selected table)
    pk_sql_raw = _load_sql_file("primary_keys.sql")
    for tbl in selected_tables:
        pk_sql = _format_sql_with_params(pk_sql_raw, {"schema_name": target_schema, "table_name": tbl})
        query_plan.append({
            "category": "04. PRIMARY KEY ANALYSIS",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": pk_sql
        })

    # Category 05: FOREIGN KEY ANALYSIS (for each selected table)
    fk_sql_raw = _load_sql_file("foreign_keys.sql")
    for tbl in selected_tables:
        fk_sql = _format_sql_with_params(fk_sql_raw, {"schema_name": target_schema, "table_name": tbl})
        query_plan.append({
            "category": "05. FOREIGN KEY ANALYSIS",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": fk_sql
        })

    # Category 06: UNIQUE KEY ANALYSIS (for each selected table)
    idx_sql_raw = _load_sql_file("indexes.sql")
    for tbl in selected_tables:
        idx_sql = _format_sql_with_params(idx_sql_raw, {"schema_name": target_schema, "table_name": tbl})
        query_plan.append({
            "category": "06. UNIQUE KEY ANALYSIS",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": idx_sql
        })

    # Category 07: RELATIONSHIP ANALYSIS (across target schema)
    rel_sql_raw = _load_sql_file("relationships.sql")
    rel_sql = _format_sql_with_params(rel_sql_raw, {"schema_name": target_schema})
    query_plan.append({
        "category": "07. RELATIONSHIP ANALYSIS",
        "schema_name": target_schema,
        "table_name": None,
        "sql_text": rel_sql
    })

    # Category 08: TABLE METADATA (for each selected table)
    # Includes operational metadata (pg_stat_user_tables) and exact table-level volume / row count (COUNT(*))
    meta_sql_raw = _load_sql_file("table_metadata.sql")
    for tbl in selected_tables:
        meta_sql = _format_sql_with_params(meta_sql_raw, {"schema_name": target_schema, "table_name": tbl})
        query_plan.append({
            "category": "08. TABLE METADATA",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": meta_sql
        })

        safe_schema = target_schema.replace('"', '""')
        safe_table = tbl.replace('"', '""')
        volume_sql = f'SELECT count(*) AS total_rows FROM "{safe_schema}"."{safe_table}";'
        query_plan.append({
            "category": "08. TABLE METADATA",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": volume_sql
        })

    # Category 09: DUPLICATE ANALYSIS (for each selected table)
    for tbl in selected_tables:
        safe_schema = target_schema.replace('"', '""')
        safe_table = tbl.replace('"', '""')
        dup_sql = f'SELECT count(*) AS total_rows, count(DISTINCT c.*) AS distinct_rows FROM "{safe_schema}"."{safe_table}" AS c;'
        query_plan.append({
            "category": "09. DUPLICATE ANALYSIS",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": dup_sql
        })

    # Category 10: GRANULARITY ANALYSIS (for each selected table)
    # Evaluates candidate-grain uniqueness: total rows, distinct combinations, duplicate rows, nulls, and uniqueness %
    for tbl in selected_tables:
        safe_schema = target_schema.replace('"', '""')
        safe_table = tbl.replace('"', '""')
        candidate_cols = STAR_AIR_CANDIDATE_GRAINS.get(tbl.lower(), [f"{tbl}_id"])
        quoted_cols = [f'"{c.replace("\"", "\"\"")}"' for c in candidate_cols]

        if len(candidate_cols) == 1:
            distinct_expr = f'COUNT(DISTINCT {quoted_cols[0]})'
            null_expr = f'SUM(CASE WHEN {quoted_cols[0]} IS NULL THEN 1 ELSE 0 END)'
        else:
            cols_tuple = ", ".join(quoted_cols)
            distinct_expr = f'COUNT(DISTINCT ({cols_tuple}))'
            null_conditions = " OR ".join([f'{c} IS NULL' for c in quoted_cols])
            null_expr = f'SUM(CASE WHEN {null_conditions} THEN 1 ELSE 0 END)'

        grain_sql = f'''SELECT
    COUNT(*) AS total_rows,
    {distinct_expr} AS distinct_grain_combinations,
    COUNT(*) - {distinct_expr} AS duplicate_grain_rows,
    COALESCE({null_expr}, 0) AS null_grain_rows,
    CASE
        WHEN COUNT(*) = 0 THEN 100.0
        ELSE ROUND(({distinct_expr}::numeric / COUNT(*)::numeric) * 100, 2)
    END AS grain_uniqueness_pct
FROM "{safe_schema}"."{safe_table}";'''.strip()

        query_plan.append({
            "category": "10. GRANULARITY ANALYSIS",
            "schema_name": target_schema,
            "table_name": tbl,
            "sql_text": grain_sql
        })

    adapter = None
    executed_records: List[DBQueryExecution] = []
    serialized_executions: List[Dict[str, Any]] = []
    succeeded_count = 0
    failed_count = 0
    total_exec_duration = 0.0

    try:
        adapter = get_source_adapter(
            db_type=config.database_type,
            host=config.host,
            port=config.port,
            database=config.database,
            username=config.username,
            password=config.password,
            ssl_mode=config.ssl_mode or "prefer",
            schema_name=target_schema,
            timeout=config.timeout or 15
        )

        # 4. Sequentially execute queries in deterministic order
        for idx, item in enumerate(query_plan, start=1):
            q_id = f"qexec-{uuid.uuid4().hex[:10]}"
            q_type = item["category"]
            tbl_name = item["table_name"]
            exact_sql = item["sql_text"]
            q_start = _get_utc_now()
            t0 = time.perf_counter()

            status = "RUNNING"
            rows_returned = 0
            result_preview = None
            err_msg = None

            try:
                # Execute read query
                rows = adapter._execute_read_query(exact_sql)
                t1 = time.perf_counter()
                duration_ms = round((t1 - t0) * 1000, 2)
                q_end = _get_utc_now()

                status = "COMPLETED"
                rows_returned = len(rows)
                succeeded_count += 1
                total_exec_duration += duration_ms

                # Create reasonable sanitized preview (up to 5 rows)
                preview_rows = []
                for r in rows[:5]:
                    preview_row = {}
                    for k, v in r.items():
                        if isinstance(v, (datetime.date, datetime.datetime)):
                            preview_row[k] = v.isoformat()
                        elif isinstance(v, Decimal):
                            preview_row[k] = float(v)
                        elif isinstance(v, (bytes, bytearray)):
                            preview_row[k] = "<binary>"
                        else:
                            preview_row[k] = v
                    preview_rows.append(preview_row)
                result_preview = preview_rows

            except Exception as ex:
                t1 = time.perf_counter()
                duration_ms = round((t1 - t0) * 1000, 2)
                q_end = _get_utc_now()

                status = "FAILED"
                failed_count += 1
                total_exec_duration += duration_ms
                err_msg = sanitize_error(str(ex), config.password)
                logger.warning(f"SSA Query [{idx}] {q_type} on {tbl_name or target_schema} failed: {err_msg}")

            # Create DBQueryExecution model
            q_exec = DBQueryExecution(
                id=q_id,
                run_id=run_id,
                project_id=project_id,
                execution_order=idx,
                query_type=q_type,
                schema_name=target_schema,
                table_name=tbl_name,
                sql_text=exact_sql,
                status=status,
                started_at=q_start,
                completed_at=q_end,
                duration_ms=duration_ms,
                rows_returned=rows_returned,
                result_preview_json=result_preview,
                error_message=err_msg,
                created_at=q_start
            )
            executed_records.append(q_exec)
            serialized_executions.append({
                "query_execution_id": q_id,
                "run_id": run_id,
                "execution_order": idx,
                "query_type": q_type,
                "schema_name": target_schema,
                "table_name": tbl_name,
                "sql_text": exact_sql,
                "status": status,
                "started_at": q_start,
                "completed_at": q_end,
                "duration_ms": duration_ms,
                "rows_returned": rows_returned,
                "result_preview": result_preview,
                "error_message": err_msg,
                "created_at": q_start
            })

    except Exception as fatal_ex:
        fatal_msg = sanitize_error(str(fatal_ex), config.password)
        logger.error(f"Fatal SSA connection failure during execution: {fatal_msg}")
        with SessionLocal() as db:
            run_rec = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if run_rec:
                run_rec.status = "FAILED"
                run_rec.error_message = f"Fatal connection error: {fatal_msg}"
                run_rec.completed_at = _get_utc_now()
                db.commit()
        raise RuntimeError(f"Fatal SSA execution error: {fatal_msg}") from None

    finally:
        if adapter:
            adapter.close()

    # 5. Determine final run status
    if failed_count == 0:
        final_status = "COMPLETED"
    elif succeeded_count > 0:
        final_status = "PARTIAL"
    else:
        final_status = "FAILED"

    run_end_time = _get_utc_now()

    # 6. Persist all query executions and update AnalysisRun status in DB
    with SessionLocal() as db:
        # Save query executions
        for qe in executed_records:
            db.add(qe)

        # Update run
        run_rec = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
        if run_rec:
            run_rec.status = final_status
            run_rec.completed_at = run_end_time
            if final_status == "PARTIAL":
                run_rec.error_message = f"{failed_count} queries failed during execution."
            elif final_status == "COMPLETED":
                run_rec.error_message = None

        # Record audit event
        audit = DBAuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            entity_type="ANALYSIS_RUN",
            entity_id=run_id,
            event_type="SSA_QUERIES_EXECUTED",
            phase="SOURCE_SYSTEM_ANALYSIS",
            action="EXECUTE_QUERIES",
            title=f"Source System Analysis Executed ({final_status})",
            description=f"Executed {len(executed_records)} SQL queries against schema '{target_schema}' ({succeeded_count} succeeded, {failed_count} failed) in {round(total_exec_duration, 2)}ms.",
            new_state={
                "run_id": run_id,
                "status": final_status,
                "total_queries": len(executed_records),
                "succeeded": succeeded_count,
                "failed": failed_count,
                "duration_ms": round(total_exec_duration, 2)
            },
            timestamp=run_end_time,
            created_at=run_end_time
        )
        db.add(audit)
        db.commit()

    # 7. Synthesize Full SSA Report, Dimensional Models & Persist Authoritative Context
    discovery_analysis = None
    if final_status in ["COMPLETED", "PARTIAL"]:
        try:
            from services.data_model_review.ssa_discovery_service import execute_analysis_plan
            discovery_analysis = execute_analysis_plan(
                project_id=project_id,
                config=config,
                schema_name=target_schema,
                selected_tables=selected_tables,
                sample_limit=1000
            )
        except Exception as synth_ex:
            logger.warning(f"Could not synthesize full SSA report automatically: {synth_ex}")

    return {
        "run_id": run_id,
        "project_id": project_id,
        "schema_name": target_schema,
        "status": final_status,
        "total_queries": len(executed_records),
        "succeeded_queries": succeeded_count,
        "failed_queries": failed_count,
        "total_duration_ms": round(total_exec_duration, 2),
        "started_at": run_start_time,
        "completed_at": run_end_time,
        "executions": serialized_executions,
        "analysis": discovery_analysis,
        "discovery": discovery_analysis,
        "message": f"Source System Analysis execution {final_status.lower()}: {succeeded_count} of {len(executed_records)} queries succeeded."
    }
