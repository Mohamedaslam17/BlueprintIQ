import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchProject, analyzeBRD } from '../api';

export default function BusinessAnalysis() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);
  const [analysisResult, setAnalysisResult] = useState(null);

  const STAGES = [
    "Reading Business Requirements...",
    "Understanding Business Context...",
    "Identifying Requirements...",
    "Identifying Business Entities...",
    "Assessing Completeness...",
    "Preparing Business Analysis Report..."
  ];

  useEffect(() => {
    const loadProject = async () => {
      try {
        setLoading(true);
        const data = await fetchProject(id);
        setProject(data);
        
        // Auto-recover result if phase is already completed
        if (data?.documents?.brd?.status === 'COMPLETED') {
           const result = await analyzeBRD(id);
           setAnalysisResult(result);
        }
      } catch (err) {
        setError('Failed to load project details.');
      } finally {
        setLoading(false);
      }
    };
    
    if (id) {
      loadProject();
    }
  }, [id]);

  const handleAnalyze = async (skipAnimation = false) => {
    if (!project || (project.documents?.brd?.status !== 'UPLOADED' && project.documents?.brd?.status !== 'COMPLETED')) return;
    
    setIsAnalyzing(!skipAnimation);
    setAnalysisStage(0);
    setAnalysisResult(null);
    setError(null);

    if (!skipAnimation) {
      // Simulate AI processing steps
      for (let i = 0; i < STAGES.length; i++) {
        setAnalysisStage(i);
        await new Promise(r => setTimeout(r, 600)); // 600ms per stage
      }
    }

    try {
      const result = await analyzeBRD(id);
      setAnalysisResult(result);
      
      // Update local project state so UI reflects it's completed if user goes back
      const updatedProject = await fetchProject(id);
        setProject(updatedProject);
    } catch (err) {
      setError(err.message || 'Failed to perform Business Analysis.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  if (loading) {
    return <div style={{ padding: '3rem', color: 'var(--cyan-primary)', textAlign: 'center' }}>Loading Business Analysis...</div>;
  }

  if (error && !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error}</h2>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Return to Workspace</button>
      </div>
    );
  }

  const brdStatus = project?.documents?.brd?.status;

  return (
    <div className="report-container" style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
      
      {/* Hide this top bar when printing */}
      <div className="no-print" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '2rem' }}>
        <div>
          <button 
            onClick={() => navigate(`/projects/${id}`)}
            style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '8px', fontSize: '12px' }}
          >
            ← Back to Workspace
          </button>
          <h1 style={{ fontSize: '1.8rem', marginBottom: '4px', color: 'white' }}>Business Analysis</h1>
          <p style={{ fontSize: '14px', color: 'var(--cyan-primary)' }}>{project.projectName}</p>
        </div>
        
        {(brdStatus === 'COMPLETED' || analysisResult) && !isAnalyzing && (
          <button 
            onClick={() => window.print()}
            style={{ 
              padding: '8px 16px', 
              background: 'transparent', 
              border: '1px solid var(--cyan-primary)', 
              color: 'var(--cyan-primary)', 
              borderRadius: '6px', 
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              fontWeight: '500'
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
              <polyline points="7 10 12 15 17 10"></polyline>
              <line x1="12" y1="15" x2="12" y2="3"></line>
            </svg>
            Download PDF
          </button>
        )}
      </div>

      {/* State 1: BRD Not Uploaded */}
      {brdStatus === 'NOT_UPLOADED' && (
        <div className="glass-panel" style={{ padding: '4rem 2rem', textAlign: 'center', border: '1px solid var(--amber)' }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '50%', background: 'rgba(255, 170, 0, 0.1)', marginBottom: '1.5rem' }}>
            <span style={{ fontSize: '24px' }}>🔒</span>
          </div>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>Business Analysis Locked</h2>
          <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5', maxWidth: '500px', margin: '0 auto 2rem' }}>
            You must upload the Business Requirements Document (BRD) in the Project Workspace before you can perform Business Analysis.
          </p>
          <button 
            onClick={() => navigate(`/projects/${id}`)}
            style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}
          >
            Go to Project Workspace
          </button>
        </div>
      )}

      {/* State 2: BRD Uploaded, Ready for Analysis */}
      {brdStatus === 'UPLOADED' && !isAnalyzing && !analysisResult && (
        <div className="glass-panel" style={{ padding: '3rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.05)' }}>
          <h2 style={{ fontSize: '1.5rem', color: 'white', marginBottom: '1rem' }}>BRD READY FOR ANALYSIS</h2>
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)', marginBottom: '2rem' }}>
            <p style={{ fontSize: '14px', color: 'white', fontWeight: 'bold' }}>{project.documents.brd.fileName}</p>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
              {(project.documents.brd.fileSize / 1024 / 1024).toFixed(2)} MB • Status: UPLOADED
            </p>
          </div>
          <p style={{ color: 'var(--text-secondary)', lineHeight: '1.5', marginBottom: '2rem' }}>
            BlueprintIQ will now process your project artifacts through our intelligence engine. This will extract business entities, rules, requirements, and assess the document for gaps or ambiguities before development begins.
          </p>
          
          {error && <p style={{ color: '#ff3333', marginBottom: '1.5rem' }}>{error}</p>}

          <button 
            onClick={handleAnalyze}
            style={{ padding: '12px 24px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold', fontSize: '1rem' }}
          >
            ANALYZE BRD
          </button>
        </div>
      )}

      {/* State 3: Analyzing Loading State */}
      {isAnalyzing && (
        <div className="glass-panel" style={{ padding: '5rem 2rem', textAlign: 'center', border: '1px solid var(--cyan-primary)' }}>
          <div style={{ 
            width: '60px', height: '60px', 
            border: '4px solid rgba(0, 240, 255, 0.2)', 
            borderTop: '4px solid var(--cyan-primary)', 
            borderRadius: '50%', 
            animation: 'spin 1s linear infinite',
            margin: '0 auto 2rem' 
          }}></div>
          <style>
            {`@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }`}
          </style>
          
          <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', height: '24px' }}>
            {STAGES[analysisStage]}
          </h3>
          
          <div style={{ maxWidth: '400px', margin: '0 auto', background: 'rgba(255,255,255,0.1)', height: '4px', borderRadius: '2px', overflow: 'hidden' }}>
            <div style={{ width: `${((analysisStage + 1) / STAGES.length) * 100}%`, height: '100%', background: 'var(--cyan-primary)', transition: 'width 0.3s ease' }}></div>
          </div>
        </div>
      )}

      {/* State 4: Report Completed */}
      {(brdStatus === 'COMPLETED' || analysisResult) && !isAnalyzing && (
        <div style={{ animation: 'fadeIn 0.5s ease' }}>
          <style>{`@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }`}</style>
          
          {error && <p style={{ color: '#ff3333', marginBottom: '1.5rem' }}>{error}</p>}
          
          {!analysisResult && (
            <div style={{ textAlign: 'center', padding: '3rem' }}>
              <button onClick={() => handleAnalyze(true)} style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', cursor: 'pointer', fontWeight: 'bold' }}>
                Load Previous Analysis Report
              </button>
            </div>
          )}

          {analysisResult && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '2rem' }}>
              
              {/* Header / Score */}
              <div className="glass-panel" style={{ padding: '2rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', border: '1px solid var(--emerald)', background: 'rgba(0, 255, 136, 0.05)' }}>
                <div>
                  <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>BUSINESS ANALYSIS REPORT</h2>
                  <p style={{ color: 'var(--text-secondary)' }}>Status: <span style={{ color: 'var(--emerald)', fontWeight: 'bold' }}>COMPLETED</span></p>
                </div>
                
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                  <div style={{ textAlign: 'right' }}>
                    <p style={{ fontSize: '11px', color: 'var(--text-secondary)', letterSpacing: '1px' }}>REQUIREMENT</p>
                    <p style={{ fontSize: '11px', color: 'var(--text-secondary)', letterSpacing: '1px' }}>INTELLIGENCE</p>
                  </div>
                  <div style={{ 
                    width: '80px', height: '80px', 
                    borderRadius: '50%', 
                    border: '4px solid var(--emerald)', 
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    boxShadow: '0 0 20px rgba(0, 255, 136, 0.2)'
                  }}>
                    <span style={{ fontSize: '1.8rem', fontWeight: 'bold', color: 'var(--emerald)' }}>{analysisResult.score}%</span>
                  </div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '2rem' }}>
                
                {/* Left Column */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                  
                  <div className="glass-panel" style={{ padding: '2rem' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Executive Summary</h3>
                    <p style={{ color: 'white', lineHeight: '1.6' }}>{analysisResult.summary}</p>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Business Context</h3>
                    <div style={{ marginBottom: '1rem' }}>
                      <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '4px' }}>Project Name</p>
                      <p style={{ color: 'white' }}>{analysisResult.project_context.project_name}</p>
                    </div>
                    <div>
                      <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '4px' }}>Business Model</p>
                      <p style={{ color: 'white', lineHeight: '1.5' }}>{analysisResult.project_context.business_model}</p>
                    </div>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Identified Business Processes</h3>
                    <ul style={{ color: 'white', lineHeight: '1.6', paddingLeft: '1.5rem' }}>
                      {analysisResult.business_processes.map((proc, i) => <li key={i} style={{ marginBottom: '8px' }}>{proc}</li>)}
                    </ul>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Reporting Requirements</h3>
                    <ul style={{ color: 'white', lineHeight: '1.6', paddingLeft: '1.5rem' }}>
                      {analysisResult.reporting_requirements.map((req, i) => <li key={i} style={{ marginBottom: '8px' }}>{req}</li>)}
                    </ul>
                  </div>

                </div>

                {/* Right Column */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                  
                  <div className="glass-panel" style={{ padding: '2rem', border: '1px solid rgba(255, 170, 0, 0.3)' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--amber)', marginBottom: '1rem', textTransform: 'uppercase' }}>Completeness Assessment</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {Object.entries(analysisResult.completeness_assessment).map(([key, val]) => {
                        let statusColor = 'var(--emerald)';
                        let displayVal = val;
                        if (val === 'PARTIALLY_COMPLETED') { statusColor = 'var(--amber)'; displayVal = 'PARTIAL'; }
                        if (val === 'MISSING' || val === 'CONFLICTING') { statusColor = '#ff5555'; }
                        if (val === 'AMBIGUOUS') { statusColor = '#ffaa00'; }
                        return (
                          <div key={key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '4px' }}>
                            <span style={{ fontSize: '12px', color: 'white', textTransform: 'capitalize' }}>{key.replace(/_/g, ' ')}</span>
                            <span style={{ fontSize: '12px', fontWeight: 'bold', color: statusColor }}>{displayVal.replace(/_/g, ' ')}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Business Entities</h3>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                      {analysisResult.business_entities.map((ent, i) => (
                        <span key={i} style={{ background: 'rgba(0, 240, 255, 0.1)', border: '1px solid rgba(0, 240, 255, 0.3)', color: 'white', padding: '4px 10px', borderRadius: '4px', fontSize: '12px' }}>
                          {ent}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem', border: '1px solid rgba(255, 50, 50, 0.3)', background: 'rgba(255, 50, 50, 0.02)' }}>
                    <h3 style={{ fontSize: '1.2rem', color: '#ff5555', marginBottom: '1rem', textTransform: 'uppercase' }}>BRD Gaps & Observations</h3>
                    <ul style={{ color: '#ffaaaa', lineHeight: '1.5', paddingLeft: '1.5rem', fontSize: '13px' }}>
                      {analysisResult.risks.map((risk, i) => <li key={i} style={{ marginBottom: '8px' }}>{risk}</li>)}
                    </ul>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem', border: '1px solid var(--cyan-primary)' }}>
                    <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Recommendations</h3>
                    <ul style={{ color: 'white', lineHeight: '1.5', paddingLeft: '1.5rem', fontSize: '13px' }}>
                      {analysisResult.recommendations.map((rec, i) => <li key={i} style={{ marginBottom: '8px' }}>{rec}</li>)}
                    </ul>
                  </div>

                </div>
              </div>
              
              <div className="glass-panel" style={{ padding: '2rem', marginTop: '1rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                <h3 style={{ fontSize: '1.2rem', color: 'var(--cyan-primary)', marginBottom: '1rem', textTransform: 'uppercase' }}>Overall Assessment</h3>
                <p style={{ color: 'white', lineHeight: '1.6', fontStyle: 'italic' }}>"{analysisResult.overall_assessment}"</p>
              </div>

            </div>
          )}
          
          {/* Print Only Text View */}
          {analysisResult && (
            <div className="print-only">
              <h1>BUSINESS ANALYSIS REPORT</h1>
              <p><strong>Project Name:</strong> {analysisResult.project_context.project_name}</p>
              <p><strong>Intelligence Score:</strong> {analysisResult.score}%</p>
              
              <h2>Executive Summary</h2>
              <p>{analysisResult.summary}</p>
              
              <h2>Business Context</h2>
              <p><strong>Business Model:</strong> {analysisResult.project_context.business_model}</p>
              
              <h2>Identified Business Processes</h2>
              <ul>
                {analysisResult.business_processes.map((proc, i) => <li key={i}>{proc}</li>)}
              </ul>
              
              <h2>Business Entities</h2>
              <p>{analysisResult.business_entities.join(', ')}</p>
              
              <h2>Business Rules</h2>
              <ul>
                {analysisResult.business_rules.map((rule, i) => <li key={i}>{rule}</li>)}
              </ul>
              
              <h2>Reporting Requirements</h2>
              <ul>
                {analysisResult.reporting_requirements.map((req, i) => <li key={i}>{req}</li>)}
              </ul>
              
              <h2>Completeness Assessment</h2>
              <ul>
                {Object.entries(analysisResult.completeness_assessment).map(([key, val]) => (
                  <li key={key}><strong>{key.replace(/_/g, ' ')}:</strong> {val === 'PARTIALLY_COMPLETED' ? 'PARTIAL' : val.replace(/_/g, ' ')}</li>
                ))}
              </ul>
              
              <h2>BRD Gaps & Observations</h2>
              <ul>
                {analysisResult.risks.map((risk, i) => <li key={i}>{risk}</li>)}
              </ul>
              
              <h2>Recommendations</h2>
              <ul>
                {analysisResult.recommendations.map((rec, i) => <li key={i}>{rec}</li>)}
              </ul>
              
              <h2>Overall Assessment</h2>
              <p>"{analysisResult.overall_assessment}"</p>
            </div>
          )}
        </div>
      )}

    </div>
  );
}
