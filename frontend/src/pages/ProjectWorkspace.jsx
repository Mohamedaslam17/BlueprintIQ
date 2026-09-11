import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import WorkflowScene from '../three/WorkflowScene';
import { fetchProject, deleteProject, uploadBRD, uploadSSA, uploadSTTM } from '../api';
import WorkspaceLoader from '../components/WorkspaceLoader';

export default function ProjectWorkspace() {
  const { id, view } = useParams();
  const navigate = useNavigate();
  
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Delete project state
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  
  // Upload state
  const fileInputRef = useRef(null);
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [isUploading, setIsUploading] = useState(false);

  // SSA Upload state
  const ssaFileInputRef = useRef(null);
  const [uploadSSAFile, setUploadSSAFile] = useState(null);
  const [uploadSSAError, setUploadSSAError] = useState(null);
  const [isSSAUploading, setIsSSAUploading] = useState(false);

  // STTM Upload state
  const sttmFileInputRef = useRef(null);
  const [uploadSTTMFile, setUploadSTTMFile] = useState(null);
  const [uploadSTTMError, setUploadSTTMError] = useState(null);
  const [isSTTMUploading, setIsSTTMUploading] = useState(false);

  const loadProject = async () => {
    try {
      setLoading(true);
      const data = await fetchProject(id);
      setProject(data);
    } catch (err) {
      setError('Failed to load project details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (id) {
      loadProject();
    }
  }, [id]);

  const handleDelete = async () => {
    try {
      setIsDeleting(true);
      await deleteProject(id);
      setIsDeleteModalOpen(false);
      // Navigation with a simple native alert for success is fine, or just rely on the new page state
      alert("Project deleted successfully.");
      navigate('/projects');
    } catch (err) {
      alert("Failed to delete project: " + err.message);
      setIsDeleting(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    const validTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword'];
    const validExtensions = ['.pdf', '.docx', '.doc'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!validTypes.includes(file.type) && !validExtensions.includes(fileExt)) {
      setUploadError("Unsupported file type. Please upload a PDF or DOCX BRD.");
      setUploadFile(null);
      return;
    }
    
    setUploadError(null);
    setUploadFile(file);
  };

  const handleSSAFileChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    const validExtensions = ['.pdf', '.docx', '.doc', '.xlsx', '.xls'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!validExtensions.includes(fileExt)) {
      setUploadSSAError("Unsupported file type. Please upload a valid document for SSA.");
      setUploadSSAFile(null);
      return;
    }
    
    setUploadSSAError(null);
    setUploadSSAFile(file);
  };

  const handleSTTMFileChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    const validExtensions = ['.pdf', '.docx', '.doc', '.xlsx', '.xls', '.csv'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!validExtensions.includes(fileExt)) {
      setUploadSTTMError("Unsupported file type. Please upload a valid document for STTM.");
      setUploadSTTMFile(null);
      return;
    }
    
    setUploadSTTMError(null);
    setUploadSTTMFile(file);
  };

  const handleUploadSubmit = async () => {
    if (!uploadFile) return;
    try {
      setIsUploading(true);
      setUploadError(null);
      await uploadBRD(id, uploadFile);
      await loadProject(); // refresh data
      setUploadFile(null);
    } catch (err) {
      setUploadError(err.message || 'Failed to upload document');
    } finally {
      setIsUploading(false);
    }
  };

  const handleSSAUploadSubmit = async () => {
    if (!uploadSSAFile) return;
    try {
      setIsSSAUploading(true);
      setUploadSSAError(null);
      await uploadSSA(id, uploadSSAFile);
      await loadProject(); // refresh data
      setUploadSSAFile(null);
    } catch (err) {
      setUploadSSAError(err.message || 'Failed to upload document');
    } finally {
      setIsSSAUploading(false);
    }
  };

  const handleSTTMUploadSubmit = async () => {
    if (!uploadSTTMFile) return;
    try {
      setIsSTTMUploading(true);
      setUploadSTTMError(null);
      await uploadSTTM(id, uploadSTTMFile);
      await loadProject(); // refresh data
      setUploadSTTMFile(null);
    } catch (err) {
      setUploadSTTMError(err.message || 'Failed to upload STTM document');
    } finally {
      setIsSTTMUploading(false);
    }
  };

  if (loading) {
    return <WorkspaceLoader label="INITIALIZING PROJECT" />;
  }

  if (error || !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error || 'Project not found'}</h2>
        <button onClick={() => navigate('/projects')} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Back to Projects</button>
      </div>
    );
  }

  if (view) {
    const viewTitles = {
      'business-analysis': 'Business Analysis',
      'data-modeling': 'Data Modeling Review',
      'mapping-validation': 'Mapping Validation',
      'readiness': 'Project Readiness'
    };
    
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center', maxWidth: '500px', border: '1px solid var(--amber)' }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '50%', background: 'rgba(255, 170, 0, 0.1)', marginBottom: '1.5rem' }}>
            <span style={{ fontSize: '24px' }}>🔒</span>
          </div>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>{viewTitles[view]} Locked</h2>
          <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5' }}>
            This review module is currently locked for {project.projectName}. You must complete the preceding steps in the project workflow to unlock this analysis.
          </p>
          <button 
            onClick={() => window.history.back()}
            style={{ marginTop: '2rem', padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}
          >
            Return to Project
          </button>
        </div>
      </div>
    );
  }

  let nextStep = 'Pending';
  if (project.currentStage === 'BRD') nextStep = 'SSA Upload & Analysis';
  else if (project.currentStage === 'SSA') nextStep = 'STTM Upload & Analysis';
  else if (project.currentStage === 'STTM') nextStep = 'Project Readiness Review';
  else if (project.currentStage === 'READINESS') nextStep = 'Ready for Engineering';

  return (
    <div className="workspace-content-fade-in" style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      
      {/* Back to Projects Button */}
      <button 
        onClick={() => navigate('/projects')}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '8px',
          padding: '8px 14px',
          background: 'rgba(8, 16, 32, 0.75)',
          border: '1px solid rgba(0, 240, 255, 0.25)',
          borderRadius: '8px',
          color: 'var(--cyan-primary)',
          fontSize: '0.85rem',
          fontWeight: '600',
          cursor: 'pointer',
          backdropFilter: 'blur(10px)',
          transition: 'all 0.2s ease',
          marginBottom: '1.25rem',
          width: 'fit-content'
        }}
        onMouseEnter={(e) => {
          e.currentTarget.style.background = 'rgba(0, 240, 255, 0.12)';
          e.currentTarget.style.borderColor = 'rgba(0, 240, 255, 0.5)';
          e.currentTarget.style.color = '#ffffff';
          e.currentTarget.style.boxShadow = '0 0 14px rgba(0, 240, 255, 0.3)';
          e.currentTarget.style.transform = 'translateX(-2px)';
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.background = 'rgba(8, 16, 32, 0.75)';
          e.currentTarget.style.borderColor = 'rgba(0, 240, 255, 0.25)';
          e.currentTarget.style.color = 'var(--cyan-primary)';
          e.currentTarget.style.boxShadow = 'none';
          e.currentTarget.style.transform = 'none';
        }}
        title="Back to My Projects"
      >
        <ArrowLeft size={16} />
        <span>Back to Projects</span>
      </button>

      <div style={{ marginBottom: '1rem' }}>
        <h1 style={{ fontSize: '1.5rem', marginBottom: '4px' }}>{project.projectName}</h1>
        <p style={{ fontSize: '14px', color: 'var(--cyan-primary)' }}>{project.domain}</p>
      </div>

      {(() => {
        const completedCount = (() => {
          const isDone = project.progress === 100 || (project.currentStage || '').toUpperCase() === 'COMPLETED' || (project.status || '').toUpperCase() === 'COMPLETED';
          if (isDone) return 4;
          if (Array.isArray(project.stages) && project.stages.length > 0) {
            const completedStages = project.stages.filter(s => (s.status || '').toUpperCase() === 'COMPLETED').length;
            if (completedStages === 4) return 4;
            if (completedStages > 0) return completedStages;
          }
          return Math.min(4, Math.max(0, Math.round((project.progress || 0) / 25)));
        })();

        const isProjectDone = completedCount === 4;
        const effectiveProgress = isProjectDone ? 100 : (typeof project.progress === 'number' ? project.progress : completedCount * 25);

        const normalizedStages = (project.stages || []).map((stage, idx) => {
          let status = stage.status || 'LOCKED';
          if (isProjectDone || idx < completedCount) {
            status = 'COMPLETED';
          } else if (idx === completedCount && completedCount < 4) {
            status = 'CURRENT';
          }
          return { ...stage, status };
        });

        return (
          <>
            <div className="glass-panel" style={{ flex: 1, minHeight: '480px', marginBottom: '2rem', position: 'relative' }}>
              <WorkflowScene stages={normalizedStages} project={project} />
            </div>

            <div className="glass-panel" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '2rem', padding: '1.5rem', marginBottom: '2rem' }}>
              <div>
                <p style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginBottom: '8px', textTransform: 'uppercase' }}>Overall Progress</p>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <div style={{ width: '40px', height: '40px', borderRadius: '50%', border: '2px solid var(--cyan-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px', fontWeight: 'bold' }}>{effectiveProgress}%</div>
                  <div>
                    <p style={{ fontSize: '12px' }}>{completedCount}/4 Completed</p>
                    <p style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                      {isProjectDone ? 'All project lifecycle phases completed' : 'Complete current step to unlock next'}
                    </p>
                  </div>
                </div>
              </div>
              
              <div style={{ borderLeft: '1px solid var(--border-color)', paddingLeft: '2rem' }}>
                <p style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginBottom: '8px', textTransform: 'uppercase' }}>Current Step</p>
                <p style={{ fontSize: '14px', fontWeight: '500' }}>
                  {isProjectDone ? 'All Phases Completed' : `${project.currentStage} Upload & Analysis`}
                </p>
                <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  {isProjectDone ? 'All validation checks satisfied.' : 'Action required to proceed.'}
                </p>
              </div>

              <div style={{ borderLeft: '1px solid var(--border-color)', paddingLeft: '2rem' }}>
                <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>Next Step</p>
                <p style={{ fontSize: '14px', fontWeight: '500', color: 'var(--text-secondary)' }}>
                  {isProjectDone ? 'Engineering Development' : nextStep}
                </p>
                <p style={{ fontSize: '11px', color: 'rgba(255,255,255,0.3)', marginTop: '4px' }}>
                  {isProjectDone ? 'Ready to begin engineering implementation' : 'Complete the current step to unlock this phase'}
                </p>
              </div>

              <div style={{ borderLeft: '1px solid var(--border-color)', paddingLeft: '2rem' }}>
                <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>Project Status</p>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: project.status === 'DRAFT' ? '#555' : 'var(--cyan-primary)' }}></div>
                  <p style={{ fontSize: '14px', fontWeight: '500' }}>{project.status}</p>
                </div>
                <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '4px' }}>Last updated: {new Date(project.updatedAt).toLocaleDateString()}</p>
              </div>
            </div>
          </>
        );
      })()}

      <h3 style={{ fontSize: '1.2rem', marginBottom: '1rem' }}>Project Workflow Actions</h3>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1rem', marginBottom: '3rem' }}>
        
        {/* Step 1: BRD Upload/Analysis */}
        <div id="workflow-step-brd" className="glass-panel" style={{ padding: '1.5rem', border: `1px solid var(--cyan-primary)`, background: 'rgba(0, 240, 255, 0.05)' }}>
          <p style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginBottom: '4px', fontWeight: 'bold' }}>01</p>
          <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>BUSINESS REQUIREMENTS DOCUMENT</h4>
          <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>Upload the BRD to begin Business Analysis.</p>
          
          {project.documents?.brd?.status === 'UPLOADED' || project.documents?.brd?.status === 'COMPLETED' ? (
            <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.brd.fileName}</p>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                    {(project.documents.brd.fileSize / 1024 / 1024).toFixed(2)} MB • Uploaded {new Date(project.documents.brd.uploadedAt).toLocaleString()}
                  </p>
                </div>
                {project.documents.brd.status === 'UPLOADED' && (
                  <button 
                    onClick={() => navigate(`/projects/${id}/business-analysis?start=true`)}
                    style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                  >
                    ANALYZE BRD
                  </button>
                )}
                {project.documents.brd.status === 'COMPLETED' && (
                  <button 
                    onClick={() => navigate(`/projects/${id}/business-analysis`)}
                    style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--emerald)', color: 'var(--emerald)', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                  >
                    View Analysis Report
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px dashed var(--cyan-primary)', textAlign: 'center' }}>
              <input 
                type="file" 
                accept=".pdf,.docx,.doc" 
                style={{ display: 'none' }} 
                ref={fileInputRef}
                onChange={handleFileChange}
              />
              {!uploadFile ? (
                <>
                  <p style={{ marginBottom: '1rem', color: 'white' }}>Drag & Drop BRD<br/>or click to browse</p>
                  <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>PDF / DOCX</p>
                  <button 
                    onClick={() => fileInputRef.current.click()}
                    style={{ padding: '8px 24px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}
                  >
                    SELECT BRD
                  </button>
                  {uploadError && <p style={{ color: '#ff3333', fontSize: '12px', marginTop: '1rem' }}>{uploadError}</p>}
                </>
              ) : (
                <>
                  <p style={{ marginBottom: '1rem', color: 'var(--cyan-primary)' }}>{uploadFile.name}</p>
                  <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
                    <button 
                      onClick={() => { setUploadFile(null); setUploadError(null); }}
                      style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '6px', cursor: 'pointer' }}
                    >
                      CANCEL
                    </button>
                    <button 
                      onClick={handleUploadSubmit}
                      disabled={isUploading}
                      style={{ padding: '8px 16px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: isUploading ? 'not-allowed' : 'pointer', fontWeight: 'bold' }}
                    >
                      {isUploading ? 'UPLOADING...' : 'UPLOAD BRD'}
                    </button>
                  </div>
                </>
              )}
            </div>
          )}
        </div>

        {/* Step 2: SSA (Locked by default unless BRD is completed) */}
        {project.documents?.brd?.status === 'COMPLETED' ? (
          <div id="workflow-step-ssa" className="glass-panel" style={{ padding: '1.5rem', border: `1px solid var(--cyan-primary)`, background: 'rgba(0, 240, 255, 0.05)' }}>
            <p style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginBottom: '4px', fontWeight: 'bold' }}>02</p>
            <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>SOURCE SYSTEM ANALYSIS</h4>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>Upload the SSA to begin Data Modeling Intelligence.</p>
            
            {project.documents?.ssa?.status === 'UPLOADED' || project.documents?.ssa?.status === 'COMPLETED' ? (
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.ssa.fileName}</p>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      {(project.documents.ssa.fileSize / 1024 / 1024).toFixed(2)} MB • Uploaded {new Date(project.documents.ssa.uploadedAt).toLocaleString()}
                    </p>
                  </div>
                  {project.documents.ssa.status === 'UPLOADED' && (
                    <button 
                      onClick={() => navigate(`/projects/${id}/data-modeling`)}
                      style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                    >
                      ANALYZE SSA
                    </button>
                  )}
                  {project.documents.ssa.status === 'COMPLETED' && (
                    <button 
                      onClick={() => navigate(`/projects/${id}/data-modeling`)}
                      style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--emerald)', color: 'var(--emerald)', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                    >
                      View Modeling Report
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px dashed var(--cyan-primary)', textAlign: 'center' }}>
                <input 
                  type="file" 
                  accept=".pdf,.docx,.doc,.xlsx,.xls" 
                  style={{ display: 'none' }} 
                  ref={ssaFileInputRef}
                  onChange={handleSSAFileChange}
                />
                {!uploadSSAFile ? (
                  <>
                    <p style={{ marginBottom: '1rem', color: 'white' }}>Connect Live PostgreSQL Source Database<br/>or upload SSA Document</p>
                    <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>PostgreSQL (Read-Only) / DOCX / XLSX</p>
                    <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
                      <button 
                        onClick={() => navigate(`/projects/${id}/data-modeling`)}
                        style={{ padding: '8px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold', fontSize: '13px' }}
                      >
                        CONNECT POSTGRESQL
                      </button>
                      <button 
                        onClick={() => ssaFileInputRef.current.click()}
                        style={{ padding: '8px 20px', background: 'transparent', border: '1px solid rgba(255,255,255,0.25)', color: 'white', borderRadius: '6px', cursor: 'pointer', fontSize: '13px' }}
                      >
                        SELECT SSA FILE
                      </button>
                    </div>
                    {uploadSSAError && <p style={{ color: '#ff3333', fontSize: '12px', marginTop: '1rem' }}>{uploadSSAError}</p>}
                  </>
                ) : (
                  <>
                    <p style={{ marginBottom: '1rem', color: 'var(--cyan-primary)' }}>{uploadSSAFile.name}</p>
                    <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
                      <button 
                        onClick={() => { setUploadSSAFile(null); setUploadSSAError(null); }}
                        style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '6px', cursor: 'pointer' }}
                      >
                        CANCEL
                      </button>
                      <button 
                        onClick={handleSSAUploadSubmit}
                        disabled={isSSAUploading}
                        style={{ padding: '8px 16px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: isSSAUploading ? 'not-allowed' : 'pointer', fontWeight: 'bold' }}
                      >
                        {isSSAUploading ? 'UPLOADING...' : 'UPLOAD SSA'}
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        ) : (
          <div id="workflow-step-ssa" className="glass-panel" style={{ padding: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', border: '1px solid transparent', background: 'rgba(255, 255, 255, 0.02)', opacity: 0.5 }}>
            <div>
              <p style={{ fontSize: '11px', color: 'var(--amber)', marginBottom: '4px', fontWeight: 'bold' }}>02 (LOCKED)</p>
              <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>Source System Analysis</h4>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Complete previous step (Business Analysis) to unlock SSA.</p>
            </div>
          </div>
        )}

        {/* Step 3: STTM */}
        {project.stages.find(s => s.id === 'sttm')?.status !== 'LOCKED' ? (
          <div id="workflow-step-sttm" className="glass-panel" style={{ padding: '1.5rem', border: `1px solid var(--cyan-primary)`, background: 'rgba(0, 240, 255, 0.05)' }}>
            <p style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginBottom: '4px', fontWeight: 'bold' }}>03</p>
            <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>SOURCE-TO-TARGET MAPPING</h4>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>Upload the STTM document to begin Mapping Validation.</p>
            
            {project.documents?.sttm?.status === 'UPLOADED' || project.documents?.sttm?.status === 'COMPLETED' ? (
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.sttm.fileName}</p>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      {(project.documents.sttm.fileSize / 1024 / 1024).toFixed(2)} MB • Uploaded {new Date(project.documents.sttm.uploadedAt).toLocaleString()}
                    </p>
                  </div>
                  {project.documents.sttm.status === 'UPLOADED' && (
                    <button 
                      onClick={() => navigate(`/projects/${id}/mapping-validation`)}
                      style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                    >
                      ANALYZE STTM
                    </button>
                  )}
                  {project.documents.sttm.status === 'COMPLETED' && (
                    <button 
                      onClick={() => navigate(`/projects/${id}/mapping-validation`)}
                      style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--emerald)', color: 'var(--emerald)', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}
                    >
                      View Validation Report
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px dashed var(--cyan-primary)', textAlign: 'center' }}>
                <input 
                  type="file" 
                  accept=".pdf,.docx,.doc,.xlsx,.xls,.csv" 
                  style={{ display: 'none' }} 
                  ref={sttmFileInputRef}
                  onChange={handleSTTMFileChange}
                />
                {!uploadSTTMFile ? (
                  <>
                    <p style={{ marginBottom: '1rem', color: 'white' }}>Drag & Drop STTM<br/>or click to browse</p>
                    <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>XLSX / CSV</p>
                    <button 
                      onClick={() => sttmFileInputRef.current.click()}
                      style={{ padding: '8px 24px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}
                    >
                      SELECT STTM
                    </button>
                    {uploadSTTMError && <p style={{ color: '#ff3333', fontSize: '12px', marginTop: '1rem' }}>{uploadSTTMError}</p>}
                  </>
                ) : (
                  <>
                    <p style={{ marginBottom: '1rem', color: 'var(--cyan-primary)' }}>{uploadSTTMFile.name}</p>
                    <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
                      <button 
                        onClick={() => { setUploadSTTMFile(null); setUploadSTTMError(null); }}
                        style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '6px', cursor: 'pointer' }}
                      >
                        CANCEL
                      </button>
                      <button 
                        onClick={handleSTTMUploadSubmit}
                        disabled={isSTTMUploading}
                        style={{ padding: '8px 16px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: isSTTMUploading ? 'not-allowed' : 'pointer', fontWeight: 'bold' }}
                      >
                        {isSTTMUploading ? 'UPLOADING...' : 'UPLOAD STTM'}
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        ) : (
          <div id="workflow-step-sttm" className="glass-panel" style={{ padding: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', border: '1px solid transparent', background: 'rgba(255, 255, 255, 0.02)', opacity: 0.5 }}>
            <div>
              <p style={{ fontSize: '11px', color: 'var(--amber)', marginBottom: '4px', fontWeight: 'bold' }}>03 (LOCKED)</p>
              <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>Source-to-Target Mapping</h4>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Complete previous step to unlock STTM.</p>
            </div>
          </div>
        )}

        {/* Step 4: Project Readiness */}
        {project.stages.find(s => s.id === 'readiness')?.status !== 'LOCKED' ? (
          <div id="workflow-step-readiness" className="glass-panel" style={{ padding: '1.5rem', border: `1px solid var(--emerald)`, background: 'rgba(0, 255, 128, 0.05)' }}>
            <p style={{ fontSize: '11px', color: 'var(--emerald)', marginBottom: '4px', fontWeight: 'bold' }}>04</p>
            <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>PROJECT READINESS</h4>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>Evaluate if the project is ready to move into development.</p>
            
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                {project.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED' ? (
                  <>
                    <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>PROJECT COMPLETE</p>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>Final readiness analysis completed.</p>
                  </>
                ) : (
                  <>
                    <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>Readiness Unlocked</p>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>Ready to generate final decision.</p>
                  </>
                )}
              </div>
              <button 
                onClick={() => navigate(`/projects/${id}/readiness`)}
                style={{ 
                  padding: '10px 20px', 
                  background: project.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED' ? 'transparent' : 'var(--emerald)', 
                  border: project.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED' ? '1px solid var(--emerald)' : 'none', 
                  color: project.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED' ? 'var(--emerald)' : '#000', 
                  borderRadius: '6px', 
                  cursor: 'pointer', 
                  fontWeight: 'bold' 
                }}
              >
                {project.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED' ? 'VIEW READINESS REPORT' : 'VIEW / ANALYZE READINESS'}
              </button>
            </div>
          </div>
        ) : (
          <div id="workflow-step-readiness" className="glass-panel" style={{ padding: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', border: '1px solid transparent', background: 'rgba(255, 255, 255, 0.02)', opacity: 0.5 }}>
            <div>
              <p style={{ fontSize: '11px', color: 'var(--amber)', marginBottom: '4px', fontWeight: 'bold' }}>04 (LOCKED)</p>
              <h4 style={{ fontSize: '16px', marginBottom: '4px' }}>Project Readiness</h4>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Complete Mapping Validation to unlock final readiness analysis.</p>
            </div>
          </div>
        )}

      </div>

      {/* Danger Zone: Delete Project */}
      <div style={{ marginTop: 'auto', paddingTop: '2rem', borderTop: '1px solid rgba(255, 255, 255, 0.05)', textAlign: 'right' }}>
        <button 
          onClick={() => setIsDeleteModalOpen(true)}
          style={{ padding: '8px 16px', background: 'transparent', border: '1px solid #ff3333', color: '#ff3333', borderRadius: '4px', cursor: 'pointer', fontSize: '12px', opacity: 0.8 }}
        >
          Delete Project
        </button>
      </div>

      {/* Delete Confirmation Modal */}
      {isDeleteModalOpen && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(5px)' }}>
          <div className="glass-panel" style={{ width: '100%', maxWidth: '400px', padding: '2rem', border: '1px solid #ff3333', boxShadow: '0 0 30px rgba(255, 50, 50, 0.1)' }}>
            <h2 style={{ fontSize: '1.2rem', marginBottom: '1rem', color: '#ff3333' }}>DELETE PROJECT?</h2>
            
            <p style={{ color: 'white', marginBottom: '1rem', lineHeight: '1.5' }}>
              Are you sure you want to delete:<br/>
              <strong>{project.projectName}</strong>
            </p>
            <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '2rem', lineHeight: '1.5' }}>
              This action will remove the project and its locally stored project documents. This cannot be undone.
            </p>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem' }}>
              <button 
                onClick={() => setIsDeleteModalOpen(false)}
                style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
              >
                CANCEL
              </button>
              <button 
                onClick={handleDelete}
                disabled={isDeleting}
                style={{ padding: '8px 16px', background: '#ff3333', border: 'none', color: 'white', fontWeight: 'bold', borderRadius: '4px', cursor: isDeleting ? 'not-allowed' : 'pointer' }}
              >
                {isDeleting ? 'DELETING...' : 'DELETE PROJECT'}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
