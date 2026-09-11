"""
BlueprintIQ PostgreSQL Source Database Adapter
Provides read-only metadata discovery, structural inspection, and bounded data profiling
for external customer PostgreSQL source systems in Source System Analysis (SSA).
"""
import re
import logging
from typing import Dict, List, Any, Optional
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL

from services.source_adapters.base_adapter import BaseSourceAdapter

logger = logging.getLogger("blueprintiq.source_adapter.postgres")

# Disallowed SQL statement patterns to enforce strict read-only guarantees
DISALLOWED_PATTERNS = [
    r"\bINSERT\b", r"\bUPDATE\b", r"\bDELETE\b", r"\bDROP\b",
    r"\bALTER\b", r"\bCREATE\b", r"\bTRUNCATE\b", r"\bGRANT\b",
    r"\bREVOKE\b", r"\bEXECUTE\b"
]

def sanitize_error(error_msg: str, password: Optional[str] = None) -> str:
    """Masks credentials, passwords, and sensitive connection details from error strings."""
    sanitized = str(error_msg)
    if password:
        sanitized = sanitized.replace(password, "********")
        sanitized = sanitized.replace(quote_plus(password), "********")
    # Mask password= in connection strings and quotes
    sanitized = re.sub(r':([^@/\s]+)@', r':********@', sanitized)
    sanitized = re.sub(r'password=[^\s;]+', 'password=********', sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"password\s*['\"][^'\"]+['\"]", "password '********'", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r'pwd=[^\s;]+', 'pwd=********', sanitized, flags=re.IGNORECASE)
    if "ENOIDENTIFIER" in sanitized or "no tenant identifier provided" in sanitized:
        sanitized += " — [Tip: When connecting via Supabase Pooler, format the username as '<user>.<project_ref>' (e.g. 'blueprintiqadmin.<project_ref>') or use direct host 'db.<project_ref>.supabase.co']"
    return sanitized

def classify_column_type(data_type: str) -> str:
    """Classifies column data type into TEXT, INTEGER, or OTHER."""
    dt = (data_type or "").strip().lower()
    text_types = {"text", "character varying", "varchar", "character", "char", "citext", "bpchar"}
    if dt in text_types or any(dt.startswith(t) for t in ["varchar", "char", "character varying", "character("]):
        return "TEXT"
    int_types = {"smallint", "integer", "bigint", "int2", "int4", "int8", "int", "serial", "bigserial", "smallserial"}
    if dt in int_types:
        return "INTEGER"
    return "OTHER"

