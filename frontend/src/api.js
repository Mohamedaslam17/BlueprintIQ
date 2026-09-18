const rawBase =
  import.meta.env.VITE_API_BASE_URL ||
  import.meta.env.VITE_API_URL ||
  "http://localhost:8000/api";

const cleanBase = rawBase.replace(/\/+$/, "");
const API_URL = cleanBase.endsWith("/api") ? cleanBase : `${cleanBase}/api`;

export async function fetchProjects() {
  const response = await fetch(`${API_URL}/projects`);
  if (!response.ok) {
    throw new Error('Failed to fetch projects');
  }
  return response.json();
}

export async function fetchProject(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}`);
  if (!response.ok) {
    throw new Error('Failed to fetch project');
  }
  return response.json();
}

export async function createProject(projectData) {
  const response = await fetch(`${API_URL}/projects`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(projectData),
  });
  
  if (!response.ok) {
    throw new Error('Failed to create project');
  }
  return response.json();
}

export async function updateProject(projectId, updateData) {
  const response = await fetch(`${API_URL}/projects/${projectId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(updateData),
  });
  
  if (!response.ok) {
    throw new Error('Failed to update project');
  }
  return response.json();
}

export async function deleteProject(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}`, {
    method: 'DELETE',
  });
  
  if (!response.ok) {
    throw new Error('Failed to delete project');
  }
  return response.json();
}

export async function uploadBRD(projectId, file) {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(`${API_URL}/projects/${projectId}/documents/brd`, {
    method: 'POST',
    body: formData,
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to upload BRD');
  }
  return response.json();
}

export async function analyzeBRD(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis`, {
    method: 'POST',
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to perform Business Analysis');
  }
  return response.json();
}

export async function fetchBusinessAnalysis(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch Business Analysis');
  }
  return response.json();
}

export async function createProjectRequirement(projectId, requirementData) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/requirements`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(requirementData),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to create requirement');
  }
  return response.json();
}

export async function fetchBALockStatus(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/lock-status`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch lock status');
  }
  return response.json();
}

export async function lockBusinessAnalysis(projectId, actor = 'Lead Business Analyst', force = false) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/lock`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ actor, force }),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to lock Business Analysis');
  }
  return response.json();
}

export async function reopenBusinessAnalysis(projectId, reason = 'Reopened for modification', actor = 'Lead Business Analyst') {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/reopen`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ reason, actor }),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to reopen Business Analysis');
  }
  return response.json();
}

export async function resolveBusinessAnalysisDecision(projectId, findingId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/findings/${encodeURIComponent(findingId)}/resolve`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to resolve decision');
  }
  return response.json();
}

export async function resolveAllBusinessAnalysisDecisions(projectId, payload = {}) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/decisions/resolve-all`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to resolve all decisions');
  }
  return response.json();
}

export async function submitFindingClarification(projectId, findingId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/findings/${encodeURIComponent(findingId)}/clarify`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to submit clarification');
  }
  return response.json();
}

export async function fetchFindingHistory(projectId, findingId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/findings/${encodeURIComponent(findingId)}/history`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch finding history');
  }
  return response.json();
}

export async function fetchRequirementVersions(projectId, reqId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/requirements/${encodeURIComponent(reqId)}/versions`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch requirement versions');
  }
  return response.json();
}

export async function reuploadBRD(projectId, file, actor = 'Lead Business Analyst') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('actor', actor);
  const response = await fetch(`${API_URL}/projects/${projectId}/documents/brd/reupload`, {
    method: 'POST',
    body: formData,
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to re-upload BRD');
  }
  return response.json();
}

export async function fetchBRDVersionDiff(projectId, oldVersionId = null, newVersionId = null) {
  const params = new URLSearchParams();
  if (oldVersionId) params.append('old_version_id', oldVersionId);
  if (newVersionId) params.append('new_version_id', newVersionId);
  const response = await fetch(`${API_URL}/projects/${projectId}/business-analysis/version-diff?${params.toString()}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch version diff');
  }
  return response.json();
}

export async function uploadSSA(projectId, file) {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(`${API_URL}/projects/${projectId}/documents/ssa`, {
    method: 'POST',
    body: formData,
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to upload SSA');
  }
  return response.json();
}

export async function analyzeSSA(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model-review`, {
    method: 'POST',
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to perform Data Model Review');
  }
  return response.json();
}

export async function fetchDataModelReview(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model-review`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch Data Model Review');
  }
  return response.json();
}

export async function uploadSTTM(projectId, file) {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(`${API_URL}/projects/${projectId}/documents/sttm`, {
    method: 'POST',
    body: formData,
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to upload STTM');
  }
  return response.json();
}

export async function analyzeSTTM(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/mapping-validation`, {
    method: 'POST',
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to perform mapping validation');
  }
  return response.json();
}

export async function analyzeProjectReadiness(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/project-readiness`, {
    method: 'POST',
  });
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to perform project readiness assessment');
  }
  return response.json();
}

// -----------------------------------------------------------------------------
// SOURCE SYSTEM ANALYSIS (SSA) - POSTGRESQL CONNECTIVITY & DISCOVERY
// -----------------------------------------------------------------------------
export async function connectSourceDatabase(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/connect`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({}),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.message || 'Failed to connect to configured source database');
  }
  return data;
}

export async function testSourceConnection(projectId, connectionConfig = {}) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/test-connection`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(connectionConfig || {}),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.message || 'Failed to test source connection');
  }
  return data;
}

