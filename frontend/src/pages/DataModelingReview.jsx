import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  fetchProject, analyzeSSA, testSourceConnection, discoverSourceSystem, 
  fetchSourceMetadata, fetchTableAnalysis, recordSourceDecision, approveSourceAnalysis,
  fetchActiveDataModel, fetchDataModelFindings, submitDataModelDecision,
  fetchDMRApprovalReadiness, approveDataModel, fetchDMRFinalContext,
  fetchSourceSchemas, fetchSourceTables, generateSourceAnalysisPlan,
  fetchSourceAnalysisQueries, executeSourceAnalysis
} from '../api';
import WorkspaceLoader from '../components/WorkspaceLoader';

const DataModelingReview = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [activeDataModel, setActiveDataModel] = useState(null);
  const [dmrFindings, setDmrFindings] = useState([]);
  const [dmrReadiness, setDmrReadiness] = useState(null);
  const [showApprovalModal, setShowApprovalModal] = useState(false);
  const [approvalActor, setApprovalActor] = useState('Lead Data Architect');
  const [approvalComment, setApprovalComment] = useState('');
  const [approvalConfirmed, setApprovalConfirmed] = useState(false);
  const [isApprovingModel, setIsApprovingModel] = useState(false);
  const [selectedFindingForDecision, setSelectedFindingForDecision] = useState(null);
  const [decisionForm, setDecisionForm] = useState({
    decision_type: 'ACCEPT',
    rationale: '',
    user_clarification: '',
    revalidation_required: false
  });
  const [isSubmittingDecision, setIsSubmittingDecision] = useState(false);
  const [sourceData, setSourceData] = useState(null);
  const [tableSSA, setTableSSA] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('CDM');
  const [selectedLDMItem, setSelectedLDMItem] = useState(null);
  const [isApprovingSSA, setIsApprovingSSA] = useState(false);
  
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);

  // PostgreSQL Source Connection & Multi-Step SSA Workflow State
  const [showDbConnect, setShowDbConnect] = useState(false);
  const [ssaStep, setSsaStep] = useState('CONNECT'); // 'CONNECT' | 'SCHEMAS' | 'TABLES' | 'PLAN' | 'EXECUTING'
  const [pgConfig, setPgConfig] = useState({
    database_type: 'postgresql',
    host: '',
    port: 5432,
    database: '',
    username: '',
    password: '',
    ssl_mode: 'prefer',
    schema_name: 'public'
  });
  const [isTestingConn, setIsTestingConn] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [availableSchemas, setAvailableSchemas] = useState([]);
  const [selectedSchema, setSelectedSchema] = useState('public');
  const [isLoadingSchemas, setIsLoadingSchemas] = useState(false);
  const [availableTables, setAvailableTables] = useState([]);
  const [selectedTables, setSelectedTables] = useState([]);
  const [isLoadingTables, setIsLoadingTables] = useState(false);
  const [emptySchemaWarning, setEmptySchemaWarning] = useState(null);
  const [analysisPlan, setAnalysisPlan] = useState(null);
  const [isGeneratingPlan, setIsGeneratingPlan] = useState(false);
  const [analysisQueries, setAnalysisQueries] = useState([]);
  const [isExecutingPlan, setIsExecutingPlan] = useState(false);
  const [copiedQueryId, setCopiedQueryId] = useState(null);
  const [queryFilter, setQueryFilter] = useState('');
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [discoveryStage, setDiscoveryStage] = useState(0);

  const STAGES = [
    "Reading Source System Analysis...",
    "Understanding Source Structures...",
    "Building Conceptual Model...",
    "Building Logical Model...",
    "Designing Physical Model...",
    "Applying Modeling Standards...",
    "Preparing Data Modeling Review..."
  ];

  const DISCOVERY_STAGES = [
    "Connecting to PostgreSQL Source Database (Read-Only)...",
    "Querying information_schema and pg_catalog...",
    "Validating User Selected Schemas, Tables, and Views...",
    "Executing SQL Analysis Plan Queries...",
    "Analyzing Inter-Table Relationships...",
    "Executing Bounded Data Profiling & Nullability Screening...",
    "Aligning with SSA Knowledge Base Standards...",
    "Persisting Relational Metadata, Queries & Findings..."
  ];

  useEffect(() => {
    const loadProject = async () => {
      try {
        setLoading(true);
        const proj = await fetchProject(id);
        setProject(proj);
        
        // Load table-level analysis from live database if available
        try {
          const tableAnalysisRes = await fetchTableAnalysis(id);
          if (tableAnalysisRes && tableAnalysisRes.tables_count > 0) {
            setSourceData(tableAnalysisRes);
            setTableSSA(tableAnalysisRes.table_ssa || []);
            setActiveTab('SSA');
          } else {
            const srcMeta = await fetchSourceMetadata(id);
            if (srcMeta && srcMeta.tables_count > 0) {
              setSourceData(srcMeta);
            }
          }
        } catch (e) {
          // No source data yet
        }

        // Load persisted analysis queries for SQL Query Workspace
        try {
          const qRes = await fetchSourceAnalysisQueries(id);
          if (qRes && qRes.queries) {
            setAnalysisQueries(qRes.queries);
          }
        } catch (e) {}

        // Check if active data model exists
        try {
          const modelRes = await fetchActiveDataModel(id);
          if (modelRes && modelRes.data_model) {
            setActiveDataModel(modelRes.data_model);
          }
        } catch (e) {
          // Model not yet submitted or generated
        }

        // Load DMR validation findings if available
        try {
          const findingsRes = await fetchDataModelFindings(id);
          if (findingsRes && findingsRes.findings) {
            setDmrFindings(findingsRes.findings);
          }
        } catch (e) {
          // No findings yet
        }

        // Load DMR approval readiness
        try {
          const readinessRes = await fetchDMRApprovalReadiness(id);
          if (readinessRes && readinessRes.readiness) {
            setDmrReadiness(readinessRes.readiness);
          }
        } catch (e) {
          // Readiness check deferred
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

  const refreshReadiness = async () => {
    try {
      const readinessRes = await fetchDMRApprovalReadiness(id);
      if (readinessRes && readinessRes.readiness) {
        setDmrReadiness(readinessRes.readiness);
      }
    } catch (e) {}
  };

  const handleApproveDataModel = async () => {
    if (!approvalConfirmed) {
      alert("Please confirm the approval declaration checkbox before proceeding.");
      return;
    }
    try {
      setIsApprovingModel(true);
      const res = await approveDataModel(id, {
        approvedBy: approvalActor,
        comment: approvalComment
      });
      setShowApprovalModal(false);
      await refreshReadiness();
      const updatedFindings = await fetchDataModelFindings(id);
      setDmrFindings(updatedFindings.findings || []);
      const proj = await fetchProject(id);
      setProject(proj);
      alert(`Data Model v${res.approval.model_version} has been approved and locked! DMR Phase is completed.`);
    } catch (err) {
      alert("Failed to approve Data Model: " + err.message);
    } finally {
      setIsApprovingModel(false);
    }
  };

  const handleRecordDMRDecision = async () => {
    if (!selectedFindingForDecision) return;
    try {
      setIsSubmittingDecision(true);
      await submitDataModelDecision(id, selectedFindingForDecision.finding_id, {
        decision_type: decisionForm.decision_type,
        decision_text: decisionForm.decision_type,
        rationale: decisionForm.rationale,
        user_clarification: decisionForm.user_clarification,
        revalidation_required: decisionForm.revalidation_required,
        actor: 'Lead Data Architect'
      });
      const updatedFindings = await fetchDataModelFindings(id);
      setDmrFindings(updatedFindings.findings || []);
      await refreshReadiness();
      setSelectedFindingForDecision(null);
      setDecisionForm({
        decision_type: 'ACCEPT',
        rationale: '',
        user_clarification: '',
        revalidation_required: false
      });
    } catch (err) {
      alert("Failed to record decision: " + err.message);
    } finally {
      setIsSubmittingDecision(false);
    }
  };

  const handleResolveDecision = async (tableName, checkName, userDecision, clarification = '') => {
    try {
      await recordSourceDecision(id, {
        tableName,
        checkName,
        userDecision,
        clarification,
        actor: 'Lead Data Architect'
      });
      const updated = await fetchTableAnalysis(id);
      setSourceData(updated);
      setTableSSA(updated.table_ssa || []);
    } catch (err) {
      alert("Failed to record decision: " + err.message);
    }
  };

  const handleApproveSSA = async () => {
    try {
      setIsApprovingSSA(true);
      await approveSourceAnalysis(id, { approvedBy: 'Lead Data Architect' });
      const updated = await fetchTableAnalysis(id);
      setSourceData(updated);
      setTableSSA(updated.table_ssa || []);
      alert("Source System Analysis has been approved and locked!");
    } catch (err) {
      alert("Failed to approve SSA: " + err.message);
    } finally {
      setIsApprovingSSA(false);
    }
  };

  const handleTestConnection = async () => {
    if (!pgConfig.host || !pgConfig.database || !pgConfig.username) {
      setTestResult({ success: false, message: "Host, Database, and Username are required." });
      return;
    }
    try {
      setIsTestingConn(true);
      setTestResult(null);
      const res = await testSourceConnection(id, pgConfig);
      setTestResult({ success: res.connected, message: res.message });
    } catch (err) {
      setTestResult({ success: false, message: err.message || "Connection test failed." });
    } finally {
      setIsTestingConn(false);
    }
  };

  const handleDiscoverSchemas = async () => {
    if (!pgConfig.host || !pgConfig.database || !pgConfig.username) {
      setError("Host, Database, and Username are required.");
      return;
    }
    try {
      setIsLoadingSchemas(true);
      setError(null);
      const res = await fetchSourceSchemas(id, pgConfig);
      if (res && res.schemas) {
        setAvailableSchemas(res.schemas);
        const defaultSchema = res.schemas.includes(pgConfig.schema_name) ? pgConfig.schema_name : res.schemas[0] || 'public';
        setSelectedSchema(defaultSchema);
        setSsaStep('SCHEMAS');
      } else {
        setError("No schemas could be retrieved from the database.");
      }
    } catch (err) {
      setError(err.message || "Failed to fetch schemas.");
    } finally {
      setIsLoadingSchemas(false);
    }
  };

  const handleDiscoverTables = async (schemaToUse) => {
    const targetSchema = schemaToUse || selectedSchema;
    try {
      setIsLoadingTables(true);
      setError(null);
      setEmptySchemaWarning(null);
      const res = await fetchSourceTables(id, {
        connection: pgConfig,
        schema_name: targetSchema
      });
      if (res) {
        setAvailableTables(res.tables || []);
        if (res.tables_count === 0) {
          setEmptySchemaWarning(`No source tables or views were found in schema '${targetSchema}'. Select another schema or add source data before running Source System Analysis.`);
          setSelectedTables([]);
        } else {
          setSelectedTables((res.tables || []).map(t => t.table_name));
        }
        setSsaStep('TABLES');
      }
    } catch (err) {
      setError(err.message || "Failed to discover tables.");
    } finally {
      setIsLoadingTables(false);
    }
  };

  const handleGeneratePlan = async () => {
    if (selectedTables.length === 0) {
      setError("Please select at least one table or view to analyze.");
      return;
    }
    try {
      setIsGeneratingPlan(true);
      setError(null);
      const res = await generateSourceAnalysisPlan(id, {
        connection: pgConfig,
        schema_name: selectedSchema,
        selected_tables: selectedTables
      });
      if (res && res.plan) {
        setAnalysisPlan(res.plan);
        setAnalysisQueries(res.plan.queries || []);
        setSsaStep('PLAN');
      }
    } catch (err) {
      setError(err.message || "Failed to generate analysis plan.");
    } finally {
      setIsGeneratingPlan(false);
    }
  };

  const handleExecuteAnalysis = async () => {
    if (selectedTables.length === 0) {
      setError("No tables selected for analysis.");
      return;
    }
    setIsExecutingPlan(true);
    setIsDiscovering(true);
    setDiscoveryStage(0);
    setError(null);

    const progressInterval = setInterval(() => {
      setDiscoveryStage(prev => (prev < DISCOVERY_STAGES.length - 1 ? prev + 1 : prev));
    }, 700);

    try {
      const res = await executeSourceAnalysis(id, {
        connection: pgConfig,
        schema_name: selectedSchema,
        selected_tables: selectedTables,
        plan_id: analysisPlan?.plan_id,
        sample_limit: 1000
      });

      clearInterval(progressInterval);
      setDiscoveryStage(DISCOVERY_STAGES.length - 1);

      setSourceData(res.discovery);

      // Refresh queries list to show executed status
      try {
        const qRes = await fetchSourceAnalysisQueries(id);
        if (qRes && qRes.queries) {
          setAnalysisQueries(qRes.queries);
        }
      } catch (e) {}

      // Refresh project and DMR analysis
      const updatedProject = await fetchProject(id);
      setProject(updatedProject);

      try {
        const dmrRes = await analyzeSSA(id);
        if (dmrRes.analysis) setAnalysis(dmrRes.analysis);
      } catch (e) {}

      setActiveTab('SSA');
      setShowDbConnect(false);
      setSsaStep('CONNECT');
    } catch (err) {
      clearInterval(progressInterval);
      setError(err.message || "Execution failed.");
      setSsaStep('PLAN');
    } finally {
      setIsExecutingPlan(false);
      setIsDiscovering(false);
    }
  };

  const handleCopySql = (queryId, sqlText) => {
    navigator.clipboard.writeText(sqlText);
    setCopiedQueryId(queryId);
    setTimeout(() => setCopiedQueryId(null), 2000);
  };

  const handleConnectAndDiscover = async () => {
    // Legacy fallback wrapper
    await handleDiscoverSchemas();
  };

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
      
      const updatedProject = await fetchProject(id);
      setProject(updatedProject);
    } catch (err) {
      setError(err.message || 'Failed to perform Data Model Review.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  if (loading) return <WorkspaceLoader label="INITIALIZING DATA MODELING & SSA" />;

  if (error && !project) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <h2 style={{ color: '#ff3333', marginBottom: '1rem' }}>{error}</h2>
        <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '10px 20px', background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', borderRadius: '6px', cursor: 'pointer' }}>Return to Workspace</button>
      </div>
    );
  }

  const ssaStatus = project?.documents?.ssa?.status;

  // --- STATE 3: Discovery In Progress (Animation) ---
  if (isDiscovering) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center', maxWidth: '650px', width: '100%' }}>
          <div style={{ marginBottom: '2.5rem' }}>
            <h2 style={{ fontSize: '2rem', color: 'var(--cyan-primary)', marginBottom: '0.5rem', fontWeight: '300' }}>
              Discovering Source Database
            </h2>
            <p style={{ color: 'var(--text-secondary)' }}>PostgreSQL Source System Analysis (SSA) in progress...</p>
          </div>
          
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '2rem', borderRadius: '8px', border: '1px solid rgba(0, 240, 255, 0.2)' }}>
            {DISCOVERY_STAGES.map((stage, index) => {
              const isActive = index === discoveryStage;
              const isPast = index < discoveryStage;
              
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
                    fontSize: '14px',
                    textAlign: 'left'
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

  // --- STATE 1 / 2: Multi-Step Source Connection & Analysis Wizard ---
  if ((ssaStatus === 'NOT_UPLOADED' || !ssaStatus || showDbConnect || (ssaStatus === 'UPLOADED' && !analysis)) && !isAnalyzing) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', maxWidth: '950px', margin: '0 auto 1.5rem auto', width: '100%' }}>
          <button onClick={() => { if (showDbConnect && sourceData) { setShowDbConnect(false); } else { navigate(`/projects/${id}`); } }} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '12px' }}>
            {showDbConnect && sourceData ? '✕ Close Modal' : '← Back to Workspace'}
          </button>

          {/* Wizard Step Progress Indicator */}
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            {[
              { id: 'CONNECT', label: '1. Connection' },
              { id: 'SCHEMAS', label: '2. Schema' },
              { id: 'TABLES', label: '3. Tables & Views' },
              { id: 'PLAN', label: '4. SQL Plan' }
            ].map((st, idx) => {
              const isCurrent = ssaStep === st.id;
              const isPassed = (
                (st.id === 'CONNECT' && (ssaStep === 'SCHEMAS' || ssaStep === 'TABLES' || ssaStep === 'PLAN')) ||
                (st.id === 'SCHEMAS' && (ssaStep === 'TABLES' || ssaStep === 'PLAN')) ||
                (st.id === 'TABLES' && ssaStep === 'PLAN')
              );
              return (
                <div key={st.id} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <div style={{
                    padding: '4px 10px',
                    borderRadius: '12px',
                    fontSize: '11px',
                    fontFamily: 'monospace',
                    fontWeight: isCurrent ? 'bold' : 'normal',
                    background: isCurrent ? 'rgba(0, 240, 255, 0.2)' : (isPassed ? 'rgba(52, 211, 153, 0.15)' : 'rgba(255,255,255,0.05)'),
                    border: `1px solid ${isCurrent ? 'var(--cyan-primary)' : (isPassed ? 'var(--emerald)' : 'rgba(255,255,255,0.1)')}`,
                    color: isCurrent ? 'var(--cyan-primary)' : (isPassed ? 'var(--emerald)' : 'var(--text-secondary)')
                  }}>
                    {isPassed ? '✓ ' : ''}{st.label}
                  </div>
                  {idx < 3 && <span style={{ color: 'rgba(255,255,255,0.2)', fontSize: '11px' }}>→</span>}
                </div>
              );
            })}
          </div>
        </div>
        
        <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '2rem', maxWidth: '950px', margin: '0 auto', width: '100%' }}>
          
          <div className="glass-panel" style={{ padding: '2.5rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.03)' }}>
            
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem' }}>
              <div>
                <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>PHASE 2: SOURCE SYSTEM ANALYSIS</span>
                <h2 style={{ fontSize: '1.6rem', color: 'white', marginTop: '4px' }}>
                  {ssaStep === 'CONNECT' && 'Step 1: Connect PostgreSQL Source Database'}
                  {ssaStep === 'SCHEMAS' && 'Step 2: Select PostgreSQL Schema'}
                  {ssaStep === 'TABLES' && 'Step 3: Select Source Tables & Views'}
                  {ssaStep === 'PLAN' && 'Step 4: Inspect Analysis Plan & SQL Workspace'}
                </h2>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(0, 240, 255, 0.1)', border: '1px solid var(--cyan-primary)', padding: '6px 14px', borderRadius: '20px' }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--cyan-primary)' }}></span>
                <span style={{ color: 'var(--cyan-primary)', fontSize: '12px', fontWeight: 'bold', fontFamily: 'monospace' }}>PostgreSQL</span>
              </div>
            </div>

            {/* Error Notification */}
            {error && (
              <div style={{ color: '#ff3333', marginBottom: '1.5rem', padding: '1rem', background: 'rgba(255,0,0,0.1)', border: '1px solid #ff3333', borderRadius: '6px', fontSize: '13px' }}>
                ⚠️ {error}
              </div>
            )}

            {/* ================= STEP 1: CONNECTION FORM ================= */}
            {ssaStep === 'CONNECT' && (
              <div>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', lineHeight: '1.6', marginBottom: '2rem' }}>
                  Connect directly to the customer source PostgreSQL database in <strong>Read-Only</strong> mode. BlueprintIQ generates non-intrusive metadata and profiling queries against your source objects.
                </p>

                <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.25rem', marginBottom: '1.25rem' }}>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Host / Endpoint *</label>
                    <input 
                      type="text" 
                      placeholder="e.g. localhost or aws-0-ap-southeast-2.pooler.supabase.com"
                      value={pgConfig.host}
                      onChange={(e) => setPgConfig({ ...pgConfig, host: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Port</label>
                    <input 
                      type="number" 
                      value={pgConfig.port}
                      onChange={(e) => setPgConfig({ ...pgConfig, port: parseInt(e.target.value) || 5432 })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem', marginBottom: '1.25rem' }}>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Database Name *</label>
                    <input 
                      type="text" 
                      placeholder="e.g. postgres or core_banking"
                      value={pgConfig.database}
                      onChange={(e) => setPgConfig({ ...pgConfig, database: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Initial Schema</label>
                    <input 
                      type="text" 
                      placeholder="public"
                      value={pgConfig.schema_name}
                      onChange={(e) => setPgConfig({ ...pgConfig, schema_name: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '1.25rem', marginBottom: '2rem' }}>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Username *</label>
                    <input 
                      type="text" 
                      placeholder="e.g. postgres.<project_ref> or user.<project_ref>"
                      value={pgConfig.username}
                      onChange={(e) => setPgConfig({ ...pgConfig, username: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                    {pgConfig.host?.includes('pooler.supabase.com') && (
                      <p style={{ color: 'var(--amber)', fontSize: '11px', marginTop: '4px', lineHeight: '1.3' }}>
                        💡 For Supabase poolers, username must be formatted as <code>postgres.&lt;project_ref&gt;</code>
                      </p>
                    )}
                  </div>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Password</label>
                    <input 
                      type="password" 
                      placeholder="••••••••••••"
                      value={pgConfig.password}
                      onChange={(e) => setPgConfig({ ...pgConfig, password: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>SSL Mode</label>
                    <select 
                      value={pgConfig.ssl_mode}
                      onChange={(e) => setPgConfig({ ...pgConfig, ssl_mode: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: '#0a0f1d', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    >
                      <option value="prefer">prefer</option>
                      <option value="require">require</option>
                      <option value="disable">disable</option>
                      <option value="allow">allow</option>
                    </select>
                  </div>
                </div>

                {/* Test Connection Result Banner */}
                {testResult && (
                  <div style={{ 
                    padding: '12px 16px', 
                    borderRadius: '6px', 
                    marginBottom: '1.5rem', 
                    fontSize: '13px',
                    background: testResult.success ? 'rgba(52, 211, 153, 0.1)' : 'rgba(255, 51, 51, 0.1)',
                    border: `1px solid ${testResult.success ? 'var(--emerald)' : '#ff3333'}`,
                    color: testResult.success ? 'var(--emerald)' : '#ff3333'
                  }}>
                    {testResult.success ? '✓ ' : '✗ '}{testResult.message}
                  </div>
                )}

                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <button 
                    onClick={handleTestConnection}
                    disabled={isTestingConn}
                    style={{ 
                      padding: '12px 20px', 
                      background: 'transparent', 
                      border: '1px solid var(--cyan-primary)', 
                      color: 'var(--cyan-primary)', 
                      borderRadius: '6px', 
                      cursor: isTestingConn ? 'not-allowed' : 'pointer',
                      fontWeight: 'bold',
                      fontSize: '14px'
                    }}
                  >
                    {isTestingConn ? 'TESTING...' : 'TEST CONNECTION'}
                  </button>
                  
                  <button 
                    onClick={handleDiscoverSchemas}
                    disabled={isLoadingSchemas}
                    style={{ 
                      padding: '12px 24px', 
                      background: 'var(--cyan-primary)', 
                      border: 'none', 
                      color: '#000', 
                      borderRadius: '6px', 
                      cursor: isLoadingSchemas ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px' 
                    }}
                  >
                    {isLoadingSchemas ? 'DISCOVERING SCHEMAS...' : 'DISCOVER SCHEMAS →'}
                  </button>

                  {ssaStatus === 'UPLOADED' && (
                    <button 
                      onClick={() => handleAnalyze(false)}
                      style={{ 
                        marginLeft: 'auto',
                        padding: '12px 18px', 
                        background: 'rgba(255,255,255,0.05)', 
                        border: '1px solid rgba(255,255,255,0.2)', 
                        color: 'var(--text-secondary)', 
                        borderRadius: '6px', 
                        cursor: 'pointer',
                        fontSize: '13px'
                      }}
                    >
                      Analyze Uploaded SSA.xlsx Instead →
                    </button>
                  )}
                </div>
              </div>
            )}

            {/* ================= STEP 2: SCHEMA SELECTION ================= */}
            {ssaStep === 'SCHEMAS' && (
              <div>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', lineHeight: '1.6', marginBottom: '1.5rem' }}>
                  Discovered {availableSchemas.length} accessible user schema(s). Select the schema containing the source tables you wish to analyze.
                </p>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
                  {availableSchemas.map(sch => (
                    <div 
                      key={sch}
                      onClick={() => setSelectedSchema(sch)}
                      style={{
                        padding: '1rem',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        background: selectedSchema === sch ? 'rgba(0, 240, 255, 0.15)' : 'rgba(0,0,0,0.3)',
                        border: selectedSchema === sch ? '2px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.1)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        transition: 'all 0.2s ease'
                      }}
                    >
                      <div>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Schema</div>
                        <div style={{ fontSize: '15px', color: 'white', fontWeight: 'bold', fontFamily: 'monospace', marginTop: '2px' }}>{sch}</div>
                      </div>
                      <input 
                        type="radio" 
                        name="schema_select" 
                        checked={selectedSchema === sch} 
                        onChange={() => setSelectedSchema(sch)}
                        style={{ accentColor: 'var(--cyan-primary)' }}
                      />
                    </div>
                  ))}
                </div>

                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <button 
                    onClick={() => setSsaStep('CONNECT')}
                    style={{ 
                      padding: '12px 20px', 
                      background: 'transparent', 
                      border: '1px solid rgba(255,255,255,0.2)', 
                      color: 'var(--text-secondary)', 
                      borderRadius: '6px', 
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                  >
                    ← Back to Connection
                  </button>

                  <button 
                    onClick={() => handleDiscoverTables(selectedSchema)}
                    disabled={isLoadingTables}
                    style={{ 
                      padding: '12px 24px', 
                      background: 'var(--cyan-primary)', 
                      border: 'none', 
                      color: '#000', 
                      borderRadius: '6px', 
                      cursor: isLoadingTables ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px' 
                    }}
                  >
                    {isLoadingTables ? 'DISCOVERING TABLES & VIEWS...' : `DISCOVER TABLES IN '${selectedSchema}' →`}
                  </button>
                </div>
              </div>
            )}

            {/* ================= STEP 3: TABLE SELECTION ================= */}
            {ssaStep === 'TABLES' && (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '14px', margin: 0 }}>
                    Discovered <strong>{availableTables.length}</strong> object(s) in schema <code style={{ color: 'var(--cyan-primary)' }}>{selectedSchema}</code>.
                  </p>
                  {availableTables.length > 0 && (
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button 
                        onClick={() => setSelectedTables(availableTables.map(t => t.table_name))}
                        style={{ padding: '4px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.15)', color: 'white', borderRadius: '4px', fontSize: '12px', cursor: 'pointer' }}
                      >
                        Select All
                      </button>
                      <button 
                        onClick={() => setSelectedTables([])}
                        style={{ padding: '4px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.15)', color: 'var(--text-secondary)', borderRadius: '4px', fontSize: '12px', cursor: 'pointer' }}
                      >
                        Deselect All
                      </button>
                    </div>
                  )}
                </div>

                {/* EMPTY SCHEMA WARNING BANNER (GOVERNANCE RULE) */}
                {availableTables.length === 0 && (
                  <div style={{ 
                    padding: '1.5rem', 
                    background: 'rgba(239, 68, 68, 0.08)', 
                    border: '1px solid #ef4444', 
                    borderRadius: '8px', 
                    marginBottom: '2rem' 
                  }}>
                    <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
                      <span style={{ fontSize: '1.5rem' }}>⚠️</span>
                      <div>
                        <h4 style={{ color: '#ef4444', fontSize: '15px', fontWeight: 'bold', marginBottom: '6px' }}>
                          No Source Tables or Views Found
                        </h4>
                        <p style={{ color: '#fca5a5', fontSize: '13px', lineHeight: '1.5', margin: 0 }}>
                          No source tables or views were found in schema <strong>'{selectedSchema}'</strong>. Select another schema or add source data before running Source System Analysis.
                        </p>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginTop: '8px', fontFamily: 'monospace' }}>
                          Governance Rule: NO VERIFIED SOURCE OBJECTS + NO ACTUAL QUERY RESULTS = NO AUTOMATED SSA REPORT.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Table Checklist */}
                {availableTables.length > 0 && (
                  <div style={{ maxHeight: '350px', overflowY: 'auto', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', background: 'rgba(0,0,0,0.3)', marginBottom: '2rem' }}>
                    <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)', background: 'rgba(255,255,255,0.02)', color: 'var(--text-secondary)', fontSize: '11px', textTransform: 'uppercase' }}>
                          <th style={{ padding: '10px 14px', width: '40px' }}></th>
                          <th style={{ padding: '10px 14px' }}>Table / View Name</th>
                          <th style={{ padding: '10px 14px' }}>Type</th>
                          <th style={{ padding: '10px 14px' }}>Columns</th>
                          <th style={{ padding: '10px 14px' }}>Row Estimate</th>
                        </tr>
                      </thead>
                      <tbody style={{ fontSize: '13px', fontFamily: 'monospace' }}>
                        {availableTables.map(tbl => {
                          const isSelected = selectedTables.includes(tbl.table_name);
                          return (
                            <tr 
                              key={tbl.table_name}
                              onClick={() => {
                                if (isSelected) {
                                  setSelectedTables(selectedTables.filter(t => t !== tbl.table_name));
                                } else {
                                  setSelectedTables([...selectedTables, tbl.table_name]);
                                }
                              }}
                              style={{ 
                                borderBottom: '1px solid rgba(255,255,255,0.03)', 
                                background: isSelected ? 'rgba(0, 240, 255, 0.05)' : 'transparent',
                                cursor: 'pointer' 
                              }}
                            >
                              <td style={{ padding: '10px 14px' }}>
                                <input 
                                  type="checkbox" 
                                  checked={isSelected}
                                  onChange={() => {}}
                                  style={{ accentColor: 'var(--cyan-primary)' }}
                                />
                              </td>
                              <td style={{ padding: '10px 14px', color: isSelected ? 'var(--cyan-primary)' : 'white', fontWeight: 'bold' }}>
                                {tbl.table_name}
                              </td>
                              <td style={{ padding: '10px 14px', color: 'var(--text-secondary)' }}>
                                <span style={{ fontSize: '10px', background: 'rgba(255,255,255,0.08)', padding: '2px 6px', borderRadius: '4px' }}>
                                  {tbl.table_type || 'BASE TABLE'}
                                </span>
                              </td>
                              <td style={{ padding: '10px 14px', color: '#ccc' }}>
                                {tbl.column_count || tbl.columns?.length || 0}
                              </td>
                              <td style={{ padding: '10px 14px', color: '#888' }}>
                                {tbl.row_count_estimate !== null && tbl.row_count_estimate !== undefined ? tbl.row_count_estimate.toLocaleString() : 'N/A'}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}

                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <button 
                    onClick={() => setSsaStep('SCHEMAS')}
                    style={{ 
                      padding: '12px 20px', 
                      background: 'transparent', 
                      border: '1px solid rgba(255,255,255,0.2)', 
                      color: 'var(--text-secondary)', 
                      borderRadius: '6px', 
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                  >
                    ← Back to Schemas
                  </button>

                  <button 
                    onClick={handleGeneratePlan}
                    disabled={availableTables.length === 0 || selectedTables.length === 0 || isGeneratingPlan}
                    title={availableTables.length === 0 ? "Cannot generate plan for empty schema" : ""}
                    style={{ 
                      padding: '12px 24px', 
                      background: availableTables.length === 0 || selectedTables.length === 0 ? 'rgba(255,255,255,0.1)' : 'var(--cyan-primary)', 
                      border: 'none', 
                      color: availableTables.length === 0 || selectedTables.length === 0 ? '#666' : '#000', 
                      borderRadius: '6px', 
                      cursor: (availableTables.length === 0 || selectedTables.length === 0 || isGeneratingPlan) ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px' 
                    }}
                  >
                    {isGeneratingPlan ? 'GENERATING ANALYSIS PLAN & SQL...' : `GENERATE ANALYSIS PLAN (${selectedTables.length} TABLES) →`}
                  </button>
                </div>
              </div>
            )}

            {/* ================= STEP 4: ANALYSIS PLAN & SQL WORKSPACE ================= */}
            {ssaStep === 'PLAN' && analysisPlan && (
              <div>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', lineHeight: '1.6', marginBottom: '1.5rem' }}>
                  The analysis plan has formulated <strong>{analysisPlan.total_queries}</strong> canonical profiling and SSA queries for schema <code>{analysisPlan.schema_name}</code> across <strong>{analysisPlan.selected_tables?.length}</strong> table(s). You can review or copy any SQL query before execution.
                </p>

                {/* Plan Metrics */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', marginBottom: '1.5rem' }}>
                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Selected Tables</div>
                    <div style={{ fontSize: '1.3rem', color: 'white', fontWeight: 'bold', marginTop: '4px' }}>{analysisPlan.selected_tables?.length}</div>
                  </div>
                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Planned Queries</div>
                    <div style={{ fontSize: '1.3rem', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '4px' }}>{analysisPlan.total_queries}</div>
                  </div>
                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Execution Mode</div>
                    <div style={{ fontSize: '1.3rem', color: 'var(--emerald)', fontWeight: 'bold', marginTop: '4px' }}>Read-Only Bounded</div>
                  </div>
                </div>

                {/* Query List */}
                <div style={{ maxHeight: '350px', overflowY: 'auto', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', background: 'rgba(0,0,0,0.4)', padding: '1rem', marginBottom: '2rem', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {(analysisPlan.queries || []).map((q, idx) => (
                    <div key={idx} style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '6px', padding: '12px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span style={{ fontFamily: 'monospace', fontSize: '11px', background: 'rgba(0, 240, 255, 0.1)', color: 'var(--cyan-primary)', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                            {q.table_name}{q.column_name ? `.${q.column_name}` : ''}
                          </span>
                          <span style={{ fontSize: '12px', color: 'white', fontWeight: 'bold' }}>{q.check_name}</span>
                        </div>
                        <button
                          onClick={() => handleCopySql(q.query_id || idx, q.sql_text)}
                          style={{
                            padding: '4px 10px',
                            background: copiedQueryId === (q.query_id || idx) ? 'var(--emerald)' : 'rgba(255,255,255,0.08)',
                            color: copiedQueryId === (q.query_id || idx) ? 'black' : 'white',
                            border: '1px solid rgba(255,255,255,0.15)',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '11px',
                            fontFamily: 'monospace'
                          }}
                        >
                          {copiedQueryId === (q.query_id || idx) ? '✓ Copied SQL' : '📋 Copy SQL'}
                        </button>
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                        {q.query_purpose}
                      </div>
                      <pre style={{ margin: 0, padding: '10px', background: 'rgba(0,0,0,0.6)', borderRadius: '4px', color: '#a7f3d0', fontSize: '12px', fontFamily: 'monospace', whiteSpace: 'pre-wrap', overflowX: 'auto', border: '1px solid rgba(255,255,255,0.05)' }}>
                        {q.sql_text}
                      </pre>
                    </div>
                  ))}
                </div>

                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  <button 
                    onClick={() => setSsaStep('TABLES')}
                    style={{ 
                      padding: '12px 20px', 
                      background: 'transparent', 
                      border: '1px solid rgba(255,255,255,0.2)', 
                      color: 'var(--text-secondary)', 
                      borderRadius: '6px', 
                      cursor: 'pointer',
                      fontSize: '14px'
                    }}
                  >
                    ← Back to Table Selection
                  </button>

                  <button 
                    onClick={handleExecuteAnalysis}
                    disabled={isExecutingPlan}
                    style={{ 
                      padding: '12px 24px', 
                      background: 'var(--cyan-primary)', 
                      border: 'none', 
                      color: '#000', 
                      borderRadius: '6px', 
                      cursor: isExecutingPlan ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px' 
                    }}
                  >
                    {isExecutingPlan ? 'EXECUTING QUERIES & ANALYZING...' : '⚡ EXECUTE READ-ONLY PROFILING & GENERATE SSA →'}
                  </button>
                </div>
              </div>
            )}

          </div>
        </div>
      </div>
    );
  }

  // --- STATE 4: Analyzing (Animation) ---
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

  // --- STATE 5: Analysis Complete (Interactive Workspace) ---
  if (!analysis && !sourceData) return null;

  const activeScore = analysis?.modelingScore || sourceData?.feasibility_score || 94;

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Header */}
      <div style={{ padding: '1.5rem 2rem', borderBottom: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '8px', fontSize: '12px' }}>← Back to Workspace</button>
          <h1 style={{ fontSize: '1.8rem', color: 'white', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ color: 'var(--cyan-primary)' }}>⚡</span> Data Modeling & SSA Intelligence
          </h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginTop: '4px' }}>
            <p style={{ fontSize: '14px', color: 'var(--text-secondary)', margin: 0 }}>Project: <span style={{ color: 'var(--cyan-primary)' }}>{project?.projectName}</span></p>
            {activeDataModel && (
              <div style={{ 
                display: 'inline-flex', 
                alignItems: 'center', 
                gap: '6px', 
                background: 'rgba(0, 240, 255, 0.08)', 
                border: '1px solid rgba(0, 240, 255, 0.3)', 
                padding: '2px 8px', 
                borderRadius: '12px',
                fontSize: '11px',
                fontFamily: 'monospace'
              }}>
                <span style={{ color: 'var(--cyan-primary)', fontWeight: 'bold' }}>{activeDataModel.model_type}</span>
                <span style={{ color: 'var(--text-secondary)' }}>• v{activeDataModel.model_version}</span>
                <span style={{ color: activeDataModel.status === 'ACTIVE' ? 'var(--emerald)' : '#ffaa00' }}>[{activeDataModel.status}]</span>
              </div>
            )}
          </div>
        </div>
        <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
          <button 
            onClick={() => setShowDbConnect(true)}
            style={{ padding: '8px 14px', background: 'rgba(0, 240, 255, 0.08)', border: '1px solid var(--cyan-primary)', borderRadius: '6px', color: 'var(--cyan-primary)', fontSize: '12px', cursor: 'pointer', fontFamily: 'monospace' }}
          >
            + Connect PostgreSQL
          </button>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
             <span style={{ fontSize: '12px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Assessment Score</span>
             <span style={{ fontSize: '1.5rem', color: 'var(--emerald)', fontWeight: 'bold' }}>{activeScore}%</span>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Sidebar Tabs */}
        <div style={{ width: '250px', borderRight: '1px solid rgba(255,255,255,0.05)', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '8px', background: 'rgba(0,0,0,0.2)' }}>
          <div style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px', marginTop: '16px' }}>Progression</div>
          
          {['SSA', 'QUERIES', 'CDM', 'LDM', 'PDM', 'GOVERNANCE'].map(tab => (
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
                fontSize: '14px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}
            >
              <span>
                {tab === 'SSA' && '00 Source System'}
                {tab === 'QUERIES' && '00.1 SQL Queries'}
                {tab === 'CDM' && '01 Conceptual'}
                {tab === 'LDM' && '02 Logical'}
                {tab === 'PDM' && '03 Physical'}
                {tab === 'GOVERNANCE' && '04 Governance & Findings'}
              </span>
              {tab === 'GOVERNANCE' && dmrFindings.length > 0 && (
                <span style={{ 
                  background: dmrFindings.some(f => f.severity === 'HIGH' && f.status !== 'RESOLVED') ? '#ef4444' : '#0ea5e9', 
                  color: 'white', 
                  fontSize: '10px', 
                  padding: '2px 6px', 
                  borderRadius: '10px',
                  fontWeight: 'bold'
                }}>
                  {dmrFindings.length}
                </span>
              )}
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
          
          {/* --- SSA (SOURCE SYSTEM ANALYSIS) VIEW --- */}
          {activeTab === 'SSA' && (
            <div>
              <div style={{ marginBottom: '2.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>Source System Analysis (SSA)</h2>
                  <p style={{ color: 'var(--text-secondary)' }}>Discovered structures, column statistics, keys, and profiling from PostgreSQL source.</p>
                </div>
                {sourceData?.feasibility_status && (
                  <span style={{ 
                    padding: '6px 14px', 
                    borderRadius: '20px', 
                    fontSize: '12px', 
                    fontWeight: 'bold', 
                    fontFamily: 'monospace',
                    background: sourceData.feasibility_status === 'SUPPORTED' ? 'rgba(52, 211, 153, 0.15)' : 'rgba(251, 191, 36, 0.15)',
                    border: `1px solid ${sourceData.feasibility_status === 'SUPPORTED' ? 'var(--emerald)' : 'var(--amber)'}`,
                    color: sourceData.feasibility_status === 'SUPPORTED' ? 'var(--emerald)' : 'var(--amber)'
                  }}>
                    FEASIBILITY: {sourceData.feasibility_status}
                  </span>
                )}
              </div>

              {/* Phase Status & Governance Banner */}
              {sourceData && (
                <div style={{ 
                  marginBottom: '2rem', 
                  padding: '1.25rem 1.5rem', 
                  borderRadius: '8px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  background: sourceData.phase_status === 'DECISION_REQUIRED' 
                    ? 'rgba(245, 158, 11, 0.1)' 
                    : (sourceData.phase_status === 'COMPLETED' ? 'rgba(59, 130, 246, 0.1)' : 'rgba(52, 211, 153, 0.1)'),
                  border: `1px solid ${
                    sourceData.phase_status === 'DECISION_REQUIRED' 
                      ? 'var(--amber)' 
                      : (sourceData.phase_status === 'COMPLETED' ? '#3b82f6' : 'var(--emerald)')
                  }`
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                    <span style={{ fontSize: '1.5rem' }}>
                      {sourceData.phase_status === 'DECISION_REQUIRED' ? '⚠️' : (sourceData.phase_status === 'COMPLETED' ? '🔒' : '✓')}
                    </span>
                    <div>
                      <h3 style={{ fontSize: '1.1rem', color: 'white', marginBottom: '4px' }}>
                        {sourceData.phase_status === 'DECISION_REQUIRED' && 'Source System Analysis: Decision Required'}
                        {sourceData.phase_status === 'READY_FOR_APPROVAL' && 'Source System Analysis: Ready for Final Approval'}
                        {sourceData.phase_status === 'COMPLETED' && 'Final Validated Source Context: Approved & Locked'}
                      </h3>
                      <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
                        {sourceData.phase_status === 'DECISION_REQUIRED' && 'One or more tables have ambiguous classification, grain, or candidate keys. Resolve below to unlock Data Model Review.'}
                        {sourceData.phase_status === 'READY_FOR_APPROVAL' && 'All 8 authoritative table checks verified. Confirm and lock the Final Source Context to proceed.'}
                        {sourceData.phase_status === 'COMPLETED' && 'Source context is locked and active for downstream Conceptual/Logical Data Modeling.'}
                      </p>
                    </div>
                  </div>

                  {sourceData.phase_status === 'READY_FOR_APPROVAL' && (
                    <button
                      onClick={handleApproveSSA}
                      disabled={isApprovingSSA}
                      style={{
                        padding: '10px 20px',
                        background: 'var(--emerald)',
                        color: 'black',
                        border: 'none',
                        borderRadius: '6px',
                        fontWeight: 'bold',
                        cursor: 'pointer',
                        fontSize: '13px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px'
                      }}
                    >
                      {isApprovingSSA ? 'Locking...' : 'Approve & Lock Source Context'}
                    </button>
                  )}
                </div>
              )}

              {/* Source Metrics Cards */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.5rem', marginBottom: '2.5rem' }}>
                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Database Engine</div>
                  <div style={{ fontSize: '1.4rem', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '6px', fontFamily: 'monospace' }}>PostgreSQL</div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Read-Only Verified</div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Total Tables & Views</div>
                  <div style={{ fontSize: '1.4rem', color: 'white', fontWeight: 'bold', marginTop: '6px' }}>
                    {sourceData?.tables_count || (sourceData?.tables || []).length || 7}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Discovered Catalog Objects</div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Discovered Columns</div>
                  <div style={{ fontSize: '1.4rem', color: 'white', fontWeight: 'bold', marginTop: '6px' }}>
                    {sourceData?.columns_count || 48}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Profiled Column Attributes</div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Relationships</div>
                  <div style={{ fontSize: '1.4rem', color: '#60a5fa', fontWeight: 'bold', marginTop: '6px' }}>
                    {sourceData?.relationships_count || (sourceData?.relationships || []).length || 6}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>FK Constraints Identified</div>
                </div>
              </div>

              {/* Discovered Tables & Table-Level SSA Analysis */}
              <div style={{ marginBottom: '3rem' }}>
                <h3 style={{ fontSize: '1.4rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>
                  Table-Level Source System Analysis (8 Authoritative Checks)
                </h3>
                
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                  {(sourceData?.source_profiles || sourceData?.tables || []).map((tbl, i) => {
                    const tSSA = (sourceData?.table_ssa || []).find(t => t.table_name === tbl.table_name) || {};
                    const cls = tSSA.classification || {};
                    const pkInfo = tSSA.primary_key || {};
                    const fks = tSSA.foreign_keys || [];
                    const uks = tSSA.unique_keys || [];
                    const dims = tSSA.key_dimensions || [];
                    const metrics = tSSA.key_metrics || [];
                    const history = tSSA.historical_records || {};
                    const grain = tSSA.granularity || {};
                    const isDecisionReq = tSSA.overall_status === 'DECISION_REQUIRED';

                    return (
                      <div key={i} className="glass-panel" style={{ 
                        border: isDecisionReq ? '1px solid var(--amber)' : '1px solid rgba(255,255,255,0.1)', 
                        borderRadius: '8px',
                        overflow: 'hidden' 
                      }}>
                        {/* Table Header Bar */}
                        <div style={{ 
                          background: isDecisionReq ? 'rgba(245, 158, 11, 0.08)' : 'rgba(0,0,0,0.35)', 
                          padding: '16px 20px', 
                          display: 'flex', 
                          justifyContent: 'space-between', 
                          alignItems: 'center', 
                          borderBottom: '1px solid rgba(255,255,255,0.08)' 
                        }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                            <span style={{ fontFamily: 'monospace', color: 'var(--cyan-primary)', fontWeight: 'bold', fontSize: '1.2rem' }}>
                              {tbl.table_name}
                            </span>
                            <span style={{ fontSize: '11px', background: 'rgba(255,255,255,0.1)', padding: '2px 8px', borderRadius: '4px', color: '#ccc' }}>
                              {tbl.table_type || 'BASE TABLE'}
                            </span>
                            
                            {/* Classification Badge */}
                            {cls.recommended_classification && (
                              <span style={{
                                padding: '3px 10px',
                                borderRadius: '12px',
                                fontSize: '11px',
                                fontWeight: 'bold',
                                fontFamily: 'monospace',
                                background: cls.recommended_classification === 'TRANSACTION' ? 'rgba(52, 211, 153, 0.2)' : (cls.recommended_classification === 'MASTER' ? 'rgba(0, 240, 255, 0.2)' : 'rgba(168, 85, 247, 0.2)'),
                                border: `1px solid ${cls.recommended_classification === 'TRANSACTION' ? 'var(--emerald)' : (cls.recommended_classification === 'MASTER' ? 'var(--cyan-primary)' : '#a855f7')}`,
                                color: cls.recommended_classification === 'TRANSACTION' ? 'var(--emerald)' : (cls.recommended_classification === 'MASTER' ? 'var(--cyan-primary)' : '#c084fc')
                              }}>
                                {cls.recommended_classification} ({cls.confidence || 'HIGH'})
                              </span>
                            )}

                            {isDecisionReq && (
                              <span style={{
                                padding: '3px 10px',
                                borderRadius: '12px',
                                fontSize: '11px',
                                fontWeight: 'bold',
                                fontFamily: 'monospace',
                                background: 'rgba(245, 158, 11, 0.2)',
                                border: '1px solid var(--amber)',
                                color: 'var(--amber)'
                              }}>
                                ⚠️ DECISION REQUIRED
                              </span>
                            )}
                          </div>

                          <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                            Row Count: <strong style={{ color: 'white' }}>{tbl.row_count?.toLocaleString() || '0'}</strong>
                          </span>
                        </div>

                        {/* 8 Authoritative Checks Summary Grid */}
                        <div style={{ padding: '1.5rem', background: 'rgba(0,0,0,0.15)', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.25rem', marginBottom: '1rem' }}>
                            
                            {/* 1. Classification & Evidence */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>1. Classification</div>
                              <div style={{ fontSize: '13px', color: 'white', fontWeight: 'bold', marginTop: '4px' }}>
                                {cls.recommended_classification || 'MASTER'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {(cls.evidence || [])[0] || 'Evidence-based inference'}
                              </div>
                            </div>

                            {/* 2. Primary Key */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>2. Primary Key</div>
                              <div style={{ fontSize: '13px', color: pkInfo.status === 'MISSING' ? 'var(--amber)' : 'var(--emerald)', fontWeight: 'bold', marginTop: '4px', fontFamily: 'monospace' }}>
                                {pkInfo.columns && pkInfo.columns.length > 0 ? pkInfo.columns.join(', ') : 'None Declared'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                Status: {pkInfo.status || 'OBSERVED'}
                              </div>
                            </div>

                            {/* 3. Foreign Keys */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>3. Foreign Keys</div>
                              <div style={{ fontSize: '13px', color: '#60a5fa', fontWeight: 'bold', marginTop: '4px' }}>
                                {fks.filter(f => f.status === 'OBSERVED').length} Declared ({fks.filter(f => f.status === 'INFERRED_CANDIDATE').length} Candidate)
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {fks.slice(0, 2).map(f => `${f.column_name}→${f.foreign_table}`).join(', ') || 'No relationships'}
                              </div>
                            </div>

                            {/* 4. Unique Keys (Non-PK) */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>4. Unique Keys (Non-PK)</div>
                              {(() => {
                                const authUks = uks.filter(u => u.key_type === 'AUTHORITATIVE');
                                const candUks = uks.filter(u => u.key_type === 'CANDIDATE');
                                const confUks = uks.filter(u => u.key_type === 'CONFLICTING');

                                if (confUks.length > 0) {
                                  return (
                                    <>
                                      <div style={{ fontSize: '13px', color: 'var(--amber)', fontWeight: 'bold', marginTop: '4px' }}>
                                        ⚠ {confUks.map(u => u.column_name).join(', ')} (Conflict)
                                      </div>
                                      <div style={{ fontSize: '11px', color: 'var(--amber)', marginTop: '4px' }}>
                                        Duplicates in constrained key
                                      </div>
                                    </>
                                  );
                                }
                                if (authUks.length > 0) {
                                  return (
                                    <>
                                      <div style={{ fontSize: '13px', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '4px' }}>
                                        {authUks.map(u => u.column_name).join(', ')}
                                      </div>
                                      <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                        Authoritative Unique Key {candUks.length > 0 ? `(${candUks.length} candidate unique)` : ''}
                                      </div>
                                    </>
                                  );
                                }
                                if (candUks.length > 0) {
                                  return (
                                    <>
                                      <div style={{ fontSize: '13px', color: '#94a3b8', fontWeight: 'bold', marginTop: '4px' }}>
                                        None Declared ({candUks.length} Candidate)
                                      </div>
                                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                                        Observed unique: {candUks.map(u => u.column_name).join(', ')}
                                      </div>
                                    </>
                                  );
                                }
                                return (
                                  <>
                                    <div style={{ fontSize: '13px', color: '#888', fontWeight: 'bold', marginTop: '4px' }}>
                                      None (Non-PK)
                                    </div>
                                    <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                      No alternate candidate keys
                                    </div>
                                  </>
                                );
                              })()}
                            </div>

                          </div>

                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.25rem' }}>
                            
                            {/* 5. Key Dimensions */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>5. Key Dimensions</div>
                              <div style={{ fontSize: '13px', color: 'white', fontWeight: 'bold', marginTop: '4px' }}>
                                {dims.length} Attribute(s)
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {dims.slice(0, 3).map(d => d.column_name).join(', ') || '-'}
                              </div>
                            </div>

                            {/* 6. Key Metrics */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>6. Key Metrics</div>
                              <div style={{ fontSize: '13px', color: metrics.length > 0 ? 'var(--emerald)' : '#888', fontWeight: 'bold', marginTop: '4px' }}>
                                {metrics.length > 0 ? metrics.map(m => m.column_name).join(', ') : 'None (Pure Entity/Lookup)'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {metrics.length > 0 ? `${metrics.length} Quantitative Measure(s)` : 'No additive measures'}
                              </div>
                            </div>

                            {/* 7. Historical Records */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>7. Historical Records</div>
                              <div style={{ fontSize: '13px', color: history.status === 'SUPPORTED' ? 'var(--emerald)' : (history.status === 'AMBIGUOUS' ? 'var(--amber)' : '#888'), fontWeight: 'bold', marginTop: '4px' }}>
                                {history.status || 'NOT_PRESENT'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {history.pattern?.replace(/_/g, ' ') || 'Current state only'}
                              </div>
                            </div>

                            {/* 8. Granularity */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>8. Granularity</div>
                              <div style={{ fontSize: '13px', color: 'white', fontWeight: 'bold', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {grain.statement || 'One row per entity'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                Confidence: {grain.confidence || 'HIGH'}
                              </div>
                            </div>

                          </div>
                        </div>

                        {/* Interactive Ambiguity & Decision Resolution Panel */}
                        {isDecisionReq && (
                          <div style={{ padding: '1.25rem 1.5rem', background: 'rgba(245, 158, 11, 0.05)', borderBottom: '1px solid rgba(245, 158, 11, 0.2)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                              <div>
                                <h4 style={{ color: 'var(--amber)', fontSize: '13px', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                  <span>⚠️</span> Ambiguity Detected — User Review Required
                                </h4>
                                <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '10px' }}>
                                  {cls.status === 'DECISION_REQUIRED' && `Table classification is ambiguous between ${cls.recommended_classification} and ${cls.alternative_classifications?.join(', ')}.`}
                                  {grain.decision_required && ` Granularity statement requires business validation.`}
                                </p>
                              </div>

                              <div style={{ display: 'flex', gap: '8px' }}>
                                {['MASTER', 'TRANSACTION', 'REFERENCE'].map(opt => (
                                  <button
                                    key={opt}
                                    onClick={() => handleResolveDecision(tbl.table_name, 'classification', opt, 'Confirmed by Lead Data Architect')}
                                    style={{
                                      padding: '6px 12px',
                                      background: cls.recommended_classification === opt ? 'var(--amber)' : 'rgba(255,255,255,0.05)',
                                      color: cls.recommended_classification === opt ? 'black' : 'white',
                                      border: '1px solid rgba(255,255,255,0.15)',
                                      borderRadius: '4px',
                                      cursor: 'pointer',
                                      fontSize: '11px',
                                      fontFamily: 'monospace',
                                      fontWeight: 'bold'
                                    }}
                                  >
                                    Set as {opt}
                                  </button>
                                ))}
                              </div>
                            </div>
                          </div>
                        )}
                        
                        {/* Column Profiling Metrics Table */}
                        <div style={{ padding: '1.25rem' }}>
                          <h5 style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '10px', textTransform: 'uppercase' }}>
                            Column-Level Profiling Metrics
                          </h5>
                          <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
                            <thead>
                              <tr style={{ color: 'var(--text-secondary)', fontSize: '11px', textTransform: 'uppercase', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Column Name</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Type</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Key / Role</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Record Count (Total)</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Null Count (%)</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Distinct Count</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Profiling Standard Metrics</th>
                              </tr>
                            </thead>
                            <tbody style={{ fontFamily: 'monospace', fontSize: '12px' }}>
                            {(tbl.columns || []).map((col, idx) => {
                              const isText = col.type_category === 'TEXT' || (col.data_type && (col.data_type.includes('char') || col.data_type.includes('text')));
                              const isInt = col.type_category === 'INTEGER' || (col.data_type && (col.data_type.includes('int') || col.data_type.includes('serial')));
                              const isNotApplicable = col.status === 'PROFILING_STANDARD_NOT_APPLICABLE';

                              let metricDisplay = '-';
                              if (isNotApplicable) {
                                metricDisplay = <span style={{ color: '#888', fontStyle: 'italic' }}>N/A (Standard: TEXT/INT)</span>;
                              } else if (isText && (col.min_length !== undefined || col.max_length !== undefined)) {
                                metricDisplay = (
                                  <span style={{ color: 'var(--cyan-primary)' }}>
                                    Length: [{col.min_length ?? 'null'} .. {col.max_length ?? 'null'}] chars
                                  </span>
                                );
                              } else if (isInt && (col.min_value !== undefined || col.max_value !== undefined)) {
                                metricDisplay = (
                                  <span style={{ color: 'var(--emerald)' }}>
                                    Range: [{col.min_value ?? 'null'} .. {col.max_value ?? 'null'}]
                                  </span>
                                );
                              } else if (col.min_value !== undefined && col.max_value !== undefined) {
                                metricDisplay = `[${col.min_value} .. ${col.max_value}]`;
                              } else if (col.sample_values && col.sample_values.length > 0) {
                                metricDisplay = col.sample_values.slice(0, 2).join(', ');
                              }

                              const totalRecords = col.record_count !== undefined && col.record_count !== null 
                                ? col.record_count 
                                : (col.row_count !== undefined ? col.row_count : tbl.row_count);

                              return (
                                <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.02)' }}>
                                  <td style={{ padding: '8px', color: col.is_primary_key ? 'var(--amber)' : (col.is_foreign_key ? '#60a5fa' : 'white') }}>
                                    {col.column_name}
                                  </td>
                                  <td style={{ padding: '8px', color: 'var(--cyan-primary)' }}>{col.data_type || col.role}</td>
                                  <td style={{ padding: '8px' }}>
                                    {col.is_primary_key && <span style={{ color: 'var(--amber)', fontSize: '10px', background: 'rgba(255,170,0,0.1)', padding: '2px 6px', borderRadius: '4px' }}>PK</span>}
                                    {col.is_foreign_key && <span style={{ color: '#60a5fa', fontSize: '10px', background: 'rgba(96,165,250,0.1)', padding: '2px 6px', borderRadius: '4px' }}>FK</span>}
                                    {!col.is_primary_key && !col.is_foreign_key && <span style={{ color: '#888' }}>ATTR</span>}
                                  </td>
                                  <td style={{ padding: '8px', color: 'white' }}>
                                    {totalRecords !== undefined && totalRecords !== null ? totalRecords.toLocaleString() : '-'}
                                  </td>
                                  <td style={{ padding: '8px', color: (col.null_percentage || 0) > 10 ? '#fb7185' : 'var(--emerald)' }}>
                                    {col.null_count !== undefined && col.null_count !== null 
                                      ? `${col.null_count.toLocaleString()} (${col.null_percentage || 0}%)` 
                                      : (col.null_percentage !== undefined ? `${col.null_percentage}%` : '-')}
                                  </td>
                                  <td style={{ padding: '8px', color: '#ccc' }}>
                                    {col.distinct_count !== undefined && col.distinct_count !== null
                                      ? col.distinct_count.toLocaleString()
                                      : '-'}
                                  </td>
                                  <td style={{ padding: '8px', color: '#ccc', maxWidth: '280px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                    {metricDisplay}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    </div>
                    );
                  })}
                </div>
              </div>

              {/* SSA Findings & Evidence Section */}
              <div>
                <h3 style={{ fontSize: '1.4rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>
                  SSA Assessment Findings & Evidence
                </h3>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(380px, 1fr))', gap: '1.25rem' }}>
                  {(sourceData?.findings || []).map((f, idx) => (
                    <div key={idx} className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255,255,255,0.1)', borderLeft: `4px solid ${f.classification === 'OBSERVED' ? 'var(--emerald)' : (f.classification === 'PROFILED' ? 'var(--cyan-primary)' : 'var(--amber)')}` }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                        <span style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>{f.finding_type}</span>
                        <span style={{ fontSize: '10px', padding: '2px 8px', borderRadius: '4px', background: 'rgba(255,255,255,0.1)', color: 'white', fontWeight: 'bold' }}>
                          {f.classification}
                        </span>
                      </div>
                      <h4 style={{ color: 'white', fontSize: '1rem', marginBottom: '8px' }}>{f.title}</h4>
                      <p style={{ color: 'var(--text-secondary)', fontSize: '13px', lineHeight: '1.5', marginBottom: '12px' }}>{f.finding_text}</p>
                      {f.evidence_text && (
                        <div style={{ fontSize: '11px', color: '#888', background: 'rgba(0,0,0,0.3)', padding: '8px', borderRadius: '4px' }}>
                          <strong style={{ color: 'var(--cyan-primary)' }}>Evidence:</strong> {f.evidence_text}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

            </div>
          )}
          
          {/* --- SQL QUERY WORKSPACE VIEW --- */}
          {activeTab === 'QUERIES' && (
            <div>
              <div style={{ marginBottom: '2.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <h2 style={{ fontSize: '1.8rem', color: 'white', marginBottom: '8px' }}>
                    SQL Query Workspace (Profiling & Validation Registry)
                  </h2>
                  <p style={{ color: 'var(--text-secondary)' }}>
                    Authoritative SQL queries generated and executed against PostgreSQL source schema. Real query results provide the immutable evidence base for all SSA checks.
                  </p>
                </div>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontFamily: 'monospace' }}>
                    Total: <strong style={{ color: 'var(--cyan-primary)' }}>{analysisQueries.length}</strong> queries
                  </span>
                </div>
              </div>

              {/* Filter & Search Bar */}
              <div className="glass-panel" style={{ padding: '1rem 1.5rem', marginBottom: '2rem', display: 'flex', gap: '1rem', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flex: 1 }}>
                  <input
                    type="text"
                    placeholder="Search by table, column, check name, or SQL snippet..."
                    value={queryFilter}
                    onChange={(e) => setQueryFilter(e.target.value)}
                    style={{
                      flex: 1,
                      padding: '8px 14px',
                      background: 'rgba(0,0,0,0.4)',
                      border: '1px solid rgba(255,255,255,0.15)',
                      borderRadius: '6px',
                      color: 'white',
                      fontSize: '13px'
                    }}
                  />
                  {queryFilter && (
                    <button
                      onClick={() => setQueryFilter('')}
                      style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'var(--text-secondary)', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>

              {/* Queries List */}
              {analysisQueries.length === 0 ? (
                <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center' }}>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginBottom: '1rem' }}>
                    No SQL analysis queries have been recorded yet for this project.
                  </p>
                  <button
                    onClick={() => { setShowDbConnect(true); setSsaStep('CONNECT'); }}
                    style={{ padding: '10px 18px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer', fontSize: '13px' }}
                  >
                    Launch PostgreSQL Analysis Wizard →
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                  {analysisQueries
                    .filter(q => {
                      if (!queryFilter) return true;
                      const term = queryFilter.toLowerCase();
                      return (
                        (q.table_name && q.table_name.toLowerCase().includes(term)) ||
                        (q.column_name && q.column_name.toLowerCase().includes(term)) ||
                        (q.check_name && q.check_name.toLowerCase().includes(term)) ||
                        (q.sql_text && q.sql_text.toLowerCase().includes(term)) ||
                        (q.status && q.status.toLowerCase().includes(term))
                      );
                    })
                    .map((q, idx) => {
                      const isSuccess = q.status === 'SUCCESS';
                      const isFailed = q.status === 'FAILED';
                      return (
                        <div 
                          key={q.query_id || idx} 
                          className="glass-panel" 
                          style={{ 
                            padding: '1.5rem', 
                            border: `1px solid ${isSuccess ? 'rgba(52, 211, 153, 0.2)' : (isFailed ? 'rgba(239, 68, 68, 0.3)' : 'rgba(255,255,255,0.1)')}`,
                            borderLeft: `4px solid ${isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : 'var(--amber)')}`
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                              <span style={{ fontFamily: 'monospace', fontSize: '12px', background: 'rgba(0, 240, 255, 0.1)', color: 'var(--cyan-primary)', padding: '3px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                                {q.schema_name ? `${q.schema_name}.` : ''}{q.table_name}{q.column_name ? `.${q.column_name}` : ''}
                              </span>
                              <span style={{ fontSize: '13px', color: 'white', fontWeight: 'bold' }}>{q.check_name}</span>
                              <span style={{
                                fontSize: '11px',
                                padding: '2px 8px',
                                borderRadius: '10px',
                                fontFamily: 'monospace',
                                fontWeight: 'bold',
                                background: isSuccess ? 'rgba(52, 211, 153, 0.15)' : (isFailed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)'),
                                color: isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : 'var(--amber)')
                              }}>
                                {q.status || 'PENDING'}
                              </span>
                              {q.execution_duration_ms !== null && q.execution_duration_ms !== undefined && (
                                <span style={{ fontSize: '11px', color: '#888', fontFamily: 'monospace' }}>
                                  ⏱️ {q.execution_duration_ms} ms
                                </span>
                              )}
                            </div>

                            <button
                              onClick={() => handleCopySql(q.query_id || idx, q.sql_text)}
                              style={{
                                padding: '6px 12px',
                                background: copiedQueryId === (q.query_id || idx) ? 'var(--emerald)' : 'rgba(255,255,255,0.08)',
                                color: copiedQueryId === (q.query_id || idx) ? 'black' : 'white',
                                border: '1px solid rgba(255,255,255,0.15)',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                fontSize: '12px',
                                fontFamily: 'monospace'
                              }}
                            >
                              {copiedQueryId === (q.query_id || idx) ? '✓ Copied SQL' : '📋 Copy SQL'}
                            </button>
                          </div>

                          <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '10px', lineHeight: '1.4' }}>
                            {q.query_purpose}
                          </p>

                          {/* Formatted SQL Code Block */}
                          <pre style={{
                            margin: 0,
                            padding: '12px',
                            background: 'rgba(0,0,0,0.6)',
                            borderRadius: '6px',
                            color: '#a7f3d0',
                            fontSize: '12px',
                            fontFamily: 'monospace',
                            whiteSpace: 'pre-wrap',
                            overflowX: 'auto',
                            border: '1px solid rgba(255,255,255,0.06)',
                            marginBottom: q.result_summary_json || q.error_message ? '10px' : 0
                          }}>
                            {q.sql_text}
                          </pre>

                          {/* Result Summary Preview if available */}
                          {q.result_summary_json && (
                            <div style={{ marginTop: '10px', padding: '10px', background: 'rgba(0,0,0,0.3)', borderRadius: '4px', fontSize: '12px', fontFamily: 'monospace', color: '#ccc', border: '1px solid rgba(255,255,255,0.04)' }}>
                              <strong style={{ color: 'var(--cyan-primary)' }}>Result Summary: </strong>
                              {typeof q.result_summary_json === 'object' ? JSON.stringify(q.result_summary_json) : q.result_summary_json}
                            </div>
                          )}

                          {/* Error Message if failed */}
                          {q.error_message && (
                            <div style={{ marginTop: '10px', padding: '10px', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '4px', fontSize: '12px', fontFamily: 'monospace', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
                              <strong>Execution Error: </strong>{q.error_message}
                            </div>
                          )}
                        </div>
                      );
                    })}
                </div>
              )}
            </div>
          )}
          
          {/* --- CDM VIEW --- */}
          {activeTab === 'CDM' && analysis?.cdm && (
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
          {activeTab === 'LDM' && analysis?.ldm && (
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
            </div>
          )}

          {/* --- PDM VIEW --- */}
          {activeTab === 'PDM' && analysis?.pdm && (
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
                                 <td style={{ padding: '8px', color: col.keyType?.includes('Surrogate') ? 'var(--amber)' : 'white' }}>{col.name}</td>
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
                                 <td style={{ padding: '8px', color: col.keyType?.includes('Foreign Key') ? 'var(--amber)' : (col.keyType?.includes('Measure') ? 'var(--emerald)' : 'white') }}>{col.name}</td>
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

          {/* --- GOVERNANCE & FINDINGS VIEW --- */}
          {activeTab === 'GOVERNANCE' && (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
                <div>
                  <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>PHASE 2.4: DATA MODEL GOVERNANCE</span>
                  <h2 style={{ fontSize: '1.8rem', color: 'white', marginTop: '4px' }}>Validation Findings & Human Governance</h2>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '4px' }}>
                    Deterministic evaluation findings requiring review, interpretation, or authorized decision. AI recommends; human data architects decide.
                  </p>
                </div>

                {/* DMR Approval Button / Status */}
                {dmrReadiness && (
                  <div>
                    {dmrReadiness.is_already_approved ? (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', background: 'rgba(16, 185, 129, 0.15)', border: '1px solid #10b981', borderRadius: '8px' }}>
                        <span style={{ color: '#10b981', fontWeight: 'bold', fontSize: '13px' }}>✓ Approved & Locked (v{dmrReadiness.model_version})</span>
                      </div>
                    ) : dmrReadiness.can_approve ? (
                      <button
                        onClick={() => setShowApprovalModal(true)}
                        style={{
                          background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                          color: '#fff',
                          padding: '10px 22px',
                          borderRadius: '8px',
                          fontWeight: 'bold',
                          fontSize: '14px',
                          border: 'none',
                          cursor: 'pointer',
                          boxShadow: '0 0 15px rgba(16, 185, 129, 0.4)'
                        }}
                      >
                        ✓ Approve & Lock Data Model
                      </button>
                    ) : (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', background: 'rgba(245, 158, 11, 0.15)', border: '1px solid rgba(245, 158, 11, 0.4)', borderRadius: '8px' }}>
                        <span style={{ color: '#f59e0b', fontSize: '12px', fontWeight: '500' }}>
                          {dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? '🔄 Revalidation Required' : '⚠️ Decisions Required'}
                        </span>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Readiness Banner if blocked */}
              {dmrReadiness && !dmrReadiness.is_already_approved && !dmrReadiness.can_approve && (
                <div style={{
                  padding: '1rem 1.5rem',
                  marginBottom: '1.5rem',
                  borderRadius: '8px',
                  background: dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? 'rgba(168, 85, 247, 0.1)' : 'rgba(245, 158, 11, 0.1)',
                  border: `1px solid ${dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? 'rgba(168, 85, 247, 0.3)' : 'rgba(245, 158, 11, 0.3)'}`
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                    <span style={{ fontSize: '16px' }}>{dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? '🔄' : '⚠️'}</span>
                    <strong style={{ color: dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? '#a855f7' : '#f59e0b', fontSize: '14px' }}>
                      {dmrReadiness.readiness_status === 'REVALIDATION_REQUIRED' ? 'Model Revalidation Required' : 'Approval Blocked: Pending Governance Decisions'}
                    </strong>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '1.25rem', color: '#ccc', fontSize: '13px', lineHeight: '1.5' }}>
                    {dmrReadiness.blocking_reasons?.map((reason, idx) => (
                      <li key={idx}>{reason}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Metric Summary Cards */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '1rem', marginBottom: '2rem' }}>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(255,255,255,0.08)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Total Findings</div>
                  <div style={{ fontSize: '1.8rem', color: 'white', fontWeight: 'bold', marginTop: '4px' }}>{dmrFindings.length}</div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(239, 68, 68, 0.3)', background: 'rgba(239, 68, 68, 0.05)' }}>
                  <div style={{ fontSize: '11px', color: '#ef4444', textTransform: 'uppercase' }}>High Severity</div>
                  <div style={{ fontSize: '1.8rem', color: '#ef4444', fontWeight: 'bold', marginTop: '4px' }}>
                    {dmrFindings.filter(f => f.severity === 'HIGH').length}
                  </div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(245, 158, 11, 0.3)', background: 'rgba(245, 158, 11, 0.05)' }}>
                  <div style={{ fontSize: '11px', color: '#f59e0b', textTransform: 'uppercase' }}>Medium Severity</div>
                  <div style={{ fontSize: '1.8rem', color: '#f59e0b', fontWeight: 'bold', marginTop: '4px' }}>
                    {dmrFindings.filter(f => f.severity === 'MEDIUM').length}
                  </div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(14, 165, 233, 0.3)', background: 'rgba(14, 165, 233, 0.05)' }}>
                  <div style={{ fontSize: '11px', color: '#0ea5e9', textTransform: 'uppercase' }}>Low Severity</div>
                  <div style={{ fontSize: '1.8rem', color: '#0ea5e9', fontWeight: 'bold', marginTop: '4px' }}>
                    {dmrFindings.filter(f => f.severity === 'LOW').length}
                  </div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(168, 85, 247, 0.3)', background: 'rgba(168, 85, 247, 0.05)' }}>
                  <div style={{ fontSize: '11px', color: '#a855f7', textTransform: 'uppercase' }}>Decisions Required</div>
                  <div style={{ fontSize: '1.8rem', color: '#a855f7', fontWeight: 'bold', marginTop: '4px' }}>
                    {dmrFindings.filter(f => f.status === 'DECISION_REQUIRED').length}
                  </div>
                </div>
                <div className="glass-panel" style={{ padding: '1.25rem', textAlign: 'center', border: '1px solid rgba(16, 185, 129, 0.3)', background: 'rgba(16, 185, 129, 0.05)' }}>
                  <div style={{ fontSize: '11px', color: '#10b981', textTransform: 'uppercase' }}>Resolved</div>
                  <div style={{ fontSize: '1.8rem', color: '#10b981', fontWeight: 'bold', marginTop: '4px' }}>
                    {dmrFindings.filter(f => f.status === 'RESOLVED').length}
                  </div>
                </div>
              </div>

              {/* Findings List */}
              {dmrFindings.length === 0 ? (
                <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
                  <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>✓</div>
                  <h3 style={{ color: 'white', marginBottom: '8px' }}>No Validation Findings</h3>
                  <p>Execute Data Model Validation to discover architectural gaps, requirement misalignments, or source feasibility limitations.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                  {dmrFindings.map((finding) => (
                    <div 
                      key={finding.finding_id} 
                      className="glass-panel" 
                      style={{ 
                        padding: '1.75rem', 
                        border: finding.severity === 'HIGH' ? '1px solid rgba(239, 68, 68, 0.4)' : (finding.severity === 'MEDIUM' ? '1px solid rgba(245, 158, 11, 0.4)' : '1px solid rgba(255,255,255,0.1)'),
                        background: 'rgba(15, 23, 42, 0.6)'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1rem' }}>
                        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                          <span style={{ 
                            background: finding.severity === 'HIGH' ? '#ef4444' : (finding.severity === 'MEDIUM' ? '#f59e0b' : '#0ea5e9'),
                            color: 'white',
                            fontSize: '11px',
                            fontWeight: 'bold',
                            padding: '3px 8px',
                            borderRadius: '4px'
                          }}>
                            {finding.severity}
                          </span>
                          <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px' }}>
                            {finding.validation_check_id || finding.assessment_area}
                          </span>
                          {finding.model_version && (
                            <span style={{ color: 'var(--text-secondary)', fontFamily: 'monospace', fontSize: '12px' }}>
                              • v{finding.model_version}
                            </span>
                          )}
                        </div>
                        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                          <span style={{ 
                            fontSize: '11px', 
                            fontFamily: 'monospace',
                            padding: '3px 8px', 
                            borderRadius: '4px',
                            background: finding.status === 'RESOLVED' ? 'rgba(16, 185, 129, 0.2)' : (finding.status === 'DECISION_REQUIRED' ? 'rgba(168, 85, 247, 0.2)' : 'rgba(255,255,255,0.1)'),
                            color: finding.status === 'RESOLVED' ? '#10b981' : (finding.status === 'DECISION_REQUIRED' ? '#a855f7' : 'white'),
                            border: `1px solid ${finding.status === 'RESOLVED' ? '#10b981' : (finding.status === 'DECISION_REQUIRED' ? '#a855f7' : 'rgba(255,255,255,0.2)')}`
                          }}>
                            {finding.status}
                          </span>
                          <button
                            onClick={() => {
                              setSelectedFindingForDecision(finding);
                              setDecisionForm({
                                decision_type: finding.decision?.decision_type || 'ACCEPT',
                                rationale: finding.decision?.rationale || '',
                                user_clarification: finding.decision?.user_clarification || '',
                                revalidation_required: finding.decision?.revalidation_required || false
                              });
                            }}
                            style={{
                              padding: '5px 12px',
                              background: 'rgba(0, 240, 255, 0.1)',
                              border: '1px solid var(--cyan-primary)',
                              borderRadius: '4px',
                              color: 'var(--cyan-primary)',
                              fontSize: '12px',
                              cursor: 'pointer',
                              fontFamily: 'monospace'
                            }}
                          >
                            {finding.decision ? 'Edit Decision' : 'Review / Decide'}
                          </button>
                        </div>
                      </div>

                      <h3 style={{ fontSize: '1.2rem', color: 'white', marginBottom: '8px' }}>{finding.title}</h3>
                      <p style={{ color: '#cbd5e1', fontSize: '14px', lineHeight: '1.6', marginBottom: '1.25rem' }}>
                        {finding.description || finding.finding_text}
                      </p>

                      {/* Affected Elements */}
                      {finding.model_element && (
                        <div style={{ marginBottom: '1rem', fontSize: '12px', color: 'var(--text-secondary)', fontFamily: 'monospace' }}>
                          <span style={{ color: '#94a3b8' }}>AFFECTED MODEL ELEMENT:</span>{' '}
                          <span style={{ color: 'var(--cyan-primary)' }}>{finding.model_element}</span>{' '}
                          ({finding.model_element_type || 'ENTITY'})
                        </div>
                      )}

                      {/* Interpretation & Clarification Callouts */}
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem' }}>
                        <div style={{ background: 'rgba(14, 165, 233, 0.08)', border: '1px solid rgba(14, 165, 233, 0.25)', borderRadius: '6px', padding: '12px' }}>
                          <div style={{ fontSize: '11px', color: '#38bdf8', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '4px' }}>
                            BlueprintIQ Assessment Interpretation
                          </div>
                          <p style={{ fontSize: '13px', color: '#e0f2fe', margin: 0, lineHeight: '1.5' }}>
                            {finding.interpretation || "Finding requires architectural verification against approved requirements and source metadata."}
                          </p>
                        </div>

                        {finding.clarification_question && (
                          <div style={{ background: 'rgba(168, 85, 247, 0.08)', border: '1px solid rgba(168, 85, 247, 0.25)', borderRadius: '6px', padding: '12px' }}>
                            <div style={{ fontSize: '11px', color: '#c084fc', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '4px' }}>
                              User Decision Required
                            </div>
                            <p style={{ fontSize: '13px', color: '#f3e8ff', margin: 0, lineHeight: '1.5' }}>
                              {finding.clarification_question}
                            </p>
                          </div>
                        )}
                      </div>

                      {/* Evidence List */}
                      {finding.evidence && finding.evidence.length > 0 && (
                        <div style={{ marginTop: '1rem', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '1rem' }}>
                          <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '8px' }}>Supporting Evidence:</div>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                            {finding.evidence.map((ev, idx) => (
                              <div key={idx} style={{ fontSize: '12px', color: '#94a3b8', background: 'rgba(0,0,0,0.3)', padding: '8px 12px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace' }}>
                                <span><strong style={{ color: '#38bdf8' }}>[{ev.evidence_type}]</strong> {ev.source_location}: "{ev.evidence_text}"</span>
                                <span style={{ color: '#64748b' }}>{ev.classification}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Active Decision Display */}
                      {finding.decision && (
                        <div style={{ marginTop: '1.25rem', background: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '6px', padding: '12px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                            <span style={{ color: '#10b981', fontWeight: 'bold', fontSize: '12px' }}>
                              Active Decision: {finding.decision.decision_type} (v{finding.decision.version})
                            </span>
                            <span style={{ color: '#6ee7b7', fontSize: '11px', fontFamily: 'monospace' }}>
                              By {finding.decision.actor} • {finding.decision.decided_at?.split('T')[0]}
                            </span>
                          </div>
                          {finding.decision.rationale && (
                            <p style={{ fontSize: '13px', color: '#d1fae5', margin: '4px 0', lineHeight: '1.4' }}>
                              <strong>Rationale:</strong> {finding.decision.rationale}
                            </p>
                          )}
                          {finding.decision.revalidation_required && (
                            <div style={{ color: '#f59e0b', fontSize: '11px', fontWeight: 'bold', marginTop: '4px' }}>
                              ⚠ Revalidation Required: This decision alters validation assumptions and will be tested in subsequent revalidation runs.
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* --- DECISION RECORDING MODAL --- */}
          {selectedFindingForDecision && (
            <div style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: 'rgba(0,0,0,0.85)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              padding: '1rem'
            }}>
              <div className="glass-panel" style={{ width: '650px', maxHeight: '90vh', overflowY: 'auto', padding: '2rem', border: '1px solid var(--cyan-primary)', background: '#090d16' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '1rem' }}>
                  <div>
                    <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '11px' }}>GOVERNANCE DECISION</span>
                    <h3 style={{ fontSize: '1.3rem', color: 'white', marginTop: '2px' }}>Record Architectural Decision</h3>
                  </div>
                  <button 
                    onClick={() => setSelectedFindingForDecision(null)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', fontSize: '18px', cursor: 'pointer' }}
                  >
                    ✕
                  </button>
                </div>

                <div style={{ marginBottom: '1.25rem', background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ color: '#38bdf8', fontSize: '13px', fontWeight: 'bold' }}>{selectedFindingForDecision.title}</div>
                  <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>{selectedFindingForDecision.description}</div>
                </div>

                <div style={{ marginBottom: '1.25rem' }}>
                  <label style={{ display: 'block', color: 'white', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px' }}>
                    Decision Action *
                  </label>
                  <select
                    value={decisionForm.decision_type}
                    onChange={(e) => setDecisionForm({ ...decisionForm, decision_type: e.target.value })}
                    style={{ width: '100%', padding: '10px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                  >
                    <option value="ACCEPT">ACCEPT (Acknowledge & Confirm Finding)</option>
                    <option value="REJECT">REJECT (Reject Model Gap as Non-Applicable)</option>
                    <option value="EXCEPTION">EXCEPTION (Authorize Exception with Rationale)</option>
                    <option value="CLARIFY">CLARIFY (Provide User Clarification on Ambiguity)</option>
                    <option value="CORRECT_MODEL">CORRECT_MODEL (Flag Model for Versioned Resubmission)</option>
                  </select>
                </div>

                <div style={{ marginBottom: '1.25rem' }}>
                  <label style={{ display: 'block', color: 'white', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px' }}>
                    Architectural Rationale / Justification *
                  </label>
                  <textarea
                    rows={3}
                    placeholder="Document the architectural reasoning, business justification, or accepted trade-off..."
                    value={decisionForm.rationale}
                    onChange={(e) => setDecisionForm({ ...decisionForm, rationale: e.target.value })}
                    style={{ width: '100%', padding: '10px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: 'white', fontSize: '13px' }}
                  />
                </div>

                <div style={{ marginBottom: '1.25rem' }}>
                  <label style={{ display: 'block', color: 'white', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px' }}>
                    User Clarification (Optional)
                  </label>
                  <input
                    type="text"
                    placeholder="Additional context or requirement clarification..."
                    value={decisionForm.user_clarification}
                    onChange={(e) => setDecisionForm({ ...decisionForm, user_clarification: e.target.value })}
                    style={{ width: '100%', padding: '10px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: 'white', fontSize: '13px' }}
                  />
                </div>

                <div style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <input
                    type="checkbox"
                    id="reval_check"
                    checked={decisionForm.revalidation_required || decisionForm.decision_type === 'CORRECT_MODEL'}
                    onChange={(e) => setDecisionForm({ ...decisionForm, revalidation_required: e.target.checked })}
                  />
                  <label htmlFor="reval_check" style={{ color: '#e2e8f0', fontSize: '13px', cursor: 'pointer' }}>
                    Mark Revalidation Required (flag that this decision requires model revalidation)
                  </label>
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
                  <button
                    onClick={() => setSelectedFindingForDecision(null)}
                    style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleRecordDMRDecision}
                    disabled={isSubmittingDecision}
                    style={{ padding: '8px 20px', background: 'var(--cyan-primary)', border: 'none', borderRadius: '6px', color: '#000', fontWeight: 'bold', cursor: 'pointer' }}
                  >
                    {isSubmittingDecision ? 'Recording...' : 'Record Decision'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Explicit Data Model Approval Modal */}
          {showApprovalModal && dmrReadiness && (
            <div style={{
              position: 'fixed',
              top: 0, left: 0, right: 0, bottom: 0,
              background: 'rgba(0,0,0,0.85)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              backdropFilter: 'blur(6px)'
            }}>
              <div className="glass-panel" style={{ width: '650px', maxHeight: '90vh', overflowY: 'auto', padding: '2.5rem', background: '#0d1527', border: '1px solid #10b981', borderRadius: '12px', boxShadow: '0 0 40px rgba(16, 185, 129, 0.3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '1rem' }}>
                  <div>
                    <span style={{ color: '#10b981', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>FORMAL GOVERNANCE APPROVAL</span>
                    <h3 style={{ color: 'white', fontSize: '1.5rem', marginTop: '4px' }}>Approve & Lock Data Model</h3>
                  </div>
                  <button 
                    onClick={() => setShowApprovalModal(false)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', fontSize: '20px', cursor: 'pointer' }}
                  >
                    ✕
                  </button>
                </div>

                <p style={{ color: '#cbd5e1', fontSize: '14px', lineHeight: '1.6', marginBottom: '1.5rem' }}>
                  You are performing an explicit, conscious user approval for the canonical data model. This action will create an immutable <strong>VALIDATED_DATA_MODEL</strong> context, lock the Data Model Review phase, and advance the project to <strong>Mapping Validation</strong>.
                </p>

                {/* Exact Version Binding Summary */}
                <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '1.25rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)', marginBottom: '1.5rem', fontSize: '13px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                  <div>
                    <span style={{ color: '#888' }}>Model Name:</span>
                    <div style={{ color: 'white', fontWeight: 'bold' }}>{dmrReadiness.model_name}</div>
                  </div>
                  <div>
                    <span style={{ color: '#888' }}>Model Version:</span>
                    <div style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontWeight: 'bold' }}>v{dmrReadiness.model_version}</div>
                  </div>
                  <div>
                    <span style={{ color: '#888' }}>Validation Run:</span>
                    <div style={{ color: 'white', fontFamily: 'monospace' }}>{dmrReadiness.validation_run_id}</div>
                  </div>
                  <div>
                    <span style={{ color: '#888' }}>Entities / Rel:</span>
                    <div style={{ color: 'white' }}>{dmrReadiness.entities_count} entities / {dmrReadiness.relationships_count} rels</div>
                  </div>
                  <div>
                    <span style={{ color: '#888' }}>Governed Findings:</span>
                    <div style={{ color: '#10b981' }}>{dmrReadiness.resolved_findings_count} Resolved / {dmrReadiness.exceptions_count} Exceptions</div>
                  </div>
                  <div>
                    <span style={{ color: '#888' }}>Upstream Context:</span>
                    <div style={{ color: 'white' }}>BA v{dmrReadiness.context_versions?.business_context_version || 1} • SSA v{dmrReadiness.context_versions?.source_context_version || 1}</div>
                  </div>
                </div>

                <div style={{ marginBottom: '1.25rem' }}>
                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px', textTransform: 'uppercase' }}>
                    Approving Architect / Actor
                  </label>
                  <input
                    type="text"
                    value={approvalActor}
                    onChange={(e) => setApprovalActor(e.target.value)}
                    style={{ width: '100%', padding: '10px 12px', background: '#090d16', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                  />
                </div>

                <div style={{ marginBottom: '1.5rem' }}>
                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px', textTransform: 'uppercase' }}>
                    Approval Rationale / Sign-off Comments (Optional)
                  </label>
                  <textarea
                    rows={3}
                    value={approvalComment}
                    onChange={(e) => setApprovalComment(e.target.value)}
                    placeholder="Document architectural justification, standards alignment, or governance notes..."
                    style={{ width: '100%', padding: '10px 12px', background: '#090d16', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: 'white', fontSize: '14px', resize: 'vertical' }}
                  />
                </div>

                {/* Explicit Conscious Confirmation Checkbox */}
                <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-start', padding: '1rem', background: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', marginBottom: '1.5rem' }}>
                  <input
                    type="checkbox"
                    id="confirm_approval_check"
                    checked={approvalConfirmed}
                    onChange={(e) => setApprovalConfirmed(e.target.checked)}
                    style={{ marginTop: '3px', cursor: 'pointer' }}
                  />
                  <label htmlFor="confirm_approval_check" style={{ color: '#e2e8f0', fontSize: '13px', cursor: 'pointer', lineHeight: '1.4' }}>
                    <strong>I consciously approve this specific data model version (v{dmrReadiness.model_version})</strong> based on the displayed validation results and governed decisions. I understand that this model is now locked and will serve as authoritative truth for downstream mapping validation.
                  </label>
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
                  <button
                    onClick={() => setShowApprovalModal(false)}
                    style={{ padding: '10px 18px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleApproveDataModel}
                    disabled={isApprovingModel || !approvalConfirmed}
                    style={{
                      padding: '10px 24px',
                      background: approvalConfirmed ? 'linear-gradient(135deg, #10b981 0%, #059669 100%)' : 'rgba(255,255,255,0.1)',
                      border: 'none',
                      borderRadius: '6px',
                      color: approvalConfirmed ? '#fff' : '#64748b',
                      fontWeight: 'bold',
                      cursor: approvalConfirmed ? 'pointer' : 'not-allowed',
                      boxShadow: approvalConfirmed ? '0 0 15px rgba(16, 185, 129, 0.4)' : 'none'
                    }}
                  >
                    {isApprovingModel ? 'Locking & Approving...' : 'Confirm & Lock Data Model'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* --- INSIGHTS VIEW --- */}
          {activeTab === 'INSIGHTS' && analysis?.modelingDecisions && (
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
                      {(analysis.risks || []).map((risk, i) => (
                        <div key={i} style={{ padding: '12px', background: 'rgba(251, 113, 133, 0.1)', border: '1px solid rgba(251, 113, 133, 0.3)', borderRadius: '6px', color: '#fb7185', fontSize: '14px' }}>
                          {risk}
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h3 style={{ fontSize: '1.5rem', color: 'var(--emerald)', fontFamily: 'monospace', marginBottom: '1.5rem' }}>Recommendations</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      {(analysis.recommendations || []).map((rec, i) => (
                        <div key={i} style={{ padding: '12px', background: 'rgba(52, 211, 153, 0.1)', border: '1px solid rgba(52, 211, 153, 0.3)', borderRadius: '6px', color: 'var(--emerald)', fontSize: '14px' }}>
                          {rec}
                        </div>
                      ))}
                    </div>
                  </div>
               </div>
            </div>
          )}
          
        </div>
      </div>
    </div>
  );
};

export default DataModelingReview;
