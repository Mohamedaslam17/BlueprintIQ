const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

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
