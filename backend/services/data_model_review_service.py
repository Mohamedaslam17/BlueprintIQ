import os
import uuid
import datetime
from typing import Optional, Dict, Any
from database import SessionLocal
from models.db_models import (
    DBProjectPhase, DBSourceMetadata, DBSourceProfile,
    DBDataModelEntity, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBFinding, DBEvidence
)
from services.project_service import get_project, update_project
from services.storage_service import storage_service
from services.data_model_review.providers.deterministic_provider import DeterministicDataModelReviewProvider
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review.governance_service import DMRGovernanceService

_provider = DeterministicDataModelReviewProvider()

def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def run_data_model_review(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None

    # 2. Ingest Approved Upstream Contexts from Project A
    # (Business Context, Requirement Context, Data Requirements Context,
    #  Source Context, Source Profiles, Approved Decisions)
    dmr_context = DMRContextIngestionService.ingest_context(project_id, require_approved=True)

    # 3. Initialize DB Analysis Run Record
    start_time = _get_utc_now()
    run_id = f"run_dmr_{uuid.uuid4().hex[:8]}"
    with SessionLocal() as db:
        analysis_run = DBAnalysisRun(
            id=run_id,
            project_id=project_id,
            phase="DATA_MODEL_REVIEW",
            artifact_version_id=getattr(project.documents.ssa, "versionId", None) if hasattr(project.documents.ssa, "versionId") else None,
            provider="DETERMINISTIC",
            status="RUNNING",
            started_at=start_time
        )
        db.add(analysis_run)
        db.commit()

    try:
        # 4. Execute Data Model Review Provider with Ingested Context
        options = {
            "project_meta": {
                "projectName": project.projectName,
                "domain": project.domain,
                "description": project.description
            }
        }
        analysis_result = _provider.review(dmr_context=dmr_context, project_id=project_id, options=options)

        # 7. Persist to Relational Database
        now = _get_utc_now()
        with SessionLocal() as db:
            # 7.1 Persist Analysis Result
            result_record = DBAnalysisResult(
                analysis_run_id=run_id,
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                result_json=analysis_result,
                created_at=now
            )
            db.add(result_record)

            # 7.2 Update Analysis Run to COMPLETED
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "COMPLETED"
                db_run.completed_at = now

            # 7.3 Project Phase record
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()
            
            score = analysis_result.get("modelingScore", 94)
            if not phase:
                phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="DATA_MODEL_REVIEW",
                    status="READY_FOR_APPROVAL",
                    version=1,
                    current_version=1,
                    readiness_score=score,
                    is_locked=False,
                    approved_context=analysis_result,
                    created_at=now,
                    updated_at=now
                )
                db.add(phase)
            else:
                phase.status = "READY_FOR_APPROVAL"
                phase.readiness_score = score
                phase.approved_context = analysis_result
                phase.updated_at = now

            # 7.4 Persist Source Metadata & Source Profiles
            profiles = analysis_result.get("source_profiles", [])
            for prof in profiles:
                t_name = prof["table_name"]
                for col in prof.get("columns", []):
                    c_name = col["column_name"]
                    prof_id = f"PROF_{project_id}_{t_name}_{c_name}"
                    existing_prof = db.query(DBSourceProfile).filter(
                        DBSourceProfile.project_id == project_id,
                        DBSourceProfile.profile_id == prof_id
                    ).first()
                    
                    if not existing_prof:
                        db_prof = DBSourceProfile(
                            profile_id=prof_id,
                            project_id=project_id,
                            table_name=t_name,
                            column_name=c_name,
                            row_count=col.get("row_count", 0),
                            null_count=col.get("null_count", 0),
                            null_percentage=col.get("null_percentage", 0.0),
                            distinct_count=col.get("distinct_count", 0),
                            cardinality_ratio=col.get("cardinality_ratio", 0.0)
                        )
                        db.add(db_prof)
                    else:
                        existing_prof.row_count = col.get("row_count", 0)
                        existing_prof.null_count = col.get("null_count", 0)
                        existing_prof.null_percentage = col.get("null_percentage", 0.0)
                        existing_prof.distinct_count = col.get("distinct_count", 0)
                        existing_prof.cardinality_ratio = col.get("cardinality_ratio", 0.0)

            # 7.5 Persist Data Model Entities (Facts & Dimensions)
            pdm = analysis_result.get("pdm", {})
            for dim in pdm.get("dimensions", []):
                t_name = dim["tableName"]
                e_id = f"ENT_{project_id}_{t_name}"
                existing_ent = db.query(DBDataModelEntity).filter(
                    DBDataModelEntity.project_id == project_id,
                    DBDataModelEntity.entity_id == e_id
                ).first()
                
                if not existing_ent:
                    db_ent = DBDataModelEntity(
                        entity_id=e_id,
                        project_id=project_id,
                        entity_name=t_name,
                        entity_type="DIMENSION",
                        primary_key=dim["columns"][0]["name"] if dim.get("columns") else "sk",
                        grain="One row per business entity instance",
                        business_description=dim.get("purpose", ""),
                        scd_type=dim.get("scdStrategy", "SCD Type 1"),
                        attributes_json=dim.get("columns", [])
                    )
                    db.add(db_ent)

            for fct in pdm.get("facts", []):
                t_name = fct["tableName"]
                e_id = f"ENT_{project_id}_{t_name}"
                existing_ent = db.query(DBDataModelEntity).filter(
                    DBDataModelEntity.project_id == project_id,
                    DBDataModelEntity.entity_id == e_id
                ).first()
                
                if not existing_ent:
                    db_ent = DBDataModelEntity(
                        entity_id=e_id,
                        project_id=project_id,
                        entity_name=t_name,
                        entity_type="FACT",
                        primary_key=fct["columns"][0]["name"] if fct.get("columns") else "sk",
                        grain=fct.get("grain", "One row per atomic business event"),
                        business_description=fct.get("purpose", ""),
                        scd_type="N/A",
                        attributes_json=fct.get("columns", [])
                    )
                    db.add(db_ent)

            # 7.6 Save Audit Event
            evt = DBAuditEvent(
                event_id=f"EVT-DMR-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                action="DATA_MODEL_REVIEW_COMPLETED",
                title="Data Model Review Completed",
                description=f"Analysis run '{run_id}' executed. Profiled {len(profiles)} source tables and derived Kimball star schema with {len(pdm.get('dimensions', []))} dimensions and {len(pdm.get('facts', []))} facts.",
                actor="Deterministic Data Modeler",
                timestamp=now,
                metadata_json={"run_id": run_id, "modeling_score": score, "source_tables": len(profiles)}
            )
            db.add(evt)

            # 7.7 Save Final Validated Data Model Context
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            if not final_ctx:
                final_ctx = DBFinalContext(
                    context_id=f"CTX-DMR-{project_id}",
                    project_id=project_id,
                    phase_name="DATA_MODEL_REVIEW",
                    version=1,
                    context_type="VALIDATED_DATA_MODEL",
                    context_data=analysis_result,
                    is_active=True,
                    created_at=now
                )
                db.add(final_ctx)
            else:
                final_ctx.context_data = analysis_result

            db.commit()

        # 8. Update project workflow state
        project.documents.ssa.status = "COMPLETED"
        for stage in project.stages:
            if stage.id in ["brd", "ssa"]:
                stage.status = "COMPLETED"
            elif stage.id == "sttm" and stage.status != "COMPLETED":
                stage.status = "CURRENT"
                
        project.progress = max(project.progress, 50)
        project.currentStage = "STTM"
        
        update_project(project_id, project.model_dump() if hasattr(project, "model_dump") else project.dict())
        return analysis_result

    except Exception as e:
        with SessionLocal() as db:
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "FAILED"
                db_run.error_message = str(e)
                db_run.completed_at = _get_utc_now()
                db.commit()
        raise e

