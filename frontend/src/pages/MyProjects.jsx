import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchProjects, createProject } from '../api';

export default function MyProjects() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newProject, setNewProject] = useState({ projectName: '', domain: '', description: '' });
  const [formErrors, setFormErrors] = useState({});
  const [isCreating, setIsCreating] = useState(false);
  
  const navigate = useNavigate();

  useEffect(() => {
    loadProjects();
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
    if (!newProject.domain.trim()) errors.domain = 'Domain is required';
    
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
      setFormErrors({ submit: 'Failed to create project.' });
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div style={{ padding: '3rem', height: '100%', overflowY: 'auto' }}>
      
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '3rem' }}>
        <div>
          <h1 style={{ fontSize: '2rem', marginBottom: '0.5rem', color: 'white' }}>MY PROJECTS</h1>
          <p style={{ color: 'var(--text-secondary)' }}>Create and manage your data engineering projects</p>
        </div>
        <button 
          onClick={() => setIsModalOpen(true)}
          style={{ 
            background: 'var(--cyan-primary)', 
            color: '#000', 
            border: 'none', 
            padding: '12px 24px', 
            borderRadius: '6px', 
            fontWeight: 'bold', 
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}
        >
          <span style={{ fontSize: '1.2rem' }}>+</span> NEW PROJECT
        </button>
      </div>

      {/* Error State */}
      {error && (
        <div style={{ background: 'rgba(255, 50, 50, 0.1)', border: '1px solid #ff3333', padding: '1rem', borderRadius: '8px', color: '#ffaaa', marginBottom: '2rem' }}>
          {error}
        </div>
      )}

      {/* Loading State */}
      {loading && !error && (
        <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--cyan-primary)' }}>
          Loading projects...
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && projects.length === 0 && (
        <div className="glass-panel" style={{ textAlign: 'center', padding: '5rem 2rem', border: '1px dashed rgba(0, 240, 255, 0.3)' }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem', color: 'rgba(255,255,255,0.1)' }}>📁</div>
          <h2 style={{ fontSize: '1.5rem', marginBottom: '1rem', color: 'white' }}>NO PROJECTS YET</h2>
          <p style={{ color: 'var(--text-secondary)', maxWidth: '400px', margin: '0 auto 2rem', lineHeight: '1.5' }}>
            Create your first Data Engineering project to begin the BlueprintIQ review lifecycle.
          </p>
          <button 
            onClick={() => setIsModalOpen(true)}
            style={{ 
              background: 'transparent', 
              color: 'var(--cyan-primary)', 
              border: '1px solid var(--cyan-primary)', 
              padding: '10px 20px', 
              borderRadius: '6px', 
              cursor: 'pointer' 
            }}
          >
            + CREATE YOUR FIRST PROJECT
          </button>
        </div>
      )}

      {/* Project Grid */}
      {!loading && !error && projects.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: '2rem' }}>
          {projects.map(project => (
            <div 
              key={project.projectId} 
              className="glass-panel project-card"
              onClick={() => navigate(`/projects/${project.projectId}`)}
              style={{ 
                padding: '1.5rem', 
                cursor: 'pointer',
                transition: 'all 0.2s',
                border: '1px solid rgba(255,255,255,0.1)'
              }}
            >
              <div style={{ marginBottom: '1rem' }}>
                <h3 style={{ fontSize: '1.2rem', marginBottom: '4px', color: 'white' }}>{project.projectName}</h3>
                <span style={{ fontSize: '12px', color: 'var(--cyan-primary)' }}>{project.domain}</span>
              </div>
              
              <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '1.5rem', minHeight: '40px', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                {project.description || 'No description provided.'}
              </p>

              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
                <div>
                  <p style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>Status</p>
                  <p style={{ fontSize: '12px', fontWeight: 'bold' }}>{project.status}</p>
                </div>
                <div>
                  <p style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>Current Stage</p>
                  <p style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--cyan-primary)' }}>{project.currentStage}</p>
                </div>
                <div>
                  <p style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>Progress</p>
                  <p style={{ fontSize: '12px', fontWeight: 'bold' }}>{project.progress / 25} / 4</p>
                </div>
              </div>

              {/* Progress Indicator */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1rem', background: 'rgba(0,0,0,0.3)', borderRadius: '6px' }}>
                {project.stages.map((stage, idx) => (
                  <React.Fragment key={stage.id}>
                    <div style={{ 
                      width: '12px', 
                      height: '12px', 
                      borderRadius: '50%',
                      background: stage.status === 'CURRENT' || stage.status === 'COMPLETED' ? 'var(--cyan-primary)' : 'transparent',
                      border: `2px solid ${stage.status === 'CURRENT' || stage.status === 'COMPLETED' ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.2)'}`,
                      boxShadow: stage.status === 'CURRENT' ? '0 0 10px var(--cyan-primary)' : 'none'
                    }}></div>
                    {idx < project.stages.length - 1 && (
                      <div style={{ 
                        flex: 1, 
                        height: '2px', 
                        background: project.stages[idx].status === 'COMPLETED' || project.stages[idx+1].status === 'CURRENT' ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.1)',
                        margin: '0 8px'
                      }}></div>
                    )}
                  </React.Fragment>
                ))}
              </div>
              
              <div style={{ marginTop: '1rem', fontSize: '10px', color: 'rgba(255,255,255,0.3)', textAlign: 'right' }}>
                Last updated: {new Date(project.updatedAt).toLocaleDateString()}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Project Modal */}
      {isModalOpen && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(5px)' }}>
          <div className="glass-panel" style={{ width: '100%', maxWidth: '500px', padding: '2rem', border: '1px solid var(--cyan-primary)', boxShadow: '0 0 30px rgba(0, 240, 255, 0.1)' }}>
            <h2 style={{ fontSize: '1.5rem', marginBottom: '1.5rem', color: 'white' }}>CREATE NEW PROJECT</h2>
            
            <form onSubmit={handleCreateProject}>
              <div style={{ marginBottom: '1.5rem' }}>
                <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px' }}>Project Name *</label>
                <input 
                  type="text" 
                  value={newProject.projectName}
                  onChange={e => setNewProject({...newProject, projectName: e.target.value})}
                  style={{ width: '100%', padding: '12px', background: 'rgba(0,0,0,0.5)', border: `1px solid ${formErrors.projectName ? '#ff3333' : 'rgba(255,255,255,0.2)'}`, color: 'white', borderRadius: '4px', outline: 'none' }}
                  placeholder="e.g. Retail Analytics Platform"
                />
                {formErrors.projectName && <p style={{ color: '#ff3333', fontSize: '11px', marginTop: '4px' }}>{formErrors.projectName}</p>}
              </div>

              <div style={{ marginBottom: '1.5rem' }}>
                <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px' }}>Domain *</label>
                <input 
                  type="text" 
                  value={newProject.domain}
                  onChange={e => setNewProject({...newProject, domain: e.target.value})}
                  style={{ width: '100%', padding: '12px', background: 'rgba(0,0,0,0.5)', border: `1px solid ${formErrors.domain ? '#ff3333' : 'rgba(255,255,255,0.2)'}`, color: 'white', borderRadius: '4px', outline: 'none' }}
                  placeholder="e.g. Retail, Aviation, Finance"
                />
                {formErrors.domain && <p style={{ color: '#ff3333', fontSize: '11px', marginTop: '4px' }}>{formErrors.domain}</p>}
              </div>

              <div style={{ marginBottom: '2rem' }}>
                <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px' }}>Description</label>
                <textarea 
                  value={newProject.description}
                  onChange={e => setNewProject({...newProject, description: e.target.value})}
                  style={{ width: '100%', padding: '12px', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '4px', minHeight: '80px', outline: 'none' }}
                  placeholder="Optional description of the project goals..."
                />
              </div>

              {formErrors.submit && <p style={{ color: '#ff3333', fontSize: '12px', marginBottom: '1rem' }}>{formErrors.submit}</p>}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem' }}>
                <button 
                  type="button" 
                  onClick={() => setIsModalOpen(false)}
                  style={{ padding: '10px 20px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  CANCEL
                </button>
                <button 
                  type="submit" 
                  disabled={isCreating}
                  style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', fontWeight: 'bold', borderRadius: '4px', cursor: isCreating ? 'not-allowed' : 'pointer', opacity: isCreating ? 0.7 : 1 }}
                >
                  {isCreating ? 'CREATING...' : 'CREATE PROJECT'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
