import os
import uuid
import datetime
from typing import Optional, Dict, Any
from database import SessionLocal
from models.db_models import (
    DBProjectPhase, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult
)
from services.project_service import get_project, update_project
from services.project_readiness.providers.deterministic_provider import DeterministicProjectReadinessProvider

_provider = DeterministicProjectReadinessProvider()

def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def run_project_readiness(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None

    # 2. Gather all Phase Contexts from DB
    phase_contexts = {}
    with SessionLocal() as db:
        for phase_name in ["BUSINESS_ANALYSIS", "DATA_MODEL_REVIEW", "MAPPING_VALIDATION"]:
            ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == phase_name
            ).first()
            if ctx:
                phase_contexts[phase_name.lower()] = ctx.context_data

    # 3. Initialize DB Analysis Run Record
    start_time = _get_utc_now()
    run_id = f"run_pr_{uuid.uuid4().hex[:8]}"
    with SessionLocal() as db:
        analysis_run = DBAnalysisRun(
            id=run_id,
            project_id=project_id,
            phase="PROJECT_READINESS",
            provider="DETERMINISTIC",
            status="RUNNING",
            started_at=start_time
        )
        db.add(analysis_run)
        db.commit()

    try:
        # 4. Evaluate Project Readiness
        options = {
            "project_meta": {
                "projectName": project.projectName,
                "domain": project.domain,
                "description": project.description
            }
        }
        readiness_result = _provider.evaluate(phase_contexts, project_id, options=options)

        # 5. Persist to Database
        now = _get_utc_now()
        with SessionLocal() as db:
            # 5.1 Persist Analysis Result
            result_record = DBAnalysisResult(
                analysis_run_id=run_id,
                project_id=project_id,
                phase="PROJECT_READINESS",
                result_json=readiness_result,
                created_at=now
            )
            db.add(result_record)

            # 5.2 Update Analysis Run to COMPLETED
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "COMPLETED"
                db_run.completed_at = now

            # 5.3 Project Phase record
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "PROJECT_READINESS"
            ).first()
            
            score = readiness_result.get("overallReadinessScore", 93)
            status = readiness_result.get("decision", {}).get("status", "CONDITIONALLY_READY")
            
            if not phase:
                phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="PROJECT_READINESS",
                    status="READY_FOR_APPROVAL" if status in ["READY", "CONDITIONALLY_READY"] else "DECISION_REQUIRED",
                    version=1,
                    current_version=1,
                    readiness_score=score,
                    is_locked=False,
                    approved_context=readiness_result,
                    created_at=now,
                    updated_at=now
                )
                db.add(phase)
            else:
                phase.status = "READY_FOR_APPROVAL" if status in ["READY", "CONDITIONALLY_READY"] else "DECISION_REQUIRED"
                phase.readiness_score = score
                phase.approved_context = readiness_result
                phase.updated_at = now

            # 5.4 Save Audit Event
            evt = DBAuditEvent(
                event_id=f"EVT-PR-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="PROJECT_READINESS",
                action="PROJECT_READINESS_EVALUATED",
                title="Final Project Readiness Intelligence Evaluated",
                description=f"Analysis run '{run_id}' executed. Overall Readiness Score: {score}%. Verdict: {readiness_result.get('decision', {}).get('label')}.",
                actor="Deterministic Project Readiness Engine",
                timestamp=now,
                metadata_json={"run_id": run_id, "score": score, "verdict": status}
            )
            db.add(evt)

            # 5.5 Save Final Context
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "PROJECT_READINESS"
            ).first()
            if not final_ctx:
                final_ctx = DBFinalContext(
                    context_id=f"CTX-PR-{project_id}",
                    project_id=project_id,
                    phase_name="PROJECT_READINESS",
                    version=1,
                    context_type="VALIDATED_PROJECT_READINESS",
                    context_data=readiness_result,
                    is_active=True,
                    created_at=now
                )
                db.add(final_ctx)
            else:
                final_ctx.context_data = readiness_result

            db.commit()

        # 6. Update project state
        for stage in project.stages:
            if stage.id == "readiness":
                stage.status = "COMPLETED"
                
        project.progress = 100
        project.status = "COMPLETED" if status == "READY" else "READY_FOR_REVIEW"
        
        update_project(project_id, project.dict())
        return readiness_result

    except Exception as e:
        with SessionLocal() as db:
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "FAILED"
                db_run.error_message = str(e)
                db_run.completed_at = _get_utc_now()
                db.commit()
        raise e

def get_project_readiness(project_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve saved Project Readiness context from DB."""
    with SessionLocal() as db:
        # Check Analysis Result first
        res_record = db.query(DBAnalysisResult).filter(
            DBAnalysisResult.project_id == project_id,
            DBAnalysisResult.phase == "PROJECT_READINESS"
        ).order_by(DBAnalysisResult.created_at.desc()).first()
        if res_record and res_record.result_json:
            return res_record.result_json

        # Fallback to FinalContext
        ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "PROJECT_READINESS"
        ).first()
        if ctx:
            return ctx.context_data
    return None