export async function fetchSourceSchemas(projectId, connection = null) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/schemas`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(connection ? { connection } : {}),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to discover database schemas');
  }
  return data;
}

export async function fetchSourceTables(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/tables`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload || {}),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to discover schema tables');
  }
  return data;
}

export async function startSourceSystemAnalysis(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/start-analysis`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload || {}),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to start Source System Analysis');
  }
  return data;
}


export async function executeSourceAnalysisRun(projectId, runId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/analysis-runs/${runId}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to execute Source System Analysis queries');
  }
  return data;
}

export async function fetchAnalysisRunExecutions(projectId, runId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/analysis-runs/${runId}/executions`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch analysis run query executions');
  }
  return response.json();
}

export async function generateSourceAnalysisPlan(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/analysis-plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to generate analysis plan');
  }
  return data;
}

export async function fetchSourceAnalysisQueries(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/analysis-queries`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch analysis queries');
  }
  return response.json();
}

export async function executeSourceAnalysis(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/execute-analysis`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to execute Source System Analysis');
  }
  return data;
}

export async function discoverSourceSystem(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/discover`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to discover and profile source system');
  }
  return data;
}

export async function fetchSourceMetadata(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/metadata`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch source metadata');
  }
  return response.json();
}

export async function fetchTableAnalysis(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/table-analysis`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch table-level analysis');
  }
  return response.json();
}

export async function recordSourceDecision(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/decisions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to record decision');
  }
  return data;
}

export async function approveSourceAnalysis(projectId, payload = {}) {
  const response = await fetch(`${API_URL}/projects/${projectId}/source/approve`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to approve Source System Analysis');
  }
  return data;
}

export async function submitDataModel(projectId, modelData, createdBy = 'Data Architect') {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model?created_by=${encodeURIComponent(createdBy)}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(modelData),
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to submit data model');
  }
  return data;
}

export async function fetchActiveDataModel(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch active data model');
  }
  return response.json();
}

export async function fetchDataModelVersions(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/versions`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch data model versions');
  }
  return response.json();
}

export async function fetchDataModelByVersion(projectId, version) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/versions/${version}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch data model version ${version}`);
  }
  return response.json();
}

export async function generateDataModelProposal(projectId, createdBy = 'Lead Data Architect') {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/generate-proposal?created_by=${encodeURIComponent(createdBy)}`, {
    method: 'POST',
  });
  
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to generate data model proposal');
  }
  return data;
}

export async function fetchDataModelFindings(projectId, filters = {}) {
  const params = new URLSearchParams();
  if (filters.run_id) params.append('run_id', filters.run_id);
  if (filters.model_version !== undefined) params.append('model_version', filters.model_version);
  if (filters.status) params.append('status', filters.status);

  const url = `${API_URL}/projects/${projectId}/data-model/findings${params.toString() ? `?${params.toString()}` : ''}`;
  const response = await fetch(url);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch data model findings');
  }
  return response.json();
}

export async function fetchFindingDetail(projectId, findingId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/findings/${findingId}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch finding detail');
  }
  return response.json();
}

export async function fetchFindingEvidence(projectId, findingId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/findings/${findingId}/evidence`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch finding evidence');
  }
  return response.json();
}

export async function submitDataModelDecision(projectId, findingId, decisionData) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/findings/${findingId}/decisions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decisionData),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to submit decision');
  }
  return data;
}

export async function fetchDataModelDecisionHistory(projectId, findingId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/findings/${findingId}/decisions`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch decision history');
  }
  return response.json();
}

export async function fetchDMRApprovalReadiness(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/approval-readiness`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch DMR approval readiness');
  }
  return response.json();
}

export async function approveDataModel(projectId, payload = {}) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Failed to approve Data Model');
  }
  return data;
}

export async function fetchDMRFinalContext(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/final-context`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch DMR final context');
  }
  return response.json();
}

export async function fetchDMRGovernanceState(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-model/governance-state`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch DMR governance state');
  }
  return response.json();
}

// ==============================================================================
// 10. PROJECT DATA REQUIREMENTS API CLIENT
// ==============================================================================
export async function analyzeDataRequirements(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to analyze Data Requirements');
  }
  return response.json();
}

export async function fetchDataRequirements(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch Data Requirements');
  }
  return response.json();
}

export async function createCustomDataRequirement(projectId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/custom`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to create custom Data Requirement');
  }
  return response.json();
}

export async function interpretDataRequirementClarification(projectId, findingId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/clarifications/${findingId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to interpret clarification');
  }
  return response.json();
}

export async function approveDataRequirementDecision(projectId, findingId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/decisions/${findingId}/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to approve decision');
  }
  return response.json();
}

export async function rejectDataRequirementDecision(projectId, findingId, payload) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/decisions/${findingId}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to reject decision');
  }
  return response.json();
}

export async function fetchDataRequirementsReadiness(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/readiness`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch Data Requirements readiness');
  }
  return response.json();
}

export async function approveAndLockDataRequirements(projectId, payload = {}) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/approve-and-lock`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to lock Data Requirements phase');
  }
  return response.json();
}

export async function fetchFinalDataRequirementsContext(projectId) {
  const response = await fetch(`${API_URL}/projects/${projectId}/data-requirements/final-context`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch Final Data Requirements Context');
  }
  return response.json();
}