def get_data_model_review(project_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve saved Data Model Review context from DB."""
    with SessionLocal() as db:
        # Check Analysis Result first
        res_record = db.query(DBAnalysisResult).filter(
            DBAnalysisResult.project_id == project_id,
            DBAnalysisResult.phase == "DATA_MODEL_REVIEW"
        ).order_by(DBAnalysisResult.created_at.desc()).first()
        if res_record and res_record.result_json:
            return res_record.result_json

        # Fallback to FinalContext (VALIDATED_DATA_MODEL or VALIDATED_SOURCE_CONTEXT)
        ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name.in_(["DATA_MODEL_REVIEW", "SOURCE_SYSTEM_ANALYSIS"]),
            DBFinalContext.context_type.in_(["VALIDATED_DATA_MODEL", "VALIDATED_SOURCE_CONTEXT", "SOURCE_SYSTEM_ANALYSIS"])
        ).first()
        if ctx and ctx.context_data:
            return ctx.context_data

        # Fallback to ProjectPhase approved_context
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name.in_(["DATA_MODEL_REVIEW", "SOURCE_SYSTEM_ANALYSIS"])
        ).first()
        if phase and phase.approved_context:
            return phase.approved_context

    # Fallback to source discovery (including on-demand query execution auto-synthesis)
    from services.data_model_review.ssa_discovery_service import get_source_discovery
    discovery = get_source_discovery(project_id)
    if discovery:
        return discovery

    return None


def generate_model_proposal_for_project(
    project_id: str,
    created_by: str = "Lead Data Architect"
) -> Dict[str, Any]:
    """
    Generates a proposed dimensional data model from approved SSA context in Project A,
    converts it to a canonical DataModelInput with model_type='GENERATED_PROPOSAL'
    and status='PROPOSED', and persists it into Project A.
    """
    from services.data_model_review.model_service import DataModelService
    from services.data_model_review.dimensional_modeling_engine import DimensionalModelingEngine

    project = get_project(project_id)
    if not project:
        raise ValueError(f"Project '{project_id}' not found.")

    # 1. Ingest approved upstream context from Project A
    dmr_context = DMRContextIngestionService.ingest_context(project_id, require_approved=True)

    b_ctx = dmr_context.get("business_context", {})
    s_ctx = dmr_context.get("source_context", {})
    p_meta = dmr_context.get("project_meta", {
        "projectName": project.projectName,
        "domain": project.domain,
        "description": project.description
    })

    ssa_data = {
        "tables_count": s_ctx.get("tables_count", len(s_ctx.get("tables", []))),
        "tables": s_ctx.get("tables", [])
    }

    # 2. Derive dimensional model using Kimball Star Schema rules
    modeler = DimensionalModelingEngine(ssa_data, b_ctx, project_meta=p_meta)
    model_result = modeler.generate_model()
    pdm = model_result.get("pdm", {})

    # 3. Convert to canonical DataModelInput
    canonical_model = DataModelService.convert_generated_proposal_to_canonical(
        generated_pdm=pdm,
        project_id=project_id,
        project_name=project.projectName,
        created_by=created_by
    )

    # 4. Submit & persist into Project A
    persisted = DataModelService.submit_data_model(
        project_id=project_id,
        model_data=canonical_model,
        created_by=created_by
    )

    return persisted


def validate_project_data_model(
    project_id: str,
    model_version: Optional[int] = None,
    created_by: str = "Lead Data Architect"
) -> Dict[str, Any]:
    """
    Executes the independent 16-point Data Model Validation Engine against the specified
    (or active) model version, binding to approved upstream DMR context in Project A.

    Guarantees:
    - Pure Project A persistence (Zero Project B connection)
    - Zero approval or phase-locking side-effects (does NOT create VALIDATED_DATA_MODEL)
    - Records exact model_version and upstream snapshot versions
    - Generates structured findings with evidence without arbitrary percentage scores
    """
    from services.data_model_review.model_service import DataModelService
    from services.data_model_review.validation_engine import ModelValidationEngine

    project = get_project(project_id)
    if not project:
        raise ValueError(f"Project '{project_id}' not found.")

    # 1. Retrieve target canonical model
    if model_version is not None:
        model_record = DataModelService.get_model_by_version(project_id, version=model_version)
        if not model_record:
            raise ValueError(f"Data model version {model_version} not found for project '{project_id}'.")
    else:
        model_record = DataModelService.get_active_model_for_review(project_id)
        if not model_record:
            raise ValueError(f"No active data model found for project '{project_id}'. Submit or generate a model before validation.")

    # 2. Ingest approved upstream DMR context from Project A
    dmr_context = DMRContextIngestionService.ingest_context(project_id, require_approved=True)

    # 3. Initialize Analysis Run
    start_time = _get_utc_now()
    run_id = f"run_val_{uuid.uuid4().hex[:8]}"

    with SessionLocal() as db:
        analysis_run = DBAnalysisRun(
            id=run_id,
            project_id=project_id,
            phase="DATA_MODEL_REVIEW",
            provider="DETERMINISTIC",
            status="RUNNING",
            started_at=start_time
        )
        db.add(analysis_run)
        db.commit()

    try:
        # 4. Execute Validation Engine
        engine = ModelValidationEngine(dmr_context=dmr_context, model=model_record["model_definition"])
        validation_result = engine.validate()
        validation_result["analysis_run_id"] = run_id
        validation_result["run_id"] = run_id

        now = _get_utc_now()
        with SessionLocal() as db:
            # 5.1 Persist Analysis Result
            result_record = DBAnalysisResult(
                analysis_run_id=run_id,
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                result_json=validation_result,
                created_at=now
            )
            db.add(result_record)

            # 5.2 Complete Analysis Run
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "COMPLETED"
                db_run.completed_at = now

            # 5.3 Record Audit Event
            audit_event = DBAuditEvent(
                event_id=f"evt_val_run_{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="DATA_MODEL_VALIDATION",
                entity_id=model_record["model_id"],
                event_type="MODEL_VALIDATION_EXECUTED",
                action="RUN_VALIDATION_ENGINE",
                title=f"Model Validation Run Executed (v{model_record['model_version']})",
                description=f"Independent validation completed with overall status '{validation_result['overall_status']}'. Total findings: {len(validation_result.get('all_findings', []))}.",
                actor=created_by or "Lead Data Architect",
                metadata_json={
                    "validation_run_id": run_id,
                    "model_id": model_record["model_id"],
                    "model_version": model_record["model_version"],
                    "overall_status": validation_result["overall_status"],
                    "findings_summary": validation_result["findings_summary"]
                },
                timestamp=now
            )
            db.add(audit_event)
            db.commit()

        # 5.4 Persist findings and evidence via DMRGovernanceService
        DMRGovernanceService.persist_validation_findings(
            project_id=project_id,
            run_id=run_id,
            model_id=model_record["model_id"],
            model_version=model_record["model_version"],
            findings=validation_result.get("all_findings", []),
            actor=created_by or "Lead Data Architect"
        )

        return validation_result

    except Exception as e:
        with SessionLocal() as db:
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "FAILED"
                db_run.error_message = str(e)
                db_run.completed_at = _get_utc_now()
                db.commit()
        raise e


def get_data_model_validation_results(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves the latest persisted validation results for a project.
    """
    with SessionLocal() as db:
        res_record = db.query(DBAnalysisResult).filter(
            DBAnalysisResult.project_id == project_id,
            DBAnalysisResult.phase == "DATA_MODEL_REVIEW"
        ).order_by(DBAnalysisResult.created_at.desc()).first()

        if res_record and res_record.result_json and "checks" in res_record.result_json:
            return res_record.result_json

    return None


