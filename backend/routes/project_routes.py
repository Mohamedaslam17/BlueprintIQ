from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List, Dict, Any
from models.project import Project, ProjectCreate
import services.project_service as project_service
from services.business_analysis_service import run_business_analysis
from services.data_model_review_service import run_data_model_review
from services.mapping_validation_service import run_mapping_validation
from services.project_readiness_service import run_project_readiness

router = APIRouter()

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

@router.delete("/{project_id}")
def delete_project(project_id: str):
    success = project_service.delete_project(project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"projectId": project_id, "status": "DELETED"}

@router.post("/{project_id}/documents/brd")
async def upload_brd(project_id: str, file: UploadFile = File(...)):
    # Validate file type
    allowed_extensions = [".pdf", ".docx", ".doc"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a PDF or DOCX BRD.")
        
    content = await file.read()
    project = project_service.upload_brd(project_id, file.filename, content)
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {
        "projectId": project_id,
        "documentType": "BRD",
        "fileName": file.filename,
        "status": "UPLOADED"
    }

@router.post("/{project_id}/business-analysis")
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

@router.post("/{project_id}/documents/ssa")
async def upload_ssa(project_id: str, file: UploadFile = File(...)):
    # Validate file type
    allowed_extensions = [".pdf", ".docx", ".doc", ".xlsx", ".xls"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a valid document for SSA.")
        
    content = await file.read()
    project = project_service.upload_ssa(project_id, file.filename, content)
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {
        "projectId": project_id,
        "documentType": "SSA",
        "fileName": file.filename,
        "status": "UPLOADED"
    }

@router.post("/{project_id}/data-model-review")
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

@router.post("/{project_id}/documents/sttm")
async def upload_sttm(project_id: str, file: UploadFile = File(...)):
    # Validate file type
    allowed_extensions = [".pdf", ".docx", ".doc", ".xlsx", ".xls"]
    file_ext = "." + file.filename.split(".")[-1].lower() if "." in file.filename else ""
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload a valid document for STTM.")
        
    content = await file.read()
    project = project_service.upload_sttm(project_id, file.filename, content)
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    return {
        "projectId": project_id,
        "documentType": "STTM",
        "fileName": file.filename,
        "status": "UPLOADED"
    }

@router.post("/{project_id}/mapping-validation")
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

@router.post("/{project_id}/project-readiness")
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
