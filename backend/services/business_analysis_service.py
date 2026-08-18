import json
import os
from typing import Optional, Dict, Any
from services.project_service import get_project, update_project

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'analysis_results')

def run_business_analysis(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None
        
    # 2. Verify BRD is uploaded
    if project.documents.brd.status not in ["UPLOADED", "COMPLETED"]:
        raise ValueError("BRD must be uploaded before analysis.")
        
    # 3. Read static JSON response (Deterministic response for PoC)
    analysis_file_path = os.path.join(RESULTS_DIR, 'business_analysis.json')
    if not os.path.exists(analysis_file_path):
        raise FileNotFoundError("Business analysis response file not found.")
        
    with open(analysis_file_path, 'r', encoding='utf-8') as f:
        analysis_data = json.load(f)
        
    # 4. Update project state
    # Set BRD to COMPLETED
    project.documents.brd.status = "COMPLETED"
    
    # Update stage workflow statuses
    for stage in project.stages:
        if stage.id == "brd":
            stage.status = "COMPLETED"
        elif stage.id == "ssa":
            stage.status = "CURRENT"
            
    # Set project progress
    project.progress = 25 # 25% on frontend
    
    update_project(project_id, project.dict())
    return analysis_data
