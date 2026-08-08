# Phase 6: Data Modeling Intelligence Implementation Plan

The objective of Phase 6 is to implement the BlueprintIQ Data Modeling Intelligence module. This module takes the outputs from the Business Analysis (BRD), actual Source System Analysis (SSA), and approved Modeling Standards to synthesize a pre-generated AI-style data modeling recommendation across three phases: Conceptual Data Model (CDM), Logical Data Model (LDM), and Physical Data Model (PDM).

## Proposed Changes

### Backend Service and Endpoints
- **[NEW] `backend/analysis_results/data_model_review.json`**
  - A deterministic JSON artifact representing the intelligent data model review output. 
  - Contains entities for the CDM, LDM, and PDM based precisely on the Ticket Sales, Interline Billing, and Card Settlement domains identified in the Star Air BRD.
  - Aligns PDM definitions (like `dim_customer`, `fct_sales`, `is_current`, etc.) perfectly with the naming conventions established in Phase 5.
- **[NEW] `backend/services/data_model_review_service.py`**
  - Implements `run_data_model_review(project_id)`.
  - Determines if the project is valid and the SSA is successfully uploaded.
  - Modifies the project workflow state (`SSA = COMPLETED`, `STTM = UNLOCKED/CURRENT`, `progress = 50`).
- **[MODIFY] `backend/routes/project_routes.py`**
  - Exposes `POST /api/projects/{project_id}/data-model-review`.

### Frontend React Application
- **[NEW] `frontend/src/pages/DataModelingReview.jsx`**
  - A dedicated view mimicking the intelligence engine interface.
  - Implements an interactive multi-tab progression (CDM -> LDM -> PDM).
  - Employs dark futuristic styling, animated analysis sequence simulation ("Reading Source System Analysis" -> "Building Physical Model"), and rich data layout.
- **[MODIFY] `frontend/src/api.js`**
  - Adds the `analyzeSSA` API call function.
- **[MODIFY] `frontend/src/App.jsx`**
  - Registers the new route `/projects/:id/data-modeling`.
- **[MODIFY] `frontend/src/pages/ProjectWorkspace.jsx`**
  - Updates the SSA workflow tile to render an "ANALYZE SSA" action button when the document is uploaded.
  - Automatically updates the 3D visual step state and project progress visual indicators to reflect completion (Step 2 turns green, Step 3 turns cyan).

## Verification Plan

### Automated/Manual Verification
- Upload SSA to a project and ensure the workflow state updates to `UPLOADED`.
- Click the "ANALYZE SSA" action and observe the frontend's artificial loading state.
- Ensure the user is properly routed to `/projects/:id/data-modeling`.
- Visually verify that the CDM, LDM, and PDM accurately reflect the deterministic definitions established in `data_model_review.json`.
- Validate that the project progress hits `50%` and `STTM` unlocks correctly on the Workspace overview.
