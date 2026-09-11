import os
import uuid
import datetime
from typing import Optional, Dict, Any
from database import SessionLocal
from models.db_models import (
    DBProjectPhase, DBSTTMMapping, DBRequirementSatisfaction,
    DBAuditEvent, DBFinalContext, DBRequirement,
    DBAnalysisRun, DBAnalysisResult
)
from services.project_service import get_project, update_project
from services.storage_service import storage_service
from services.mapping_validation.providers.deterministic_provider import DeterministicMappingValidationProvider

_provider = DeterministicMappingValidationProvider()

def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def run_mapping_validation(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None

    # 2. Verify approved Data Model Review final context exists
    with SessionLocal() as db:
        dmr_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
            DBFinalContext.context_type == "VALIDATED_DATA_MODEL",
            DBFinalContext.is_active == True
        ).first()
        if not dmr_ctx or not dmr_ctx.context_data:
            raise ValueError(
                f"Mapping Validation requires an approved and locked VALIDATED_DATA_MODEL context for project '{project_id}'. Complete and approve Data Model Review first."
            )

    # 3. Verify STTM is uploaded
    if project.documents.sttm.status not in ["UPLOADED", "COMPLETED"]:
        raise ValueError("STTM must be uploaded before Mapping Validation.")

    # 3. Locate STTM document file or storage reference
    doc_source = None
    sttm_doc = project.documents.sttm
    storage_ref = getattr(sttm_doc, "storageReference", None) or getattr(sttm_doc, "filePath", None)
    if not storage_ref and isinstance(sttm_doc, dict):
        storage_ref = sttm_doc.get("storageReference") or sttm_doc.get("filePath")

    if storage_ref:
        try:
            doc_source = storage_service.download_file_bytes(storage_ref)
        except Exception:
            if isinstance(storage_ref, str) and os.path.exists(storage_ref):
                doc_source = storage_ref

    # Fallback to reference STTM
    if not doc_source:
        ref_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reference_data", "sttm", "STTM.xlsx")
        if os.path.exists(ref_path):
            doc_source = ref_path
        else:
            raise FileNotFoundError("STTM source document not found on server.")

    # 4. Fetch context from DB
    business_context = {}
    data_model_context = {}
    with SessionLocal() as db:
        ba_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "BUSINESS_ANALYSIS"
        ).first()
        if ba_ctx and ba_ctx.context_data:
            business_context = ba_ctx.context_data
        else:
            ba_res_rec = db.query(DBAnalysisResult).filter(
                DBAnalysisResult.project_id == project_id,
                DBAnalysisResult.phase == "BUSINESS_ANALYSIS"
            ).order_by(DBAnalysisResult.created_at.desc()).first()
            if ba_res_rec and ba_res_rec.result_json:
                business_context = ba_res_rec.result_json
            else:
                ba_phase = db.query(DBProjectPhase).filter(
                    DBProjectPhase.project_id == project_id,
                    DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
                ).first()
                if ba_phase and ba_phase.approved_context:
                    business_context = ba_phase.approved_context

        dmr_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
            DBFinalContext.context_type == "VALIDATED_DATA_MODEL",
            DBFinalContext.is_active == True
        ).first()
        if dmr_ctx and dmr_ctx.context_data:
            data_model_context = dmr_ctx.context_data
        else:
            raise ValueError(
                f"Mapping Validation requires an approved and locked VALIDATED_DATA_MODEL context for project '{project_id}'. Complete and approve Data Model Review first."
            )

    # 5. Initialize DB Analysis Run Record
    start_time = _get_utc_now()
    run_id = f"run_mv_{uuid.uuid4().hex[:8]}"
    with SessionLocal() as db:
        analysis_run = DBAnalysisRun(
            id=run_id,
            project_id=project_id,
            phase="MAPPING_VALIDATION",
            artifact_version_id=getattr(project.documents.sttm, "versionId", None) if hasattr(project.documents.sttm, "versionId") else None,
            provider="DETERMINISTIC",
            status="RUNNING",
            started_at=start_time
        )
        db.add(analysis_run)
        db.commit()

    try:
        # 6. Run Mapping Validation Provider
        analysis_result = _provider.validate(doc_source, data_model_context, business_context, project_id)

        # 7. Persist to Database
        now = _get_utc_now()
        with SessionLocal() as db:
            # 7.1 Persist Analysis Result
            result_record = DBAnalysisResult(
                analysis_run_id=run_id,
                project_id=project_id,
                phase="MAPPING_VALIDATION",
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
                DBProjectPhase.phase_name == "MAPPING_VALIDATION"
            ).first()
            
            score = analysis_result.get("overallScore", 90)
            if not phase:
                phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="MAPPING_VALIDATION",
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

            # 7.4 Persist STTM Mappings
            mappings = analysis_result.get("mappingValidation", [])
            for idx, m in enumerate(mappings, start=1):
                m_id = f"MAP_{project_id}_{idx}"
                existing_map = db.query(DBSTTMMapping).filter(
                    DBSTTMMapping.project_id == project_id,
                    DBSTTMMapping.mapping_id == m_id
                ).first()
                
                if not existing_map:
                    db_map = DBSTTMMapping(
                        mapping_id=m_id,
                        project_id=project_id,
                        target_table=m.get("target_table", ""),
                        target_column=m.get("target_column", ""),
                        source_table=m.get("source_table", ""),
                        source_column=m.get("source_column", ""),
                        transformation_rule=m.get("transformation_rule", ""),
                        business_rule_id=m.get("business_rule_id", ""),
                        status=m.get("status", "VALIDATED"),
                        confidence=m.get("confidence", "HIGH")
                    )
                    db.add(db_map)
                else:
                    existing_map.status = m.get("status", "VALIDATED")
                    existing_map.transformation_rule = m.get("transformation_rule", "")

            # 7.5 Persist Requirement Satisfaction & Update DBRequirements
            satisfactions = analysis_result.get("requirementSatisfaction") or analysis_result.get("requirementTraceability") or []
            for sat in satisfactions:
                req_id = sat.get("requirementId") or sat.get("requirement_id") or ""
                if not req_id:
                    continue
                sat_id = f"SAT_{project_id}_{req_id}"
                status = sat.get("status") or sat.get("satisfactionStatus") or "FULLY_SATISFIED"
                
                related_tables = sat.get("relatedPdmTables", [])
                model_elem = ", ".join(related_tables) if isinstance(related_tables, list) else str(related_tables)
                related_maps = sat.get("relatedMappings", [])
                sttm_map = ", ".join(related_maps) if isinstance(related_maps, list) else str(related_maps)

                existing_sat = db.query(DBRequirementSatisfaction).filter(
                    DBRequirementSatisfaction.project_id == project_id,
                    DBRequirementSatisfaction.satisfaction_id == sat_id
                ).first()
                
                if not existing_sat:
                    db_sat = DBRequirementSatisfaction(
                        satisfaction_id=sat_id,
                        project_id=project_id,
                        requirement_id=req_id,
                        status=status,
                        data_requirement=sat.get("businessObjective") or sat.get("dataRequirement", ""),
                        source_evidence=sat.get("evidence") or sat.get("sourceEvidence", ""),
                        model_element=model_elem or sat.get("modelElement", ""),
                        sttm_mapping=sttm_map or sat.get("sttmMapping", ""),
                        rationale=sat.get("rationale") or sat.get("evidence", "")
                    )
                    db.add(db_sat)
                else:
                    existing_sat.status = status
                    existing_sat.model_element = model_elem
                    existing_sat.sttm_mapping = sttm_map
                    existing_sat.rationale = sat.get("rationale") or sat.get("evidence", "")

                # Update requirement satisfaction status in DBRequirement
                db_req = db.query(DBRequirement).filter(
                    DBRequirement.project_id == project_id,
                    DBRequirement.requirement_id == req_id
                ).first()
                if db_req:
                    db_req.satisfaction_status = status
                    db_req.updated_at = now

            # 7.6 Save Audit Event
            evt = DBAuditEvent(
                event_id=f"EVT-MV-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="MAPPING_VALIDATION",
                action="MAPPING_VALIDATION_COMPLETED",
                title="Mapping Validation & Requirement Satisfaction Completed",
                description=f"Analysis run '{run_id}' executed. Validated {len(mappings)} mappings and verified satisfaction for {len(satisfactions)} requirements.",
                actor="Deterministic Mapping Validator",
                timestamp=now,
                metadata_json={"run_id": run_id, "validation_score": score, "mappings_count": len(mappings)}
            )
            db.add(evt)

            # 7.7 Save Final Validated Mapping Context
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "MAPPING_VALIDATION"
            ).first()
            if not final_ctx:
                final_ctx = DBFinalContext(
                    context_id=f"CTX-MV-{project_id}",
                    project_id=project_id,
                    phase_name="MAPPING_VALIDATION",
                    version=1,
                    context_type="VALIDATED_MAPPINGS",
                    context_data=analysis_result,
                    is_active=True,
                    created_at=now
                )
                db.add(final_ctx)
            else:
                final_ctx.context_data = analysis_result

            db.commit()

        # 8. Update project workflow state
        project.documents.sttm.status = "COMPLETED"
        for stage in project.stages:
            if stage.id in ["brd", "ssa", "sttm"]:
                stage.status = "COMPLETED"
            elif stage.id == "readiness" and stage.status != "COMPLETED":
                stage.status = "CURRENT"
                
        project.progress = max(project.progress, 75)
        project.currentStage = "READINESS"
        
        update_project(project_id, project.dict())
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

def get_mapping_validation(project_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve saved Mapping Validation context from DB."""
    with SessionLocal() as db:
        # Check Analysis Result first
        res_record = db.query(DBAnalysisResult).filter(
            DBAnalysisResult.project_id == project_id,
            DBAnalysisResult.phase == "MAPPING_VALIDATION"
        ).order_by(DBAnalysisResult.created_at.desc()).first()
        if res_record and res_record.result_json:
            return res_record.result_json

        # Fallback to FinalContext
        ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "MAPPING_VALIDATION"
        ).first()
        if ctx:
            return ctx.context_data
    return None
