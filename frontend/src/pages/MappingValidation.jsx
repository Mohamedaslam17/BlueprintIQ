import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchProject, analyzeSTTM } from '../api';

const STAGES = [
  'Reading STTM Metadata',
  'Checking Target Coverage',
  'Validating Source Mappings',
  'Reviewing Transformations',
  'Tracing Business Requirements',
  'Checking PDM Alignment',
  'Preparing Mapping Validation'
];

export default function MappingValidation() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [analysis, setAnalysis] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);

  const [activeTab, setActiveTab] = useState('TRACEABILITY');
  const [selectedReq, setSelectedReq] = useState(null);
  const [selectedMapping, setSelectedMapping] = useState(null);

  useEffect(() => {
    const loadProject = async () => {
      try {
        setLoading(true);
        const proj = await fetchProject(id);
        setProject(proj);
        
        // If STTM is already COMPLETED, try to fetch existing validation
        if (proj.documents?.sttm?.status === 'COMPLETED') {
           const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000/api'}/projects/${id}/mapping-validation`, { method: 'POST' });
           if(response.ok) {
             const data = await response.json();
             setAnalysis(data.analysis);
           }
        }
      } catch (err) {
        setError(err.message || 'Failed to load project');
      } finally {
        setLoading(false);
      }
    };
    
    if (id) {
      loadProject();
    }
  }, [id]);

  const handleAnalyze = async (skipAnimation = false) => {
    if (!project || (project.documents?.sttm?.status !== 'UPLOADED' && project.documents?.sttm?.status !== 'COMPLETED')) return;
    
    setIsAnalyzing(!skipAnimation);
    setAnalysisStage(0);
    setAnalysis(null);
    setError(null);

    if (!skipAnimation) {
      for (let i = 0; i < STAGES.length; i++) {
        setAnalysisStage(i);
        await new Promise(r => setTimeout(r, 600));
      }
    }

    try {
      const result = await analyzeSTTM(id);
      setAnalysis(result.analysis);
      
      setProject(prev => ({
        ...prev,
        documents: {
          ...prev.documents,
          sttm: { ...prev.documents.sttm, status: 'COMPLETED' }
        },
        stages: prev.stages.map(s => {
          if (s.id === 'sttm') return { ...s, status: 'COMPLETED' };
          if (s.id === 'readiness') return { ...s, status: 'CURRENT' };
          return s;
        }),
        progress: 75,
        currentStage: 'READINESS'
      }));
    } catch (err) {
      setError(err.message || 'Failed to perform Mapping Validation.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  if (loading) return <div style={{ padding: '3rem', color: 'var(--cyan-primary)', textAlign: 'center' }}>LOADING MAPPING VALIDATION...</div>;

  if (error && !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error}</h2>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Return to Workspace</button>
      </div>
    );
  }

  const sttmStatus = project?.documents?.sttm?.status;

  // --- STATE 1: STTM Not Uploaded ---
  if (sttmStatus === 'NOT_UPLOADED' || !sttmStatus) {
    return (
      <div className="glass-panel" style={{ padding: '4rem 2rem', textAlign: 'center', border: '1px solid var(--amber)', margin: '2rem' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '50%', background: 'rgba(255, 170, 0, 0.1)', marginBottom: '1.5rem' }}>
          <span style={{ fontSize: '24px' }}>🔒</span>
        </div>
        <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>Mapping Validation Locked</h2>
        <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5', maxWidth: '500px', margin: '0 auto 2rem' }}>
          You must upload the Source-to-Target Mapping (STTM) in the Project Workspace before you can perform Mapping Validation.
        </p>
        <button 
          onClick={() => navigate(`/projects/${id}`)}
          style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}
        >
          Go to Project Workspace
        </button>
      </div>
    );
  }

  // --- STATE 2: STTM Uploaded, Ready for Analysis ---
  if (sttmStatus === 'UPLOADED' && !isAnalyzing && !analysis) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '2rem', fontSize: '12px', alignSelf: 'flex-start' }}>← Back to Workspace</button>
        <div className="glass-panel" style={{ padding: '3rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.05)' }}>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>STTM READY FOR VALIDATION</h2>
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)', marginBottom: '2rem' }}>
            <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.sttm.fileName}</p>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
              {(project.documents.sttm.fileSize / 1024 / 1024).toFixed(2)} MB • Uploaded {new Date(project.documents.sttm.uploadedAt).toLocaleString()}
            </p>
          </div>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', lineHeight: '1.5' }}>
            BlueprintIQ will now analyze the STTM against the Physical Data Model (PDM) and Business Requirements (BRD) to validate source coverage and transformation logic.
          </p>
          <div style={{ padding: '12px', background: 'rgba(255,170,0,0.1)', border: '1px solid rgba(255,170,0,0.3)', borderRadius: '6px', marginBottom: '2rem' }}>
            <span style={{ color: 'var(--amber)', fontSize: '12px' }}>⚠️ Source data validation is not connected. Validation is based purely on metadata mapping.</span>
          </div>
          <button 
            onClick={() => handleAnalyze(false)}
            style={{ padding: '12px 24px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold', fontSize: '16px' }}
          >
            START MAPPING VALIDATION
          </button>
          
          {error && <div style={{ color: '#ff3333', marginTop: '1rem', padding: '1rem', background: 'rgba(255,0,0,0.1)', border: '1px solid #ff3333', borderRadius: '4px' }}>{error}</div>}
        </div>
      </div>
    );
  }

  // --- STATE 3: Analyzing (Animation) ---
  if (isAnalyzing) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center', maxWidth: '600px', width: '100%' }}>
          <div style={{ marginBottom: '3rem' }}>
            <h2 style={{ fontSize: '2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', fontWeight: '300' }}>
              Validating Mappings
            </h2>
            <p style={{ color: 'var(--text-secondary)' }}>BlueprintIQ Intelligence Engine is processing...</p>
          </div>
          
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px solid rgba(0, 240, 255, 0.2)' }}>
            {STAGES.map((stage, index) => {
              const isActive = index === analysisStage;
              const isPast = index < analysisStage;
              
              return (
                <div 
                  key={index} 
                  style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    gap: '1rem',
                    marginBottom: '1rem',
                    opacity: isActive ? 1 : (isPast ? 0.5 : 0.2),
                    transition: 'opacity 0.3s ease'
                  }}
                >
                  <div style={{ 
                    width: '24px', 
                    height: '24px', 
                    borderRadius: '50%', 
                    background: isActive ? 'var(--cyan-primary)' : (isPast ? 'var(--emerald)' : 'transparent'),
                    border: `1px solid ${isActive ? 'var(--cyan-primary)' : (isPast ? 'var(--emerald)' : 'var(--text-secondary)')}`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    {isPast && <span style={{ color: 'black', fontSize: '12px' }}>✓</span>}
                  </div>
                  <span style={{ 
                    color: isActive ? 'white' : 'var(--text-secondary)',
                    fontWeight: isActive ? 'bold' : 'normal',
                    fontSize: '14px'
                  }}>
                    {stage}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  // --- STATE 4: Analysis Complete (Interactive Workspace) ---
  if (!analysis) return null;

  const getStatusColor = (status) => {
    switch (status) {
      case 'SATISFIED':
      case 'VALID':
        return 'var(--emerald)';
      case 'PARTIALLY_SATISFIED':
      case 'REQUIRES_REVIEW':
      case 'WARNING':
        return 'var(--amber)';
      case 'NOT_SATISFIED':
      case 'MISSING':
      case 'INVALID':
        return '#ff3333';
      default:
        return 'var(--text-secondary)';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'SATISFIED':
      case 'VALID':
        return '✓';
      case 'PARTIALLY_SATISFIED':
      case 'REQUIRES_REVIEW':
      case 'WARNING':
        return '⚠️';
      case 'NOT_SATISFIED':
      case 'MISSING':
      case 'INVALID':
        return '❌';
      default:
        return '❓';
    }
  };

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Header */}
      <div style={{ padding: '1.5rem 2rem', borderBottom: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '8px', fontSize: '12px' }}>← Back to Workspace</button>
          <h1 style={{ fontSize: '1.8rem', color: 'white', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ color: 'var(--cyan-primary)' }}>⚡</span> Mapping Validation
          </h1>
          <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>Project: <span style={{ color: 'var(--cyan-primary)' }}>{project?.projectName}</span></p>
        </div>
        <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', background: 'rgba(255,170,0,0.1)', padding: '8px 12px', borderRadius: '4px', border: '1px solid rgba(255,170,0,0.2)' }}>
             <span style={{ fontSize: '11px', color: 'var(--amber)' }}>{analysis.sourceDataValidation.status}</span>
             <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Source Data Not Connected</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
             <span style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Validation Score</span>
             <span style={{ fontSize: '1.5rem', color: 'var(--emerald)', fontWeight: 'bold' }}>{analysis.overallScore}%</span>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Sidebar Tabs */}
        <div style={{ width: '250px', borderRight: '1px solid rgba(255,255,255,0.05)', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '8px', background: 'rgba(0,0,0,0.2)' }}>
          <div style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px', marginTop: '16px' }}>Modules</div>
          
          {['TRACEABILITY', 'MAPPINGS'].map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              style={{
                textAlign: 'left',
                padding: '12px 16px',
                borderRadius: '6px',
                border: activeTab === tab ? '1px solid var(--cyan-primary)' : '1px solid transparent',
                background: activeTab === tab ? 'rgba(0, 240, 255, 0.1)' : 'transparent',
                color: activeTab === tab ? 'var(--cyan-primary)' : 'var(--text-secondary)',
                cursor: 'pointer',
                transition: 'all 0.2s',
                fontFamily: 'monospace',
                fontSize: '14px'
              }}
            >
              {tab === 'TRACEABILITY' ? 'Business Traceability' : 'Source-to-Target Maps'}
            </button>
          ))}

          <div style={{ marginTop: '2rem', paddingTop: '2rem', borderTop: '1px solid rgba(255,255,255,0.1)' }}>
            <h4 style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '1rem' }}>Coverage Summary</h4>
            <div style={{ marginBottom: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                <span style={{ fontSize: '12px', color: 'white' }}>Mappings</span>
                <span style={{ fontSize: '12px', color: 'var(--cyan-primary)' }}>{analysis.mappingCoverage.percentage}%</span>
              </div>
              <div style={{ height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                <div style={{ height: '100%', width: `${analysis.mappingCoverage.percentage}%`, background: 'var(--cyan-primary)', borderRadius: '2px' }}></div>
              </div>
            </div>
            
            <div style={{ marginBottom: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                <span style={{ fontSize: '12px', color: 'white' }}>Transformations</span>
                <span style={{ fontSize: '12px', color: 'var(--amber)' }}>{analysis.transformationCoverage.percentage}%</span>
              </div>
              <div style={{ height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                <div style={{ height: '100%', width: `${analysis.transformationCoverage.percentage}%`, background: 'var(--amber)', borderRadius: '2px' }}></div>
              </div>
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                <span style={{ fontSize: '12px', color: 'white' }}>Requirements</span>
                <span style={{ fontSize: '12px', color: 'var(--emerald)' }}>{analysis.businessRequirementCoverage.percentage}%</span>
              </div>
              <div style={{ height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                <div style={{ height: '100%', width: `${analysis.businessRequirementCoverage.percentage}%`, background: 'var(--emerald)', borderRadius: '2px' }}></div>
              </div>
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div style={{ flex: 1, padding: '2rem', overflowY: 'auto' }}>
          
          {activeTab === 'TRACEABILITY' && (
            <div style={{ display: 'flex', gap: '2rem', height: '100%' }}>
              {/* Requirements List */}
              <div style={{ flex: '0 0 350px', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <h3 style={{ fontSize: '1.2rem', marginBottom: '0.5rem' }}>Business Requirements</h3>
                {analysis.requirementTraceability.map((req, i) => (
                  <div 
                    key={i} 
                    onClick={() => setSelectedReq(req)}
                    style={{ 
                      padding: '1.2rem', 
                      background: selectedReq?.requirementId === req.requirementId ? 'rgba(0, 240, 255, 0.1)' : 'rgba(0,0,0,0.3)', 
                      border: selectedReq?.requirementId === req.requirementId ? '1px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.05)', 
                      borderRadius: '8px', 
                      cursor: 'pointer',
                      transition: 'all 0.2s'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 'bold' }}>{req.requirementId}</span>
                      <span style={{ fontSize: '12px', color: getStatusColor(req.coverage), display: 'flex', alignItems: 'center', gap: '4px' }}>
                        {getStatusIcon(req.coverage)} {req.coverage.replace('_', ' ')}
                      </span>
                    </div>
                    <h4 style={{ fontSize: '14px', color: 'white', marginBottom: '8px' }}>{req.requirementName}</h4>
                  </div>
                ))}
              </div>
              
              {/* Traceability View */}
              <div style={{ flex: 1, background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '8px', padding: '2rem', display: 'flex', flexDirection: 'column' }}>
                {selectedReq ? (
                  <div>
                    <h3 style={{ fontSize: '1.5rem', marginBottom: '1rem' }}>{selectedReq.requirementId}: {selectedReq.requirementName}</h3>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginBottom: '2rem' }}>{selectedReq.businessObjective}</p>
                    
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem', margin: '2rem 0' }}>
                      
                      {/* Node: BRD Requirement */}
                      <div style={{ padding: '12px 24px', background: 'rgba(255, 255, 255, 0.05)', border: '1px solid rgba(255, 255, 255, 0.2)', borderRadius: '6px', textAlign: 'center', minWidth: '250px' }}>
                        <div style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>BRD Requirement</div>
                        <div style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{selectedReq.requirementName}</div>
                      </div>
                      
                      <div style={{ height: '30px', width: '2px', background: 'rgba(255,255,255,0.2)' }}></div>
                      
                      {/* Node: PDM Target */}
                      <div style={{ padding: '12px 24px', background: 'rgba(0, 240, 255, 0.05)', border: '1px solid var(--cyan-primary)', borderRadius: '6px', textAlign: 'center', minWidth: '250px' }}>
                        <div style={{ fontSize: '10px', color: 'var(--cyan-primary)', textTransform: 'uppercase', marginBottom: '4px' }}>PDM Target Models</div>
                        <div style={{ fontSize: '13px', color: 'white', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          {selectedReq.relatedPdmTables.map((t, idx) => <span key={idx}>{t}</span>)}
                        </div>
                      </div>
                      
                      <div style={{ height: '30px', width: '2px', background: 'var(--cyan-primary)' }}></div>
                      
                      {/* Node: STTM Mapping */}
                      <div style={{ padding: '12px 24px', background: 'rgba(96, 165, 250, 0.05)', border: '1px solid #60a5fa', borderRadius: '6px', textAlign: 'center', minWidth: '250px' }}>
                        <div style={{ fontSize: '10px', color: '#60a5fa', textTransform: 'uppercase', marginBottom: '4px' }}>STTM Mappings</div>
                        <div style={{ fontSize: '13px', color: 'white', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          {selectedReq.relatedMappings.map((m, idx) => <span key={idx}>{m}</span>)}
                        </div>
                      </div>

                      <div style={{ height: '30px', width: '2px', background: getStatusColor(selectedReq.coverage) }}></div>
                      
                      {/* Node: Status */}
                      <div style={{ padding: '12px 24px', background: `${getStatusColor(selectedReq.coverage)}22`, border: `1px solid ${getStatusColor(selectedReq.coverage)}`, borderRadius: '6px', textAlign: 'center', minWidth: '250px' }}>
                        <div style={{ fontSize: '10px', color: getStatusColor(selectedReq.coverage), textTransform: 'uppercase', marginBottom: '4px' }}>Validation Status</div>
                        <div style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{selectedReq.coverage.replace('_', ' ')}</div>
                      </div>

                    </div>

                    <div style={{ marginTop: '2rem', padding: '1.5rem', background: 'rgba(0,0,0,0.3)', borderRadius: '8px' }}>
                      <h4 style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px' }}>Validation Evidence</h4>
                      <p style={{ fontSize: '14px', color: 'white', lineHeight: '1.5' }}>{selectedReq.evidence}</p>
                      
                      {selectedReq.gaps && selectedReq.gaps.length > 0 && (
                        <div style={{ marginTop: '1rem' }}>
                          <h4 style={{ fontSize: '12px', color: '#ff3333', textTransform: 'uppercase', marginBottom: '8px' }}>Identified Gaps</h4>
                          <ul style={{ paddingLeft: '20px', margin: 0 }}>
                            {selectedReq.gaps.map((gap, idx) => (
                              <li key={idx} style={{ fontSize: '13px', color: 'rgba(255, 255, 255, 0.8)', marginBottom: '4px' }}>{gap}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
                    Select a business requirement to view its lineage and validation traceability.
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'MAPPINGS' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
                {analysis.mappingValidation.map((mapping, i) => (
                  <div 
                    key={i} 
                    onClick={() => setSelectedMapping(mapping)}
                    style={{ 
                      padding: '1.5rem', 
                      background: 'rgba(0,0,0,0.3)', 
                      border: selectedMapping === mapping ? '1px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.05)', 
                      borderRadius: '8px',
                      cursor: 'pointer',
                      transition: 'all 0.2s'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>STTM Line {i + 1}</span>
                      <span style={{ fontSize: '12px', color: getStatusColor(mapping.status), fontWeight: 'bold' }}>{getStatusIcon(mapping.status)} {mapping.status}</span>
                    </div>
                    
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Target</span>
                        <span style={{ fontSize: '13px', color: 'white', fontWeight: 'bold' }}>{mapping.targetTable}.{mapping.targetColumn}</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Source</span>
                        <span style={{ fontSize: '13px', color: 'var(--cyan-primary)' }}>{mapping.sourceTable}.{mapping.sourceColumn}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {selectedMapping && (
                <div style={{ padding: '2rem', background: 'rgba(0, 0, 0, 0.4)', borderRadius: '8px', border: `1px solid ${getStatusColor(selectedMapping.status)}` }}>
                  <h3 style={{ fontSize: '1.2rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                    Mapping Details <span style={{ padding: '4px 8px', fontSize: '12px', background: `${getStatusColor(selectedMapping.status)}22`, color: getStatusColor(selectedMapping.status), borderRadius: '4px' }}>{selectedMapping.status}</span>
                  </h3>
                  
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2rem', padding: '2rem', background: 'rgba(255,255,255,0.02)', borderRadius: '8px' }}>
                    <div style={{ flex: 1, textAlign: 'center' }}>
                      <div style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px' }}>Source Field</div>
                      <div style={{ fontSize: '16px', color: 'var(--cyan-primary)', fontWeight: 'bold' }}>{selectedMapping.sourceTable}</div>
                      <div style={{ fontSize: '14px', color: 'white' }}>{selectedMapping.sourceColumn}</div>
                    </div>
                    
                    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', color: 'var(--text-secondary)' }}>
                      <span style={{ fontSize: '10px', textTransform: 'uppercase', marginBottom: '4px' }}>Transformation</span>
                      <div style={{ padding: '8px 16px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', fontSize: '12px', fontFamily: 'monospace', color: 'white', textAlign: 'center', minWidth: '150px' }}>
                        {selectedMapping.transformation}
                      </div>
                      <span style={{ margin: '8px 0', fontSize: '20px' }}>→</span>
                    </div>

                    <div style={{ flex: 1, textAlign: 'center' }}>
                      <div style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px' }}>Target Field (PDM)</div>
                      <div style={{ fontSize: '16px', color: 'var(--emerald)', fontWeight: 'bold' }}>{selectedMapping.targetTable}</div>
                      <div style={{ fontSize: '14px', color: 'white' }}>{selectedMapping.targetColumn}</div>
                    </div>
                  </div>

                  <div>
                    <h4 style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px' }}>Validation Reason</h4>
                    <p style={{ fontSize: '14px', color: 'white', lineHeight: '1.5' }}>{selectedMapping.reason}</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
