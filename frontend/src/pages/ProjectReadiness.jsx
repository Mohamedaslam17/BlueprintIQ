import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchProject, analyzeProjectReadiness } from '../api';

const STAGES = [
  'Reading Business Analysis',
  'Reviewing Data Model',
  'Checking PDM Standards',
  'Reviewing STTM Mappings',
  'Checking Business Requirement Coverage',
  'Evaluating Risks & Gaps',
  'Calculating Readiness',
  'Preparing Final Decision'
];

export default function ProjectReadiness() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [analysis, setAnalysis] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);

  useEffect(() => {
    const loadProject = async () => {
      try {
        setLoading(true);
        const proj = await fetchProject(id);
        setProject(proj);
        
        // If READINESS is already COMPLETED, try to fetch existing result
        if (proj.stages.find(s => s.id === 'readiness')?.status === 'COMPLETED') {
           const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000/api'}/projects/${id}/project-readiness`, { method: 'POST' });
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
    if (!project) return;
    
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
      const result = await analyzeProjectReadiness(id);
      setAnalysis(result.analysis);
      
      setProject(prev => ({
        ...prev,
        stages: prev.stages.map(s => {
          if (s.id === 'readiness') return { ...s, status: 'COMPLETED' };
          return s;
        }),
        progress: 100,
        currentStage: 'COMPLETED'
      }));
    } catch (err) {
      setError(err.message || 'Failed to perform Project Readiness Analysis.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  if (loading) return <div style={{ padding: '3rem', color: 'var(--cyan-primary)', textAlign: 'center' }}>LOADING PROJECT READINESS...</div>;

  if (error && !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error}</h2>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Return to Workspace</button>
      </div>
    );
  }

  const readinessStatus = project?.stages?.find(s => s.id === 'readiness')?.status;

  // --- STATE 1: Locked ---
  if (readinessStatus === 'LOCKED' || !readinessStatus) {
    return (
      <div className="glass-panel" style={{ padding: '4rem 2rem', textAlign: 'center', border: '1px solid var(--amber)', margin: '2rem' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '50%', background: 'rgba(255, 170, 0, 0.1)', marginBottom: '1.5rem' }}>
          <span style={{ fontSize: '24px' }}>🔒</span>
        </div>
        <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>Project Readiness Locked</h2>
        <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5', maxWidth: '500px', margin: '0 auto 2rem' }}>
          You must complete the previous intelligence phases (Business Analysis, Data Modeling, Mapping Validation) before you can assess final Project Readiness.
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

  // --- STATE 2: Unlocked, Ready for Analysis ---
  if (readinessStatus === 'CURRENT' && !isAnalyzing && !analysis) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '2rem', fontSize: '12px', alignSelf: 'flex-start' }}>← Back to Workspace</button>
        <div className="glass-panel" style={{ padding: '3rem', border: '1px solid var(--emerald)', background: 'rgba(0, 255, 128, 0.05)' }}>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>PROJECT READINESS UNLOCKED</h2>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', lineHeight: '1.5' }}>
            BlueprintIQ will now aggregate the deterministic results from Business Analysis, Data Modeling Review, and Mapping Validation to assess final project readiness for development.
          </p>
          <button 
            onClick={() => handleAnalyze(false)}
            style={{ padding: '12px 24px', background: 'var(--emerald)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold', fontSize: '16px' }}
          >
            ANALYZE PROJECT READINESS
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
            <h2 style={{ fontSize: '2rem', color: 'var(--emerald)', marginBottom: '1rem', fontWeight: '300' }}>
              Assessing Readiness
            </h2>
            <p style={{ color: 'var(--text-secondary)' }}>BlueprintIQ Intelligence Engine is calculating final score...</p>
          </div>
          
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px solid rgba(0, 255, 128, 0.2)' }}>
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
                    background: isActive ? 'var(--emerald)' : (isPast ? 'var(--emerald)' : 'transparent'),
                    border: `1px solid ${isActive || isPast ? 'var(--emerald)' : 'var(--text-secondary)'}`,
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

  // --- STATE 4: Analysis Complete (Dashboard) ---
  if (!analysis) return null;

  const getDecisionColor = (status) => {
    switch(status) {
      case 'READY_FOR_DEVELOPMENT': return 'var(--emerald)';
      case 'CONDITIONALLY_READY': return 'var(--amber)';
      case 'NOT_READY': return '#ff3333';
      default: return 'white';
    }
  };

  const decisionColor = getDecisionColor(analysis.decision.status);

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      
      {/* HEADER */}
      <div style={{ padding: '1.5rem 2rem', borderBottom: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '8px', fontSize: '12px' }}>← Back to Workspace</button>
          <h1 style={{ fontSize: '1.8rem', color: 'white' }}>
            Project Readiness Intelligence
          </h1>
          <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>Project: <span style={{ color: 'var(--cyan-primary)' }}>{project?.projectName}</span></p>
        </div>
        <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
           <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
             <span style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Readiness Score</span>
             <span style={{ fontSize: '1.8rem', color: decisionColor, fontWeight: 'bold' }}>{analysis.overallReadinessScore}%</span>
           </div>
           <div style={{ padding: '8px 16px', border: `1px solid ${decisionColor}`, background: `${decisionColor}22`, borderRadius: '6px' }}>
              <span style={{ fontSize: '14px', color: decisionColor, fontWeight: 'bold', textTransform: 'uppercase' }}>{analysis.decision.label}</span>
           </div>
        </div>
      </div>

      {/* DASHBOARD CONTENT */}
      <div style={{ padding: '2rem', display: 'flex', flexDirection: 'column', gap: '2rem' }}>
        
        {/* Section 1 & 2: Final Decision and Readiness Breakdown */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', gap: '2rem' }}>
          
          <div style={{ padding: '2rem', background: 'rgba(0,0,0,0.3)', border: `1px solid ${decisionColor}`, borderRadius: '8px' }}>
            <h2 style={{ fontSize: '1.2rem', color: 'white', marginBottom: '1rem', textTransform: 'uppercase' }}>Final Decision</h2>
            <div style={{ fontSize: '3rem', color: decisionColor, marginBottom: '1rem' }}>
              {analysis.decision.status === 'READY_FOR_DEVELOPMENT' ? '✓' : 
               analysis.decision.status === 'CONDITIONALLY_READY' ? '⚠' : '❌'}
            </div>
            <h3 style={{ fontSize: '1.5rem', color: decisionColor, marginBottom: '1rem' }}>{analysis.decision.label}</h3>
            <p style={{ color: 'white', lineHeight: '1.6', fontSize: '15px' }}>{analysis.decision.explanation}</p>
          </div>
          
          <div style={{ padding: '2rem', background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '8px' }}>
            <h2 style={{ fontSize: '1.2rem', color: 'white', marginBottom: '1.5rem', textTransform: 'uppercase' }}>Readiness Dimension Breakdown</h2>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              
              {/* Dimensions */}
              {[
                { key: 'businessRequirements', label: 'Business Requirements', weight: '20%' },
                { key: 'businessAnalysis', label: 'Business Analysis', weight: '15%' },
                { key: 'dataModel', label: 'Data Model', weight: '25%' },
                { key: 'mapping', label: 'Mapping', weight: '20%' },
                { key: 'transformations', label: 'Transformations', weight: '10%' },
                { key: 'standardsAlignment', label: 'Standards Alignment', weight: '10%' }
              ].map(dim => {
                const item = analysis.dimensions[dim.key];
                const isWarn = item.status === 'WARNING';
                return (
                  <div key={dim.key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px', background: 'rgba(255,255,255,0.02)', borderRadius: '6px', border: `1px solid ${isWarn ? 'var(--amber)' : 'rgba(0, 255, 128, 0.2)'}` }}>
                    <div>
                      <div style={{ fontSize: '13px', color: 'white', fontWeight: 'bold' }}>{dim.label} <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>({dim.weight})</span></div>
                      <div style={{ fontSize: '11px', color: isWarn ? 'var(--amber)' : 'var(--text-secondary)', marginTop: '4px' }}>{isWarn ? '⚠ Needs Review' : '✓ Satisfied'}</div>
                    </div>
                    <div style={{ fontSize: '1.2rem', color: isWarn ? 'var(--amber)' : 'var(--emerald)', fontWeight: 'bold' }}>
                      {item.score}%
                    </div>
                  </div>
                );
              })}
            </div>
            <div style={{ marginTop: '1.5rem', textAlign: 'right', fontSize: '12px', color: 'var(--text-secondary)' }}>
              Overall Score = Weighted Sum of Dimensions
            </div>
          </div>
        </div>

        {/* Section 4, 5, 6: Insights */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
          
          {/* Strengths & Success */}
          <div style={{ padding: '2rem', background: 'rgba(0, 255, 128, 0.05)', border: '1px solid rgba(0, 255, 128, 0.2)', borderRadius: '8px' }}>
            <h3 style={{ fontSize: '1.1rem', color: 'var(--emerald)', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
              ✓ Readiness Strengths
            </h3>
            <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '1rem', margin: 0 }}>
              {analysis.strengths.map((s, i) => (
                <li key={i} style={{ color: 'white', fontSize: '14px', lineHeight: '1.4' }}>{s}</li>
              ))}
            </ul>
          </div>
          
          {/* Blockers & Warnings */}
          <div style={{ padding: '2rem', background: analysis.criticalBlockers.length > 0 ? 'rgba(255, 50, 50, 0.05)' : 'rgba(255, 170, 0, 0.05)', border: `1px solid ${analysis.criticalBlockers.length > 0 ? '#ff3333' : 'var(--amber)'}`, borderRadius: '8px' }}>
            {analysis.criticalBlockers.length > 0 ? (
              <div style={{ marginBottom: '2rem' }}>
                <h3 style={{ fontSize: '1.1rem', color: '#ff3333', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  ❌ CRITICAL BLOCKERS
                </h3>
                <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '1rem', margin: 0 }}>
                  {analysis.criticalBlockers.map((b, i) => (
                    <li key={i} style={{ color: 'white', fontSize: '14px', lineHeight: '1.4', fontWeight: 'bold' }}>{b}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <div style={{ marginBottom: '2rem', padding: '1rem', background: 'rgba(0, 255, 128, 0.1)', border: '1px solid var(--emerald)', borderRadius: '6px', textAlign: 'center' }}>
                <h3 style={{ fontSize: '1.1rem', color: 'var(--emerald)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}>
                  ✓ NO CRITICAL BLOCKERS
                </h3>
              </div>
            )}
            
            {analysis.warnings.length > 0 && (
              <div>
                <h3 style={{ fontSize: '1.1rem', color: 'var(--amber)', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  ⚠ Actionable Warnings
                </h3>
                <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '1rem', margin: 0 }}>
                  {analysis.warnings.map((w, i) => (
                    <li key={i} style={{ color: 'white', fontSize: '14px', lineHeight: '1.4' }}>{w}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>

        {/* Section 7: Requirement Coverage & Recommendations */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
          
          <div style={{ padding: '2rem', background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '8px' }}>
            <h3 style={{ fontSize: '1.1rem', color: 'white', marginBottom: '1.5rem' }}>Business Requirement Coverage</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              {analysis.requirementCoverage.map((req, i) => {
                const isSat = req.coverage === 'SATISFIED';
                return (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px', background: 'rgba(255,255,255,0.02)', borderRadius: '4px' }}>
                    <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 'bold' }}>{req.requirementId}</span>
                      <span style={{ fontSize: '14px', color: 'white' }}>{req.requirementName}</span>
                    </div>
                    <span style={{ fontSize: '12px', color: isSat ? 'var(--emerald)' : 'var(--amber)', fontWeight: 'bold' }}>
                      {isSat ? '✓ SATISFIED' : `⚠ ${req.coverage.replace('_', ' ')}`}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
          
          <div style={{ padding: '2rem', background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '8px' }}>
            <h3 style={{ fontSize: '1.1rem', color: 'white', marginBottom: '1.5rem' }}>Recommendations</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {analysis.recommendations.map((rec, i) => (
                <div key={i} style={{ display: 'flex', gap: '1rem' }}>
                  <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: 'rgba(0, 240, 255, 0.1)', color: 'var(--cyan-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, fontSize: '12px', fontWeight: 'bold' }}>
                    {i + 1}
                  </div>
                  <p style={{ color: 'white', fontSize: '14px', lineHeight: '1.5', margin: 0, paddingTop: '2px' }}>{rec}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Section 9: Disclaimer */}
        <div style={{ padding: '1.5rem', background: 'transparent', border: '1px dashed var(--text-secondary)', borderRadius: '8px', textAlign: 'center', marginTop: '1rem' }}>
           <h4 style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px', letterSpacing: '1px' }}>Source Data Validation: Not Connected</h4>
           <p style={{ fontSize: '13px', color: 'rgba(255,255,255,0.5)', maxWidth: '800px', margin: '0 auto', lineHeight: '1.5' }}>
             {analysis.sourceDataValidation.message}
           </p>
        </div>

      </div>
    </div>
  );
}
