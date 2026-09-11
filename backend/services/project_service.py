import hashlib
import uuid
import datetime
import json
from typing import List, Optional
from sqlalchemy.orm.attributes import flag_modified

from database import SessionLocal
from models.project import Project, ProjectCreate, StageBase, DocumentState, DocumentsBase
from models.db_models import (
    DBProject, DBProjectPhase, DBArtifact, DBArtifactVersion, DBAuditEvent
)
from services.storage_service import storage_service

def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def _normalize_stage(s: dict) -> StageBase:
    if isinstance(s, StageBase):
        return s
    stage_id = s.get("id", "stage")
    label = s.get("label") or s.get("name") or stage_id.upper()
    subtitle = s.get("subtitle") or s.get("name") or ""
    status = s.get("status", "LOCKED")
    return StageBase(id=stage_id, label=label, subtitle=subtitle, status=status)

def _db_to_pydantic(db_proj: DBProject) -> Project:
    return Project(
        projectId=db_proj.project_id,
        projectName=db_proj.project_name,
        domain=db_proj.domain,
        description=db_proj.description,
        status=db_proj.status,
        currentStage=db_proj.current_stage,
        progress=db_proj.progress,
        stages=[_normalize_stage(s) for s in (db_proj.stages or [])],
        documents=DocumentsBase(**(db_proj.documents or {})),
        createdAt=db_proj.created_at,
        updatedAt=db_proj.updated_at
    )

def create_project(project_in: ProjectCreate) -> Project:
    project_id = f"proj_{uuid.uuid4().hex[:6]}"
    now = _get_utc_now()
    
    stages = [
        {"id": "brd", "label": "BRD", "subtitle": "Business Requirements", "status": "CURRENT"},
        {"id": "ssa", "label": "SSA", "subtitle": "Source System Analysis", "status": "LOCKED"},
        {"id": "sttm", "label": "STTM", "subtitle": "Source-to-Target Mapping", "status": "LOCKED"},
        {"id": "readiness", "label": "PROJECT READINESS", "subtitle": "Final Review", "status": "LOCKED"}
    ]
    
    documents = {
        "brd": {"status": "NOT_UPLOADED"},
        "ssa": {"status": "NOT_UPLOADED"},
        "sttm": {"status": "NOT_UPLOADED"}
    }
    
    db_proj = DBProject(
        project_id=project_id,
        project_name=project_in.projectName,
        domain=project_in.domain,
        description=project_in.description,
        status="DRAFT",
        current_stage="BRD",
        progress=0,
        stages=stages,
        documents=documents,
        created_at=now,
        updated_at=now
    )
    
    with SessionLocal() as db:
        db.add(db_proj)
        
        # Initialize 4 Project Phases cleanly: Phase 1 IN_PROGRESS, Phases 2-4 LOCKED
        phases_init = [
            ("BUSINESS_ANALYSIS", "IN_PROGRESS", False),
            ("DATA_MODEL_REVIEW", "LOCKED", True),
            ("MAPPING_VALIDATION", "LOCKED", True),
            ("PROJECT_READINESS", "LOCKED", True)
        ]
        for p_name, p_status, p_locked in phases_init:
            phase = DBProjectPhase(
                project_id=project_id,
                phase_name=p_name,
                status=p_status,
                current_version=1,
                version=1,
                readiness_score=0,
                is_locked=p_locked,
                created_at=now,
                updated_at=now
            )
            db.add(phase)
            
        # Log Project Creation Audit Event
        audit = DBAuditEvent(
            event_id=f"EVT-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="GENERAL",
            event_type="PROJECT_CREATED",
            action="PROJECT_CREATED",
            title=f"Project Created: {project_in.projectName}",
            description=f"Initialized project '{project_in.projectName}' in domain '{project_in.domain}'. All phases initialized with strict tenant isolation.",
            actor="User / Business Lead",
            timestamp=now,
            metadata_json={"domain": project_in.domain, "status": "DRAFT"}
        )
        db.add(audit)
        
        db.commit()
        db.refresh(db_proj)
        return _db_to_pydantic(db_proj)

def get_projects() -> List[Project]:
    with SessionLocal() as db:
        db_projects = db.query(DBProject).order_by(DBProject.updated_at.desc()).all()
        return [_db_to_pydantic(p) for p in db_projects]

def get_project(project_id: str) -> Optional[Project]:
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if db_proj:
            return _db_to_pydantic(db_proj)
    return None

def update_project(project_id: str, project_data: dict) -> Optional[Project]:
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if not db_proj:
            return None
            
        if "projectName" in project_data:
            db_proj.project_name = project_data["projectName"]
        if "domain" in project_data:
            db_proj.domain = project_data["domain"]
        if "description" in project_data:
            db_proj.description = project_data["description"]
        if "progress" in project_data:
            db_proj.progress = project_data["progress"]
        if "stages" in project_data:
            db_proj.stages = [s if isinstance(s, dict) else s.dict() for s in project_data["stages"]]
            flag_modified(db_proj, "stages")
        if "currentStage" in project_data:
            db_proj.current_stage = project_data["currentStage"]
        if "status" in project_data:
            db_proj.status = project_data["status"]
        if "documents" in project_data:
            docs = project_data["documents"]
            db_proj.documents = docs if isinstance(docs, dict) else docs.dict()
            flag_modified(db_proj, "documents")
            
        db_proj.updated_at = _get_utc_now()
        db.commit()
        db.refresh(db_proj)
        return _db_to_pydantic(db_proj)

