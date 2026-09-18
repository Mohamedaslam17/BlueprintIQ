from fastapi import APIRouter, HTTPException, UploadFile, File, Body
from typing import List, Dict, Any, Optional
from models.project import Project, ProjectCreate, ProjectUpdate
import services.project_service as project_service
from services.business_analysis_service import (
    run_business_analysis, get_business_analysis,
    submit_finding_clarification, get_finding_history, get_requirement_versions,
    reupload_brd, compare_brd_versions,
    evaluate_business_analysis_lock_eligibility, lock_business_analysis,
    reopen_business_analysis, resolve_decision, resolve_all_decisions, create_project_requirement
)
from services.data_model_review_service import (
    run_data_model_review, get_data_model_review, generate_model_proposal_for_project,
    validate_project_data_model, get_data_model_validation_results
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.governance_service import DMRGovernanceService
from models.data_model_input import DataModelInput
from services.mapping_validation_service import (
    run_mapping_validation, get_mapping_validation
)
from services.project_readiness_service import (
    run_project_readiness, get_project_readiness
)
from database import SessionLocal
from models.db_models import (
    DBRequirement, DBBusinessRule, DBFinding, DBDecision,
    DBAuditEvent, DBProjectPhase, DBArtifact, DBArtifactVersion,
    DBAnalysisRun, DBAnalysisResult, DBApproval, DBEvidence,
    DBSourceMetadata, DBSourceProfile
)
from models.source_connection import (
    SourceConnectionConfig, SourceTestResponse, SourceDiscoveryRequest,
    SourceSchemasRequest, SourceSchemasResponse, SourceTablesRequest,
    SourceTablesResponse, AnalysisPlanRequest, AnalysisPlanResponse,
    ExecuteAnalysisRequest, AnalysisQueryModel,
    StartAnalysisRunRequest, StartAnalysisRunResponse,
    ExecuteAnalysisRunRequest, ExecuteAnalysisRunResponse, AnalysisRunExecutionsResponse,
    SourceConnectResponse, get_preconfigured_source_config
)
from services.data_model_review.ssa_discovery_service import (
    test_source_connection, discover_and_profile_source, get_source_discovery,
    record_table_decision, approve_source_analysis,
    discover_source_schemas, discover_source_tables, generate_analysis_plan,
    get_source_analysis_queries, execute_analysis_plan,
    start_source_system_analysis
)
from services.data_model_review.ssa_execution_service import (
    execute_source_system_analysis_run, get_analysis_run_executions
)

router = APIRouter()


# -----------------------------------------------------------------------------
# 1. PROJECT CORE CRUD
# -----------------------------------------------------------------------------
@router.get("/", response_model=List[Project])
def get_projects():
    return project_service.get_projects()

@router.post("/", response_model=Project)
def create_project(project: ProjectCreate):
    return project_service.create_project(project)

@router.get("/{project_id}", response_model=Project)
def get_project(project_id: str):
    project = project_service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.patch("/{project_id}", response_model=Project)
def update_project(project_id: str, project_update: ProjectUpdate):
    update_data = {k: v for k, v in project_update.dict().items() if v is not None}
    project = project_service.update_project(project_id, update_data)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.delete("/{project_id}")
def delete_project(project_id: str):
    success = project_service.delete_project(project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"projectId": project_id, "status": "DELETED"}

# -----------------------------------------------------------------------------
# 2. DOCUMENT UPLOADS & ARTIFACT MANAGEMENT
# -----------------------------------------------------------------------------
@router.post("/{project_id}/documents/brd")
async def upload_brd(project_id: str, file: UploadFile = File(...)):
    allowed_extensions = [".pdf", ".docx", ".doc"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a PDF or DOCX BRD.")
        
    content = await file.read()
    project = project_service.upload_brd(project_id, file.filename, content)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {"projectId": project_id, "documentType": "BRD", "fileName": file.filename, "status": "UPLOADED"}

@router.post("/{project_id}/documents/ssa")
async def upload_ssa(project_id: str, file: UploadFile = File(...)):
    allowed_extensions = [".pdf", ".docx", ".doc", ".xlsx", ".xls"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a valid document for SSA.")
        
    content = await file.read()
    project = project_service.upload_ssa(project_id, file.filename, content)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {"projectId": project_id, "documentType": "SSA", "fileName": file.filename, "status": "UPLOADED"}

@router.post("/{project_id}/documents/sttm")
async def upload_sttm(project_id: str, file: UploadFile = File(...)):
    allowed_extensions = [".pdf", ".docx", ".doc", ".xlsx", ".xls"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a valid document for STTM.")
        
    content = await file.read()
    project = project_service.upload_sttm(project_id, file.filename, content)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {"projectId": project_id, "documentType": "STTM", "fileName": file.filename, "status": "UPLOADED"}

import io
from fastapi.responses import StreamingResponse
from services.storage_service import storage_service

@router.get("/{project_id}/artifacts")
def get_project_artifacts(project_id: str):
    """Retrieve all artifacts and immutable version histories for a project."""
    with SessionLocal() as db:
        artifacts = db.query(DBArtifact).filter(DBArtifact.project_id == project_id).all()
        result = []
        for art in artifacts:
            versions = db.query(DBArtifactVersion).filter(
                DBArtifactVersion.project_id == project_id,
                DBArtifactVersion.artifact_id == art.artifact_id
            ).order_by(DBArtifactVersion.version_number.desc()).all()
            
            result.append({
                "artifact_id": art.artifact_id,
                "project_id": art.project_id,
                "artifact_type": art.artifact_type,
                "name": art.name,
                "file_name": art.file_name,
                "current_version": art.current_version,
                "current_version_id": art.current_version_id,
                "updated_at": art.updated_at,
                "versions": [
                    {
                        "version_id": v.version_id,
                        "version_number": v.version_number,
                        "filename": v.filename,
                        "file_size": v.file_size,
                        "content_hash": v.content_hash,
                        "content_type": v.content_type,
                        "storage_reference": v.storage_reference,
                        "status": v.status,
                        "created_by": v.created_by,
                        "created_at": v.created_at
                    }
                    for v in versions
                ]
            })
        return result

@router.get("/{project_id}/artifacts/{artifact_type}/download")
def download_project_artifact(
    project_id: str,
    artifact_type: str,
    version_number: Optional[int] = None,
    version_id: Optional[str] = None
):
    """
    Secure authenticated endpoint to download an artifact binary from managed object storage.
    Enforces project-tenant boundary verification and version integrity.
    """
    art_type_upper = artifact_type.upper()
    with SessionLocal() as db:
        query = db.query(DBArtifactVersion).filter(DBArtifactVersion.project_id == project_id)
        
        if version_id:
            art_ver = query.filter(DBArtifactVersion.version_id == version_id).first()
        elif version_number:
            art_id = f"art_{project_id}_{artifact_type.lower()}"
            art_ver = query.filter(
                DBArtifactVersion.artifact_id == art_id,
                DBArtifactVersion.version_number == version_number
            ).first()
        else:
            # Fetch latest version for this artifact type
            art = db.query(DBArtifact).filter(
                DBArtifact.project_id == project_id,
                DBArtifact.artifact_type == art_type_upper
            ).first()
            if not art:
                raise HTTPException(status_code=404, detail=f"Artifact '{artifact_type}' not found for project {project_id}")
            art_ver = query.filter(DBArtifactVersion.version_id == art.current_version_id).first()

        if not art_ver:
            raise HTTPException(status_code=404, detail=f"Artifact version not found for project {project_id}")

        try:
            file_bytes = storage_service.download_file_bytes(art_ver.storage_reference)
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"File binary not found in storage: {str(e)}")

        safe_filename = art_ver.filename or f"{artifact_type}_{art_ver.version_number}"
        media_type = art_ver.content_type or "application/octet-stream"

        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{safe_filename}"',
                "Content-Length": str(len(file_bytes)),
                "X-Artifact-Version": str(art_ver.version_number),
                "X-Artifact-Hash": art_ver.content_hash or ""
            }
        )

@router.get("/{project_id}/artifacts/{artifact_type}/signed-url")
def get_artifact_signed_url(
    project_id: str,
    artifact_type: str,
    version_number: Optional[int] = None,
    version_id: Optional[str] = None,
    expires_in: int = 900
):
    """
    Generates short-lived signed URL for private cloud object storage access.
    """
    art_type_upper = artifact_type.upper()
    with SessionLocal() as db:
        query = db.query(DBArtifactVersion).filter(DBArtifactVersion.project_id == project_id)
        
        if version_id:
            art_ver = query.filter(DBArtifactVersion.version_id == version_id).first()
        elif version_number:
            art_id = f"art_{project_id}_{artifact_type.lower()}"
            art_ver = query.filter(
                DBArtifactVersion.artifact_id == art_id,
                DBArtifactVersion.version_number == version_number
            ).first()
        else:
            art = db.query(DBArtifact).filter(
                DBArtifact.project_id == project_id,
                DBArtifact.artifact_type == art_type_upper
            ).first()
            if not art:
                raise HTTPException(status_code=404, detail=f"Artifact '{artifact_type}' not found for project {project_id}")
            art_ver = query.filter(DBArtifactVersion.version_id == art.current_version_id).first()

        if not art_ver:
            raise HTTPException(status_code=404, detail=f"Artifact version not found for project {project_id}")

        signed_url = storage_service.get_signed_url(
            storage_ref=art_ver.storage_reference,
            expires_in=expires_in,
            download_filename=art_ver.filename
        )

        return {
            "projectId": project_id,
            "artifactType": art_type_upper,
            "versionNumber": art_ver.version_number,
            "versionId": art_ver.version_id,
            "filename": art_ver.filename,
            "signedUrl": signed_url,
            "expiresIn": expires_in,
            "contentHash": art_ver.content_hash,
            "fileSize": art_ver.file_size
        }

# -----------------------------------------------------------------------------
# 3. PHASE 1: BUSINESS ANALYSIS
# -----------------------------------------------------------------------------
@router.post("/{project_id}/business-analysis")
@router.post("/{project_id}/business-analysis/analyze")
def run_business_analysis_route(project_id: str) -> Dict[str, Any]:
    try:
        result = run_business_analysis(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_id}/business-analysis")
def get_business_analysis_route(project_id: str) -> Dict[str, Any]:
    result = get_business_analysis(project_id)
    if not result:
        try:
            return run_business_analysis(project_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Business analysis data not found for project")
    return result

@router.post("/{project_id}/business-analysis/findings/{finding_id}/clarify")
def clarify_finding_route(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    try:
        user_clarification = payload.get("user_clarification") or payload.get("clarification")
        if not user_clarification:
            raise HTTPException(status_code=400, detail="user_clarification text is required.")
        actor = payload.get("actor", "Lead Business Analyst")
        res = submit_finding_clarification(project_id, finding_id, user_clarification, actor=actor)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clarify finding: {str(e)}")

@router.get("/{project_id}/business-analysis/findings/{finding_id}/history")
def get_finding_history_route(project_id: str, finding_id: str):
    res = get_finding_history(project_id, finding_id)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res

@router.get("/{project_id}/business-analysis/requirements/{req_id}/versions")
def get_requirement_versions_route(project_id: str, req_id: str):
    return get_requirement_versions(project_id, req_id)

@router.post("/{project_id}/business-analysis/requirements")
def create_requirement_route(
    project_id: str,
    payload: Dict[str, Any] = Body(...)
):
    actor = payload.get("actor", "Lead Business Analyst")
    try:
        res = create_project_requirement(project_id, payload, actor=actor)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create requirement: {str(e)}")

@router.post("/{project_id}/documents/brd/reupload")
async def reupload_brd_route(
    project_id: str,
    file: UploadFile = File(...),
    actor: str = "Lead Business Analyst"
):
    try:
        file_bytes = await file.read()
        res = reupload_brd(project_id, file_bytes, file.filename, actor=actor)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to re-upload BRD: {str(e)}")

@router.get("/{project_id}/business-analysis/version-diff")
def get_brd_version_diff_route(
    project_id: str,
    old_version_id: Optional[str] = None,
    new_version_id: Optional[str] = None
):
    return compare_brd_versions(project_id, old_version_id=old_version_id, new_version_id=new_version_id)

@router.get("/{project_id}/business-analysis/lock-status")
def get_business_analysis_lock_status_route(project_id: str):
    return evaluate_business_analysis_lock_eligibility(project_id)

@router.post("/{project_id}/business-analysis/lock")
def lock_business_analysis_route(
    project_id: str,
    payload: Optional[Dict[str, Any]] = Body(default={})
):
    actor = (payload or {}).get("actor", "Lead Business Analyst")
    force = (payload or {}).get("force", False)
    try:
        res = lock_business_analysis(project_id, actor=actor, force=force)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to lock Business Analysis: {str(e)}")

@router.post("/{project_id}/business-analysis/reopen")
def reopen_business_analysis_route(
    project_id: str,
    payload: Optional[Dict[str, Any]] = Body(default={})
):
    actor = (payload or {}).get("actor", "Lead Business Analyst")
    reason = (payload or {}).get("reason", "Reopened for modification")
    try:
        res = reopen_business_analysis(project_id, reason=reason, actor=actor)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reopen Business Analysis: {str(e)}")

@router.post("/{project_id}/business-analysis/findings/{finding_id}/clarify")
def clarify_finding_route(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    actor = payload.get("actor", "Lead Business Analyst")
    user_clarification = payload.get("user_clarification", "")
    try:
        res = submit_finding_clarification(project_id, finding_id, user_clarification, actor=actor)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit clarification: {str(e)}")

@router.post("/{project_id}/business-analysis/findings/{finding_id}/resolve")
@router.post("/{project_id}/business-analysis/findings/{finding_id}/approve")
@router.post("/{project_id}/business-analysis/decisions/{finding_id}/resolve")
def resolve_decision_route(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    actor = payload.get("actor", "Lead Business Analyst")
    try:
        res = resolve_decision(project_id, finding_id, payload, actor=actor)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve decision: {str(e)}")

@router.post("/{project_id}/business-analysis/decisions/resolve-all")
def resolve_all_decisions_route(
    project_id: str,
    payload: Optional[Dict[str, Any]] = Body(default={})
):
    actor = (payload or {}).get("actor", "Lead Business Analyst")
    try:
        res = resolve_all_decisions(project_id, actor=actor)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve all decisions: {str(e)}")

# -----------------------------------------------------------------------------
# 4. PHASE 2: DATA MODEL REVIEW
# -----------------------------------------------------------------------------
@router.post("/{project_id}/data-model-review")
@router.post("/{project_id}/data-model-review/analyze")
def run_data_model_review_route(project_id: str) -> Dict[str, Any]:
    try:
        result = run_data_model_review(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"projectId": project_id, "analysis": result}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_id}/data-model-review")
def get_data_model_review_route(project_id: str) -> Dict[str, Any]:
    result = get_data_model_review(project_id)
    if not result:
        try:
            res = run_data_model_review(project_id)
            return {"projectId": project_id, "analysis": res}
        except Exception:
            raise HTTPException(status_code=404, detail="Data model review not found for project")
    return {"projectId": project_id, "analysis": result}

# -----------------------------------------------------------------------------
# 4.0 DATA MODEL MANAGEMENT (STEP 5B-2)
# -----------------------------------------------------------------------------
@router.post("/{project_id}/data-model")
def submit_data_model_route(
    project_id: str,
    payload: Dict[str, Any] = Body(...),
    created_by: str = "Data Architect"
):
    """
    Submits, structurally validates, and persists a canonical proposed or existing data model
    with auto-incrementing versioning in Project A.
    """
    try:
        res = DataModelService.submit_data_model(
            project_id=project_id,
            model_data=payload,
            created_by=created_by
        )
        return {"projectId": project_id, "data_model": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit data model: {str(e)}")

@router.get("/{project_id}/data-model")
def get_active_data_model_route(project_id: str):
    """
    Retrieves the currently active data model for a project.
    """
    model = DataModelService.get_active_model_for_review(project_id)
    if not model:
        raise HTTPException(status_code=404, detail=f"No active data model found for project '{project_id}'")
    return {"projectId": project_id, "data_model": model}

@router.get("/{project_id}/data-model/versions")
def get_data_model_versions_route(project_id: str):
    """
    Retrieves the version history of all data models for a project.
    """
    versions = DataModelService.get_model_versions(project_id)
    return {"projectId": project_id, "versions": versions, "total_versions": len(versions)}

@router.get("/{project_id}/data-model/versions/{version}")
def get_data_model_by_version_route(project_id: str, version: int):
    """
    Retrieves a specific historical version of a data model for a project.
    """
    model = DataModelService.get_model_by_version(project_id, version=version)
    if not model:
        raise HTTPException(status_code=404, detail=f"Data model version {version} not found for project '{project_id}'")
    return {"projectId": project_id, "data_model": model}

@router.post("/{project_id}/data-model/generate-proposal")
def generate_data_model_proposal_route(
    project_id: str,
    created_by: str = "Lead Data Architect"
):
    """
    Generates a proposed dimensional data model from approved SSA context in Project A,
    converts it to canonical DataModelInput with model_type='GENERATED_PROPOSAL' and status='PROPOSED',
    and persists it into Project A.
    """
    try:
        res = generate_model_proposal_for_project(project_id, created_by=created_by)
        return {"projectId": project_id, "data_model": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Proposal generation failed: {str(e)}")

@router.post("/{project_id}/data-model/validate")
def validate_data_model_route(
    project_id: str,
    model_version: Optional[int] = None,
    created_by: str = "Lead Data Architect"
):
    """
    Executes the independent 16-point Model Validation Engine against the specified
    (or active) model version, producing structured findings and evidence.
    """
    try:
        res = validate_project_data_model(
            project_id=project_id,
            model_version=model_version,
            created_by=created_by
        )
        return {"projectId": project_id, "validation": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data model validation failed: {str(e)}")

@router.get("/{project_id}/data-model/validation-results")
def get_data_model_validation_results_route(project_id: str):
    """
    Retrieves the latest persisted validation results for a project.
    """
    res = get_data_model_validation_results(project_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"No validation results found for project '{project_id}'")
    return {"projectId": project_id, "validation": res}

@router.get("/{project_id}/data-model/findings")
def get_data_model_findings_route(
    project_id: str,
    run_id: Optional[str] = None,
    model_version: Optional[int] = None,
    status: Optional[str] = None
):
    """
    Retrieves validation findings for a project's data model review, with associated evidence and active decisions.
    """
    findings = DMRGovernanceService.get_project_findings(
        project_id=project_id,
        run_id=run_id,
        model_version=model_version,
        status=status
    )
    return {"projectId": project_id, "findings_count": len(findings), "findings": findings}

@router.get("/{project_id}/data-model/findings/{finding_id}")
def get_data_model_finding_detail_route(project_id: str, finding_id: str):
    """
    Retrieves detailed information for a specific finding, including evidence and decision history.
    """
    finding = DMRGovernanceService.get_finding_detail(project_id=project_id, finding_id=finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found in project '{project_id}'.")
    return {"projectId": project_id, "finding": finding}

@router.get("/{project_id}/data-model/findings/{finding_id}/evidence")
def get_data_model_finding_evidence_route(project_id: str, finding_id: str):
    """
    Retrieves immutable evidence records associated with a specific validation finding.
    """
    evidence = DMRGovernanceService.get_finding_evidence(project_id=project_id, finding_id=finding_id)
    return {"projectId": project_id, "finding_id": finding_id, "evidence_count": len(evidence), "evidence": evidence}

@router.post("/{project_id}/data-model/findings/{finding_id}/decisions")
def record_data_model_decision_route(project_id: str, finding_id: str, payload: Dict[str, Any] = Body(...)):
    """
    Records a versioned governing decision for a validation finding (ACCEPT, REJECT, EXCEPTION, CLARIFY, CORRECT_MODEL).
    Never mutates the data model. Marks revalidation_required if necessary.
    """
    actor = payload.get("actor", "Lead Data Architect")
    try:
        res = DMRGovernanceService.record_decision(
            project_id=project_id,
            finding_id=finding_id,
            decision_data=payload,
            actor=actor
        )
        return {"projectId": project_id, "decision": res}
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record decision: {str(e)}")

@router.get("/{project_id}/data-model/findings/{finding_id}/decisions")
def get_data_model_decision_history_route(project_id: str, finding_id: str):
    """
    Retrieves the complete immutable version history for a finding's decision.
    """
    history = DMRGovernanceService.get_decision_history(project_id=project_id, finding_id=finding_id)
    return {"projectId": project_id, "finding_id": finding_id, "versions_count": len(history), "history": history}

@router.get("/{project_id}/data-model/approval-readiness")
def get_data_model_approval_readiness_route(project_id: str):
    """
    Evaluates governance readiness for Data Model Review approval.
    """
    readiness = DMRGovernanceService.evaluate_approval_readiness(project_id)
    return {"projectId": project_id, "readiness": readiness}

@router.post("/{project_id}/data-model/approve")
def approve_data_model_route(project_id: str, payload: Dict[str, Any] = Body(default={})):
    """
    Executes explicit user approval for the Data Model version, creates immutable VALIDATED_DATA_MODEL
    final context, locks DMR phase, advances project stage to MAPPING_VALIDATION, and logs audit events.
    """
    actor = payload.get("approvedBy") or payload.get("approved_by") or payload.get("actor") or "Lead Data Architect"
    comment = payload.get("comment") or payload.get("approval_comment")
    try:
        res = DMRGovernanceService.approve_data_model(
            project_id=project_id,
            actor=actor,
            comment=comment
        )
        return {"projectId": project_id, "approval": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to approve Data Model: {str(e)}")

@router.get("/{project_id}/data-model/final-context")
def get_data_model_final_context_route(project_id: str):
    """
    Retrieves the active VALIDATED_DATA_MODEL final context for a project.
    """
    final_ctx = DMRGovernanceService.get_final_data_model_context(project_id)
    if not final_ctx:
        raise HTTPException(status_code=404, detail=f"No active VALIDATED_DATA_MODEL context found for project '{project_id}'.")
    return {"projectId": project_id, "final_context": final_ctx}

@router.get("/{project_id}/data-model/governance-state")
def get_data_model_governance_state_route(project_id: str):
    """
    Retrieves complete DMR governance state: readiness, active model, validation, findings, approvals, and final context.
    """
    state = DMRGovernanceService.get_dmr_governance_state(project_id)
    return {"projectId": project_id, "governance_state": state}

# -----------------------------------------------------------------------------
# 4.1 SOURCE SYSTEM ANALYSIS (SSA) - POSTGRESQL CONNECTIVITY & DISCOVERY
# -----------------------------------------------------------------------------
@router.post("/{project_id}/source/connect", response_model=SourceConnectResponse)
def connect_preconfigured_source_route(project_id: str, request: Optional[SourceSchemasRequest] = None):
    """
    Connects to the preconfigured external customer PostgreSQL source database in read-only mode,
    tests live connectivity, and discovers available schemas automatically.
    The source database credentials remain server-side and are NEVER exposed to the frontend.
    """
    config = (request.connection if request and request.connection else None) or get_preconfigured_source_config()
    try:
        # 1. Test source database connectivity
        test_res = test_source_connection(config, project_id=project_id)
        if not test_res.get("connected"):
            return SourceConnectResponse(
                connected=False,
                database_type="PostgreSQL",
                database_name=config.database or "postgres",
                status="FAILED",
                schemas=[],
                message=test_res.get("message", "Source connection failed. BlueprintIQ could not establish a connection to the configured source database.")
            )

        # 2. Discover available user schemas from database catalog
        schema_res = discover_source_schemas(config, project_id=project_id)
        if isinstance(schema_res, dict):
            schemas = schema_res.get("schemas", ["public"])
        elif hasattr(schema_res, "schemas"):
            schemas = schema_res.schemas
        else:
            schemas = ["public"]

        return SourceConnectResponse(
            connected=True,
            database_type="PostgreSQL",
            database_name=config.database or "postgres",
            status="CONNECTED",
            schemas=schemas,
            message="Connected to configured source database successfully."
        )
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error connecting to source database for project {project_id}: {e}")
        return SourceConnectResponse(
            connected=False,
            database_type="PostgreSQL",
            database_name=config.database or "postgres",
            status="FAILED",
            schemas=[],
            message=f"Source connection failed: {str(e)}"
        )

@router.post("/{project_id}/source/test-connection", response_model=SourceTestResponse)
def test_source_connection_route(project_id: str, config: Optional[SourceConnectionConfig] = None):
    """
    Tests live connectivity to an external customer PostgreSQL source database in read-only mode.
    Defaults to server-side preconfigured source configuration if not provided.
    Never exposes passwords or sensitive credentials.
    """
    resolved_config = config or get_preconfigured_source_config()
    try:
        res = test_source_connection(resolved_config, project_id=project_id)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))

@router.post("/{project_id}/source/schemas", response_model=SourceSchemasResponse)
def discover_source_schemas_route(project_id: str, request: Optional[SourceSchemasRequest] = None):
    """
    Retrieves available user schemas from the external PostgreSQL source database in read-only mode.
    """
    resolved_config = (request.connection if request and request.connection else None) or get_preconfigured_source_config()
    try:
        res = discover_source_schemas(resolved_config, project_id=project_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Schema discovery failed: {str(e)}")

@router.post("/{project_id}/source/tables", response_model=SourceTablesResponse)
def discover_source_tables_route(project_id: str, request: SourceTablesRequest):
    """
    Retrieves tables and views available within the specified schema for user selection.
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = discover_source_tables(resolved_config, schema_name=request.schema_name or "public", project_id=project_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Table discovery failed: {str(e)}")

@router.post("/{project_id}/source/start-analysis", response_model=StartAnalysisRunResponse)
def start_source_system_analysis_route(project_id: str, request: StartAnalysisRunRequest):
    """
    PHASE 1: Start Source System Analysis Run Foundation.
    Validates project authorization, source connection, schema, and selected tables existence,
    creates AnalysisRun lifecycle record, verifies live source objects, and sets status to READY_FOR_EXECUTION.
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = start_source_system_analysis(
            project_id=project_id,
            config=resolved_config,
            schema_name=request.schema_name or "public",
            selected_tables=request.selected_tables
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=400, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start Source System Analysis run: {str(e)}")


@router.get("/{project_id}/source/analysis-runs/{run_id}")
def get_source_analysis_run_route(project_id: str, run_id: str):
    """
    Retrieves the execution status and lifecycle details for a specific Source System Analysis run.
    """
    with SessionLocal() as db:
        run = db.query(DBAnalysisRun).filter(
            DBAnalysisRun.project_id == project_id,
            DBAnalysisRun.id == run_id
        ).first()
        if not run:
            raise HTTPException(status_code=404, detail=f"Analysis run '{run_id}' not found for project '{project_id}'.")
        return {
            "run_id": run.id,
            "project_id": run.project_id,
            "source_connection_id": run.source_connection_id,
            "schema_name": run.schema_name,
            "status": run.status,
            "started_at": run.started_at,
            "completed_at": run.completed_at,
            "engine_version": run.engine_version,
            "error_message": run.error_message,
            "created_at": run.created_at
        }

@router.post("/{project_id}/source/analysis-runs/{run_id}/execute", response_model=ExecuteAnalysisRunResponse)
def execute_source_analysis_run_route(project_id: str, run_id: str, request: ExecuteAnalysisRunRequest):
    """
    PHASE 2: Executes real SSA SQL queries against customer's separate Source System Analysis PostgreSQL DB.
    Records every executed SQL statement into persistent QueryExecution platform records, measuring duration,
    rows returned, result preview, and status (COMPLETED, PARTIAL, FAILED).
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = execute_source_system_analysis_run(
            project_id=project_id,
            run_id=run_id,
            config=resolved_config,
            schema_name=request.schema_name or "public",
            selected_tables=request.selected_tables
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=400, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SSA Query execution failed: {str(e)}")

@router.get("/{project_id}/source/analysis-runs/{run_id}/executions", response_model=AnalysisRunExecutionsResponse)
def get_source_analysis_run_executions_route(project_id: str, run_id: str):
    """
    Retrieves all executed SQL queries, timing, status, and result previews for a specific Source System Analysis run.
    """
    try:
        res = get_analysis_run_executions(project_id=project_id, run_id=run_id)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve analysis run executions: {str(e)}")

@router.post("/{project_id}/source/analysis-plan", response_model=AnalysisPlanResponse)
def generate_source_analysis_plan_route(project_id: str, request: AnalysisPlanRequest):
    """
    Generates an explicit Analysis Plan containing all read-only SQL queries required
    for canonical column profiling and table-level SSA, and persists them into the DBAnalysisQuery workspace.
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = generate_analysis_plan(
            project_id=project_id,
            config=resolved_config,
            schema_name=request.schema_name or "public",
            selected_tables=request.selected_tables,
            sample_limit=request.sample_limit or 1000
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis plan generation failed: {str(e)}")

@router.get("/{project_id}/source/analysis-queries")
def get_source_analysis_queries_route(project_id: str):
    """
    Retrieves the persisted analysis queries from the SQL Query Workspace for inspection/copying.
    """
    try:
        queries = get_source_analysis_queries(project_id)
        return {"projectId": project_id, "queries": queries}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch analysis queries: {str(e)}")

@router.post("/{project_id}/source/execute-analysis")
def execute_source_analysis_route(project_id: str, request: ExecuteAnalysisRequest):
    """
    Executes the Analysis Plan queries through the read-only PostgreSQL source adapter.
    Enforces completeness gate and persists actual query evidence and SSA results.
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = execute_analysis_plan(
            project_id=project_id,
            config=resolved_config,
            schema_name=request.schema_name or "public",
            selected_tables=request.selected_tables,
            sample_limit=request.sample_limit or 1000,
            plan_id=request.plan_id
        )
        return {"projectId": project_id, "discovery": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=502, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SSA execution failed: {str(e)}")

@router.post("/{project_id}/source/discover")
def discover_source_route(project_id: str, request: SourceDiscoveryRequest):
    """
    Connects to the external customer PostgreSQL source database, discovers complete metadata,
    executes bounded data profiling, evaluates findings against SSA Knowledge Base standards,
    and persists all results scoped strictly to project_id.
    """
    resolved_config = request.connection or get_preconfigured_source_config()
    try:
        res = discover_and_profile_source(
            project_id=project_id,
            config=resolved_config,
            selected_schemas=request.selected_schemas,
            sample_limit=request.sample_limit or 1000
        )
        return {"projectId": project_id, "discovery": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=502, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SSA Discovery failed: {str(e)}")


@router.get("/{project_id}/source/metadata")
def get_source_metadata_route(project_id: str):
    """
    Retrieves persisted source database metadata, tables, columns, and relationships for the project.
    """
    from database import SessionLocal
    with SessionLocal() as db:
        meta_rows = db.query(DBSourceMetadata).filter(DBSourceMetadata.project_id == project_id).all()
        profiles = db.query(DBSourceProfile).filter(DBSourceProfile.project_id == project_id).all()
        findings = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            DBFinding.phase == "DATA_MODEL_REVIEW"
        ).all()

        tables_map = {}
        for m in meta_rows:
            if m.table_name not in tables_map:
                tables_map[m.table_name] = {
                    "schema": m.schema_name,
                    "table_name": m.table_name,
                    "columns": []
                }
            tables_map[m.table_name]["columns"].append({
                "column_name": m.column_name,
                "data_type": m.data_type,
                "is_nullable": m.is_nullable,
                "is_primary_key": m.is_primary_key,
                "is_foreign_key": m.is_foreign_key,
                "foreign_table": m.foreign_table,
                "foreign_column": m.foreign_column
            })

        return {
            "projectId": project_id,
            "database_type": "postgresql",
            "tables_count": len(tables_map),
            "columns_count": len(meta_rows),
            "tables": list(tables_map.values()),
            "profiles_count": len(profiles),
            "profiles": [
                {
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
                    "sample_values": (p.distribution_json or {}).get("sample_values", []) if isinstance(p.distribution_json, dict) else []
                }
                for p in profiles
            ],
            "findings_count": len(findings),
            "findings": [
                {
                    "finding_id": f.finding_id,
                    "title": f.title,
                    "finding_text": f.finding_text,
                    "severity": f.severity,
                    "classification": f.classification,
                    "status": f.status,
                    "evidence_text": f.evidence_text
                }
                for f in findings
            ]
        }

@router.get("/{project_id}/source/table-analysis")
def get_source_table_analysis_route(project_id: str):
    """
    Retrieves the 8-check Table-Level Source System Analysis results and pending ambiguity decisions.
    """
    discovery = get_source_discovery(project_id)
    if not discovery:
        raise HTTPException(status_code=404, detail="Source discovery data not found. Please connect and discover the database first.")
    
    return {
        "projectId": project_id,
        "database_type": discovery.get("database_type", "postgresql"),
        "database_name": discovery.get("database_name"),
        "phase_status": discovery.get("phase_status", "READY_FOR_APPROVAL"),
        "has_decisions_required": discovery.get("has_decisions_required", False),
        "feasibility_status": discovery.get("feasibility_status", "SUPPORTED"),
        "feasibility_score": discovery.get("feasibility_score", 95),
        "table_ssa": discovery.get("table_ssa", []),
        "tables_count": discovery.get("tables_count", 0),
        "columns_count": discovery.get("columns_count", 0),
        "findings": discovery.get("findings", [])
    }

@router.post("/{project_id}/source/decisions")
def record_source_decision_route(project_id: str, payload: Dict[str, Any] = Body(...)):
    """
    Records a user decision resolving an ambiguity in a table-level check (e.g. classification, grain, history).
    """
    table_name = payload.get("tableName") or payload.get("table_name")
    check_name = payload.get("checkName") or payload.get("check_name")
    user_decision = payload.get("userDecision") or payload.get("user_decision") or payload.get("decision")
    clarification = payload.get("clarification")
    actor = payload.get("actor", "Lead Data Architect")

    if not table_name or not check_name or not user_decision:
        raise HTTPException(status_code=400, detail="tableName, checkName, and userDecision are required.")

    try:
        res = record_table_decision(
            project_id=project_id,
            table_name=table_name,
            check_name=check_name,
            user_decision=user_decision,
            clarification=clarification,
            actor=actor
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record decision: {str(e)}")

@router.post("/{project_id}/source/approve")
def approve_source_analysis_route(project_id: str, payload: Dict[str, Any] = Body({})):
    """
    Approves and locks the Final Validated Source Context once all required decisions are resolved.
    """
    approved_by = payload.get("approvedBy") or payload.get("approved_by") or "Lead Data Architect"
    try:
        res = approve_source_analysis(project_id=project_id, approved_by=approved_by)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to approve Source System Analysis: {str(e)}")

# -----------------------------------------------------------------------------
# 5. PHASE 3: MAPPING VALIDATION
# -----------------------------------------------------------------------------
@router.post("/{project_id}/mapping-validation")
@router.post("/{project_id}/mapping-validation/analyze")
def run_mapping_validation_route(project_id: str) -> Dict[str, Any]:
    try:
        result = run_mapping_validation(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"projectId": project_id, "analysis": result}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_id}/mapping-validation")
def get_mapping_validation_route(project_id: str) -> Dict[str, Any]:
    result = get_mapping_validation(project_id)
    if not result:
        try:
            res = run_mapping_validation(project_id)
            return {"projectId": project_id, "analysis": res}
        except Exception:
            raise HTTPException(status_code=404, detail="Mapping validation not found for project")
    return {"projectId": project_id, "analysis": result}

# -----------------------------------------------------------------------------
# 6. PHASE 4: PROJECT READINESS
# -----------------------------------------------------------------------------
@router.post("/{project_id}/project-readiness")
@router.post("/{project_id}/project-readiness/analyze")
def run_project_readiness_route(project_id: str) -> Dict[str, Any]:
    try:
        result = run_project_readiness(project_id)
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"projectId": project_id, "analysis": result}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_id}/project-readiness")
def get_project_readiness_route(project_id: str) -> Dict[str, Any]:
    result = get_project_readiness(project_id)
    if not result:
        try:
            res = run_project_readiness(project_id)
            return {"projectId": project_id, "analysis": res}
        except Exception:
            raise HTTPException(status_code=404, detail="Project readiness not found for project")
    return {"projectId": project_id, "analysis": result}

# -----------------------------------------------------------------------------
# 7. ANALYSIS RUNS & RESULTS HISTORY
# -----------------------------------------------------------------------------
@router.get("/{project_id}/analysis-runs")
def get_project_analysis_runs(project_id: str, phase: Optional[str] = None):
    """Retrieve history of analysis runs and execution status."""
    with SessionLocal() as db:
        query = db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == project_id)
        if phase:
            query = query.filter(DBAnalysisRun.phase == phase)
        runs = query.order_by(DBAnalysisRun.started_at.desc()).all()
        return [
            {
                "run_id": r.id,
                "project_id": r.project_id,
                "phase": r.phase,
                "artifact_version_id": r.artifact_version_id,
                "provider": r.provider,
                "status": r.status,
                "started_at": r.started_at,
                "completed_at": r.completed_at,
                "error_message": r.error_message
            }
            for r in runs
        ]

# -----------------------------------------------------------------------------
# 8. DECISIONS, APPROVALS & PHASE GATES
# -----------------------------------------------------------------------------
@router.get("/{project_id}/decisions")
def get_decisions(project_id: str, phase: Optional[str] = None):
    with SessionLocal() as db:
        query = db.query(DBDecision).filter(DBDecision.project_id == project_id)
        if phase:
            query = query.filter(DBDecision.phase == phase)
        decisions = query.all()
        return [
            {
                "decision_id": d.decision_id,
                "project_id": d.project_id,
                "phase": d.phase,
                "requirement_no": d.requirement_no,
                "finding_id": d.finding_id,
                "version": d.version,
                "status": d.status,
                "user_clarification": d.user_clarification,
                "interpretation": d.interpretation,
                "decision_text": d.decision_text,
                "actor": d.actor,
                "timestamp": d.timestamp,
                "revalidation_required": d.revalidation_required,
                "updated_at": d.updated_at
            }
            for d in decisions
        ]

@router.patch("/{project_id}/decisions/{decision_id}")
def update_decision_route(project_id: str, decision_id: str, payload: Dict[str, Any] = Body(...)):
    res = update_decision(project_id, decision_id, payload)
    if not res:
        raise HTTPException(status_code=404, detail="Decision not found")
    return res

@router.post("/{project_id}/phase/{phase_name}/lock")
def lock_phase_route(project_id: str, phase_name: str, payload: Dict[str, Any] = Body(default={})):
    actor = payload.get("actor", "Lead Business Analyst")
    res = lock_phase(project_id, phase_name, actor)
    if not res:
        raise HTTPException(status_code=404, detail="Phase not found")
    return res

@router.get("/{project_id}/phase/{phase_name}")
def get_phase_status_route(project_id: str, phase_name: str):
    with SessionLocal() as db:
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == phase_name
        ).first()
        if not phase:
            raise HTTPException(status_code=404, detail="Phase not found")
        return {
            "project_id": phase.project_id,
            "phase_name": phase.phase_name,
            "status": phase.status,
            "is_locked": phase.is_locked,
            "readiness_score": phase.readiness_score,
            "locked_at": phase.locked_at,
            "updated_at": phase.updated_at
        }

@router.get("/{project_id}/approvals")
def get_project_approvals(project_id: str):
    with SessionLocal() as db:
        approvals = db.query(DBApproval).filter(DBApproval.project_id == project_id).all()
        return [
            {
                "id": a.id,
                "project_id": a.project_id,
                "phase": a.phase,
                "version": a.version,
                "approved_by": a.approved_by,
                "approval_type": a.approval_type,
                "created_at": a.created_at
            }
            for a in approvals
        ]

# -----------------------------------------------------------------------------
# 9. REQUIREMENTS, FINDINGS & AUDIT LOGS
# -----------------------------------------------------------------------------
@router.get("/{project_id}/requirements")
def get_project_requirements(project_id: str):
    with SessionLocal() as db:
        reqs = db.query(DBRequirement).filter(DBRequirement.project_id == project_id).all()
        return [
            {
                "requirement_id": r.requirement_id,
                "requirement_name": r.requirement_name,
                "requirement_statement": r.requirement_statement,
                "category": r.category,
                "business_context": r.business_context,
                "associated_rules": r.associated_rules,
                "data_requirements": r.data_requirements,
                "source_evidence": r.source_evidence,
                "assessment_status": r.assessment_status,
                "satisfaction_status": r.satisfaction_status,
                "provenance": r.provenance,
                "updated_at": r.updated_at
            }
            for r in reqs
        ]

@router.get("/{project_id}/findings")
def get_project_findings(project_id: str, phase: Optional[str] = None):
    with SessionLocal() as db:
        query = db.query(DBFinding).filter(DBFinding.project_id == project_id)
        if phase:
            query = query.filter(DBFinding.phase == phase)
        findings = query.all()
        return [
            {
                "finding_id": f.finding_id,
                "project_id": f.project_id,
                "phase": f.phase,
                "analysis_run_id": f.analysis_run_id,
                "finding_type": f.finding_type,
                "classification": f.classification,
                "severity": f.severity,
                "title": f.title,
                "description": f.description,
                "status": f.status,
                "requirement_no": f.requirement_no,
                "evidence_location": f.evidence_location,
                "evidence_text": f.evidence_text,
                "interpretation": f.interpretation,
                "clarification_required": f.clarification_required,
                "clarification_question": f.clarification_question,
                "created_at": f.created_at
            }
            for f in findings
        ]

@router.get("/{project_id}/business-rules")
def get_project_business_rules(project_id: str):
    with SessionLocal() as db:
        rules = db.query(DBBusinessRule).filter(DBBusinessRule.project_id == project_id).all()
        return [
            {
                "rule_id": r.rule_id,
                "rule_name": r.rule_name,
                "rule_definition": r.rule_definition,
                "location": r.location,
                "status": r.status,
                "provenance": r.provenance
            }
            for r in rules
        ]

@router.get("/{project_id}/audit-events")
def get_project_audit_events(project_id: str):
    with SessionLocal() as db:
        events = db.query(DBAuditEvent).filter(
            DBAuditEvent.project_id == project_id
        ).order_by(DBAuditEvent.timestamp.desc()).all()
        return [
            {
                "event_id": e.event_id,
                "phase": e.phase,
                "event_type": e.event_type,
                "title": e.title,
                "description": e.description,
                "actor": e.actor,
                "timestamp": e.timestamp,
                "metadata": e.metadata_json
            }
            for e in events
        ]

# -----------------------------------------------------------------------------
# 11. PROJECT DATA REQUIREMENTS WORKSPACE & LIFECYCLE
# -----------------------------------------------------------------------------
from services.data_requirements.service import DataRequirementsService

@router.post("/{project_id}/data-requirements/analyze")
def analyze_project_data_requirements(project_id: str):
    """
    Dynamically generates or refreshes Project Data Requirements from validated requirements,
    business rules, SSA source context, and data profiles.
    """
    with SessionLocal() as db:
        try:
            result = DataRequirementsService.generate_or_refresh(project_id, db)
            return result
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to analyze Data Requirements: {str(e)}")

@router.get("/{project_id}/data-requirements")
def get_project_data_requirements(project_id: str):
    """
    Fetches the active Data Requirements workspace, including requirements, entities,
    measures, events, findings, decisions, and source feasibility summaries.
    """
    with SessionLocal() as db:
        try:
            return DataRequirementsService.get_workspace_data(project_id, db)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch Data Requirements: {str(e)}")

@router.post("/{project_id}/data-requirements/custom")
def create_custom_data_requirement(project_id: str, payload: Dict[str, Any] = Body(...)):
    """
    Manually creates a user-specified Data Requirement with provenance USER_PROVIDED.
    """
    with SessionLocal() as db:
        try:
            return DataRequirementsService.create_custom_requirement(project_id, payload, db)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to create custom requirement: {str(e)}")

@router.post("/{project_id}/data-requirements/clarifications/{finding_id}")
def interpret_data_requirement_clarification(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    """
    Interprets user natural-language clarification, distinguishes CORRECTION vs CHANGE,
    and returns downstream impact analysis.
    """
    user_clarification = payload.get("user_clarification", "")
    decision_type = payload.get("decision_type", "CORRECTION")
    if not user_clarification.strip():
        raise HTTPException(status_code=400, detail="Clarification text is required.")

    with SessionLocal() as db:
        try:
            return DataRequirementsService.interpret_clarification(
                project_id, finding_id, user_clarification, decision_type, db
            )
        except ValueError as ve:
            raise HTTPException(status_code=404, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Interpretation failed: {str(e)}")

@router.post("/{project_id}/data-requirements/decisions/{finding_id}/approve")
def approve_data_requirement_decision(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    """
    Approves and codifies a Data Requirement decision, incrementing the requirement version.
    """
    decision_type = payload.get("decision_type", "CORRECTION")
    user_clarification = payload.get("user_clarification", "")
    interpreted_decision = payload.get("interpreted_decision", "")
    actor = payload.get("actor", "Lead Business Analyst")

    with SessionLocal() as db:
        try:
            return DataRequirementsService.approve_decision(
                project_id=project_id,
                finding_id=finding_id,
                decision_type=decision_type,
                user_clarification=user_clarification,
                interpreted_decision=interpreted_decision,
                actor=actor,
                db=db
            )
        except ValueError as ve:
            raise HTTPException(status_code=404, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Decision approval failed: {str(e)}")

@router.post("/{project_id}/data-requirements/decisions/{finding_id}/reject")
def reject_data_requirement_decision(
    project_id: str,
    finding_id: str,
    payload: Dict[str, Any] = Body(...)
):
    """
    Rejects an interpretation or finding.
    """
    reason = payload.get("reason", "Rejected by user")
    with SessionLocal() as db:
        try:
            return DataRequirementsService.reject_decision(project_id, finding_id, reason, db)
        except ValueError as ve:
            raise HTTPException(status_code=404, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Decision rejection failed: {str(e)}")

@router.get("/{project_id}/data-requirements/readiness")
def get_data_requirements_readiness(project_id: str):
    """
    Evaluates phase readiness and lock eligibility.
    """
    with SessionLocal() as db:
        try:
            return DataRequirementsService.evaluate_readiness(project_id, db)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Readiness check failed: {str(e)}")

@router.post("/{project_id}/data-requirements/approve-and-lock")
def approve_and_lock_data_requirements(
    project_id: str,
    payload: Dict[str, Any] = Body(...)
):
    """
    Locks the Final Data Requirements Context upon formal user approval.
    """
    actor = payload.get("actor", "Lead Data Architect")
    comment = payload.get("comment", "Final Data Requirements Context approved and locked.")
    with SessionLocal() as db:
        try:
            return DataRequirementsService.approve_and_lock_context(project_id, actor, comment, db)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Locking failed: {str(e)}")

@router.get("/{project_id}/data-requirements/final-context")
def get_final_data_requirements_context(project_id: str):
    """
    Retrieves the locked Final Data Requirements Context for downstream modeling.
    """
    with SessionLocal() as db:
        ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_REQUIREMENTS",
            DBFinalContext.context_type == "FINAL_DATA_REQUIREMENTS_CONTEXT",
            DBFinalContext.is_active == True
        ).first()
        if not ctx:
            raise HTTPException(status_code=404, detail="Final Data Requirements Context not found or not yet locked.")
        return ctx.context_data

