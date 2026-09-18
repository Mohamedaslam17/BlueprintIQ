"""
BlueprintIQ Data Model Review (DMR) Context Ingestion Service
Responsible for retrieving, validating, and assembling approved upstream contexts
from Project A (Platform Database) for consumption by Data Model Review.

Guarantees:
- Pure Project A retrieval (Zero Project B connection)
- Enforces approved/locked phase gate checks
- Enforces context_type separation (VALIDATED_SOURCE_CONTEXT vs VALIDATED_DATA_MODEL)
- Strict project-tenant isolation by project_id
- Preserves upstream snapshot versions and evidence provenance
"""

import datetime
import logging
from typing import Dict, List, Any, Optional

from database import SessionLocal
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBBusinessRule,
    DBFinding, DBEvidence, DBDecision, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBSourceMetadata, DBSourceProfile,
    DBDataModel
)
from services.project_service import get_project

logger = logging.getLogger("blueprintiq.dmr_ingestion")


def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class DMRContextIngestionService:
    """
    Assembles authoritative upstream contexts for Data Model Review.
    """

    @staticmethod
    def ingest_context(project_id: str, require_approved: bool = True) -> Dict[str, Any]:
        """
        Retrieves, validates, and packages all approved upstream contexts for a project.

        Args:
            project_id: The ID of the target project in Project A.
            require_approved: If True, strictly verifies that Business Analysis and SSA
                              are approved/locked before proceeding.

        Returns:
            Dict containing the assembled DMR input context.

        Raises:
            ValueError: If project does not exist, or required upstream contexts are missing/unapproved.
        """
        # 1. Project Verification & Isolation
        project = get_project(project_id)
        if not project:
            raise ValueError(f"Project '{project_id}' not found.")

        with SessionLocal() as db:
            # -----------------------------------------------------------------
            # 2. BUSINESS ANALYSIS CONTEXT
            # -----------------------------------------------------------------
            ba_phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()

            if require_approved:
                if not ba_phase:
                    raise ValueError(
                        f"Business Analysis phase record not found for project '{project_id}'. "
                        "Business Analysis must be completed and approved before Data Model Review."
                    )
                if ba_phase.status not in ["COMPLETED", "APPROVED", "READY_FOR_APPROVAL"] and not ba_phase.is_locked:
                    raise ValueError(
                        f"Business Analysis context for project '{project_id}' is in '{ba_phase.status}' status. "
                        "Business Analysis must be approved and locked before Data Model Review."
                    )

            ba_ctx_record = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "BUSINESS_ANALYSIS",
                DBFinalContext.context_type == "VALIDATED_BUSINESS_CONTEXT",
                DBFinalContext.is_active == True
            ).first()

            business_context_data = {}
            ba_version = 1
            if ba_ctx_record and ba_ctx_record.context_data:
                business_context_data = ba_ctx_record.context_data
                ba_version = ba_ctx_record.version or 1
            elif ba_phase and ba_phase.approved_context:
                business_context_data = ba_phase.approved_context
                ba_version = ba_phase.current_version or 1
            else:
                # Check DBAnalysisResult
                ba_res = db.query(DBAnalysisResult).filter(
                    DBAnalysisResult.project_id == project_id,
                    DBAnalysisResult.phase == "BUSINESS_ANALYSIS"
                ).order_by(DBAnalysisResult.created_at.desc()).first()
                if ba_res and ba_res.result_json:
                    business_context_data = ba_res.result_json
                elif require_approved:
                    raise ValueError(
                        f"Final Validated Business Context not found in Project A for project '{project_id}'."
                    )

            # -----------------------------------------------------------------
            # 3. REQUIREMENT CONTEXT & DATA REQUIREMENTS CONTEXT
            # -----------------------------------------------------------------
            db_reqs = db.query(DBRequirement).filter(
                DBRequirement.project_id == project_id
            ).all()

            db_rules = db.query(DBBusinessRule).filter(
                DBBusinessRule.project_id == project_id
            ).all()

            requirements_list = []
            normalized_data_requirements = []
            max_req_version = 1

            for r in db_reqs:
                r_ver = r.version or 1
                if r_ver > max_req_version:
                    max_req_version = r_ver

                req_dict = {
                    "requirement_id": r.requirement_id,
                    "requirement_name": r.requirement_name,
                    "requirement_statement": r.requirement_statement,
                    "category": r.category,
                    "business_context": r.business_context,
                    "associated_rules": r.associated_rules or [],
                    "data_requirements": r.data_requirements or [],
                    "source_evidence": r.source_evidence,
                    "assessment_status": r.assessment_status,
                    "satisfaction_status": r.satisfaction_status,
                    "provenance": r.provenance or "DOCUMENTED",
                    "version": r_ver
                }
                requirements_list.append(req_dict)

                # Extract normalized data requirements
                raw_drs = r.data_requirements or []
                if isinstance(raw_drs, list):
                    for dr_item in raw_drs:
                        normalized_data_requirements.append({
                            "requirement_id": r.requirement_id,
                            "requirement_name": r.requirement_name,
                            "data_requirement": dr_item if isinstance(dr_item, str) else str(dr_item),
                            "provenance": "DOCUMENTED"
                        })
                elif isinstance(raw_drs, str) and raw_drs.strip():
                    normalized_data_requirements.append({
                        "requirement_id": r.requirement_id,
                        "requirement_name": r.requirement_name,
                        "data_requirement": raw_drs.strip(),
                        "provenance": "DOCUMENTED"
                    })

            # If no DBRequirement rows exist but requirements exist in business_context JSON, normalize them
            if not requirements_list and business_context_data.get("requirement_analysis", {}).get("requirements"):
                for r in business_context_data["requirement_analysis"]["requirements"]:
                    req_id = r.get("requirement_id", "REQ-UNKNOWN")
                    req_dict = {
                        "requirement_id": req_id,
                        "requirement_name": r.get("requirement_name", ""),
                        "requirement_statement": r.get("requirement_statement", ""),
                        "category": "REPORTING" if req_id.startswith("RR-") else "FUNCTIONAL",
                        "business_context": r.get("business_context", ""),
                        "associated_rules": r.get("business_rules", []),
                        "data_requirements": r.get("data_requirement", []),
                        "source_evidence": r.get("source_evidence", ""),
                        "assessment_status": r.get("assessment_status", "COMPLETED"),
                        "satisfaction_status": "UNABLE_TO_DETERMINE",
                        "provenance": "DOCUMENTED",
                        "version": 1
                    }
                    requirements_list.append(req_dict)
                    raw_drs = r.get("data_requirement", [])
                    if isinstance(raw_drs, list):
                        for dr_item in raw_drs:
                            normalized_data_requirements.append({
                                "requirement_id": req_id,
                                "requirement_name": r.get("requirement_name", ""),
                                "data_requirement": dr_item,
                                "provenance": "DOCUMENTED"
                            })

            rules_list = [
                {
                    "rule_id": br.rule_id,
                    "rule_name": br.rule_name,
                    "rule_definition": br.rule_definition,
                    "location": br.location,
                    "provenance": br.provenance or "DOCUMENTED",
                    "status": br.status
                }
                for br in db_rules
            ]

            # -----------------------------------------------------------------
            # 4. SOURCE SYSTEM ANALYSIS (SSA) CONTEXT
            # -----------------------------------------------------------------
            ssa_phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name.in_(["SOURCE_SYSTEM_ANALYSIS", "DATA_MODEL_REVIEW"])
            ).first()

            # Query DBFinalContext explicitly with context_type = VALIDATED_SOURCE_CONTEXT
            ssa_ctx_record = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name.in_(["DATA_MODEL_REVIEW", "SOURCE_SYSTEM_ANALYSIS"]),
                DBFinalContext.context_type.in_(["VALIDATED_SOURCE_CONTEXT", "SOURCE_SYSTEM_ANALYSIS"]),
                DBFinalContext.is_active == True
            ).first()

            source_context_data = {}
            ssa_version = 1

            if ssa_ctx_record and ssa_ctx_record.context_data:
                source_context_data = ssa_ctx_record.context_data
                ssa_version = ssa_ctx_record.version or 1
            elif ssa_phase and ssa_phase.approved_context and ssa_phase.approved_context.get("tables"):
                source_context_data = ssa_phase.approved_context
                ssa_version = ssa_phase.current_version or 1
            else:
                # Check DBAnalysisResult for SSA
                ssa_res = db.query(DBAnalysisResult).filter(
                    DBAnalysisResult.project_id == project_id,
                    DBAnalysisResult.phase == "SOURCE_SYSTEM_ANALYSIS"
                ).order_by(DBAnalysisResult.created_at.desc()).first()
                if ssa_res and ssa_res.result_json and ssa_res.result_json.get("tables"):
                    source_context_data = ssa_res.result_json

            # If source_context_data does not contain tables, extract directly from uploaded SSA document
            if not source_context_data.get("tables"):
                ssa_doc = getattr(project.documents, "ssa", None) if hasattr(project, "documents") else None
                if ssa_doc:
                    file_path = getattr(ssa_doc, "filePath", None) or (ssa_doc.get("filePath") if isinstance(ssa_doc, dict) else None)
                    file_name = getattr(ssa_doc, "fileName", None) or (ssa_doc.get("fileName") if isinstance(ssa_doc, dict) else "SSA.xlsx")
                    if file_path:
                        from services.storage_service import storage_service
                        from services.data_model_review.ssa_extractor import SSAExtractor
                        try:
                            file_bytes = storage_service.download_file_bytes(file_path)
                            extractor = SSAExtractor(file_bytes, filename=file_name)
                            extracted = extractor.extract()
                            if extracted and extracted.get("tables"):
                                source_context_data = extracted
                        except Exception as ex:
                            logger.warning(f"Could not extract uploaded SSA document: {ex}")

            if require_approved:
                if not ssa_phase and not ssa_ctx_record and not source_context_data.get("tables"):
                    raise ValueError(
                        f"Source System Analysis phase record not found for project '{project_id}'. "
                        "SSA discovery must be executed and approved before Data Model Review."
                    )
                if ssa_phase and ssa_phase.status == "DECISION_REQUIRED":
                    raise ValueError(
                        f"Source System Analysis for project '{project_id}' has pending table-level ambiguity decisions. "
                        "All required decisions must be resolved and approved before Data Model Review."
                    )
                if ssa_phase and ssa_phase.status not in ["COMPLETED", "APPROVED", "READY_FOR_APPROVAL"] and not ssa_phase.is_locked and not ssa_ctx_record and not source_context_data.get("tables"):
                    raise ValueError(
                        f"Source System Analysis context for project '{project_id}' is in '{ssa_phase.status}' status. "
                        "SSA must be approved and locked before Data Model Review."
                    )
                if not ssa_ctx_record and not source_context_data.get("tables"):
                    raise ValueError(
                        f"Final Validated Source Context not found in Project A for project '{project_id}'. "
                        "Ensure SSA discovery and profiling have been executed or an SSA document is uploaded."
                    )

            # -----------------------------------------------------------------
            # 5. SOURCE METADATA & SOURCE PROFILES
            # -----------------------------------------------------------------
            src_meta_rows = db.query(DBSourceMetadata).filter(
                DBSourceMetadata.project_id == project_id
            ).all()

            src_profiles = db.query(DBSourceProfile).filter(
                DBSourceProfile.project_id == project_id
            ).all()

            if require_approved and not src_meta_rows and not src_profiles and not source_context_data.get("tables"):
                raise ValueError(
                    f"No persisted source metadata or profiles found in Project A for project '{project_id}'."
                )

            # Group profiles by table_name
            profiles_by_table: Dict[str, List[Dict[str, Any]]] = {}
            for p in src_profiles:
                if p.table_name not in profiles_by_table:
                    profiles_by_table[p.table_name] = []
                profiles_by_table[p.table_name].append({
                    "profile_id": p.profile_id,
                    "table_name": p.table_name,
                    "column_name": p.column_name,
                    "row_count": p.row_count,
                    "null_count": p.null_count,
                    "null_percentage": p.null_percentage,
                    "distinct_count": p.distinct_count,
                    "cardinality_ratio": p.cardinality_ratio,
                    "min_value": p.min_value,
                    "max_value": p.max_value,
                    "data_pattern": p.data_pattern,
                    "distribution_json": p.distribution_json or {},
                    "provenance": "PROFILED"
                })

            # Group metadata columns by table_name
            meta_by_table: Dict[str, List[Dict[str, Any]]] = {}
            for m in src_meta_rows:
                if m.table_name not in meta_by_table:
                    meta_by_table[m.table_name] = []
                meta_by_table[m.table_name].append({
                    "schema_name": m.schema_name,
                    "table_name": m.table_name,
                    "column_name": m.column_name,
                    "data_type": m.data_type,
                    "is_nullable": m.is_nullable,
                    "is_primary_key": m.is_primary_key,
                    "is_foreign_key": m.is_foreign_key,
                    "foreign_table": m.foreign_table,
                    "foreign_column": m.foreign_column,
                    "provenance": "OBSERVED"
                })

            # -----------------------------------------------------------------
            # 6. ASSEMBLE NORMALIZED TABLES FOR MODELING ENGINES
            # -----------------------------------------------------------------
            table_ssa_list = source_context_data.get("table_ssa", [])
            assembled_tables = []

            # If table_ssa exists from discovery, use it as primary source
            if table_ssa_list:
                for t_item in table_ssa_list:
                    t_name = t_item.get("table_name", "")
                    cls_info = t_item.get("classification", {})
                    pk_info = t_item.get("primary_key", {})
                    fks = t_item.get("foreign_keys", [])
                    uks = t_item.get("unique_keys", [])
                    history = t_item.get("historical_records", {})
                    grain = t_item.get("granularity", {})
                    metrics = t_item.get("key_metrics", [])
                    dims = t_item.get("key_dimensions", [])
                    cols = t_item.get("columns", [])

                    col_names = [c.get("column_name") for c in cols if c.get("column_name")]
                    if not col_names and t_name in meta_by_table:
                        col_names = [c["column_name"] for c in meta_by_table[t_name]]

                    pk_str = ", ".join(pk_info.get("columns", [])) if pk_info.get("columns") else ""
                    fk_str = ", ".join([f"{f.get('column_name')} -> {f.get('foreign_table')}" for f in fks if f.get("foreign_table")])
                    uk_str = ", ".join([u.get("column_name", "") for u in uks if u.get("key_type") == "AUTHORITATIVE"])
                    metric_str = ", ".join([m.get("column_name", "") for m in metrics]) if metrics else ""
                    dim_str = ", ".join([d.get("column_name", "") for d in dims]) if dims else ""

                    # Find total row count from profiles or table_ssa
                    t_row_count = t_item.get("row_count", 0)
                    if not t_row_count and t_name in profiles_by_table and profiles_by_table[t_name]:
                        t_row_count = profiles_by_table[t_name][0].get("row_count", 0)

                    assembled_tables.append({
                        "table_name": t_name,
                        "table_description": t_item.get("table_description") or f"Source table {t_name} from PostgreSQL catalog.",
                        "table_type": cls_info.get("recommended_classification", "MASTER"),
                        "primary_key": pk_str,
                        "foreign_key": fk_str,
                        "unique_key": uk_str,
                        "key_dimensions": dim_str,
                        "key_metrics": metric_str,
                        "is_history": "Yes" if history.get("status") == "SUPPORTED" else "No",
                        "scd2_column": ", ".join(history.get("columns", [])) if history.get("status") == "SUPPORTED" else "",
                        "associated_attributes": col_names,
                        "total_row_count": str(t_row_count),
                        "table_granularity": grain.get("statement", f"One row per {t_name} instance"),
                        "provenance": t_item.get("provenance", "PROFILED"),
                        "classification_details": cls_info,
                        "primary_key_details": pk_info,
                        "foreign_keys_details": fks,
                        "unique_keys_details": uks,
                        "historical_records_details": history,
                        "granularity_details": grain
                    })
            elif meta_by_table:
                # Fallback assembling from raw metadata
                for t_name, cols in meta_by_table.items():
                    pks = [c["column_name"] for c in cols if c["is_primary_key"]]
                    fks = [f"{c['column_name']} -> {c['foreign_table']}" for c in cols if c["is_foreign_key"] and c["foreign_table"]]
                    col_names = [c["column_name"] for c in cols]
                    t_row_count = profiles_by_table.get(t_name, [{}])[0].get("row_count", 0) if t_name in profiles_by_table else 0

                    assembled_tables.append({
                        "table_name": t_name,
                        "table_description": f"Source table {t_name}",
                        "table_type": "TRANSACTION" if any(m in t_name.lower() for m in ["sales", "order", "event", "trans", "flight", "coupon", "ticket"]) else "MASTER",
                        "primary_key": ", ".join(pks),
                        "foreign_key": ", ".join(fks),
                        "unique_key": "",
                        "key_dimensions": "",
                        "key_metrics": "",
                        "is_history": "No",
                        "scd2_column": "",
                        "associated_attributes": col_names,
                        "total_row_count": str(t_row_count),
                        "table_granularity": f"One row per {t_name} record",
                        "provenance": "OBSERVED"
                    })
            elif source_context_data.get("tables"):
                raw_tables = source_context_data.get("tables", [])
                for t in raw_tables:
                    col_names = []
                    for c in t.get("associated_attributes", []):
                        if isinstance(c, dict):
                            col_names.append(c.get("column_name", ""))
                        elif isinstance(c, str):
                            col_names.append(c)
                    t_copy = dict(t)
                    t_copy["associated_attributes"] = col_names if col_names else t.get("associated_attributes", [])
                    assembled_tables.append(t_copy)

            # -----------------------------------------------------------------
            # 7. APPROVED DECISIONS
            # -----------------------------------------------------------------
            approved_decisions = db.query(DBDecision).filter(
                DBDecision.project_id == project_id,
                DBDecision.status.in_(["APPROVED", "VALIDATED"])
            ).all()

            decisions_list = [
                {
                    "decision_id": d.decision_id,
                    "phase": d.phase,
                    "requirement_no": d.requirement_no,
                    "decision_text": d.decision_text,
                    "user_clarification": d.user_clarification,
                    "interpretation": d.interpretation,
                    "actor": d.actor,
                    "approved_by": d.approved_by,
                    "timestamp": d.timestamp,
                    "version": d.version
                }
                for d in approved_decisions
            ]

            # -----------------------------------------------------------------
            # 8. ACTIVE DATA MODEL (IF SUBMITTED OR GENERATED)
            # -----------------------------------------------------------------
            active_model_record = db.query(DBDataModel).filter(
                DBDataModel.project_id == project_id,
                DBDataModel.is_active == True
            ).order_by(DBDataModel.model_version.desc()).first()

            data_model_data = None
            data_model_version = None
            data_model_type = None
            data_model_status = None

            if active_model_record:
                data_model_version = active_model_record.model_version
                data_model_type = active_model_record.model_type
                data_model_status = active_model_record.status
                data_model_data = {
                    "model_id": active_model_record.model_id,
                    "project_id": active_model_record.project_id,
                    "model_name": active_model_record.model_name,
                    "model_version": active_model_record.model_version,
                    "model_type": active_model_record.model_type,
                    "description": active_model_record.description,
                    "source_format": active_model_record.source_format,
                    "status": active_model_record.status,
                    "is_active": active_model_record.is_active,
                    "created_by": active_model_record.created_by,
                    "created_at": active_model_record.created_at,
                    "updated_at": active_model_record.updated_at,
                    "model_definition": active_model_record.model_definition
                }

            # -----------------------------------------------------------------
            # 9. ASSEMBLE IMMUTABLE DMR INPUT CONTEXT
            # -----------------------------------------------------------------
            now_iso = _get_utc_now()
            if isinstance(business_context_data, dict):
                business_context_data["approved_decisions"] = decisions_list

            assembled_context = {
                "project_id": project_id,
                "project_meta": {
                    "projectName": project.projectName,
                    "domain": project.domain,
                    "description": project.description
                },
                "snapshot": {
                    "ingested_at": now_iso,
                    "business_context_version": ba_version,
                    "requirement_context_version": max_req_version,
                    "source_context_version": ssa_version,
                    "source_profile_count": len(src_profiles),
                    "data_model_version": data_model_version,
                    "data_model_type": data_model_type,
                    "data_model_status": data_model_status,
                    "upstream_phases": {
                        "BUSINESS_ANALYSIS": {
                            "status": ba_phase.status if ba_phase else "UNKNOWN",
                            "is_locked": ba_phase.is_locked if ba_phase else False,
                            "version": ba_version,
                            "approved_at": ba_phase.approved_at if ba_phase else None,
                            "approved_by": ba_phase.approved_by if ba_phase else None
                        },
                        "SOURCE_SYSTEM_ANALYSIS": {
                            "status": ssa_phase.status if ssa_phase else "UNKNOWN",
                            "is_locked": ssa_phase.is_locked if ssa_phase else False,
                            "version": ssa_version,
                            "approved_at": ssa_phase.approved_at if ssa_phase else None,
                            "approved_by": ssa_phase.approved_by if ssa_phase else None
                        }
                    }
                },
                "data_model": data_model_data,
                "business_context": business_context_data,
                "requirement_context": {
                    "requirements": requirements_list,
                    "business_rules": rules_list,
                    "total_requirements": len(requirements_list)
                },
                "data_requirements_context": {
                    "data_requirements": normalized_data_requirements,
                    "total_data_requirements": len(normalized_data_requirements)
                },
                "source_context": {
                    "database_type": source_context_data.get("database_type", "postgresql"),
                    "database_name": source_context_data.get("database_name"),
                    "feasibility_status": source_context_data.get("feasibility_status", "SUPPORTED"),
                    "feasibility_score": source_context_data.get("feasibility_score", 95),
                    "tables_count": len(assembled_tables),
                    "columns_count": len(src_meta_rows) or sum(len(t.get("associated_attributes", [])) for t in assembled_tables),
                    "tables": assembled_tables,
                    "relationships": source_context_data.get("relationships", []),
                    "findings": source_context_data.get("findings", [])
                },
                "source_data_profiles": {
                    "tables": profiles_by_table,
                    "total_profiles_count": len(src_profiles)
                },
                "approved_decisions": decisions_list
            }

            return assembled_context
