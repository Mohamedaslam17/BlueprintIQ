import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchProject, analyzeSSA } from '../api';

const DataModelingReview = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('CDM');
  const [selectedLDMItem, setSelectedLDMItem] = useState(null);
  
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);

  const STAGES = [
    "Reading Source System Analysis...",
    "Understanding Source Structures...",
    "Building Conceptual Model...",
    "Building Logical Model...",
    "Designing Physical Model...",
    "Applying Modeling Standards...",
    "Preparing Data Modeling Review..."
  ];

  useEffect(() => {
    const loadProject = async () => {
      try {
        setLoading(true);
        const proj = await fetchProject(id);
        setProject(proj);
        
        if (proj.documents?.ssa?.status === 'COMPLETED') {
           const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000/api'}/projects/${id}/data-model-review`, { method: 'POST' });
           if(response.ok) {
             const data = await response.json();
             setAnalysis(data.analysis);
           }
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    
    if (id) {
      loadProject();
    }
  }, [id]);

  const handleAnalyze = async (skipAnimation = false) => {
    if (!project || (project.documents?.ssa?.status !== 'UPLOADED' && project.documents?.ssa?.status !== 'COMPLETED')) return;
    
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
      const result = await analyzeSSA(id);
      setAnalysis(result.analysis);
      
      setProject(prev => ({
        ...prev,
        documents: {
          ...prev.documents,
          ssa: { ...prev.documents.ssa, status: 'COMPLETED' }
        },
        stages: prev.stages.map(s => s.id === 'ssa' ? { ...s, status: 'COMPLETED' } : s)
      }));
    } catch (err) {
      setError(err.message || 'Failed to perform Data Model Review.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  if (loading) return <div style={{ padding: '3rem', color: 'var(--cyan-primary)', textAlign: 'center' }}>LOADING DATA MODELING INTELLIGENCE...</div>;

  if (error && !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error}</h2>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Return to Workspace</button>
      </div>
    );
  }

  const ssaStatus = project?.documents?.ssa?.status;

  // --- STATE 1: SSA Not Uploaded ---
  if (ssaStatus === 'NOT_UPLOADED' || !ssaStatus) {
    return (
      <div className="glass-panel" style={{ padding: '4rem 2rem', textAlign: 'center', border: '1px solid var(--amber)', margin: '2rem' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '50%', background: 'rgba(255, 170, 0, 0.1)', marginBottom: '1.5rem' }}>
          <span style={{ fontSize: '24px' }}>🔒</span>
        </div>
        <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>Data Modeling Locked</h2>
        <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5', maxWidth: '500px', margin: '0 auto 2rem' }}>
          You must upload the Source System Analysis (SSA) in the Project Workspace before you can perform Data Modeling Intelligence.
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

  // --- STATE 2: SSA Uploaded, Ready for Analysis ---
  if (ssaStatus === 'UPLOADED' && !isAnalyzing && !analysis) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '2rem', fontSize: '12px', alignSelf: 'flex-start' }}>← Back to Workspace</button>
        <div className="glass-panel" style={{ padding: '3rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.05)' }}>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>SSA READY FOR ANALYSIS</h2>
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)', marginBottom: '2rem' }}>
            <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.ssa.fileName}</p>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
              {(project.documents.ssa.fileSize / 1024 / 1024).toFixed(2)} MB • Uploaded {new Date(project.documents.ssa.uploadedAt).toLocaleString()}
            </p>
          </div>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', lineHeight: '1.5' }}>
            BlueprintIQ will now analyze the SSA to intelligently generate the Conceptual, Logical, and Physical data models according to the approved Modeling Standards.
          </p>
          <button 
            onClick={() => handleAnalyze(false)}
            style={{ padding: '12px 24px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold', fontSize: '16px' }}
          >
            START INTELLIGENCE ANALYSIS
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
              Synthesizing Models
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

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Header */}
      <div style={{ padding: '1.5rem 2rem', borderBottom: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '8px', fontSize: '12px' }}>← Back to Workspace</button>
          <h1 style={{ fontSize: '1.8rem', color: 'white', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ color: 'var(--cyan-primary)' }}>⚡</span> Data Modeling Intelligence
          </h1>
          <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>Project: <span style={{ color: 'var(--cyan-primary)' }}>{project?.projectName}</span></p>
        </div>
        <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
             <span style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Modeling Score</span>
             <span style={{ fontSize: '1.5rem', color: 'var(--emerald)', fontWeight: 'bold' }}>{analysis.modelingScore}%</span>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Sidebar Tabs */}
        <div style={{ width: '250px', borderRight: '1px solid rgba(255,255,255,0.05)', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '8px', background: 'rgba(0,0,0,0.2)' }}>
          <div style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px', marginTop: '16px' }}>Progression</div>
          
          {['CDM', 'LDM', 'PDM'].map(tab => (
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
              {tab === 'CDM' && '01 Conceptual'}
              {tab === 'LDM' && '02 Logical'}
              {tab === 'PDM' && '03 Physical'}
            </button>
          ))}
          
          <div style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px', marginTop: '32px' }}>Insights</div>
          <button 
            onClick={() => setActiveTab('INSIGHTS')} 
            style={{
              textAlign: 'left',
              padding: '12px 16px',
              borderRadius: '6px',
              border: activeTab === 'INSIGHTS' ? '1px solid var(--cyan-primary)' : '1px solid transparent',
              background: activeTab === 'INSIGHTS' ? 'rgba(0, 240, 255, 0.1)' : 'transparent',
              color: activeTab === 'INSIGHTS' ? 'var(--cyan-primary)' : 'var(--text-secondary)',
              cursor: 'pointer',
              transition: 'all 0.2s',
              fontFamily: 'monospace',
              fontSize: '14px'
            }}
          >
            Decisions & Risks
          </button>
        </div>

        {/* Dynamic Workspace Area */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '2.5rem', position: 'relative' }}>
          
          {/* --- CDM VIEW --- */}
          {activeTab === 'CDM' && (
            <div>
              <div style={{ marginBottom: '2.5rem' }}>
                <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>Conceptual Data Model</h2>
                <p style={{ color: 'var(--text-secondary)' }}>Business-oriented entities and concepts derived strictly from the BRD.</p>
              </div>
              
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1.5rem' }}>
                {analysis.cdm.entities.map((ent, i) => (
                  <div key={i} className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
                      <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'rgba(0,240,255,0.1)', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'monospace' }}>
                        {i+1}
                      </div>
                      <h3 style={{ fontSize: '1.2rem', color: 'white' }}>{ent.name}</h3>
                    </div>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginBottom: '1.5rem', minHeight: '60px' }}>{ent.description}</p>
                    <div style={{ background: 'rgba(0,0,0,0.4)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)', fontSize: '12px' }}>
                      <span style={{ color: 'var(--cyan-primary)', display: 'block', marginBottom: '4px' }}>Business Purpose:</span>
                      <span style={{ color: '#ccc' }}>{ent.businessPurpose}</span>
                    </div>
                  </div>
                ))}
              </div>
              
              <div style={{ marginTop: '4rem' }}>
                <h3 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1.5rem' }}>Business Relationships</h3>
                <div className="glass-panel" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  {analysis.cdm.relationships.map((rel, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '1rem', fontSize: '14px' }}>
                      <span style={{ padding: '6px 12px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', color: 'white', minWidth: '150px', textAlign: 'center' }}>{rel.from}</span>
                      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                         <span style={{ fontSize: '12px', color: 'var(--cyan-primary)', marginBottom: '4px' }}>{rel.description}</span>
                         <div style={{ width: '100%', height: '1px', background: 'var(--cyan-primary)', position: 'relative' }}>
                            <div style={{ position: 'absolute', right: 0, top: '-4px', width: '8px', height: '8px', borderTop: '1px solid var(--cyan-primary)', borderRight: '1px solid var(--cyan-primary)', transform: 'rotate(45deg)' }}></div>
                         </div>
                      </div>
                      <span style={{ padding: '6px 12px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', color: 'white', minWidth: '150px', textAlign: 'center' }}>{rel.to}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* --- LDM VIEW --- */}
          {activeTab === 'LDM' && (
            <div>
              <div style={{ marginBottom: '2.5rem' }}>
                <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>Logical Data Model</h2>
                <p style={{ color: 'var(--text-secondary)' }}>Business entities classified into facts and dimensions with defined grain and relationships.</p>
              </div>
              
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
                {/* Dimensions Column */}
                <div>
                  <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', fontFamily: 'monospace', marginBottom: '1.5rem', borderBottom: '1px solid rgba(0, 240, 255, 0.2)', paddingBottom: '8px' }}>DIMENSIONS</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    {analysis.ldm.dimensions.map((dim, i) => {
                      const isSelected = selectedLDMItem?.type === 'dimension' && selectedLDMItem?.name === dim.name;
                      const isHighlighted = isSelected || 
                                            (selectedLDMItem?.type === 'fact' && analysis.ldm.facts.find(f => f.name === selectedLDMItem.name)?.foreignKeyDimensions.some(d => d.includes(dim.name)));
                      
                      return (
                        <div 
                          key={i} 
                          onClick={() => setSelectedLDMItem({ type: 'dimension', name: dim.name })}
                          className="glass-panel" 
                          style={{ 
                            padding: '1.5rem', 
                            border: `1px solid ${isHighlighted ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.1)'}`, 
                            background: isHighlighted ? 'rgba(0, 240, 255, 0.05)' : 'rgba(0,0,0,0.3)',
                            cursor: 'pointer',
                            transition: 'all 0.2s',
                            boxShadow: isHighlighted ? '0 0 15px rgba(0, 240, 255, 0.1)' : 'none'
                          }}
                        >
                          <div style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontFamily: 'monospace', marginBottom: '8px' }}>DIMENSION</div>
                          <h3 style={{ fontSize: '1.4rem', color: 'white', marginBottom: '12px' }}>{dim.name}</h3>
                          
                          <div style={{ fontSize: '13px', display: 'grid', gridTemplateColumns: '1fr', gap: '8px', marginBottom: '16px' }}>
                            <div><span style={{ color: 'var(--text-secondary)' }}>Business Key:</span> <span style={{ color: 'var(--amber)', fontFamily: 'monospace' }}>{dim.businessKey}</span></div>
                            <div><span style={{ color: 'var(--text-secondary)' }}>Grain:</span> <span style={{ color: 'white' }}>{dim.logicalGrain}</span></div>
                            {isSelected && (
                              <>
                                <div><span style={{ color: 'var(--text-secondary)' }}>Source:</span> <span style={{ color: 'var(--emerald)' }}>{dim.sourceAlignment}</span></div>
                                <div><span style={{ color: 'var(--text-secondary)' }}>History:</span> <span style={{ color: '#ccc' }}>{dim.historicalBehavior}</span></div>
                              </>
                            )}
                          </div>
                          
                          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', padding: '12px', background: 'rgba(0,0,0,0.4)', borderRadius: '4px', border: '1px solid rgba(255,255,255,0.05)' }}>
                            {dim.businessPurpose}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Facts Column */}
                <div>
                  <h3 style={{ fontSize: '1.2rem', color: '#60a5fa', fontFamily: 'monospace', marginBottom: '1.5rem', borderBottom: '1px solid rgba(96, 165, 250, 0.2)', paddingBottom: '8px' }}>FACTS</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    {analysis.ldm.facts.map((fact, i) => {
                      const isSelected = selectedLDMItem?.type === 'fact' && selectedLDMItem?.name === fact.name;
                      const isHighlighted = isSelected || 
                                            (selectedLDMItem?.type === 'dimension' && analysis.ldm.facts.find(f => f.name === fact.name)?.foreignKeyDimensions.some(d => d.includes(selectedLDMItem.name)));

                      return (
                        <div 
                          key={i} 
                          onClick={() => setSelectedLDMItem({ type: 'fact', name: fact.name })}
                          className="glass-panel" 
                          style={{ 
                            padding: '1.5rem', 
                            border: `1px solid ${isHighlighted ? '#60a5fa' : 'rgba(255,255,255,0.1)'}`, 
                            background: isHighlighted ? 'rgba(96, 165, 250, 0.05)' : 'rgba(0,0,0,0.3)',
                            cursor: 'pointer',
                            transition: 'all 0.2s',
                            boxShadow: isHighlighted ? '0 0 15px rgba(96, 165, 250, 0.1)' : 'none'
                          }}
                        >
                          <div style={{ fontSize: '11px', color: '#60a5fa', fontFamily: 'monospace', marginBottom: '8px' }}>FACT</div>
                          <h3 style={{ fontSize: '1.4rem', color: 'white', marginBottom: '12px' }}>{fact.name}</h3>
                          
                          <div style={{ fontSize: '13px', display: 'grid', gridTemplateColumns: '1fr', gap: '8px', marginBottom: '16px' }}>
                            <div><span style={{ color: 'var(--text-secondary)' }}>Grain:</span> <span style={{ color: 'white' }}>{fact.logicalGrain}</span></div>
                            {isSelected && (
                              <>
                                <div><span style={{ color: 'var(--text-secondary)' }}>Process:</span> <span style={{ color: '#ccc' }}>{fact.businessProcess}</span></div>
                                <div><span style={{ color: 'var(--text-secondary)' }}>Source:</span> <span style={{ color: 'var(--emerald)' }}>{fact.sourceAlignment}</span></div>
                              </>
                            )}
                          </div>
                          
                          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                            <div>
                              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>Measures</div>
                              <ul style={{ listStyleType: 'disc', paddingLeft: '1rem', color: '#ccc', fontSize: '13px', margin: 0 }}>
                                {fact.measures.map((m, idx) => <li key={idx} style={{ marginBottom: '4px' }}>{m}</li>)}
                              </ul>
                            </div>
                            <div>
                              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>Dimensions</div>
                              <ul style={{ listStyleType: 'disc', paddingLeft: '1rem', color: 'var(--cyan-primary)', fontSize: '13px', margin: 0 }}>
                                {fact.foreignKeyDimensions.map((d, idx) => <li key={idx} style={{ marginBottom: '4px' }}>{d}</li>)}
                              </ul>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
              
              {/* Dimensional Relationships */}
              <div style={{ marginTop: '4rem' }}>
                <h3 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>Dimensional Relationships</h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                  {analysis.ldm.relationships.map((rel, i) => (
                    <div key={i} className="glass-panel" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', alignItems: 'center', background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', overflowX: 'auto' }}>
                      <div style={{ padding: '12px 24px', background: 'rgba(96, 165, 250, 0.1)', border: '1px solid #60a5fa', borderRadius: '6px', color: 'white', fontWeight: 'bold', fontSize: '1.2rem', boxShadow: '0 0 15px rgba(96, 165, 250, 0.15)', zIndex: 2 }}>
                        {rel.fact}
                      </div>
                      
                      <div style={{ width: '2px', height: '30px', background: 'var(--cyan-primary)' }}></div>
                      
                      <div style={{ display: 'flex', justifyContent: 'center' }}>
                        {rel.dimensions.map((dim, idx) => (
                          <div key={idx} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative', padding: '0 1rem' }}>
                            {idx !== 0 && (
                              <div style={{ position: 'absolute', top: 0, left: 0, width: '50%', height: '2px', background: 'var(--cyan-primary)' }}></div>
                            )}
                            {idx !== rel.dimensions.length - 1 && (
                              <div style={{ position: 'absolute', top: 0, right: 0, width: '50%', height: '2px', background: 'var(--cyan-primary)' }}></div>
                            )}
                            <div style={{ width: '2px', height: '20px', background: 'var(--cyan-primary)', marginBottom: '8px' }}></div>
                            <span style={{ padding: '8px 16px', background: 'rgba(0, 240, 255, 0.05)', border: '1px solid var(--cyan-primary)', borderRadius: '4px', color: 'white', fontSize: '13px', zIndex: 2, whiteSpace: 'nowrap' }}>
                              {dim}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Modeling Decisions */}
              <div style={{ marginTop: '4rem' }}>
                <h3 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>Modeling Decisions</h3>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1.5rem' }}>
                  {(() => {
                    const allDecisions = [];
                    analysis.ldm.facts.forEach(fact => {
                      const dec = analysis.ldm.dimensionalDecisions.find(d => d.entity === fact.name);
                      allDecisions.push({
                        entity: fact.name,
                        classification: 'FACT',
                        reason: dec ? dec.reason : fact.businessProcess
                      });
                    });
                    analysis.ldm.dimensions.forEach(dim => {
                      const dec = analysis.ldm.dimensionalDecisions.find(d => d.entity === dim.name);
                      const isConnected = analysis.ldm.relationships.some(r => r.dimensions.includes(dim.name));
                      allDecisions.push({
                        entity: dim.name,
                        classification: 'DIMENSION',
                        reason: dec ? dec.reason : dim.businessPurpose,
                        isStandalone: !isConnected
                      });
                    });
                    
                    return allDecisions.map((dec, i) => (
                      <div key={i} className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255,255,255,0.1)', borderLeft: `4px solid ${dec.classification === 'FACT' ? '#60a5fa' : 'var(--cyan-primary)'}`, display: 'flex', flexDirection: 'column' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                          <h4 style={{ color: 'white', fontSize: '1.1rem', margin: 0 }}>{dec.entity}</h4>
                          <span style={{ fontSize: '11px', background: 'rgba(255,255,255,0.1)', padding: '4px 8px', borderRadius: '4px', color: dec.classification === 'FACT' ? '#60a5fa' : 'var(--cyan-primary)', fontWeight: 'bold' }}>
                            {dec.classification}
                          </span>
                        </div>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '13px', lineHeight: '1.5', margin: 0, flexGrow: 1 }}>{dec.reason}</p>
                      </div>
                    ));
                  })()}
                </div>
              </div>
            </div>
          )}

          {/* --- PDM VIEW --- */}
          {activeTab === 'PDM' && (
            <div>
              <div style={{ marginBottom: '2.5rem' }}>
                <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>Physical Data Model</h2>
                <p style={{ color: 'var(--text-secondary)' }}>Warehouse implementation recommendation applying approved modeling standards.</p>
              </div>
              
              {/* Dimensions */}
              <div style={{ marginBottom: '3rem' }}>
                <h3 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>Dimension Tables</h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1.5rem' }}>
                  {analysis.pdm.dimensions.map((dim, i) => (
                    <div key={i} className="glass-panel" style={{ border: '1px solid rgba(255,255,255,0.1)', overflow: 'hidden' }}>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                         <span style={{ fontFamily: 'monospace', color: 'var(--emerald)', fontWeight: 'bold', fontSize: '1.2rem' }}>{dim.tableName}</span>
                         <span style={{ fontSize: '12px', background: 'rgba(0,0,0,0.5)', padding: '4px 10px', borderRadius: '4px', color: '#ccc', border: '1px solid rgba(255,255,255,0.1)' }}>{dim.scdStrategy}</span>
                      </div>
                      <div style={{ padding: '1.5rem' }}>
                         <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>{dim.purpose}</p>
                         <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
                           <thead>
                             <tr style={{ color: 'var(--text-secondary)', fontSize: '12px', textTransform: 'uppercase', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Column</th>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Type</th>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Key/Role</th>
                             </tr>
                           </thead>
                           <tbody style={{ fontFamily: 'monospace', fontSize: '13px' }}>
                             {dim.columns.map((col, idx) => (
                               <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.02)' }}>
                                 <td style={{ padding: '8px', color: col.keyType.includes('Surrogate') ? 'var(--amber)' : 'white' }}>{col.name}</td>
                                 <td style={{ padding: '8px', color: 'var(--cyan-primary)' }}>{col.dataType}</td>
                                 <td style={{ padding: '8px', color: 'var(--text-secondary)' }}>{col.keyType}</td>
                               </tr>
                             ))}
                           </tbody>
                         </table>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Facts */}
              <div>
                <h3 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>Fact Tables</h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1.5rem' }}>
                  {analysis.pdm.facts.map((fact, i) => (
                    <div key={i} className="glass-panel" style={{ border: '1px solid rgba(255,255,255,0.1)', overflow: 'hidden' }}>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                         <span style={{ fontFamily: 'monospace', color: '#60a5fa', fontWeight: 'bold', fontSize: '1.2rem' }}>{fact.tableName}</span>
                         <span style={{ fontSize: '12px', background: 'rgba(0,0,0,0.5)', padding: '4px 10px', borderRadius: '4px', color: '#ccc', border: '1px solid rgba(255,255,255,0.1)' }}>Grain: {fact.grain}</span>
                      </div>
                      <div style={{ padding: '1.5rem' }}>
                         <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>{fact.purpose}</p>
                         <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
                           <thead>
                             <tr style={{ color: 'var(--text-secondary)', fontSize: '12px', textTransform: 'uppercase', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Column</th>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Type</th>
                               <th style={{ padding: '8px', fontWeight: 'normal' }}>Key/Role</th>
                             </tr>
                           </thead>
                           <tbody style={{ fontFamily: 'monospace', fontSize: '13px' }}>
                             {fact.columns.map((col, idx) => (
                               <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.02)' }}>
                                 <td style={{ padding: '8px', color: col.keyType.includes('Foreign Key') ? 'var(--amber)' : col.keyType.includes('Measure') ? 'var(--emerald)' : 'white' }}>{col.name}</td>
                                 <td style={{ padding: '8px', color: 'var(--cyan-primary)' }}>{col.dataType}</td>
                                 <td style={{ padding: '8px', color: 'var(--text-secondary)' }}>{col.keyType}</td>
                               </tr>
                             ))}
                           </tbody>
                         </table>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* --- INSIGHTS VIEW --- */}
          {activeTab === 'INSIGHTS' && (
            <div>
               <div style={{ marginBottom: '3rem' }}>
                  <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '1.5rem' }}>Modeling Decisions</h2>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: '1.5rem' }}>
                    {analysis.modelingDecisions.map((dec, i) => (
                      <div key={i} className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <h4 style={{ color: 'var(--cyan-primary)', fontSize: '1rem', marginBottom: '8px' }}>{dec.decision}</h4>
                        <p style={{ color: '#ccc', fontSize: '14px', marginBottom: '1rem' }}>{dec.reason}</p>
                        <div style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          <div><span style={{ textTransform: 'uppercase', color: '#888' }}>Evidence:</span> {dec.sourceEvidence}</div>
                          <div><span style={{ textTransform: 'uppercase', color: '#888' }}>Standard:</span> {dec.standardApplied}</div>
                        </div>
                      </div>
                    ))}
                  </div>
               </div>

               <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
                  <div>
                    <h3 style={{ fontSize: '1.5rem', color: '#fb7185', fontFamily: 'monospace', marginBottom: '1.5rem' }}>Identified Risks</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      {analysis.risks.map((risk, i) => (
                        <div key={i} style={{ padding: '12px', background: 'rgba(251, 113, 133, 0.1)', border: '1px solid rgba(251, 113, 133, 0.3)', borderRadius: '6px', color: '#fb7185', fontSize: '14px' }}>
                          {risk}
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h3 style={{ fontSize: '1.5rem', color: 'var(--emerald)', fontFamily: 'monospace', marginBottom: '1.5rem' }}>Recommendations</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      {analysis.recommendations.map((rec, i) => (
                        <div key={i} style={{ padding: '12px', background: 'rgba(52, 211, 153, 0.1)', border: '1px solid rgba(52, 211, 153, 0.3)', borderRadius: '6px', color: 'var(--emerald)', fontSize: '14px' }}>
                          {rec}
                        </div>
                      ))}
                    </div>
                  </div>
               </div>
               
               <div className="glass-panel" style={{ marginTop: '3rem', padding: '2rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                 <h3 style={{ fontSize: '14px', fontWeight: 'bold', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '12px' }}>Source Data Validation</h3>
                 <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                   <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#64748b' }}></div>
                   <span style={{ color: 'white', fontFamily: 'monospace', fontSize: '1.1rem' }}>{analysis.sourceDataValidation.status}</span>
                 </div>
                 <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '12px' }}>{analysis.sourceDataValidation.message}</p>
               </div>
            </div>
          )}
          
        </div>
      </div>
    </div>
  );
};

export default DataModelingReview;
