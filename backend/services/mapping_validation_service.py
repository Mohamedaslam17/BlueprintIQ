import json
import os
from typing import Optional, Dict, Any
from services.project_service import get_project, update_project

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'analysis_results')

def run_mapping_validation(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None

    # 2. Verify STTM is uploaded
    if project.documents.sttm.status not in ["UPLOADED", "COMPLETED"]:
        raise ValueError("STTM must be uploaded before mapping validation.")

    # 3. Read JSON
    json_path = os.path.join(RESULTS_DIR, 'mapping_validation.json')
    if not os.path.exists(json_path):
        raise FileNotFoundError("Mapping validation response file not found.")
        
    with open(json_path, 'r', encoding='utf-8') as f:
        validation_result = json.load(f)

    # 4. Update project workflow state
    project.documents.sttm.status = "COMPLETED"
    
    for stage in project.stages:
        if stage.id == "sttm":
            stage.status = "COMPLETED"
        elif stage.id == "readiness":
            stage.status = "CURRENT"
            
    # Update progress to 75%
    project.progress = 75
    project.currentStage = "READINESS"
    
    update_project(project_id, project.dict())
    return validation_result
