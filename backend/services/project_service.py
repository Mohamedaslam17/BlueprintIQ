from models.project import Project, ProjectCreate, StageBase, DocumentState, DocumentsBase
from typing import List, Optional
import uuid
from datetime import datetime
import json
from database import SessionLocal
from models.db_models import DBProject
from services.storage_service import storage_service

def _db_to_pydantic(db_proj: DBProject) -> Project:
    return Project(
        projectId=db_proj.project_id,
        projectName=db_proj.project_name,
        domain=db_proj.domain,
        description=db_proj.description,
        status=db_proj.status,
        currentStage=db_proj.current_stage,
        progress=db_proj.progress,
        stages=[StageBase(**s) for s in db_proj.stages],
        documents=DocumentsBase(**db_proj.documents),
        createdAt=db_proj.created_at,
        updatedAt=db_proj.updated_at
    )

def create_project(project_in: ProjectCreate) -> Project:
    project_id = f"proj_{uuid.uuid4().hex[:6]}"
    now = datetime.utcnow().isoformat() + "Z"
    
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
            
        if "progress" in project_data:
            db_proj.progress = project_data["progress"]
        if "stages" in project_data:
            db_proj.stages = [s if isinstance(s, dict) else s.dict() for s in project_data["stages"]]
        if "currentStage" in project_data:
            db_proj.current_stage = project_data["currentStage"]
        if "status" in project_data:
            db_proj.status = project_data["status"]
        if "documents" in project_data:
            docs = project_data["documents"]
            db_proj.documents = docs if isinstance(docs, dict) else docs.dict()
            
        db_proj.updated_at = datetime.utcnow().isoformat() + "Z"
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

def upload_brd(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    file_path = storage_service.save_file(project_id, file_name, file_content)
    now = datetime.utcnow().isoformat() + "Z"
    
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if not db_proj:
            return None
            
        doc_data = dict(db_proj.documents)
        doc_data["brd"] = {
            "status": "UPLOADED",
            "fileName": file_name,
            "filePath": file_path,
            "fileSize": len(file_content),
            "uploadedAt": now
        }
        db_proj.documents = doc_data
        db_proj.updated_at = now
        
        db.commit()
        db.refresh(db_proj)
        return _db_to_pydantic(db_proj)

def upload_ssa(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    file_path = storage_service.save_file(project_id, file_name, file_content)
    now = datetime.utcnow().isoformat() + "Z"
    
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if not db_proj:
            return None
            
        doc_data = dict(db_proj.documents)
        doc_data["ssa"] = {
            "status": "UPLOADED",
            "fileName": file_name,
            "filePath": file_path,
            "fileSize": len(file_content),
            "uploadedAt": now
        }
        db_proj.documents = doc_data
        db_proj.updated_at = now
        
        db.commit()
        db.refresh(db_proj)
        return _db_to_pydantic(db_proj)

def upload_sttm(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    file_path = storage_service.save_file(project_id, file_name, file_content)
    now = datetime.utcnow().isoformat() + "Z"
    
    with SessionLocal() as db:
        db_proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
        if not db_proj:
            return None
            
        doc_data = dict(db_proj.documents)
        doc_data["sttm"] = {
            "status": "UPLOADED",
            "fileName": file_name,
            "filePath": file_path,
            "fileSize": len(file_content),
            "uploadedAt": now
        }
        db_proj.documents = doc_data
        db_proj.updated_at = now
        
        db.commit()
        db.refresh(db_proj)
        return _db_to_pydantic(db_proj)
