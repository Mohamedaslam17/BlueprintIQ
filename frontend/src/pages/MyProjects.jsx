import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Plus, 
  MoreVertical, 
  ArrowRight, 
  X, 
  AlertCircle, 
  Folder, 
  Loader2,
  CheckCircle2,
  Trash2,
  Pencil
} from 'lucide-react';
import { fetchProjects, createProject, updateProject, deleteProject } from '../api';
import WorkspaceLoader from '../components/WorkspaceLoader';
import './MyProjects.css';

const BLUEPRINTIQ_PHASES = [
  { id: 'brd', number: '01', name: '01 — Business Analysis', defaultSubtitle: 'Business Requirements' },
  { id: 'ssa', number: '02', name: '02 — Data Model Review', defaultSubtitle: 'Source System Analysis' },
  { id: 'sttm', number: '03', name: '03 — Mapping Validation', defaultSubtitle: 'Source-to-Target Mapping' },
  { id: 'readiness', number: '04', name: '04 — Project Readiness', defaultSubtitle: 'Final Readiness Gate' }
];

export default function MyProjects() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Modal & Form State (Create)
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newProject, setNewProject] = useState({ projectName: '', domain: '', description: '' });
  const [formErrors, setFormErrors] = useState({});
  const [isCreating, setIsCreating] = useState(false);
  
  // Modal & Form State (Edit)
  const [projectToEdit, setProjectToEdit] = useState(null);
  const [editFormErrors, setEditFormErrors] = useState({});
  const [isEditing, setIsEditing] = useState(false);

  // Interactive UI State
  const [openMenuProjectId, setOpenMenuProjectId] = useState(null);
  const [hoveredPhase, setHoveredPhase] = useState(null); // { projectId, phaseIndex }
  const [projectToDelete, setProjectToDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [actionLoadingId, setActionLoadingId] = useState(null);
  
  const navigate = useNavigate();

  useEffect(() => {
    loadProjects();
  }, []);

  // Close open action menu on outside click
  useEffect(() => {
    const handleOutsideClick = () => setOpenMenuProjectId(null);
    window.addEventListener('click', handleOutsideClick);
    return () => window.removeEventListener('click', handleOutsideClick);
  }, []);

  const loadProjects = async () => {
    try {
      setLoading(true);
      const data = await fetchProjects();
      setProjects(data);
      setError(null);
    } catch (err) {
      setError('Failed to load projects. Ensure the backend is running.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (e) => {
    e.preventDefault();
    
    // Validation
    const errors = {};
    if (!newProject.projectName.trim()) errors.projectName = 'Project Name is required';
    if (!newProject.domain.trim()) errors.domain = 'Business Domain is required';
    
    if (Object.keys(errors).length > 0) {
      setFormErrors(errors);
      return;
    }
    
    try {
      setIsCreating(true);
      setFormErrors({});
      await createProject(newProject);
      await loadProjects();
      setIsModalOpen(false);
      setNewProject({ projectName: '', domain: '', description: '' });
    } catch (err) {
      setFormErrors({ submit: 'Failed to create project. Please try again.' });
    } finally {
      setIsCreating(false);
    }
  };

  const handleEditClick = (project, e) => {
    e.stopPropagation();
    setOpenMenuProjectId(null);
    setEditFormErrors({});
    setProjectToEdit({
      projectId: project.projectId,
      projectName: project.projectName || '',
      domain: project.domain || '',
      description: project.description || ''
    });
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!projectToEdit) return;

    const errors = {};
    if (!projectToEdit.projectName.trim()) errors.projectName = 'Project Name is required';
    if (!projectToEdit.domain.trim()) errors.domain = 'Business Domain is required';

    if (Object.keys(errors).length > 0) {
      setEditFormErrors(errors);
      return;
    }

    try {
      setIsEditing(true);
      setEditFormErrors({});
      const payload = {
        projectName: projectToEdit.projectName.trim(),
        domain: projectToEdit.domain.trim(),
        description: projectToEdit.description.trim()
      };
      
      const updated = await updateProject(projectToEdit.projectId, payload);
      setProjects(prev => prev.map(p => 
        p.projectId === projectToEdit.projectId ? { ...p, ...payload, ...updated } : p
      ));
      setProjectToEdit(null);
    } catch (err) {
      console.error('Failed to update project details:', err);
      setEditFormErrors({ submit: 'Failed to save changes. Please try again.' });
    } finally {
      setIsEditing(false);
    }
  };

  const handleToggleComplete = async (project, e) => {
    e.stopPropagation();
    setOpenMenuProjectId(null);
    const isCurrentlyCompleted = (project.status || '').toUpperCase() === 'COMPLETED';
    const newStatus = isCurrentlyCompleted ? 'IN_PROGRESS' : 'COMPLETED';
    const newProgress = isCurrentlyCompleted ? (project.progress === 100 ? 75 : project.progress) : 100;
    
    try {
      setActionLoadingId(project.projectId);
      // Optimistic update
      setProjects(prev => prev.map(p => 
        p.projectId === project.projectId ? { ...p, status: newStatus, progress: newProgress } : p
      ));
      await updateProject(project.projectId, { status: newStatus, progress: newProgress });
    } catch (err) {
      console.error('Failed to update project status:', err);
      loadProjects();
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleDeleteClick = (project, e) => {
    e.stopPropagation();
    setOpenMenuProjectId(null);
    setProjectToDelete(project);
  };

  const handleConfirmDelete = async () => {
    if (!projectToDelete) return;
    try {
      setIsDeleting(true);
      await deleteProject(projectToDelete.projectId);
      setProjects(prev => prev.filter(p => p.projectId !== projectToDelete.projectId));
      setProjectToDelete(null);
    } catch (err) {
      console.error('Failed to delete project:', err);
      alert('Failed to delete project. Please try again.');
    } finally {
      setIsDeleting(false);
    }
  };

  const formatLastUpdated = (dateString) => {
    if (!dateString) return '09 Jul 2026';
    try {
      const d = new Date(dateString);
      if (isNaN(d.getTime())) return dateString;
      return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
    } catch {
      return dateString;
    }
  };

  const getStatusBadgeConfig = (statusStr) => {
    const normalized = (statusStr || 'DRAFT').toUpperCase().replace(/\s+/g, '_');
    switch (normalized) {
      case 'IN_PROGRESS':
        return { label: 'IN PROGRESS', className: 'status-in-progress' };
      case 'COMPLETED':
        return { label: 'COMPLETED', className: 'status-completed' };
      case 'ON_HOLD':
        return { label: 'ON HOLD', className: 'status-on-hold' };
      case 'DRAFT':
      default:
        return { label: 'DRAFT', className: 'status-draft' };
    }
  };

  const getCompletedCount = (project) => {
    if (!project) return 0;
    
    const currentStageUpper = (project.currentStage || '').toUpperCase();
    const statusUpper = (project.status || '').toUpperCase();

    // 1. If explicitly marked COMPLETED or 100%
    if (statusUpper === 'COMPLETED' || currentStageUpper === 'COMPLETED' || project.progress === 100) {
      return 4;
    }

    // 2. Count completed stages from stages array
    if (Array.isArray(project.stages) && project.stages.length > 0) {
      const completedStages = project.stages.filter(s => (s.status || '').toUpperCase() === 'COMPLETED').length;
      if (completedStages === 4) return 4;
      if (completedStages > 0) return Math.min(4, completedStages);
    }

    // 3. From numerical progress
    if (typeof project.progress === 'number' && project.progress > 0) {
      return Math.min(4, Math.max(0, Math.round(project.progress / 25)));
    }

    // 4. From current stage name
    if (currentStageUpper === 'READINESS' || currentStageUpper === 'PROJECT READINESS') return 3;
    if (currentStageUpper === 'STTM') return 2;
    if (currentStageUpper === 'SSA') return 1;

    return 0;
  };

  const getProjectPhaseProgressData = (project) => {
    const completedCount = getCompletedCount(project);

    return BLUEPRINTIQ_PHASES.map((phaseDef, idx) => {
      let statusLabel = 'Status: Pending';
      let stateClass = 'locked';

      if (idx < completedCount) {
        statusLabel = 'Status: Completed';
        stateClass = 'completed';
      } else if (idx === completedCount && completedCount < 4) {
        statusLabel = 'Status: In Progress';
        stateClass = 'current';
      } else {
        statusLabel = 'Status: Pending';
        stateClass = 'locked';
      }

      // Check if project has an explicit stage object that marks it completed
      const stageObj = project.stages && project.stages[idx];
      if (stageObj) {
        const s = (stageObj.status || '').toUpperCase();
        if (s === 'COMPLETED' || completedCount === 4) {
          statusLabel = 'Status: Completed';
          stateClass = 'completed';
        } else if (s === 'CURRENT' && stateClass !== 'completed') {
          statusLabel = 'Status: In Progress';
          stateClass = 'current';
        }
      }

      return {
        phaseDef,
        statusLabel,
        stateClass,
        isCompleted: stateClass === 'completed',
        isCurrent: stateClass === 'current'
      };
    });
  };

  return (
    <div className="my-projects-container">
      
      {/* --------------------------------------------------------------------
          PAGE HEADER
          -------------------------------------------------------------------- */}
      <header className="projects-header">
        <div className="projects-header-info">
          <h1 className="projects-title">MY PROJECTS</h1>
          <p className="projects-subtitle">Create and manage your data engineering projects</p>
        </div>
        
        <button 
          className="btn-new-project"
          onClick={() => {
            setFormErrors({});
            setIsModalOpen(true);
          }}
          title="Create a new BlueprintIQ project"
        >
          <Plus size={18} strokeWidth={2.5} />
          <span>NEW PROJECT</span>
        </button>
      </header>

      {/* Error State Banner */}
      {error && (
        <div style={{ 
          background: 'rgba(239, 68, 68, 0.12)', 
          border: '1px solid rgba(239, 68, 68, 0.4)', 
          padding: '1rem 1.25rem', 
          borderRadius: '10px', 
          color: '#fca5a5', 
          marginBottom: '2rem',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          fontSize: '0.88rem'
        }}>
          <AlertCircle size={18} color="#ef4444" />
          <span>{error}</span>
        </div>
      )}

      {/* Loading State */}
      {loading && !error && (
        <WorkspaceLoader label="LOADING PROJECTS" minHeight="260px" />
      )}

      {/* Empty State */}
      {!loading && !error && projects.length === 0 && (
        <div className="projects-empty-state">
          <div className="empty-icon">📁</div>
          <h2 className="empty-title">NO PROJECTS YET</h2>
          <p className="empty-desc">
            Create your first Data Engineering project to begin the BlueprintIQ review lifecycle.
          </p>
          <button 
            className="btn-new-project"
            onClick={() => {
              setFormErrors({});
              setIsModalOpen(true);
            }}
          >
            <Plus size={16} strokeWidth={2.5} />
            <span>CREATE YOUR FIRST PROJECT</span>
          </button>
        </div>
      )}

      {/* --------------------------------------------------------------------
          PROJECTS GRID
          -------------------------------------------------------------------- */}
      {!loading && !error && projects.length > 0 && (
        <>
          <div className="projects-grid">
            {projects.map((project) => {
              const statusCfg = getStatusBadgeConfig(project.status);
              const isMenuOpen = openMenuProjectId === project.projectId;

              return (
                <div 
                  key={project.projectId} 
                  className="project-card-wrapper"
                  onClick={() => navigate(`/projects/${project.projectId}`)}
                  title={`Open project: ${project.projectName}`}
                >
                  
                  {/* Card Header: Title & Action Menu */}
                  <div className="card-header-row">
                    <div className="card-title-group">
                      <h3 className="card-project-name">{project.projectName}</h3>
                      <span className="card-project-domain">{project.domain || 'Data Warehouse'}</span>
                    </div>

                    {/* Three-Dot Action Menu */}
                    <div 
                      className="card-menu-container"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button 
                        className="btn-card-menu"
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenMenuProjectId(isMenuOpen ? null : project.projectId);
                        }}
                        title="Project options"
                        aria-label="Project actions"
                      >
                        <MoreVertical size={16} />
                      </button>

                      {isMenuOpen && (
                        <div className="card-menu-dropdown">
                          <button 
                            className="menu-item"
                            onClick={(e) => {
                              e.stopPropagation();
                              setOpenMenuProjectId(null);
                              navigate(`/projects/${project.projectId}`);
                            }}
                          >
                            <div className="menu-item-left">
                              <Folder size={14} className="menu-item-icon text-cyan" />
                              <span>Open Project</span>
                            </div>
                            <ArrowRight size={13} />
                          </button>

                          <button 
                            className="menu-item menu-item-edit"
                            onClick={(e) => handleEditClick(project, e)}
                            title="Edit project name and domain"
                          >
                            <div className="menu-item-left">
                              <Pencil size={14} className="menu-item-icon text-cyan" />
                              <span>Edit Project</span>
                            </div>
                          </button>

                          <button 
                            className="menu-item menu-item-complete"
                            onClick={(e) => handleToggleComplete(project, e)}
                            title={(project.status || '').toUpperCase() === 'COMPLETED' ? "Mark project as In Progress" : "Mark project as Completed"}
                          >
                            <div className="menu-item-left">
                              <CheckCircle2 size={14} className="menu-item-icon text-emerald" />
                              <span>
                                {(project.status || '').toUpperCase() === 'COMPLETED'
                                  ? 'Mark as In Progress'
                                  : 'Mark as Completed'}
                              </span>
                            </div>
                          </button>

                          <div className="menu-divider" />

                          <button 
                            className="menu-item menu-item-danger"
                            onClick={(e) => handleDeleteClick(project, e)}
                            title="Delete project"
                          >
                            <div className="menu-item-left">
                              <Trash2 size={14} className="menu-item-icon text-danger" />
                              <span>Delete Project</span>
                            </div>
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                  
                  {/* Description */}
                  <p className="card-description">
                    {project.description || 'Pre-development data warehouse and intelligence assessment.'}
                  </p>

                  {/* Metadata Row: Status, Current Stage, Progress */}
                  <div className="card-metadata-row">
                    <div className="metadata-col">
                      <span className="metadata-label">Status</span>
                      <div className={`status-badge ${statusCfg.className}`}>
                        <span className="status-badge-dot" />
                        <span>{statusCfg.label}</span>
                      </div>
                    </div>

                    <div className="metadata-col">
                      <span className="metadata-label">Current Stage</span>
                      <span className="metadata-value stage-name">
                        {getCompletedCount(project) === 4 ? 'Completed' : (project.currentStage || 'Business Analysis')}
                      </span>
                    </div>

                    <div className="metadata-col">
                      <span className="metadata-label">Progress</span>
                      <span className="metadata-value">
                        {getCompletedCount(project)} / 4
                      </span>
                    </div>
                  </div>

                  {/* Interactive Horizontal Phase Progress */}
                  <div 
                    className="phase-progress-strip"
                    onClick={(e) => e.stopPropagation()}
                  >
                    {(() => {
                      const phasesData = getProjectPhaseProgressData(project);
                      return phasesData.map((item, idx) => {
                        const { phaseDef, statusLabel, stateClass, isCompleted } = item;
                        const isHovered = hoveredPhase?.projectId === project.projectId && hoveredPhase?.phaseIndex === idx;
                        const nextPhase = phasesData[idx + 1];
                        const isTrackActive = isCompleted && nextPhase && (nextPhase.isCompleted || nextPhase.isCurrent);

                        return (
                          <React.Fragment key={phaseDef.id}>
                            {/* Phase Node Dot */}
                            <div 
                              className="phase-node-container"
                              onMouseEnter={() => setHoveredPhase({ projectId: project.projectId, phaseIndex: idx })}
                              onMouseLeave={() => setHoveredPhase(null)}
                            >
                              <div className={`phase-node-dot ${stateClass}`} />

                              {/* Hover Tooltip */}
                              {isHovered && (
                                <div className="phase-tooltip">
                                  <span className="tooltip-phase-title">{phaseDef.name}</span>
                                  <span className="tooltip-phase-status">{statusLabel}</span>
                                </div>
                              )}
                            </div>

                            {/* Connecting Track between Nodes */}
                            {idx < 3 && (
                              <div className={`phase-connector-track ${isTrackActive ? 'active' : ''}`} />
                            )}
                          </React.Fragment>
                        );
                      });
                    })()}
                  </div>
                  
                  {/* Card Footer: Last Updated & Open Project Action */}
                  <div className="card-footer-row">
                    <span className="card-updated-time">
                      Last updated: {formatLastUpdated(project.updatedAt || project.createdAt)}
                    </span>

                    <span className="card-open-action">
                      <span>Open Project</span>
                      <ArrowRight size={13} className="card-open-icon" />
                    </span>
                  </div>

                </div>
              );
            })}
          </div>

          {/* Subtle Workspace Footer Notice */}
          <p className="projects-subtle-footer-notice">
            Create a new project to begin a BlueprintIQ assessment.
          </p>
        </>
      )}

      {/* --------------------------------------------------------------------
          NEW PROJECT MODAL
          -------------------------------------------------------------------- */}
      {isModalOpen && (
        <div 
          className="modal-backdrop"
          onClick={() => !isCreating && setIsModalOpen(false)}
        >
          <div 
            className="modal-dialog-card"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header-row">
              <h2 className="modal-title">CREATE NEW PROJECT</h2>
              <button 
                className="btn-modal-close"
                onClick={() => !isCreating && setIsModalOpen(false)}
                title="Close modal"
              >
                <X size={18} />
              </button>
            </div>
            
            <form onSubmit={handleCreateProject} className="modal-form" noValidate>
              
              {/* Project Name */}
              <div className="modal-field-group">
                <label className="modal-label">Project Name *</label>
                <input 
                  type="text" 
                  value={newProject.projectName}
                  onChange={e => setNewProject({...newProject, projectName: e.target.value})}
                  className={`modal-input ${formErrors.projectName ? 'has-error' : ''}`}
                  placeholder="e.g. Retail Analytics Platform"
                  disabled={isCreating}
                  autoFocus
                />
                {formErrors.projectName && (
                  <p className="field-error-text">{formErrors.projectName}</p>
                )}
              </div>

              {/* Business Domain */}
              <div className="modal-field-group">
                <label className="modal-label">Business Domain / Industry *</label>
                <input 
                  type="text" 
                  value={newProject.domain}
                  onChange={e => setNewProject({...newProject, domain: e.target.value})}
                  className={`modal-input ${formErrors.domain ? 'has-error' : ''}`}
                  placeholder="e.g. Retail, Banking, Healthcare, Supply Chain, Insurance"
                  disabled={isCreating}
                />
                {/* Domain Quick Select Chips */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '6px' }}>
                  {['Retail', 'Banking', 'Healthcare', 'Aviation', 'Insurance', 'Manufacturing', 'Telecommunications', 'Logistics', 'Finance'].map(dom => (
                    <button
                      key={dom}
                      type="button"
                      onClick={() => setNewProject({ ...newProject, domain: dom })}
                      style={{
                        padding: '2px 8px',
                        fontSize: '11px',
                        background: newProject.domain === dom ? 'rgba(0,240,255,0.2)' : 'rgba(255,255,255,0.05)',
                        border: `1px solid ${newProject.domain === dom ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.1)'}`,
                        borderRadius: '4px',
                        color: newProject.domain === dom ? 'var(--cyan-primary)' : '#999',
                        cursor: 'pointer'
                      }}
                    >
                      {dom}
                    </button>
                  ))}
                </div>
                {formErrors.domain && (
                  <p className="field-error-text">{formErrors.domain}</p>
                )}
              </div>

              {/* Description */}
              <div className="modal-field-group">
                <label className="modal-label">Description</label>
                <textarea 
                  value={newProject.description}
                  onChange={e => setNewProject({...newProject, description: e.target.value})}
                  className="modal-textarea"
                  placeholder="Optional description of the data warehouse scope or assessment goals..."
                  disabled={isCreating}
                />
              </div>

              {formErrors.submit && (
                <div style={{ 
                  background: 'rgba(239, 68, 68, 0.12)', 
                  border: '1px solid rgba(239, 68, 68, 0.35)', 
                  padding: '8px 12px', 
                  borderRadius: '6px', 
                  color: '#fca5a5', 
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}>
                  <AlertCircle size={14} color="#ef4444" />
                  <span>{formErrors.submit}</span>
                </div>
              )}

              {/* Modal Actions */}
              <div className="modal-actions-row">
                <button 
                  type="button" 
                  className="btn-modal-cancel"
                  onClick={() => setIsModalOpen(false)}
                  disabled={isCreating}
                >
                  CANCEL
                </button>
                <button 
                  type="submit" 
                  className="btn-modal-create"
                  disabled={isCreating}
                >
                  {isCreating ? 'CREATING...' : 'CREATE PROJECT'}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}

      {/* Edit Project Modal */}
      {projectToEdit && (
        <div className="modal-backdrop" onClick={() => !isEditing && setProjectToEdit(null)}>
          <div className="modal-container" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title-group">
                <div className="modal-icon-badge">
                  <Pencil size={18} />
                </div>
                <div>
                  <h3 className="modal-title">Edit Project</h3>
                  <p className="modal-subtitle">Update project name, domain, and description</p>
                </div>
              </div>
              <button 
                className="btn-modal-close" 
                onClick={() => !isEditing && setProjectToEdit(null)}
                disabled={isEditing}
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="modal-form">
              {/* Project Name */}
              <div className="modal-field-group">
                <label className="modal-label">Project Name *</label>
                <input 
                  type="text" 
                  value={projectToEdit.projectName}
                  onChange={e => setProjectToEdit({ ...projectToEdit, projectName: e.target.value })}
                  className={`modal-input ${editFormErrors.projectName ? 'has-error' : ''}`}
                  placeholder="e.g. Enterprise Analytics Platform"
                  disabled={isEditing}
                  autoFocus
                />
                {editFormErrors.projectName && (
                  <p className="field-error-text">{editFormErrors.projectName}</p>
                )}
              </div>

              {/* Business Domain */}
              <div className="modal-field-group">
                <label className="modal-label">Business Domain *</label>
                <input 
                  type="text" 
                  value={projectToEdit.domain}
                  onChange={e => setProjectToEdit({ ...projectToEdit, domain: e.target.value })}
                  className={`modal-input ${editFormErrors.domain ? 'has-error' : ''}`}
                  placeholder="e.g. Aviation, Retail, Supply Chain, Healthcare, Finance"
                  disabled={isEditing}
                />
                {editFormErrors.domain && (
                  <p className="field-error-text">{editFormErrors.domain}</p>
                )}
              </div>

              {/* Description */}
              <div className="modal-field-group">
                <label className="modal-label">Description</label>
                <textarea 
                  value={projectToEdit.description}
                  onChange={e => setProjectToEdit({ ...projectToEdit, description: e.target.value })}
                  className="modal-textarea"
                  placeholder="Optional description of the data warehouse scope or assessment goals..."
                  disabled={isEditing}
                />
              </div>

              {editFormErrors.submit && (
                <div style={{ 
                  background: 'rgba(239, 68, 68, 0.12)', 
                  border: '1px solid rgba(239, 68, 68, 0.35)', 
                  padding: '8px 12px', 
                  borderRadius: '6px', 
                  color: '#fca5a5', 
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}>
                  <AlertCircle size={14} color="#ef4444" />
                  <span>{editFormErrors.submit}</span>
                </div>
              )}

              {/* Modal Actions */}
              <div className="modal-actions-row">
                <button 
                  type="button" 
                  className="btn-modal-cancel"
                  onClick={() => setProjectToEdit(null)}
                  disabled={isEditing}
                >
                  CANCEL
                </button>
                <button 
                  type="submit" 
                  className="btn-modal-create"
                  disabled={isEditing}
                >
                  {isEditing ? 'SAVING...' : 'SAVE CHANGES'}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {projectToDelete && (
        <div className="modal-backdrop" onClick={() => !isDeleting && setProjectToDelete(null)}>
          <div 
            className="modal-container delete-modal-container" 
            onClick={(e) => e.stopPropagation()}
          >
            <div className="delete-modal-header">
              <div className="delete-modal-icon-wrap">
                <Trash2 size={24} className="delete-modal-icon" />
              </div>
              <div className="delete-modal-title-group">
                <h3 className="delete-modal-title">Delete Project</h3>
                <p className="delete-modal-subtitle">Permanent action</p>
              </div>
              <button 
                className="btn-modal-close" 
                onClick={() => !isDeleting && setProjectToDelete(null)}
                disabled={isDeleting}
              >
                <X size={18} />
              </button>
            </div>

            <div className="delete-modal-body">
              <p className="delete-modal-text">
                Are you sure you want to delete <strong className="highlight-delete-name">{projectToDelete.projectName}</strong>?
              </p>
              <p className="delete-modal-warning">
                All associated requirements, source analysis, STTM validations, and readiness data will be permanently deleted.
              </p>
            </div>

            <div className="modal-actions-row">
              <button 
                type="button" 
                className="btn-modal-cancel"
                onClick={() => setProjectToDelete(null)}
                disabled={isDeleting}
              >
                CANCEL
              </button>
              <button 
                type="button" 
                className="btn-delete-confirm"
                onClick={handleConfirmDelete}
                disabled={isDeleting}
              >
                {isDeleting ? (
                  <>
                    <Loader2 size={16} className="animate-spin" />
                    <span>DELETING...</span>
                  </>
                ) : (
                  <>
                    <Trash2 size={16} />
                    <span>DELETE PROJECT</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