class PostgreSQLSourceAdapter(BaseSourceAdapter):
    """
    Read-only PostgreSQL source adapter for SSA.
    Connects to customer PostgreSQL instances with explicit transaction read-only configuration.
    """

    def __init__(
        self,
        host: str,
        port: int = 5432,
        database: str = "postgres",
        username: Optional[str] = None,
        password: str = "",
        ssl_mode: str = "prefer",
        schema_name: str = "public",
        timeout: int = 15,
        **kwargs
    ):
        self.host = (host or "").strip()
        self.port = int(port) if port else 5432
        self.database = (database or "").strip()
        # Accept username from explicit argument or kwargs (preserving pooler format e.g. postgres.pozenbdtkflahgduhual)
        passed_user = username if username is not None else kwargs.get("user", kwargs.get("userName", kwargs.get("user_name")))
        if passed_user is not None and str(passed_user).strip():
            self.username = str(passed_user).strip()
        else:
            self.username = "postgres"
        self._password = password or ""
        self.ssl_mode = (ssl_mode or "prefer").strip()
        self.default_schema = (schema_name or "public").strip()
        self.timeout = int(timeout) if timeout else 15
        self._engine: Optional[Engine] = None

    def _get_connection_url(self) -> URL:
        """Constructs safe SQLAlchemy URL object with exact username and credentials."""
        query_params = {}
        if self.ssl_mode:
            query_params["sslmode"] = self.ssl_mode
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.username,
            password=self._password,
            host=self.host,
            port=self.port,
            database=self.database,
            query=query_params
        )

    def _get_engine(self) -> Engine:
        """Creates or returns the read-only SQLAlchemy engine."""
        if self._engine is None:
            url = self._get_connection_url()
            connect_args = {
                "connect_timeout": self.timeout,
                "options": "-c default_transaction_read_only=on"
            }
            self._engine = create_engine(
                url,
                connect_args=connect_args,
                pool_pre_ping=True
            )
        return self._engine

    def _execute_read_query(self, query_str: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Executes a strictly validated read-only SQL query against the source database."""
        # Safety check: Verify query contains no DDL/DML
        clean_q = query_str.strip().upper()
        for pat in DISALLOWED_PATTERNS:
            if re.search(pat, clean_q):
                raise ValueError(f"Execution of modifying SQL statement is strictly prohibited in SSA read-only mode: {pat}")

        engine = self._get_engine()
        try:
            with engine.connect() as conn:
                res = conn.execute(text(query_str), params or {})
                if res.returns_rows:
                    return [dict(row) for row in res.mappings().all()]
                return []
        except Exception as e:
            sanitized = sanitize_error(str(e), self._password)
            logger.error(f"PostgreSQL Source Query Error: {sanitized}")
            raise RuntimeError(sanitized) from None

    def test_connection(self) -> Dict[str, Any]:
        """Tests connectivity by executing SELECT 1."""
        try:
            rows = self._execute_read_query("SELECT 1 AS alive")
            if rows and rows[0].get("alive") == 1:
                return {
                    "connected": True,
                    "database_type": "postgresql",
                    "message": "Successfully connected to PostgreSQL source database (Read-Only)."
                }
            return {
                "connected": False,
                "database_type": "postgresql",
                "message": "Connected but verification query returned unexpected response."
            }
        except Exception as e:
            return {
                "connected": False,
                "database_type": "postgresql",
                "message": sanitize_error(str(e), self._password)
            }

    def get_schemas(self) -> List[str]:
        """Discovers non-system user schemas."""
        query = """
            SELECT schema_name 
            FROM information_schema.schemata 
            WHERE schema_name NOT IN (
                'pg_catalog', 'information_schema', 'pg_toast',
                'auth', 'storage', 'realtime', 'vault', 'extensions',
                'pgsodium', 'pgsodium_masks', 'graphql', 'graphql_public',
                'net', 'pgtle', 'supabase_functions', 'supabase_migrations',
                '_analytics', '_realtime'
            )
              AND schema_name NOT LIKE 'pg_temp_%'
              AND schema_name NOT LIKE 'pg_toast_temp_%'
              AND schema_name NOT LIKE '_realtime%'
            ORDER BY schema_name;
        """
        rows = self._execute_read_query(query)
        return [r["schema_name"] for r in rows]

    def get_tables(self, schema_name: str = "public") -> List[Dict[str, Any]]:
        """Discovers tables and views in the schema."""
        query = """
            SELECT 
                table_schema AS schema,
                table_name,
                table_type
            FROM information_schema.tables 
            WHERE table_schema = :schema_name
            ORDER BY table_name;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name})
        return [
            {
                "schema": r["schema"],
                "table_name": r["table_name"],
                "table_type": "VIEW" if "VIEW" in r["table_type"] else "BASE TABLE"
            }
            for r in rows
        ]

    def get_columns(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """Discovers column definitions and data types."""
        query = """
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                ordinal_position,
                character_maximum_length,
                numeric_precision,
                numeric_scale
            FROM information_schema.columns 
            WHERE table_schema = :schema_name AND table_name = :table_name
            ORDER BY ordinal_position;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name, "table_name": table_name})
        return [
            {
                "column_name": r["column_name"],
                "data_type": r["data_type"],
                "is_nullable": r["is_nullable"].upper() == "YES",
                "column_default": r["column_default"],
                "ordinal_position": r["ordinal_position"],
                "max_length": r["character_maximum_length"],
                "numeric_precision": r["numeric_precision"],
                "numeric_scale": r["numeric_scale"]
            }
            for r in rows
        ]

    def get_primary_keys(self, schema_name: str, table_name: str) -> List[str]:
        """Discovers primary key columns."""
        query = """
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY'
              AND tc.table_schema = :schema_name
              AND tc.table_name = :table_name
            ORDER BY kcu.ordinal_position;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name, "table_name": table_name})
        return [r["column_name"] for r in rows]

    def get_foreign_keys(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """Discovers foreign key relationships for a given table."""
        query = """
            SELECT
                tc.constraint_name,
                kcu.column_name,
                ccu.table_schema AS foreign_schema,
                ccu.table_name AS foreign_table,
                ccu.column_name AS foreign_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name
              AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_schema = :schema_name
              AND tc.table_name = :table_name;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name, "table_name": table_name})
        return [
            {
                "constraint_name": r["constraint_name"],
                "column_name": r["column_name"],
                "foreign_schema": r["foreign_schema"],
                "foreign_table": r["foreign_table"],
                "foreign_column": r["foreign_column"]
            }
            for r in rows
        ]

    def get_unique_constraints(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """
        Discovers non-PK UNIQUE constraints from database catalog.
        Returns list of dicts: [{'constraint_name': str, 'columns': [str]}]
        """
        query = """
            SELECT
                tc.constraint_name,
                kcu.column_name,
                kcu.ordinal_position
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'UNIQUE'
              AND tc.table_schema = :schema_name
              AND tc.table_name = :table_name
            ORDER BY tc.constraint_name, kcu.ordinal_position;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name, "table_name": table_name})
        grouped: Dict[str, Dict[str, Any]] = {}
        for r in rows:
            c_name = r["constraint_name"]
            if c_name not in grouped:
                grouped[c_name] = {
                    "constraint_name": c_name,
                    "columns": []
                }
            grouped[c_name]["columns"].append(r["column_name"])
        return list(grouped.values())

    def get_relationships(self, schema_name: str = "public") -> List[Dict[str, Any]]:
        """Discovers all inter-table relationships in the specified schema."""
        query = """
            SELECT
                tc.constraint_name,
                tc.table_name AS from_table,
                kcu.column_name AS from_column,
                ccu.table_name AS to_table,
                ccu.column_name AS to_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name
              AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_schema = :schema_name
            ORDER BY tc.table_name, kcu.column_name;
        """
        rows = self._execute_read_query(query, {"schema_name": schema_name})
        return [
            {
                "constraint_name": r["constraint_name"],
                "from_table": r["from_table"],
                "from_column": r["from_column"],
                "to_table": r["to_table"],
                "to_column": r["to_column"]
            }
            for r in rows
        ]

    def get_row_count(self, schema_name: str, table_name: str) -> int:
        """Retrieves exact row count via safe parameterized count query."""
        # Sanitize identifier names
        safe_schema = schema_name.replace('"', '""')
        safe_table = table_name.replace('"', '""')
        query = f'SELECT COUNT(*) AS total_count FROM "{safe_schema}"."{safe_table}";'
        rows = self._execute_read_query(query)
        if rows:
            return int(rows[0].get("total_count", 0))
        return 0

    def profile_column(
        self,
        schema_name: str,
        table_name: str,
        column_name: str,
        data_type: str,
        row_count: int,
        sample_limit: int = 1000
    ) -> Dict[str, Any]:
        """
        Computes authoritative statistical data profiling metrics for a specific column in read-only mode.
        - TEXT: record_count, null_count, distinct_count, min_length, max_length
        - INTEGER: record_count, null_count, distinct_count, min_value, max_value
        - OTHER: status PROFILING_STANDARD_NOT_APPLICABLE
        """
        safe_schema = schema_name.replace('"', '""')
        safe_table = table_name.replace('"', '""')
        safe_col = column_name.replace('"', '""')
        
        type_category = classify_column_type(data_type)

        if type_category == "OTHER":
            return {
                "column_name": column_name,
                "data_type": data_type,
                "type_category": "OTHER",
                "status": "PROFILING_STANDARD_NOT_APPLICABLE",
                "record_count": row_count,
                "null_count": None,
                "null_percentage": None,
                "distinct_count": None,
                "cardinality_ratio": None,
                "min_length": None,
                "max_length": None,
                "min_value": None,
                "max_value": None,
                "applicable_checks": [],
                "evidence_provenance": "OBSERVED",
                "source": "Automated PostgreSQL Analysis",
                "message": f"Column data type '{data_type}' is outside the authoritative TEXT and INTEGER profiling standard."
            }

        if row_count == 0:
            checks = (
                ["record_count", "null_count", "distinct_count", "min_length", "max_length"]
                if type_category == "TEXT"
                else ["record_count", "null_count", "distinct_count", "min_value", "max_value"]
            )
            return {
                "column_name": column_name,
                "data_type": data_type,
                "type_category": type_category,
                "status": "PROFILED",
                "record_count": 0,
                "null_count": 0,
                "null_percentage": 0.0,
                "distinct_count": 0,
                "cardinality_ratio": 0.0,
                "min_length": None,
                "max_length": None,
                "min_value": None,
                "max_value": None,
                "applicable_checks": checks,
                "evidence_provenance": "PROFILED",
                "source": "Automated PostgreSQL Analysis"
            }

        try:
            if type_category == "TEXT":
                agg_query = f"""
                    SELECT
                        COUNT(*) AS record_count,
                        COUNT(*) - COUNT("{safe_col}") AS null_count,
                        COUNT(DISTINCT "{safe_col}") AS distinct_count,
                        MIN(LENGTH("{safe_col}")) AS min_length,
                        MAX(LENGTH("{safe_col}")) AS max_length
                    FROM "{safe_schema}"."{safe_table}";
                """
                agg_res = self._execute_read_query(agg_query)
                row = agg_res[0] if agg_res else {}
                rec_cnt = int(row.get("record_count", row_count))
                null_cnt = int(row.get("null_count", 0))
                distinct_cnt = int(row.get("distinct_count", 0))
                min_len = int(row.get("min_length")) if row.get("min_length") is not None else None
                max_len = int(row.get("max_length")) if row.get("max_length") is not None else None
                null_pct = round((null_cnt / max(rec_cnt, 1)) * 100.0, 2)
                cardinality = round(distinct_cnt / max(rec_cnt, 1), 4)

                return {
                    "column_name": column_name,
                    "data_type": data_type,
                    "type_category": "TEXT",
                    "status": "PROFILED",
                    "record_count": rec_cnt,
                    "null_count": null_cnt,
                    "null_percentage": null_pct,
                    "distinct_count": distinct_cnt,
                    "cardinality_ratio": cardinality,
                    "min_length": min_len,
                    "max_length": max_len,
                    "min_value": None,
                    "max_value": None,
                    "applicable_checks": ["record_count", "null_count", "distinct_count", "min_length", "max_length"],
                    "evidence_provenance": "PROFILED",
                    "source": "Automated PostgreSQL Analysis"
                }

            elif type_category == "INTEGER":
                agg_query = f"""
                    SELECT
                        COUNT(*) AS record_count,
                        COUNT(*) - COUNT("{safe_col}") AS null_count,
                        COUNT(DISTINCT "{safe_col}") AS distinct_count,
                        MIN("{safe_col}") AS min_value,
                        MAX("{safe_col}") AS max_value
                    FROM "{safe_schema}"."{safe_table}";
                """
                agg_res = self._execute_read_query(agg_query)
                row = agg_res[0] if agg_res else {}
                rec_cnt = int(row.get("record_count", row_count))
                null_cnt = int(row.get("null_count", 0))
                distinct_cnt = int(row.get("distinct_count", 0))
                min_val = int(row.get("min_value")) if row.get("min_value") is not None else None
                max_val = int(row.get("max_value")) if row.get("max_value") is not None else None
                null_pct = round((null_cnt / max(rec_cnt, 1)) * 100.0, 2)
                cardinality = round(distinct_cnt / max(rec_cnt, 1), 4)

                return {
                    "column_name": column_name,
                    "data_type": data_type,
                    "type_category": "INTEGER",
                    "status": "PROFILED",
                    "record_count": rec_cnt,
                    "null_count": null_cnt,
                    "null_percentage": null_pct,
                    "distinct_count": distinct_cnt,
                    "cardinality_ratio": cardinality,
                    "min_length": None,
                    "max_length": None,
                    "min_value": min_val,
                    "max_value": max_val,
                    "applicable_checks": ["record_count", "null_count", "distinct_count", "min_value", "max_value"],
                    "evidence_provenance": "PROFILED",
                    "source": "Automated PostgreSQL Analysis"
                }

        except Exception as e:
            sanitized = sanitize_error(str(e), self._password)
            logger.warning(f"Could not profile column {column_name}: {sanitized}")
            return {
                "column_name": column_name,
                "data_type": data_type,
                "type_category": type_category,
                "status": "PROFILING_FAILED",
                "record_count": row_count,
                "null_count": None,
                "null_percentage": None,
                "distinct_count": None,
                "cardinality_ratio": None,
                "min_length": None,
                "max_length": None,
                "min_value": None,
                "max_value": None,
                "applicable_checks": [],
                "evidence_provenance": "OBSERVED",
                "source": "Automated PostgreSQL Analysis",
                "error": sanitized
            }

    def profile_table(self, schema_name: str, table_name: str, sample_limit: int = 1000) -> Dict[str, Any]:
        """Profiles all columns in a table."""
        row_cnt = self.get_row_count(schema_name, table_name)
        cols = self.get_columns(schema_name, table_name)
        pks = self.get_primary_keys(schema_name, table_name)
        fks = self.get_foreign_keys(schema_name, table_name)
        unique_constraints = self.get_unique_constraints(schema_name, table_name)
        fk_col_names = {f["column_name"] for f in fks}

        col_profiles = []
        for col in cols:
            c_name = col["column_name"]
            c_type = col["data_type"]
            prof = self.profile_column(
                schema_name=schema_name,
                table_name=table_name,
                column_name=c_name,
                data_type=c_type,
                row_count=row_cnt,
                sample_limit=sample_limit
            )
            prof["is_primary_key"] = c_name in pks
            prof["is_foreign_key"] = c_name in fk_col_names
            prof["is_nullable"] = col["is_nullable"]
            col_profiles.append(prof)

        return {
            "schema": schema_name,
            "table_name": table_name,
            "row_count": row_cnt,
            "columns_count": len(cols),
            "primary_keys": pks,
            "foreign_keys": fks,
            "unique_constraints": unique_constraints,
            "columns": col_profiles
        }

    @staticmethod
    def get_profiling_sql(schema_name: str, table_name: str, column_name: str, data_type: str) -> Optional[Dict[str, str]]:
        """
        Generates the canonical read-only SQL query and metadata for a column.
        """
        safe_schema = schema_name.replace('"', '""')
        safe_table = table_name.replace('"', '""')
        safe_col = column_name.replace('"', '""')
        cat = classify_column_type(data_type)

        if cat == "TEXT":
            sql = f"""SELECT
    COUNT(*) AS record_count,
    COUNT(*) - COUNT("{safe_col}") AS null_count,
    COUNT(DISTINCT "{safe_col}") AS distinct_count,
    MIN(LENGTH("{safe_col}")) AS min_length,
    MAX(LENGTH("{safe_col}")) AS max_length
FROM "{safe_schema}"."{safe_table}";"""
            return {
                "check_name": "TEXT_CANONICAL_PROFILING",
                "purpose": f"Canonical 5-check profiling (record_count, null_count, distinct_count, min_length, max_length) for TEXT column '{column_name}'",
                "sql": sql
            }
        elif cat == "INTEGER":
            sql = f"""SELECT
    COUNT(*) AS record_count,
    COUNT(*) - COUNT("{safe_col}") AS null_count,
    COUNT(DISTINCT "{safe_col}") AS distinct_count,
    MIN("{safe_col}") AS min_value,
    MAX("{safe_col}") AS max_value
FROM "{safe_schema}"."{safe_table}";"""
            return {
                "check_name": "INTEGER_CANONICAL_PROFILING",
                "purpose": f"Canonical 5-check profiling (record_count, null_count, distinct_count, min_value, max_value) for INTEGER column '{column_name}'",
                "sql": sql
            }
        else:
            return {
                "check_name": "TYPE_INSPECTION_ONLY",
                "purpose": f"Data type inspection for non-standard column '{column_name}' ({data_type})",
                "sql": f'-- Standard profiling not applicable for type {data_type}\nSELECT "{safe_col}" FROM "{safe_schema}"."{safe_table}" LIMIT 1;'
            }

    def execute_single_query(self, sql_text: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes a single read-only SQL query with timing and sanitized error capture.
        """
        import time
        start_t = time.time()
        try:
            rows = self._execute_read_query(sql_text, params)
            duration_ms = int((time.time() - start_t) * 1000)
            return {
                "success": True,
                "rows": rows,
                "duration_ms": duration_ms,
                "error": None
            }
        except Exception as e:
            duration_ms = int((time.time() - start_t) * 1000)
            sanitized = sanitize_error(str(e), self._password)
            return {
                "success": False,
                "rows": [],
                "duration_ms": duration_ms,
                "error": sanitized
            }

    def close(self) -> None:
        """Closes and disposes the SQLAlchemy engine connection pool."""
        if self._engine:
            self._engine.dispose()
            self._engine = None

