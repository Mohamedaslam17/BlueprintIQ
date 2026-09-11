from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime

class StageBase(BaseModel):
    id: str
    label: str = ""
    subtitle: str = ""
    status: str = "LOCKED"
    name: Optional[str] = None

class DocumentState(BaseModel):
    status: str = "NOT_UPLOADED"
    fileName: Optional[str] = None
    filePath: Optional[str] = None
    fileSize: Optional[int] = None
    uploadedAt: Optional[str] = None
    storageReference: Optional[str] = None
    versionId: Optional[str] = None

class DocumentsBase(BaseModel):
    brd: DocumentState = DocumentState()
    ssa: DocumentState = DocumentState()
    sttm: DocumentState = DocumentState()

class ProjectBase(BaseModel):
    projectName: str
    domain: str
    description: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    projectName: Optional[str] = None
    domain: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    currentStage: Optional[str] = None
    progress: Optional[int] = None
    stages: Optional[List[StageBase]] = None
    documents: Optional[DocumentsBase] = None

class Project(ProjectBase):
    projectId: str
    status: str
    currentStage: str
    progress: int
    stages: List[StageBase]
    documents: DocumentsBase
    createdAt: str
    updatedAt: str
