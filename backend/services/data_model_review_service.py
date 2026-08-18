import json
import os
from typing import Optional, Dict, Any
from services.project_service import get_project, update_project

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'analysis_results')

def run_data_model_review(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None

    # 2. Verify SSA is uploaded
    if project.documents.ssa.status not in ["UPLOADED", "COMPLETED"]:
        raise ValueError("SSA must be uploaded before analysis.")

    # 3. Read JSON
    json_path = os.path.join(RESULTS_DIR, 'data_model_review.json')
    if not os.path.exists(json_path):
        raise FileNotFoundError("Data model review response file not found.")
        
    with open(json_path, 'r', encoding='utf-8') as f:
        analysis_result = json.load(f)

    # 4. Update project workflow state
    project.documents.ssa.status = "COMPLETED"
    
    for stage in project.stages:
        if stage.id == "ssa":
            stage.status = "COMPLETED"
        elif stage.id == "sttm":
            stage.status = "CURRENT"
            
    # Update progress to 50%
    project.progress = 50
    project.currentStage = "STTM"
    
    update_project(project_id, project.dict())
    return analysis_result