def delete_project(project_id: str) -> bool:
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if not db_proj:
            return False
            
        db.delete(db_proj)
        db.commit()
        
        storage_service.delete_project_files(project_id)
        return True

def _save_and_version_artifact(project_id: str, artifact_type: str, file_name: str, file_content: bytes) -> tuple:
    """
    Saves artifact file to managed object storage and creates an immutable artifact version in the database.
    Performs transactional rollback if database persistence fails.
    """
    now = _get_utc_now()
    content_hash = storage_service.compute_hash(file_content)
    safe_name = storage_service.sanitize_filename(file_name)
    
    # Determine MIME content type
    ext = file_name.split(".")[-1].lower() if "." in file_name else ""
    mime_types = {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "doc": "application/msword",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "xls": "application/vnd.ms-excel",
        "pdf": "application/pdf"
    }
    content_type = mime_types.get(ext, "application/octet-stream")

    # 1. Determine next version number from DB
    art_id = f"art_{project_id}_{artifact_type.lower()}"
    with SessionLocal() as db:
        artifact = db.query(DBArtifact).filter(
            DBArtifact.project_id == project_id,
            DBArtifact.artifact_type == artifact_type
        ).first()
        next_version = (artifact.current_version or 0) + 1 if artifact else 1

    # 2. Upload file to managed object storage (S3 or local)
    file_path = storage_service.upload_file(
        project_id=project_id,
        artifact_type=artifact_type,
        version=next_version,
        filename=safe_name,
        content=file_content,
        content_type=content_type
    )

    # 3. Persist metadata into PostgreSQL with transactional rollback protection
    try:
        with SessionLocal() as db:
            artifact = db.query(DBArtifact).filter(
                DBArtifact.project_id == project_id,
                DBArtifact.artifact_type == artifact_type
            ).first()
            
            if not artifact:
                artifact = DBArtifact(
                    artifact_id=art_id,
                    project_id=project_id,
                    artifact_type=artifact_type,
                    name=f"{artifact_type} Document",
                    file_name=file_name,
                    current_version=next_version,
                    created_at=now,
                    updated_at=now
                )
                db.add(artifact)
                db.flush()
            else:
                artifact.current_version = next_version
                artifact.file_name = file_name
                artifact.updated_at = now
                
            # Create immutable DBArtifactVersion
            version_id = f"ver_{uuid.uuid4().hex[:8]}"
            art_version = DBArtifactVersion(
                version_id=version_id,
                artifact_id=artifact.artifact_id,
                project_id=project_id,
                version_number=next_version,
                storage_reference=file_path,
                storage_path=file_path,
                filename=file_name,
                file_name=file_name,
                content_type=content_type,
                status="ACTIVE",
                created_by="Lead Business Analyst",
                uploaded_by="Lead Business Analyst",
                file_size=len(file_content),
                content_hash=content_hash,
                metadata_json={
                    "file_name": file_name,
                    "safe_name": safe_name,
                    "version": next_version,
                    "storage_reference": file_path
                },
                created_at=now,
                uploaded_at=now
            )
            db.add(art_version)
            
            # Link current version id to parent artifact
            artifact.current_version_id = version_id
            
            # Update DBProject.documents metadata
            db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
            if db_proj:
                doc_data = dict(db_proj.documents or {})
                doc_key = artifact_type.lower()
                doc_data[doc_key] = {
                    "status": "UPLOADED",
                    "fileName": file_name,
                    "filePath": file_path,
                    "storageReference": file_path,
                    "fileSize": len(file_content),
                    "uploadedAt": now,
                    "version": next_version,
                    "versionId": version_id,
                    "contentHash": content_hash
                }
                db_proj.documents = doc_data
                flag_modified(db_proj, "documents")
                db_proj.updated_at = now
                
            # Log Audit Event
            audit = DBAuditEvent(
                event_id=f"EVT-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="GENERAL",
                event_type="ARTIFACT_UPLOADED",
                action="ARTIFACT_UPLOADED",
                title=f"{artifact_type} Uploaded (v{next_version})",
                description=f"Uploaded {file_name} as {artifact_type} v{next_version} ({len(file_content)} bytes). SHA256: {content_hash[:12]}...",
                actor="Lead Business Analyst",
                timestamp=now,
                metadata_json={
                    "artifact_type": artifact_type,
                    "version": next_version,
                    "file_name": file_name,
                    "storage_ref": file_path
                }
            )
            db.add(audit)
            
            db.commit()
            if db_proj:
                db.refresh(db_proj)
                return _db_to_pydantic(db_proj), version_id, next_version

    except Exception as e:
        # Transaction failed: Rollback object storage to prevent orphaned files
        storage_service.delete_file(file_path)
        raise e

    return None, None, None

def upload_brd(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    proj, _, _ = _save_and_version_artifact(project_id, "BRD", file_name, file_content)
    return proj

def upload_ssa(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    proj, _, _ = _save_and_version_artifact(project_id, "SSA", file_name, file_content)
    return proj

def upload_sttm(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    proj, _, _ = _save_and_version_artifact(project_id, "STTM", file_name, file_content)
    return proj
