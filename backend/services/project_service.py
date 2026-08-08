from models.project import Project, ProjectCreate, StageBase, DocumentState, DocumentsBase
from typing import List, Optional
import uuid
import os
import shutil
from datetime import datetime

# In-memory storage for projects
projects_db = {}

PROJECTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'projects')

def create_project(project_in: ProjectCreate) -> Project:
    project_id = f"proj_{uuid.uuid4().hex[:6]}"
    now = datetime.utcnow().isoformat() + "Z"
    
    stages = [
        StageBase(id="brd", label="BRD", subtitle="Business Requirements", status="CURRENT"),
        StageBase(id="ssa", label="SSA", subtitle="Source System Analysis", status="LOCKED"),
        StageBase(id="sttm", label="STTM", subtitle="Source-to-Target Mapping", status="LOCKED"),
        StageBase(id="readiness", label="PROJECT READINESS", subtitle="Final Review", status="LOCKED")
    ]
    
    project = Project(
        projectId=project_id,
        projectName=project_in.projectName,
        domain=project_in.domain,
        description=project_in.description,
        status="DRAFT",
        currentStage="BRD",
        progress=0,
        stages=stages,
        documents=DocumentsBase(),
        createdAt=now,
        updatedAt=now
    )
    
    projects_db[project_id] = project
    return project

def get_projects() -> List[Project]:
    projects_list = list(projects_db.values())
    projects_list.sort(key=lambda x: x.updatedAt, reverse=True)
    return projects_list

def get_project(project_id: str) -> Optional[Project]:
    return projects_db.get(project_id)

def update_project(project_id: str, project_data: dict) -> Optional[Project]:
    if project_id in projects_db:
        project = projects_db[project_id]
        if "progress" in project_data:
            project.progress = project_data["progress"]
        if "stages" in project_data:
            project.stages = [StageBase(**s) if isinstance(s, dict) else s for s in project_data["stages"]]
        project.updatedAt = datetime.utcnow().isoformat() + "Z"
        return project
    return None

def delete_project(project_id: str) -> bool:
    if project_id in projects_db:
        del projects_db[project_id]
        
        # Delete local files
        project_dir = os.path.join(PROJECTS_DIR, project_id)
        if os.path.exists(project_dir):
            try:
                shutil.rmtree(project_dir)
            except Exception as e:
                print(f"Failed to delete project directory {project_dir}: {e}")
                
        return True
    return False

def upload_brd(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    project = projects_db.get(project_id)
    if not project:
        return None
        
    doc_dir = os.path.join(PROJECTS_DIR, project_id, 'documents')
    os.makedirs(doc_dir, exist_ok=True)
    
    file_path = os.path.join(doc_dir, file_name)
    with open(file_path, 'wb') as f:
        f.write(file_content)
        
    now = datetime.utcnow().isoformat() + "Z"
    
    project.documents.brd = DocumentState(
        status="UPLOADED",
        fileName=file_name,
        filePath=file_path,
        fileSize=len(file_content),
        uploadedAt=now
    )
    project.updatedAt = now
    
    return project

def upload_ssa(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    project = projects_db.get(project_id)
    if not project:
        return None
        
    doc_dir = os.path.join(PROJECTS_DIR, project_id, 'documents')
    os.makedirs(doc_dir, exist_ok=True)
    
    file_path = os.path.join(doc_dir, file_name)
    with open(file_path, 'wb') as f:
        f.write(file_content)
        
    now = datetime.utcnow().isoformat() + "Z"
    
    project.documents.ssa = DocumentState(
        status="UPLOADED",
        fileName=file_name,
        filePath=file_path,
        fileSize=len(file_content),
        uploadedAt=now
    )
    project.updatedAt = now
    
    return project

def upload_sttm(project_id: str, file_name: str, file_content: bytes) -> Optional[Project]:
    project = projects_db.get(project_id)
    if not project:
        return None
        
    doc_dir = os.path.join(PROJECTS_DIR, project_id, "documents")
    os.makedirs(doc_dir, exist_ok=True)
    
    file_path = os.path.join(doc_dir, file_name)
    with open(file_path, "wb") as f:
        f.write(file_content)
        
    now = datetime.utcnow().isoformat() + "Z"
    
    project.documents.sttm = DocumentState(
        status="UPLOADED",
        fileName=file_name,
        filePath=file_path,
        fileSize=len(file_content),
        uploadedAt=now
    )
    project.updatedAt = now
    
    return project
