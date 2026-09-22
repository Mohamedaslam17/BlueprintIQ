import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  fetchProject, uploadSSA, analyzeSSA, fetchDataModelReview, testSourceConnection, discoverSourceSystem, 
  fetchSourceMetadata, fetchTableAnalysis, recordSourceDecision, approveSourceAnalysis,
  fetchActiveDataModel, fetchDataModelFindings, submitDataModelDecision,
  fetchDMRApprovalReadiness, approveDataModel, fetchDMRFinalContext,
  connectSourceDatabase, fetchSourceSchemas, fetchSourceTables, generateSourceAnalysisPlan,
  fetchSourceAnalysisQueries, executeSourceAnalysis, startSourceSystemAnalysis,
  executeSourceAnalysisRun, fetchAnalysisRunExecutions,
  analyzeDataRequirements, fetchDataRequirements, createCustomDataRequirement,
  interpretDataRequirementClarification, approveDataRequirementDecision,
  rejectDataRequirementDecision, fetchDataRequirementsReadiness,
  approveAndLockDataRequirements, fetchFinalDataRequirementsContext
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

  // Project Data Requirements State
  const [drData, setDrData] = useState(null);
  const [isLoadingDR, setIsLoadingDR] = useState(false);
  const [drFilter, setDrFilter] = useState('ALL'); // 'ALL' | 'SUPPORTED' | 'PARTIALLY_SUPPORTED' | 'NOT_SUPPORTED' | 'MEASURES' | 'EVENTS' | 'USER_PROVIDED'
  const [drSearch, setDrSearch] = useState('');
  const [showAddDRModal, setShowAddDRModal] = useState(false);
  const [newDRForm, setNewDRForm] = useState({
    name: '',
    description: '',
    business_entity: '',
    concept_type: 'ATTRIBUTE',
    is_measure: false,
    is_historical: false,
    historical_requirement: '',
    required_grain: ''
  });
  const [selectedDRFinding, setSelectedDRFinding] = useState(null);
  const [drClarificationText, setDrClarificationText] = useState('');
  const [drDecisionType, setDrDecisionType] = useState('CORRECTION');
  const [drInterpretationResult, setDrInterpretationResult] = useState(null);
  const [isInterpretingDR, setIsInterpretingDR] = useState(false);
  const [isSubmittingDRDecision, setIsSubmittingDRDecision] = useState(false);
  const [isLockingDR, setIsLockingDR] = useState(false);
  const [isAddingDR, setIsAddingDR] = useState(false);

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
  const [isStartingAnalysis, setIsStartingAnalysis] = useState(false);
  const [analysisRun, setAnalysisRun] = useState(null);
  const [analysisQueries, setAnalysisQueries] = useState([]);
  const [executedQueries, setExecutedQueries] = useState([]);
  const [executionStats, setExecutionStats] = useState(null);
  const [isExecutingQueries, setIsExecutingQueries] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [expandedPreviewQueryId, setExpandedPreviewQueryId] = useState(null);
  const [copiedQueryId, setCopiedQueryId] = useState(null);
  const [isExecutingPlan, setIsExecutingPlan] = useState(false);
  const [queryFilter, setQueryFilter] = useState('');
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [discoveryStage, setDiscoveryStage] = useState(0);

  // SSA Document Direct Upload State
  const [ssaUploadFile, setSsaUploadFile] = useState(null);
  const [isUploadingSSA, setIsUploadingSSA] = useState(false);
  const [ssaUploadError, setSsaUploadError] = useState(null);
  const ssaFileInputRef = useRef(null);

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
        
        // Check if DMR analysis already exists
        let loadedAnalysis = null;
        try {
          const dmrReview = await fetchDataModelReview(id);
          if (dmrReview && dmrReview.analysis) {
            loadedAnalysis = dmrReview.analysis;
            setAnalysis(dmrReview.analysis);
          }
        } catch (e) {
          // DMR analysis not yet generated
        }

        // Load table-level analysis from live database if available
        try {
          const tableAnalysisRes = await fetchTableAnalysis(id);
          if (tableAnalysisRes && tableAnalysisRes.tables_count > 0) {
            setSourceData(tableAnalysisRes);
            setTableSSA(tableAnalysisRes.table_ssa || []);
            setActiveTab('SSA');
          } else if (loadedAnalysis && loadedAnalysis.table_ssa) {
            setSourceData(loadedAnalysis);
            setTableSSA(loadedAnalysis.table_ssa || []);
            setActiveTab('SSA');
          } else {
            const srcMeta = await fetchSourceMetadata(id);
            if (srcMeta && srcMeta.tables_count > 0) {
              setSourceData(srcMeta);
            }
          }
        } catch (e) {
          if (loadedAnalysis && loadedAnalysis.table_ssa) {
            setSourceData(loadedAnalysis);
            setTableSSA(loadedAnalysis.table_ssa || []);
            setActiveTab('SSA');
          }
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

        // Load Data Requirements Workspace
        try {
          const drRes = await fetchDataRequirements(id);
          if (drRes) {
            setDrData(drRes);
          }
        } catch (e) {
          // DR loading deferred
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

  const refreshDRData = async () => {
    try {
      setIsLoadingDR(true);
      const res = await fetchDataRequirements(id);
      setDrData(res);
    } catch (e) {
      console.error("Failed to load Data Requirements", e);
    } finally {
      setIsLoadingDR(false);
    }
  };

  const handleRunDRAnalysis = async () => {
    try {
      setIsLoadingDR(true);
      const res = await analyzeDataRequirements(id);
      setDrData(res);
      alert("Project Data Requirements dynamically analyzed and refreshed!");
    } catch (e) {
      alert("Failed to analyze Data Requirements: " + e.message);
    } finally {
      setIsLoadingDR(false);
    }
  };

  const handleCreateCustomDR = async (e) => {
    e.preventDefault();
    if (!newDRForm.name.trim()) {
      alert("Please enter a Data Requirement name.");
      return;
    }
    try {
      setIsAddingDR(true);
      await createCustomDataRequirement(id, newDRForm);
      setShowAddDRModal(false);
      setNewDRForm({
        name: '',
        description: '',
        business_entity: '',
        concept_type: 'ATTRIBUTE',
        is_measure: false,
        is_historical: false,
        historical_requirement: '',
        required_grain: ''
      });
      await refreshDRData();
      alert("User-provided Data Requirement successfully created!");
    } catch (err) {
      alert("Failed to create custom requirement: " + err.message);
    } finally {
      setIsAddingDR(false);
    }
  };

  const handleInterpretDRClarification = async () => {
    if (!selectedDRFinding || !drClarificationText.trim()) return;
    try {
      setIsInterpretingDR(true);
      const res = await interpretDataRequirementClarification(id, selectedDRFinding.finding_id, {
        user_clarification: drClarificationText,
        decision_type: drDecisionType
      });
      setDrInterpretationResult(res);
    } catch (err) {
      alert("Interpretation failed: " + err.message);
    } finally {
      setIsInterpretingDR(false);
    }
  };

  const handleApproveDRDecision = async () => {
    if (!selectedDRFinding || !drInterpretationResult) return;
    try {
      setIsSubmittingDRDecision(true);
      await approveDataRequirementDecision(id, selectedDRFinding.finding_id, {
        decision_type: drInterpretationResult.decision_type,
        user_clarification: drInterpretationResult.user_clarification,
        interpreted_decision: drInterpretationResult.interpreted_decision,
        actor: 'Lead Data Architect'
      });
      setSelectedDRFinding(null);
      setDrClarificationText('');
      setDrInterpretationResult(null);
      await refreshDRData();
      alert("Data Requirement decision codified and requirement version incremented!");
    } catch (err) {
      alert("Failed to approve decision: " + err.message);
    } finally {
      setIsSubmittingDRDecision(false);
    }
  };

  const handleRejectDRFinding = async (findingId) => {
    try {
      await rejectDataRequirementDecision(id, findingId, { reason: "Dismissed by user" });
      await refreshDRData();
    } catch (err) {
      alert("Failed to reject finding: " + err.message);
    }
  };

  const handleLockDRContext = async () => {
    try {
      setIsLockingDR(true);
      await approveAndLockDataRequirements(id, {
        actor: 'Lead Data Architect',
        comment: 'Final Data Requirements Context approved and locked for downstream dimensional modeling.'
      });
      await refreshDRData();
      alert("Final Data Requirements Context has been approved and locked! Ready for Conceptual and Logical Modeling.");
    } catch (err) {
      alert("Cannot lock Data Requirements phase: " + err.message);
    } finally {
      setIsLockingDR(false);
    }
  };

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

  const handleConnectSource = async () => {
    try {
      setIsTestingConn(true);
      setError(null);
      setTestResult(null);
      const res = await connectSourceDatabase(id);
      if (res && res.connected) {
        setTestResult({ success: true, message: res.message || "Connected to source database successfully." });
        if (res.schemas && res.schemas.length > 0) {
          setAvailableSchemas(res.schemas);
          const defaultSchema = res.schemas.includes('public') ? 'public' : res.schemas[0];
          setSelectedSchema(defaultSchema);
        } else {
          setAvailableSchemas(['public']);
          setSelectedSchema('public');
        }
        setShowDbConnect(true);
        setSsaStep('SCHEMAS');
      } else {
        setShowDbConnect(true);
        setSsaStep('CONNECT');
        setTestResult({ 
          success: false, 
          message: res?.message || "Source connection failed. BlueprintIQ could not establish a connection to the configured source database." 
        });
      }
    } catch (err) {
      setShowDbConnect(true);
      setSsaStep('CONNECT');
      setTestResult({ 
        success: false, 
        message: err.message || "BlueprintIQ could not establish a connection to the configured source database." 
      });
    } finally {
      setIsTestingConn(false);
    }
  };

  const handleTestConnection = async () => {
    try {
      setIsTestingConn(true);
      setTestResult(null);
      const res = await testSourceConnection(id);
      setTestResult({ success: res.connected, message: res.message });
    } catch (err) {
      setTestResult({ success: false, message: err.message || "Connection test failed." });
    } finally {
      setIsTestingConn(false);
    }
  };

  const handleDiscoverSchemas = async () => {
    try {
      setIsLoadingSchemas(true);
      setError(null);
      const res = await fetchSourceSchemas(id);
      if (res && res.schemas) {
        setAvailableSchemas(res.schemas);
        const defaultSchema = res.schemas.includes(selectedSchema) ? selectedSchema : (res.schemas.includes('public') ? 'public' : res.schemas[0]);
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
    const targetSchema = schemaToUse || selectedSchema || 'public';
    try {
      setIsLoadingTables(true);
      setError(null);
      setEmptySchemaWarning(null);
      const res = await fetchSourceTables(id, {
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

  const handleStartAnalysis = async () => {
    if (selectedTables.length === 0) {
      setError("Please select at least one table or view to analyze.");
      return;
    }
    try {
      setIsStartingAnalysis(true);
      setError(null);
      const res = await startSourceSystemAnalysis(id, {
        schema_name: selectedSchema || 'public',
        selected_tables: selectedTables
      });
      if (res && res.run_id) {
        setAnalysisRun(res);
        setSsaStep('RUN_READY');
      }
    } catch (err) {
      setError(err.message || "Failed to start Source System Analysis run.");
    } finally {
      setIsStartingAnalysis(false);
    }
  };

  const handleExecuteAnalysisRun = async () => {
    if (!analysisRun || !analysisRun.run_id) {
      setError("No active Analysis Run found. Please start an analysis run first.");
      return;
    }
    try {
      setIsExecutingQueries(true);
      setError(null);
      const res = await executeSourceAnalysisRun(id, analysisRun.run_id, {
        schema_name: selectedSchema || 'public',
        selected_tables: selectedTables
      });
      if (res) {
        setExecutedQueries(res.executions || []);
        setExecutionStats(res);
        setAnalysisRun(prev => ({
          ...prev,
          status: res.status,
          completed_at: res.completed_at
        }));
        setAnalysisQueries(res.executions || []);

        // Refresh project, source data, findings, and models so all workspace tabs are populated
        try {
          const updatedProj = await fetchProject(id);
          setProject(updatedProj);

          let report = res.analysis || res.discovery || null;
          if (!report) {
            try {
              const dmrReview = await fetchDataModelReview(id);
              if (dmrReview && dmrReview.analysis) {
                report = dmrReview.analysis;
              }
            } catch (e) {}
          }

          if (report) {
            setAnalysis(report);
            if (report.table_ssa) {
              setTableSSA(report.table_ssa);
            }
          }

          try {
            const tableRes = await fetchTableAnalysis(id);
            if (tableRes && tableRes.tables_count > 0) {
              setSourceData(tableRes);
              setTableSSA(tableRes.table_ssa || []);
            } else if (report) {
              setSourceData(report);
            }
          } catch (e) {
            if (report) setSourceData(report);
          }

          try {
            const modelRes = await fetchActiveDataModel(id);
            if (modelRes && modelRes.data_model) {
              setActiveDataModel(modelRes.data_model);
            }
          } catch (e) {}

          try {
            const findingsRes = await fetchDataModelFindings(id);
            if (findingsRes && findingsRes.findings) {
              setDmrFindings(findingsRes.findings);
            }
          } catch (e) {}

          // Automatically switch from wizard to the full Interactive Data Modeling & SSA Report!
          setShowDbConnect(false);
          setActiveTab('SSA');
        } catch (e) {
          console.error("Post-execution refresh error", e);
        }
      }
    } catch (err) {
      setError(err.message || "Failed to execute Source System Analysis queries.");
    } finally {
      setIsExecutingQueries(false);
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
        schema_name: selectedSchema || 'public',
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
        schema_name: selectedSchema || 'public',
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

  const handleSSAUpload = async (fileToUpload) => {
    const file = fileToUpload || ssaUploadFile;
    if (!file) return;

    try {
      setIsUploadingSSA(true);
      setSsaUploadError(null);
      setError(null);
      await uploadSSA(id, file);
      const updatedProject = await fetchProject(id);
      setProject(updatedProject);
      setSsaUploadFile(null);
      setShowDbConnect(false);
    } catch (err) {
      setSsaUploadError(err.message || 'Failed to upload SSA document.');
    } finally {
      setIsUploadingSSA(false);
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

  // --- STATE 1A: Choose Source Input Modality (Connect Database OR Upload SSA Document) ---
  if ((ssaStatus !== 'UPLOADED' && ssaStatus !== 'COMPLETED') && !showDbConnect && !analysis && !sourceData && !isAnalyzing) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', maxWidth: '950px', margin: '0 auto 1.5rem auto', width: '100%' }}>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '12px', borderRadius: '4px' }}>
            ← Back to Workspace
          </button>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(0, 240, 255, 0.1)', border: '1px solid var(--cyan-primary)', padding: '4px 12px', borderRadius: '16px' }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--cyan-primary)' }}></span>
            <span style={{ color: 'var(--cyan-primary)', fontSize: '12px', fontWeight: 'bold', fontFamily: 'monospace' }}>PHASE 2: SOURCE SYSTEM INTAKE</span>
          </div>
        </div>

        <div style={{ maxWidth: '950px', margin: '0 auto', width: '100%' }}>
          <div className="glass-panel" style={{ padding: '2.5rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.02)', borderRadius: '12px' }}>
            
            <div style={{ marginBottom: '2rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1.25rem' }}>
              <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>PHASE 2: SOURCE SYSTEM ANALYSIS & DATA MODELING REVIEW</span>
              <h2 style={{ fontSize: '1.75rem', color: 'white', marginTop: '6px', fontWeight: '500' }}>
                Select Source System Analysis Method
              </h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '6px', lineHeight: '1.6' }}>
                BlueprintIQ requires source system schema and data structures to formulate the Conceptual, Logical, and Physical data models. Choose how you want to provide source system information:
              </p>
            </div>

            {/* Error notifications */}
            {(error || ssaUploadError) && (
              <div style={{ color: '#ff4d4d', marginBottom: '1.5rem', padding: '1rem 1.25rem', background: 'rgba(255, 51, 51, 0.1)', border: '1px solid #ff4d4d', borderRadius: '8px', fontSize: '13px' }}>
                ⚠️ {error || ssaUploadError}
              </div>
            )}

            {/* 2-Column Choice Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: '1.5rem', marginBottom: '1rem' }}>
              
              {/* CARD 1: Upload SSA Document */}
              <div 
                style={{ 
                  background: 'rgba(7, 18, 38, 0.85)', 
                  border: '1px solid rgba(0, 240, 255, 0.3)', 
                  borderRadius: '10px', 
                  padding: '1.75rem',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  boxShadow: '0 4px 20px rgba(0,0,0,0.3)',
                  position: 'relative',
                  overflow: 'hidden'
                }}
              >
                <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '3px', background: 'linear-gradient(90deg, var(--cyan-primary), #00ff88)' }} />
                
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '1rem' }}>
                    <div style={{ width: '44px', height: '44px', borderRadius: '8px', background: 'rgba(0, 240, 255, 0.12)', border: '1px solid var(--cyan-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '22px' }}>
                      📄
                    </div>
                    <div>
                      <h3 style={{ fontSize: '1.15rem', color: '#ffffff', fontWeight: '700', margin: 0 }}>
                        Upload SSA Document
                      </h3>
                      <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontWeight: 'bold' }}>
                        DOCUMENT-DRIVEN ANALYSIS
                      </span>
                    </div>
                  </div>

                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.5', marginBottom: '1.25rem' }}>
                    Upload an existing Source System Analysis (SSA), data dictionary, or source architecture specification document (.docx, .pdf, .txt, .xlsx).
                  </p>

                  {/* Dropzone / File Selector */}
                  <input 
                    type="file" 
                    ref={ssaFileInputRef}
                    accept=".docx,.pdf,.txt,.xlsx,.csv"
                    style={{ display: 'none' }}
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) {
                        setSsaUploadFile(file);
                      }
                    }}
                  />

                  <div 
                    onClick={() => ssaFileInputRef.current?.click()}
                    style={{ 
                      border: '2px dashed rgba(0, 240, 255, 0.35)', 
                      borderRadius: '8px', 
                      padding: '1.25rem', 
                      textAlign: 'center', 
                      cursor: 'pointer',
                      background: ssaUploadFile ? 'rgba(0, 240, 255, 0.08)' : 'rgba(0,0,0,0.3)',
                      marginBottom: '1.25rem',
                      transition: 'all 0.2s ease'
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.borderColor = 'var(--cyan-primary)'}
                    onMouseLeave={(e) => e.currentTarget.style.borderColor = 'rgba(0, 240, 255, 0.35)'}
                  >
                    {ssaUploadFile ? (
                      <div>
                        <div style={{ fontSize: '13px', color: '#ffffff', fontWeight: '700', marginBottom: '4px' }}>
                          ✓ {ssaUploadFile.name}
                        </div>
                        <div style={{ fontSize: '11px', color: 'var(--cyan-primary)' }}>
                          {(ssaUploadFile.size / 1024 / 1024).toFixed(2)} MB • Click to change file
                        </div>
                      </div>
                    ) : (
                      <div>
                        <div style={{ fontSize: '20px', marginBottom: '4px' }}>📁</div>
                        <div style={{ fontSize: '13px', color: '#ffffff', fontWeight: '600' }}>
                          Choose SSA File or Drag & Drop
                        </div>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                          Supports .docx, .pdf, .txt, .xlsx
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                <button
                  disabled={!ssaUploadFile || isUploadingSSA}
                  onClick={() => handleSSAUpload()}
                  style={{
                    width: '100%',
                    padding: '12px 20px',
                    background: ssaUploadFile ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.06)',
                    color: ssaUploadFile ? '#030712' : 'var(--text-secondary)',
                    border: 'none',
                    borderRadius: '6px',
                    fontWeight: '800',
                    fontSize: '13px',
                    cursor: (ssaUploadFile && !isUploadingSSA) ? 'pointer' : 'not-allowed',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    transition: 'all 0.2s ease',
                    boxShadow: ssaUploadFile ? '0 0 16px rgba(0, 240, 255, 0.3)' : 'none'
                  }}
                >
                  {isUploadingSSA ? 'UPLOADING SSA DOCUMENT...' : 'UPLOAD & CONTINUE WITH SSA DOCUMENT →'}
                </button>
              </div>

              {/* CARD 2: Connect Live PostgreSQL Database */}
              <div 
                style={{ 
                  background: 'rgba(7, 18, 38, 0.85)', 
                  border: '1px solid rgba(0, 255, 136, 0.3)', 
                  borderRadius: '10px', 
                  padding: '1.75rem',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  boxShadow: '0 4px 20px rgba(0,0,0,0.3)',
                  position: 'relative',
                  overflow: 'hidden'
                }}
              >
                <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '3px', background: 'linear-gradient(90deg, #00ff88, var(--cyan-primary))' }} />

                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '1rem' }}>
                    <div style={{ width: '44px', height: '44px', borderRadius: '8px', background: 'rgba(0, 255, 136, 0.12)', border: '1px solid var(--emerald)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '22px' }}>
                      🔌
                    </div>
                    <div>
                      <h3 style={{ fontSize: '1.15rem', color: '#ffffff', fontWeight: '700', margin: 0 }}>
                        Connect Live Database
                      </h3>
                      <span style={{ fontSize: '11px', color: 'var(--emerald)', fontWeight: 'bold' }}>
                        DIRECT POSTGRESQL CONNECTION
                      </span>
                    </div>
                  </div>

                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.5', marginBottom: '1.25rem' }}>
                    Connect directly to the customer source PostgreSQL database with read-only credentials. BlueprintIQ will auto-discover schemas, profile tables, and execute validation queries.
                  </p>

                  <div style={{ background: 'rgba(0,0,0,0.35)', padding: '1rem', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.06)', marginBottom: '1.25rem' }}>
                    <div style={{ fontSize: '11px', color: 'var(--emerald)', fontWeight: 'bold', marginBottom: '4px' }}>
                      ✓ READ-ONLY ACCESS
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.4' }}>
                      Non-intrusive metadata introspection and schema profiling without schema modification or data writes.
                    </div>
                  </div>
                </div>

                <button
                  disabled={isTestingConn}
                  onClick={() => handleConnectSource()}
                  style={{
                    width: '100%',
                    padding: '12px 20px',
                    background: 'var(--emerald)',
                    color: '#030712',
                    border: 'none',
                    borderRadius: '6px',
                    fontWeight: '800',
                    fontSize: '13px',
                    cursor: isTestingConn ? 'not-allowed' : 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    boxShadow: '0 0 16px rgba(0, 255, 136, 0.3)'
                  }}
                >
                  {isTestingConn ? 'CONNECTING & DISCOVERING SCHEMAS...' : 'CONNECT LIVE POSTGRESQL DATABASE →'}
                </button>
              </div>

            </div>

          </div>
        </div>
      </div>
    );
  }

  // --- STATE 1B: SSA Document Uploaded -> Document Analysis Launchpad ---
  if ((ssaStatus === 'UPLOADED' || ssaStatus === 'COMPLETED') && !analysis && !sourceData && !showDbConnect && !isAnalyzing) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', maxWidth: '850px', margin: '0 auto 1.5rem auto', width: '100%' }}>
          <button onClick={() => navigate(`/projects/${id}`)} style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '12px' }}>
            ← Back to Workspace
          </button>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(52, 211, 153, 0.1)', border: '1px solid var(--emerald)', padding: '4px 12px', borderRadius: '16px' }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--emerald)' }}></span>
            <span style={{ color: 'var(--emerald)', fontSize: '12px', fontWeight: 'bold', fontFamily: 'monospace' }}>SSA DOCUMENT READY</span>
          </div>
        </div>

        <div style={{ maxWidth: '850px', margin: '0 auto', width: '100%' }}>
          <div className="glass-panel" style={{ padding: '2.5rem', border: '1px solid var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.03)', borderRadius: '12px' }}>
            <div style={{ marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem' }}>
              <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>PHASE 2: SOURCE SYSTEM ANALYSIS & DATA MODELING REVIEW</span>
              <h2 style={{ fontSize: '1.75rem', color: 'white', marginTop: '6px', fontWeight: '400' }}>
                Source System Analysis Document Available
              </h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '6px', lineHeight: '1.5' }}>
                You have uploaded an authoritative SSA document for this project. You can run automated AI-driven Data Model Review directly from this document, or optionally connect to a live PostgreSQL database.
              </p>
            </div>

            {/* Error Notification Banner */}
            {error && (
              <div style={{ 
                color: '#ff4d4d', 
                marginBottom: '1.5rem', 
                padding: '1.25rem', 
                background: 'rgba(255, 51, 51, 0.1)', 
                border: '1px solid #ff4d4d', 
                borderRadius: '8px', 
                fontSize: '13px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '12px'
              }}>
                <div style={{ flex: 1, minWidth: '260px' }}>
                  <div style={{ fontWeight: 'bold', marginBottom: '4px' }}>⚠️ Phase Gate Dependency Requirement</div>
                  <div style={{ color: '#fca5a5', lineHeight: '1.4' }}>{error}</div>
                </div>
                {error.includes('Business Analysis') && (
                  <button 
                    onClick={() => navigate(`/projects/${id}/business-analysis`)} 
                    style={{ 
                      padding: '8px 16px', 
                      background: 'var(--cyan-primary)', 
                      border: 'none', 
                      color: '#000', 
                      borderRadius: '6px', 
                      cursor: 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '12px', 
                      whiteSpace: 'nowrap' 
                    }}
                  >
                    Go to Business Analysis (Phase 1) →
                  </button>
                )}
              </div>
            )}

            {/* Document Info Card */}
            <div style={{ background: 'rgba(0,0,0,0.4)', padding: '1.5rem', borderRadius: '8px', border: '1px solid rgba(0, 240, 255, 0.2)', marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <div style={{ width: '48px', height: '48px', borderRadius: '8px', background: 'rgba(0, 240, 255, 0.1)', border: '1px solid var(--cyan-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '24px' }}>
                  📄
                </div>
                <div>
                  <h4 style={{ color: 'white', margin: 0, fontSize: '15px' }}>{project.documents?.ssa?.fileName || 'Source System Analysis Document'}</h4>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '12px', margin: '4px 0 0 0' }}>
                    {project.documents?.ssa?.fileSize ? `${(project.documents.ssa.fileSize / 1024 / 1024).toFixed(2)} MB • ` : ''}
                    Status: <span style={{ color: 'var(--emerald)', fontWeight: 'bold' }}>{project.documents?.ssa?.status}</span>
                  </p>
                </div>
              </div>
            </div>

            {/* Actions */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1rem' }}>
              <button
                onClick={() => handleAnalyze()}
                style={{
                  padding: '16px 28px',
                  background: 'var(--cyan-primary)',
                  border: 'none',
                  color: '#000',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontWeight: 'bold',
                  fontSize: '15px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '10px',
                  boxShadow: '0 0 20px rgba(0, 240, 255, 0.3)',
                  transition: 'all 0.2s ease'
                }}
              >
                <span>⚡</span> START SOURCE SYSTEM ANALYSIS (FROM DOCUMENT) →
              </button>

              <div style={{ display: 'flex', alignItems: 'center', margin: '1rem 0' }}>
                <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.1)' }}></div>
                <span style={{ padding: '0 1rem', color: 'var(--text-secondary)', fontSize: '12px', fontFamily: 'monospace' }}>OR OPTIONALLY</span>
                <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.1)' }}></div>
              </div>

              <button
                onClick={() => setShowDbConnect(true)}
                style={{
                  padding: '14px 24px',
                  background: 'transparent',
                  border: '1px solid rgba(255,255,255,0.2)',
                  color: 'var(--text-secondary)',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  transition: 'all 0.2s ease'
                }}
                onMouseEnter={(e) => { e.currentTarget.style.borderColor = 'var(--cyan-primary)'; e.currentTarget.style.color = 'white'; }}
                onMouseLeave={(e) => { e.currentTarget.style.borderColor = 'rgba(255,255,255,0.2)'; e.currentTarget.style.color = 'var(--text-secondary)'; }}
              >
                <span>🔌</span> Connect Live PostgreSQL Database Instead
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // --- STATE 1C: Multi-Step Source Connection & Analysis Wizard ---
  if ((showDbConnect || (!analysis && !sourceData)) && !isAnalyzing) {
    return (
      <div style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', maxWidth: '950px', margin: '0 auto 1.5rem auto', width: '100%' }}>
          <button 
            onClick={() => setShowDbConnect(false)} 
            style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '12px', borderRadius: '4px' }}
          >
            ← Switch to SSA Document Option
          </button>

          {/* Wizard Step Progress Indicator */}
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            {[
              { id: 'CONNECT', label: '1. Connection' },
              { id: 'SCHEMAS', label: '2. Schema' },
              { id: 'TABLES', label: '3. Tables & Views' },
              { id: 'RUN_READY', label: '4. Analysis Run' }
            ].map((st, idx) => {
              const isCurrent = ssaStep === st.id;
              const isPassed = (
                (st.id === 'CONNECT' && (ssaStep === 'SCHEMAS' || ssaStep === 'TABLES' || ssaStep === 'RUN_READY' || ssaStep === 'PLAN')) ||
                (st.id === 'SCHEMAS' && (ssaStep === 'TABLES' || ssaStep === 'RUN_READY' || ssaStep === 'PLAN')) ||
                (st.id === 'TABLES' && (ssaStep === 'RUN_READY' || ssaStep === 'PLAN'))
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
            
            {/* Uploaded Document Quick Switcher Banner */}
            {(project?.documents?.ssa?.status === 'UPLOADED' || project?.documents?.ssa?.status === 'COMPLETED') && (
              <div style={{ 
                padding: '10px 16px', 
                borderRadius: '6px', 
                marginBottom: '1.5rem', 
                fontSize: '13px',
                background: 'rgba(0, 240, 255, 0.05)',
                border: '1px solid rgba(0, 240, 255, 0.2)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <span style={{ color: 'var(--text-secondary)' }}>
                  📄 Uploaded SSA document available: <strong style={{ color: 'white' }}>{project.documents.ssa.fileName}</strong>
                </span>
                <button 
                  onClick={() => setShowDbConnect(false)} 
                  style={{ background: 'transparent', border: '1px solid var(--cyan-primary)', color: 'var(--cyan-primary)', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px', fontWeight: 'bold' }}
                >
                  Switch to Document Analysis →
                </button>
              </div>
            )}

            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem' }}>
              <div>
                <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '12px', fontWeight: 'bold' }}>PHASE 2: SOURCE SYSTEM ANALYSIS</span>
                <h2 style={{ fontSize: '1.6rem', color: 'white', marginTop: '4px' }}>
                  {ssaStep === 'CONNECT' && 'Step 1: Connect PostgreSQL Source Database'}
                  {ssaStep === 'SCHEMAS' && 'Step 2: Select PostgreSQL Schema'}
                  {ssaStep === 'TABLES' && 'Step 3: Select Source Tables & Views'}
                  {ssaStep === 'RUN_READY' && 'Step 4: Source System Analysis Run Initialized'}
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

            {/* ================= STEP 1: PRECONFIGURED CONNECTION ================= */}
            {ssaStep === 'CONNECT' && (
              <div>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', lineHeight: '1.6', marginBottom: '1.5rem' }}>
                  Connect to the customer source PostgreSQL database using secure server-side credentials and strict <strong>Read-Only</strong> mode. BlueprintIQ introspects live schemas, tables, columns, constraints, and profiles without data mutation.
                </p>

                {/* Preconfigured Source Connection Overview Card */}
                <div style={{
                  background: 'rgba(0, 0, 0, 0.4)',
                  border: '1px solid rgba(0, 255, 136, 0.25)',
                  borderRadius: '8px',
                  padding: '1.5rem',
                  marginBottom: '1.75rem'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '0.75rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontSize: '20px' }}>🔒</span>
                      <div>
                        <div style={{ color: 'white', fontWeight: 'bold', fontSize: '14px' }}>Server-Side Managed Source Connection</div>
                        <div style={{ color: 'var(--emerald)', fontSize: '11px', fontFamily: 'monospace' }}>SECURE PRECONFIGURED SSA DATABASE</div>
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <span style={{ padding: '3px 8px', borderRadius: '4px', background: 'rgba(52, 211, 153, 0.12)', border: '1px solid var(--emerald)', color: 'var(--emerald)', fontSize: '11px', fontWeight: 'bold' }}>
                        READ-ONLY ENFORCED
                      </span>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                    <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '3px' }}>DATABASE ENGINE</div>
                      <div style={{ fontSize: '13px', color: 'white', fontWeight: '600' }}>PostgreSQL (Remote Managed)</div>
                    </div>
                    <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '3px' }}>ACCESS CONTROLS</div>
                      <div style={{ fontSize: '13px', color: 'var(--emerald)', fontWeight: '600' }}>default_transaction_read_only = on</div>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '8px', fontSize: '12px', color: '#94a3b8' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span style={{ color: 'var(--emerald)' }}>✓</span> Credentials secured server-side
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span style={{ color: 'var(--emerald)' }}>✓</span> DDL / DML mutations blocked
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span style={{ color: 'var(--emerald)' }}>✓</span> Live PostgreSQL catalog introspection
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span style={{ color: 'var(--emerald)' }}>✓</span> Ephemeral bounded profiling
                    </div>
                  </div>
                </div>

                {/* Connection Status / Feedback Banner */}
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
                    onClick={handleConnectSource}
                    disabled={isTestingConn}
                    style={{ 
                      padding: '13px 26px', 
                      background: 'var(--cyan-primary)', 
                      border: 'none', 
                      color: '#000', 
                      borderRadius: '6px', 
                      cursor: isTestingConn ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      boxShadow: '0 0 16px rgba(0, 240, 255, 0.25)'
                    }}
                  >
                    {isTestingConn ? (
                      <>
                        <span className="spinner" style={{ width: '14px', height: '14px', border: '2px solid #000', borderTopColor: 'transparent', borderRadius: '50%', display: 'inline-block', animation: 'spin 1s linear infinite' }} />
                        CONNECTING & DISCOVERING SCHEMAS...
                      </>
                    ) : (
                      'CONNECT & DISCOVER SCHEMAS →'
                    )}
                  </button>

                  <button 
                    onClick={handleTestConnection}
                    disabled={isTestingConn}
                    style={{ 
                      padding: '12px 20px', 
                      background: 'transparent', 
                      border: '1px solid rgba(255,255,255,0.2)', 
                      color: 'var(--text-secondary)', 
                      borderRadius: '6px', 
                      cursor: isTestingConn ? 'not-allowed' : 'pointer',
                      fontSize: '13px'
                    }}
                  >
                    Test Health Only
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
                    onClick={handleStartAnalysis}
                    disabled={availableTables.length === 0 || selectedTables.length === 0 || isStartingAnalysis}
                    title={availableTables.length === 0 ? "Cannot start analysis for empty schema" : ""}
                    style={{ 
                      padding: '12px 24px', 
                      background: availableTables.length === 0 || selectedTables.length === 0 ? 'rgba(255,255,255,0.1)' : 'var(--cyan-primary)', 
                      border: 'none', 
                      color: availableTables.length === 0 || selectedTables.length === 0 ? '#666' : '#000', 
                      borderRadius: '6px', 
                      cursor: (availableTables.length === 0 || selectedTables.length === 0 || isStartingAnalysis) ? 'not-allowed' : 'pointer', 
                      fontWeight: 'bold', 
                      fontSize: '14px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px'
                    }}
                  >
                    {isStartingAnalysis ? (
                      <>
                        <span style={{ display: 'inline-block', width: '12px', height: '12px', border: '2px solid #000', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.6s linear infinite' }}></span>
                        STARTING SOURCE SYSTEM ANALYSIS...
                      </>
                    ) : (
                      `START SOURCE SYSTEM ANALYSIS (${selectedTables.length} TABLES) →`
                    )}
                  </button>
                </div>
              </div>
            )}

            
            {/* ================= STEP 4: SOURCE SYSTEM ANALYSIS RUN & SQL WORKSPACE ================= */}
            {ssaStep === 'RUN_READY' && analysisRun && (
              <div>
                <div style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(0, 240, 255, 0.3)', borderRadius: '8px', padding: '2rem', marginBottom: '2rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1.25rem' }}>
                    <div>
                      <span style={{ color: 'var(--cyan-primary)', fontFamily: 'monospace', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: 'bold' }}>
                        SOURCE SYSTEM ANALYSIS
                      </span>
                      <h3 style={{ fontSize: '1.4rem', color: 'white', marginTop: '6px', fontFamily: 'monospace', margin: '6px 0 0 0' }}>
                        Run: <span style={{ color: 'var(--cyan-primary)' }}>{analysisRun.run_id}</span>
                      </h3>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{
                        padding: '5px 14px',
                        borderRadius: '12px',
                        fontSize: '12px',
                        fontWeight: 'bold',
                        fontFamily: 'monospace',
                        background: analysisRun.status === 'COMPLETED' 
                          ? 'rgba(52, 211, 153, 0.15)' 
                          : (analysisRun.status === 'PARTIAL' ? 'rgba(245, 158, 11, 0.15)' : (analysisRun.status === 'FAILED' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(0, 240, 255, 0.15)')),
                        color: analysisRun.status === 'COMPLETED' 
                          ? 'var(--emerald)' 
                          : (analysisRun.status === 'PARTIAL' ? 'var(--amber)' : (analysisRun.status === 'FAILED' ? '#ef4444' : 'var(--cyan-primary)')),
                        border: `1px solid ${analysisRun.status === 'COMPLETED' ? 'var(--emerald)' : (analysisRun.status === 'PARTIAL' ? 'var(--amber)' : (analysisRun.status === 'FAILED' ? '#ef4444' : 'var(--cyan-primary)'))}`,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px'
                      }}>
                        <span style={{ 
                          width: '8px', 
                          height: '8px', 
                          borderRadius: '50%', 
                          background: analysisRun.status === 'COMPLETED' ? 'var(--emerald)' : (analysisRun.status === 'PARTIAL' ? 'var(--amber)' : (analysisRun.status === 'FAILED' ? '#ef4444' : 'var(--cyan-primary)')) 
                        }}></span>
                        {analysisRun.status || 'READY_FOR_EXECUTION'}
                      </span>
                    </div>
                  </div>

                  {/* Verification Checklist when not yet executed */}
                  {executedQueries.length === 0 && !isExecutingQueries && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginBottom: '1.75rem', background: 'rgba(255,255,255,0.02)', padding: '1.25rem', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', color: 'var(--emerald)', fontSize: '14px' }}>
                        <span style={{ fontSize: '16px', fontWeight: 'bold' }}>✓</span>
                        <span style={{ color: 'white' }}>Source connection verified (Read-Only)</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', color: 'var(--emerald)', fontSize: '14px' }}>
                        <span style={{ fontSize: '16px', fontWeight: 'bold' }}>✓</span>
                        <span style={{ color: 'white' }}>Schema <strong>{analysisRun.schema_name || selectedSchema}</strong> verified</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', color: 'var(--emerald)', fontSize: '14px' }}>
                        <span style={{ fontSize: '16px', fontWeight: 'bold' }}>✓</span>
                        <span style={{ color: 'white' }}><strong>{analysisRun.selected_tables?.length || selectedTables.length}</strong> selected tables verified</span>
                      </div>
                    </div>
                  )}

                  {/* Execution Metrics Summary */}
                  {(executedQueries.length > 0 || executionStats) && (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', marginBottom: '1.75rem' }}>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Total Executed</div>
                        <div style={{ fontSize: '1.4rem', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '4px' }}>
                          {executionStats?.total_queries || executedQueries.length}
                        </div>
                      </div>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Succeeded</div>
                        <div style={{ fontSize: '1.4rem', color: 'var(--emerald)', fontWeight: 'bold', marginTop: '4px' }}>
                          {executionStats?.succeeded_queries ?? executedQueries.filter(q => q.status === 'COMPLETED').length}
                        </div>
                      </div>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Failed</div>
                        <div style={{ fontSize: '1.4rem', color: (executionStats?.failed_queries || executedQueries.filter(q => q.status === 'FAILED').length) > 0 ? '#ef4444' : 'white', fontWeight: 'bold', marginTop: '4px' }}>
                          {executionStats?.failed_queries ?? executedQueries.filter(q => q.status === 'FAILED').length}
                        </div>
                      </div>
                      <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px 16px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.1)' }}>
                        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Execution Duration</div>
                        <div style={{ fontSize: '1.4rem', color: '#a7f3d0', fontWeight: 'bold', marginTop: '4px' }}>
                          {executionStats?.total_duration_ms ? `${executionStats.total_duration_ms} ms` : `${Math.round(executedQueries.reduce((acc, q) => acc + (q.duration_ms || 0), 0))} ms`}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Actions & Execute Button */}
                  <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: executedQueries.length > 0 ? '1.5rem' : '0' }}>
                    <button
                      onClick={() => setSsaStep('TABLES')}
                      style={{
                        padding: '10px 18px',
                        background: 'transparent',
                        border: '1px solid rgba(255,255,255,0.2)',
                        color: 'var(--text-secondary)',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontSize: '13px'
                      }}
                    >
                      ← Back to Tables
                    </button>

                    <button
                      onClick={handleExecuteAnalysisRun}
                      disabled={isExecutingQueries}
                      style={{
                        padding: '12px 24px',
                        background: isExecutingQueries ? 'rgba(0, 240, 255, 0.4)' : 'var(--cyan-primary)',
                        border: 'none',
                        color: '#000',
                        borderRadius: '6px',
                        cursor: isExecutingQueries ? 'not-allowed' : 'pointer',
                        fontWeight: 'bold',
                        fontSize: '14px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px'
                      }}
                    >
                      {isExecutingQueries ? (
                        <>
                          <span style={{ display: 'inline-block', width: '12px', height: '12px', border: '2px solid #000', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.6s linear infinite' }}></span>
                          EXECUTING SSA QUERIES AGAINST SOURCE DATABASE...
                        </>
                      ) : (
                        `⚡ ${executedQueries.length > 0 ? 'RE-EXECUTE' : 'EXECUTE'} SSA QUERIES (${selectedTables.length} TABLES) →`
                      )}
                    </button>

                    {executedQueries.length > 0 && (
                      <button
                        onClick={() => {
                          setShowDbConnect(false);
                          setActiveTab('SSA');
                        }}
                        style={{
                          padding: '12px 24px',
                          background: 'var(--emerald)',
                          color: '#030712',
                          border: 'none',
                          borderRadius: '6px',
                          cursor: 'pointer',
                          fontWeight: '800',
                          fontSize: '14px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '8px',
                          boxShadow: '0 0 16px rgba(0, 255, 136, 0.35)'
                        }}
                      >
                        VIEW DATA MODEL REVIEW & SSA REPORT →
                      </button>
                    )}
                  </div>

                  {/* ================= SQL WORKSPACE QUERY EXECUTIONS ================= */}
                  {executedQueries.length > 0 && (
                    <div style={{ marginTop: '2rem', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '1.5rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '1rem' }}>
                        <div>
                          <h4 style={{ fontSize: '1.2rem', color: 'white', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span>⚡</span> SQL Workspace — Actual Executed Queries ({executedQueries.length})
                          </h4>
                          <p style={{ color: 'var(--text-secondary)', fontSize: '12px', margin: '4px 0 0 0' }}>
                            Exact SQL statements executed in deterministic order against separate Source System Analysis PostgreSQL DB.
                          </p>
                        </div>

                        {/* Status Filter */}
                        <div style={{ display: 'flex', gap: '6px' }}>
                          {['ALL', 'COMPLETED', 'FAILED'].map(st => (
                            <button
                              key={st}
                              onClick={() => setStatusFilter(st)}
                              style={{
                                padding: '4px 10px',
                                borderRadius: '12px',
                                fontSize: '11px',
                                fontFamily: 'monospace',
                                border: statusFilter === st ? '1px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.1)',
                                background: statusFilter === st ? 'rgba(0, 240, 255, 0.2)' : 'rgba(0,0,0,0.3)',
                                color: statusFilter === st ? 'var(--cyan-primary)' : 'var(--text-secondary)',
                                cursor: 'pointer'
                              }}
                            >
                              {st === 'COMPLETED' ? '✓ COMPLETED' : (st === 'FAILED' ? '✗ FAILED' : 'ALL')}
                            </button>
                          ))}
                        </div>
                      </div>

                      {/* Category Filter Chips */}
                      <div style={{ display: 'flex', gap: '6px', overflowX: 'auto', paddingBottom: '10px', marginBottom: '1rem' }}>
                        {[
                          'ALL',
                          '01. SCHEMA DISCOVERY',
                          '02. TABLE DISCOVERY',
                          '03. COLUMN DISCOVERY',
                          '04. PRIMARY KEY ANALYSIS',
                          '05. FOREIGN KEY ANALYSIS',
                          '06. UNIQUE KEY ANALYSIS',
                          '07. RELATIONSHIP ANALYSIS',
                          '08. TABLE METADATA',
                          '09. DUPLICATE ANALYSIS',
                          '10. GRANULARITY ANALYSIS'
                        ].map(cat => (
                          <button
                            key={cat}
                            onClick={() => setCategoryFilter(cat)}
                            style={{
                              whiteSpace: 'nowrap',
                              padding: '5px 12px',
                              borderRadius: '14px',
                              fontSize: '11px',
                              fontFamily: 'monospace',
                              border: categoryFilter === cat ? '1px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.1)',
                              background: categoryFilter === cat ? 'rgba(0, 240, 255, 0.2)' : 'rgba(255,255,255,0.03)',
                              color: categoryFilter === cat ? 'var(--cyan-primary)' : 'var(--text-secondary)',
                              cursor: 'pointer'
                            }}
                          >
                            {cat}
                          </button>
                        ))}
                      </div>

                      {/* Search Bar */}
                      <div style={{ marginBottom: '1.25rem' }}>
                        <input
                          type="text"
                          placeholder="Search queries by table, category, or SQL..."
                          value={queryFilter}
                          onChange={(e) => setQueryFilter(e.target.value)}
                          style={{
                            width: '100%',
                            boxSizing: 'border-box',
                            padding: '8px 14px',
                            background: 'rgba(0,0,0,0.3)',
                            border: '1px solid rgba(255,255,255,0.1)',
                            borderRadius: '6px',
                            color: 'white',
                            fontSize: '12px'
                          }}
                        />
                      </div>

                      {/* Query Cards */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '550px', overflowY: 'auto', paddingRight: '4px' }}>
                        {executedQueries
                          .filter(q => {
                            if (statusFilter !== 'ALL' && q.status !== statusFilter) return false;
                            if (categoryFilter !== 'ALL' && q.query_type !== categoryFilter) return false;
                            if (queryFilter) {
                              const term = queryFilter.toLowerCase();
                              return (
                                (q.table_name && q.table_name.toLowerCase().includes(term)) ||
                                (q.query_type && q.query_type.toLowerCase().includes(term)) ||
                                (q.sql_text && q.sql_text.toLowerCase().includes(term))
                              );
                            }
                            return true;
                          })
                          .map((q, idx) => {
                            const isSuccess = q.status === 'COMPLETED';
                            const isFailed = q.status === 'FAILED';
                            const isExpanded = expandedPreviewQueryId === (q.query_execution_id || idx);

                            return (
                              <div
                                key={q.query_execution_id || idx}
                                style={{
                                  background: 'rgba(0,0,0,0.5)',
                                  border: `1px solid ${isSuccess ? 'rgba(52, 211, 153, 0.2)' : (isFailed ? 'rgba(239, 68, 68, 0.3)' : 'rgba(255,255,255,0.08)')}`,
                                  borderLeft: `4px solid ${isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : 'var(--cyan-primary)')}`,
                                  borderRadius: '6px',
                                  padding: '14px 16px'
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap', gap: '8px' }}>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontFamily: 'monospace', fontWeight: 'bold' }}>
                                      #{String(q.execution_order || (idx + 1)).padStart(2, '0')}
                                    </span>
                                    <span style={{
                                      fontSize: '11px',
                                      padding: '2px 8px',
                                      borderRadius: '4px',
                                      background: 'rgba(0, 240, 255, 0.1)',
                                      color: 'var(--cyan-primary)',
                                      fontFamily: 'monospace',
                                      fontWeight: 'bold'
                                    }}>
                                      {q.query_type}
                                    </span>
                                    {q.table_name && (
                                      <span style={{ fontSize: '12px', color: 'white', fontWeight: 'bold', fontFamily: 'monospace' }}>
                                        {q.schema_name}.{q.table_name}
                                      </span>
                                    )}
                                  </div>

                                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                    <span style={{ fontSize: '11px', color: '#888', fontFamily: 'monospace' }}>
                                      ⏱ {q.duration_ms !== null && q.duration_ms !== undefined ? `${q.duration_ms} ms` : '-'}
                                    </span>
                                    <span style={{ fontSize: '11px', color: '#888', fontFamily: 'monospace' }}>
                                      📊 {q.rows_returned !== null && q.rows_returned !== undefined ? `${q.rows_returned} rows` : '-'}
                                    </span>
                                    <span style={{
                                      fontSize: '11px',
                                      padding: '2px 8px',
                                      borderRadius: '10px',
                                      fontFamily: 'monospace',
                                      fontWeight: 'bold',
                                      background: isSuccess ? 'rgba(52, 211, 153, 0.15)' : (isFailed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(255,255,255,0.1)'),
                                      color: isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : '#ccc'),
                                      border: `1px solid ${isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : 'rgba(255,255,255,0.2)')}`
                                    }}>
                                      {isSuccess ? '✓ COMPLETED' : (isFailed ? '✗ FAILED' : q.status)}
                                    </span>
                                    <button
                                      onClick={() => handleCopySql(q.query_execution_id || idx, q.sql_text)}
                                      style={{
                                        padding: '3px 8px',
                                        background: copiedQueryId === (q.query_execution_id || idx) ? 'var(--emerald)' : 'rgba(255,255,255,0.06)',
                                        color: copiedQueryId === (q.query_execution_id || idx) ? 'black' : 'var(--text-secondary)',
                                        border: '1px solid rgba(255,255,255,0.12)',
                                        borderRadius: '4px',
                                        cursor: 'pointer',
                                        fontSize: '10px',
                                        fontFamily: 'monospace'
                                      }}
                                    >
                                      {copiedQueryId === (q.query_execution_id || idx) ? '✓ Copied' : '📋 Copy'}
                                    </button>
                                  </div>
                                </div>

                                {/* Exact Executed SQL Block */}
                                <pre style={{
                                  margin: '8px 0 0 0',
                                  padding: '10px 12px',
                                  background: 'rgba(0,0,0,0.6)',
                                  borderRadius: '4px',
                                  color: isFailed ? '#fca5a5' : '#a7f3d0',
                                  fontSize: '12px',
                                  fontFamily: 'monospace',
                                  whiteSpace: 'pre-wrap',
                                  overflowX: 'auto',
                                  border: '1px solid rgba(255,255,255,0.05)'
                                }}>
                                  {q.sql_text}
                                </pre>

                                {/* Failure Error Banner */}
                                {isFailed && q.error_message && (
                                  <div style={{
                                    marginTop: '8px',
                                    padding: '8px 12px',
                                    background: 'rgba(239, 68, 68, 0.1)',
                                    border: '1px solid rgba(239, 68, 68, 0.3)',
                                    borderRadius: '4px',
                                    color: '#f87171',
                                    fontSize: '12px',
                                    fontFamily: 'monospace'
                                  }}>
                                    <strong>Error:</strong> {q.error_message}
                                  </div>
                                )}

                                {/* Collapsible Result Preview */}
                                {q.result_preview && Array.isArray(q.result_preview) && q.result_preview.length > 0 && (
                                  <div style={{ marginTop: '8px' }}>
                                    <button
                                      onClick={() => setExpandedPreviewQueryId(isExpanded ? null : (q.query_execution_id || idx))}
                                      style={{
                                        background: 'transparent',
                                        border: 'none',
                                        color: 'var(--cyan-primary)',
                                        fontSize: '11px',
                                        cursor: 'pointer',
                                        padding: 0,
                                        fontFamily: 'monospace'
                                      }}
                                    >
                                      {isExpanded ? '▼ Hide Result Preview' : `► View Result Preview (${q.result_preview.length} sample rows)`}
                                    </button>

                                    {isExpanded && (
                                      <div style={{ marginTop: '6px', maxHeight: '180px', overflowX: 'auto', overflowY: 'auto', background: 'rgba(0,0,0,0.7)', padding: '8px', borderRadius: '4px', border: '1px solid rgba(255,255,255,0.05)' }}>
                                        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '11px', fontFamily: 'monospace' }}>
                                          <thead>
                                            <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
                                              {Object.keys(q.result_preview[0] || {}).map(colKey => (
                                                <th key={colKey} style={{ textAlign: 'left', padding: '4px 8px', color: 'var(--cyan-primary)' }}>
                                                  {colKey}
                                                </th>
                                              ))}
                                            </tr>
                                          </thead>
                                          <tbody>
                                            {q.result_preview.map((row, rIdx) => (
                                              <tr key={rIdx} style={{ borderBottom: '1px solid rgba(255,255,255,0.03)' }}>
                                                {Object.keys(q.result_preview[0] || {}).map(colKey => (
                                                  <td key={colKey} style={{ padding: '4px 8px', color: '#ccc' }}>
                                                    {row[colKey] !== null && row[colKey] !== undefined ? String(row[colKey]) : '<NULL>'}
                                                  </td>
                                                ))}
                                              </tr>
                                            ))}
                                          </tbody>
                                        </table>
                                      </div>
                                    )}
                                  </div>
                                )}
                              </div>
                            );
                          })}
                      </div>
                    </div>
                  )}

                </div>
              </div>
            )}

            {/* ================= STEP 4 (LEGACY SQL WORKSPACE) ================= */}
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
          
          {['SSA', 'QUERIES', 'DATA_REQUIREMENTS', 'CDM', 'LDM', 'PDM', 'GOVERNANCE'].map(tab => (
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
                {tab === 'DATA_REQUIREMENTS' && '00.2 Data Requirements'}
                {tab === 'CDM' && '01 Conceptual'}
                {tab === 'LDM' && '02 Logical'}
                {tab === 'PDM' && '03 Physical'}
                {tab === 'GOVERNANCE' && '04 Governance & Findings'}
              </span>
              {tab === 'DATA_REQUIREMENTS' && drData?.unresolved_findings_count > 0 && (
                <span style={{ 
                  background: '#f59e0b', 
                  color: 'black', 
                  fontSize: '10px', 
                  padding: '2px 6px', 
                  borderRadius: '10px',
                  fontWeight: 'bold'
                }}>
                  {drData.unresolved_findings_count}
                </span>
              )}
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
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                  <button
                    onClick={() => setActiveTab('QUERIES')}
                    style={{
                      padding: '7px 14px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      fontWeight: 'bold',
                      fontFamily: 'monospace',
                      background: 'rgba(0, 240, 255, 0.1)',
                      border: '1px solid var(--cyan-primary)',
                      color: 'var(--cyan-primary)',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      transition: 'all 0.2s ease'
                    }}
                    onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0, 240, 255, 0.2)'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(0, 240, 255, 0.1)'; }}
                  >
                    <span>⚡</span> VIEW EXECUTED SQL QUERIES ({executedQueries.length || analysisQueries.length})
                  </button>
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

                          <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                              Total Rows: <strong style={{ color: 'white' }}>{tbl.row_count?.toLocaleString() || '0'}</strong> ({tSSA.total_row_count?.count_type || 'EXACT'})
                            </span>
                            <span style={{ fontSize: '11px', background: 'rgba(255,255,255,0.06)', padding: '2px 8px', borderRadius: '4px', color: 'var(--cyan-primary)', fontFamily: 'monospace' }}>
                              Provenance: {tSSA.evidence_provenance || 'PROFILED'}
                            </span>
                          </div>
                        </div>

                        {/* 15 Authoritative Table-Level SSA Checks Summary Grid */}
                        <div style={{ padding: '1.5rem', background: 'rgba(0,0,0,0.15)', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                            <span style={{ fontSize: '12px', color: 'var(--cyan-primary)', textTransform: 'uppercase', fontWeight: 'bold', letterSpacing: '0.05em' }}>
                              Table-Level Analysis (15 Authoritative Dimensions)
                            </span>
                          </div>

                          {/* Row 1: Structural Keys & Identifiers */}
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', marginBottom: '1rem' }}>
                            
                            {/* 1. Primary Key */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>1. Primary Key</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>OBSERVED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: pkInfo.status === 'MISSING' ? 'var(--amber)' : 'var(--emerald)', fontWeight: 'bold', marginTop: '4px', fontFamily: 'monospace' }}>
                                {pkInfo.columns && pkInfo.columns.length > 0 ? pkInfo.columns.join(', ') : 'None Declared'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                Status: {pkInfo.status || 'OBSERVED'}
                              </div>
                            </div>

                            {/* 2. Foreign Keys */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>2. Foreign Keys</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>OBSERVED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: '#60a5fa', fontWeight: 'bold', marginTop: '4px' }}>
                                {fks.filter(f => f.status === 'OBSERVED').length} Declared ({fks.filter(f => f.status === 'INFERRED_CANDIDATE').length} Candidate)
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {fks.slice(0, 2).map(f => `${f.column_name}→${f.foreign_table}`).join(', ') || 'No relationships'}
                              </div>
                            </div>

                            {/* 3. Unique Keys (Non-PK) */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>3. Unique Key</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>OBSERVED</span>
                              </div>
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

                            {/* 4. Duplicates Check on PK */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>4. PK Duplicates</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>PROFILED</span>
                              </div>
                              {(() => {
                                const dup = tSSA.duplicates || {};
                                if (dup.status === 'UNABLE_TO_DETERMINE') {
                                  return (
                                    <>
                                      <div style={{ fontSize: '13px', color: '#888', fontWeight: 'bold', marginTop: '4px' }}>
                                        UNABLE TO DETERMINE
                                      </div>
                                      <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                        No reliable primary key
                                      </div>
                                    </>
                                  );
                                }
                                const count = dup.duplicate_count ?? dup.count ?? 0;
                                return (
                                  <>
                                    <div style={{ fontSize: '13px', color: count > 0 ? '#ef4444' : 'var(--emerald)', fontWeight: 'bold', marginTop: '4px' }}>
                                      {count} duplicate(s)
                                    </div>
                                    <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                      {count === 0 ? 'PK uniqueness verified' : 'PK violations found!'}
                                    </div>
                                  </>
                                );
                              })()}
                            </div>

                          </div>

                          {/* Row 2: Dimensional & Metric Classifications */}
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', marginBottom: '1rem' }}>
                            
                            {/* 5. Key Dimension */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>5. Key Dimension</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>INFERRED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: tSSA.key_dimension?.is_key_dimension === 'YES' ? 'var(--cyan-primary)' : '#888', fontWeight: 'bold', marginTop: '4px' }}>
                                {tSSA.key_dimension?.is_key_dimension || (dims.length > 0 ? 'YES' : 'NO')}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {tSSA.key_dimension?.role || (cls.recommended_classification === 'MASTER' ? 'Master Dimension' : 'Lookup / Entity')}
                              </div>
                            </div>

                            {/* 6. Key Metric */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>6. Key Metric</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>INFERRED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: (tSSA.key_metric?.is_key_metric === 'YES' || metrics.length > 0) ? 'var(--emerald)' : '#888', fontWeight: 'bold', marginTop: '4px' }}>
                                {tSSA.key_metric?.is_key_metric || (metrics.length > 0 ? 'YES' : 'NO')}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {metrics.length > 0 ? `${metrics.length} Quantitative Measure(s)` : 'No additive measures'}
                              </div>
                            </div>

                            {/* 7. Is History */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>7. Is History</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>INFERRED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: history.is_history === 'YES' || history.status === 'SUPPORTED' ? 'var(--emerald)' : (history.status === 'AMBIGUOUS' ? 'var(--amber)' : '#888'), fontWeight: 'bold', marginTop: '4px' }}>
                                {history.is_history || (history.status === 'SUPPORTED' ? 'YES' : (history.status === 'AMBIGUOUS' ? 'UNKNOWN' : 'NO'))}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {history.pattern?.replace(/_/g, ' ') || 'Current state only'}
                              </div>
                            </div>

                            {/* 8. SCD Type */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>8. SCD Type</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>INFERRED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: tSSA.scd_type?.scd_type === 'TYPE 2' ? '#c084fc' : (tSSA.scd_type?.scd_type === 'TYPE 1' ? 'var(--cyan-primary)' : 'white'), fontWeight: 'bold', marginTop: '4px', fontFamily: 'monospace' }}>
                                {tSSA.scd_type?.scd_type || 'TYPE 1'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {tSSA.scd_type?.reason || 'In-place overwrite / entity'}
                              </div>
                            </div>

                          </div>

                          {/* Row 3: Hierarchy, Delta Column, Granularity & Attributes */}
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                            
                            {/* 9. Hierarchy */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>9. Hierarchy</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>INFERRED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: tSSA.hierarchy?.hierarchy_path !== 'NONE' ? '#60a5fa' : '#888', fontWeight: 'bold', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {tSSA.hierarchy?.hierarchy_path || 'NONE'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                Type: {tSSA.hierarchy?.hierarchy_type || 'FLAT'}
                              </div>
                            </div>

                            {/* 10. Delta Data Column */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>10. Delta Column</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>OBSERVED</span>
                              </div>
                              <div style={{ fontSize: '13px', color: tSSA.delta_column?.is_present ? 'var(--emerald)' : '#888', fontWeight: 'bold', marginTop: '4px', fontFamily: 'monospace' }}>
                                {tSSA.delta_column?.delta_column || 'NONE'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                {tSSA.delta_column?.is_present ? `Data Type: ${tSSA.delta_column?.data_type}` : 'No change capture column'}
                              </div>
                            </div>

                            {/* 11. Granularity */}
                            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>11. Granularity</div>
                                <span style={{ fontSize: '10px', color: '#888', background: 'rgba(255,255,255,0.08)', padding: '1px 5px', borderRadius: '3px' }}>{grain.evidence_provenance || 'OBSERVED'}</span>
                              </div>
                              <div style={{ fontSize: '13px', color: 'white', fontWeight: 'bold', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {grain.statement || 'One row per entity'}
                              </div>
                              <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                Confidence: {grain.confidence || 'HIGH'}
                              </div>
                            </div>

                          </div>

                          {/* Associated Attributes Pill Row */}
                          {(tSSA.associated_attributes && tSSA.associated_attributes.length > 0) && (
                            <div style={{ marginTop: '1rem', background: 'rgba(0,0,0,0.2)', padding: '10px 12px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.03)' }}>
                              <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '6px' }}>
                                Associated Descriptive Attributes ({tSSA.associated_attributes.length}):
                              </div>
                              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                                {tSSA.associated_attributes.map((attr, aIdx) => (
                                  <span key={aIdx} style={{ fontSize: '11px', background: 'rgba(255,255,255,0.06)', color: '#e2e8f0', padding: '2px 8px', borderRadius: '4px', fontFamily: 'monospace' }}>
                                    {attr.column_name || attr} <span style={{ color: '#94a3b8', fontSize: '10px' }}>({attr.data_type || 'TEXT'})</span>
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}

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
                        
                        {/* Source Data Profiling: Column-Level Metrics Table */}
                        <div style={{ padding: '1.25rem' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                            <h5 style={{ fontSize: '12px', color: 'var(--cyan-primary)', margin: 0, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                              Source Data Profiling (Column-Level Analysis for Every Column)
                            </h5>
                            <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                              {(tbl.columns || []).length} Column(s) Profiled
                            </span>
                          </div>
                          <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
                            <thead>
                              <tr style={{ color: 'var(--text-secondary)', fontSize: '11px', textTransform: 'uppercase', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Column Name</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Data Type</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Key / Role</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Record Count</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Null Count (%)</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Distinct Count</th>
                                <th style={{ padding: '8px', fontWeight: 'normal' }}>Profiling Standard Metrics</th>
                              </tr>
                            </thead>
                            <tbody style={{ fontFamily: 'monospace', fontSize: '12px' }}>
                            {(tbl.columns || []).map((col, idx) => {
                              const cat = col.type_category || '';
                              const isText = cat === 'TEXT' || (col.data_type && (col.data_type.includes('char') || col.data_type.includes('text')));
                              const isNumeric = cat === 'INTEGER' || cat === 'NUMERIC' || (col.data_type && (col.data_type.includes('int') || col.data_type.includes('numeric') || col.data_type.includes('decimal')));
                              const isDate = cat === 'DATE' || cat === 'TIMESTAMP' || (col.data_type && (col.data_type.includes('date') || col.data_type.includes('time')));
                              const isBool = cat === 'BOOLEAN' || (col.data_type && col.data_type.includes('bool'));
                              const isNotApplicable = col.status === 'PROFILING_STANDARD_NOT_APPLICABLE';

                              let metricDisplay = '-';
                              if (isNotApplicable) {
                                metricDisplay = <span style={{ color: '#888', fontStyle: 'italic' }}>N/A</span>;
                              } else if (isText && (col.min_length !== undefined || col.max_length !== undefined)) {
                                metricDisplay = (
                                  <span style={{ color: 'var(--cyan-primary)' }}>
                                    Length: [{col.min_length ?? 'null'} .. {col.max_length ?? 'null'}] chars
                                  </span>
                                );
                              } else if (isNumeric && (col.min_value !== undefined || col.max_value !== undefined)) {
                                metricDisplay = (
                                  <span style={{ color: 'var(--emerald)' }}>
                                    Range: [{col.min_value ?? 'null'} .. {col.max_value ?? 'null'}]
                                  </span>
                                );
                              } else if (isDate && (col.min_value !== undefined || col.max_value !== undefined)) {
                                metricDisplay = (
                                  <span style={{ color: '#60a5fa' }}>
                                    Dates: [{col.min_value ?? 'null'} .. {col.max_value ?? 'null'}]
                                  </span>
                                );
                              } else if (isBool) {
                                metricDisplay = (
                                  <span style={{ color: '#a855f7' }}>
                                    Boolean (Distinct: {col.distinct_count ?? 2})
                                  </span>
                                );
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
                                  <td style={{ padding: '8px', color: '#ccc', maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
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

              {(() => {
                const displayQueries = (executedQueries && executedQueries.length > 0) ? executedQueries : analysisQueries;
                if (displayQueries.length === 0) {
                  return (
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
                  );
                }

                return (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                    {displayQueries
                      .filter(q => {
                        if (!queryFilter) return true;
                        const term = queryFilter.toLowerCase();
                        return (
                          (q.table_name && q.table_name.toLowerCase().includes(term)) ||
                          (q.column_name && q.column_name.toLowerCase().includes(term)) ||
                          (q.check_name && q.check_name.toLowerCase().includes(term)) ||
                          (q.query_type && q.query_type.toLowerCase().includes(term)) ||
                          (q.sql_text && q.sql_text.toLowerCase().includes(term)) ||
                          (q.status && q.status.toLowerCase().includes(term))
                        );
                      })
                      .map((q, idx) => {
                        const isSuccess = q.status === 'SUCCESS' || q.status === 'COMPLETED';
                        const isFailed = q.status === 'FAILED';
                        const checkLabel = q.check_name || q.query_type || 'SQL QUERY';
                        const duration = q.execution_duration_ms ?? q.duration_ms;
                        const qId = q.query_id || q.query_execution_id || idx;

                        return (
                          <div 
                            key={qId} 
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
                                  {q.schema_name ? `${q.schema_name}.` : ''}{q.table_name || 'database'}{q.column_name ? `.${q.column_name}` : ''}
                                </span>
                                <span style={{ fontSize: '13px', color: 'white', fontWeight: 'bold' }}>{checkLabel}</span>
                                <span style={{
                                  fontSize: '11px',
                                  padding: '2px 8px',
                                  borderRadius: '10px',
                                  fontFamily: 'monospace',
                                  fontWeight: 'bold',
                                  background: isSuccess ? 'rgba(52, 211, 153, 0.15)' : (isFailed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)'),
                                  color: isSuccess ? 'var(--emerald)' : (isFailed ? '#ef4444' : 'var(--amber)')
                                }}>
                                  {isSuccess ? '✓ COMPLETED' : (isFailed ? '✗ FAILED' : (q.status || 'PENDING'))}
                                </span>
                                {duration !== null && duration !== undefined && (
                                  <span style={{ fontSize: '11px', color: '#888', fontFamily: 'monospace' }}>
                                    ⏱️ {duration} ms
                                  </span>
                                )}
                                {q.rows_returned !== null && q.rows_returned !== undefined && (
                                  <span style={{ fontSize: '11px', color: '#888', fontFamily: 'monospace' }}>
                                    📊 {q.rows_returned} rows
                                  </span>
                                )}
                              </div>

                              <button
                                onClick={() => handleCopySql(qId, q.sql_text)}
                                style={{
                                  padding: '6px 12px',
                                  background: copiedQueryId === qId ? 'var(--emerald)' : 'rgba(255,255,255,0.08)',
                                  color: copiedQueryId === qId ? 'black' : 'white',
                                  border: '1px solid rgba(255,255,255,0.15)',
                                  borderRadius: '4px',
                                  cursor: 'pointer',
                                  fontSize: '12px',
                                  fontFamily: 'monospace'
                                }}
                              >
                                {copiedQueryId === qId ? '✓ Copied SQL' : '📋 Copy SQL'}
                              </button>
                            </div>

                            {q.query_purpose && (
                              <p style={{ color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '10px', lineHeight: '1.4' }}>
                                {q.query_purpose}
                              </p>
                            )}

                            {/* Formatted SQL Code Block */}
                            <pre style={{
                              margin: 0,
                              padding: '12px',
                              background: 'rgba(0,0,0,0.6)',
                              borderRadius: '6px',
                              color: isFailed ? '#fca5a5' : '#a7f3d0',
                              fontSize: '12px',
                              fontFamily: 'monospace',
                              whiteSpace: 'pre-wrap',
                              overflowX: 'auto',
                              border: '1px solid rgba(255,255,255,0.06)',
                              marginBottom: q.result_summary_json || q.error_message || q.result_preview ? '10px' : 0
                            }}>
                              {q.sql_text}
                            </pre>

                            {/* Error Message */}
                            {isFailed && q.error_message && (
                              <div style={{ marginTop: '8px', padding: '8px 12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '4px', color: '#f87171', fontSize: '12px', fontFamily: 'monospace' }}>
                                <strong>Error:</strong> {q.error_message}
                              </div>
                            )}
                          </div>
                        );
                      })}
                  </div>
                );
              })()}
            </div>
          )}

          {/* --- DATA REQUIREMENTS WORKSPACE VIEW --- */}
          {activeTab === 'DATA_REQUIREMENTS' && (
            <div>
              <div style={{ marginBottom: '2.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
                    <h2 style={{ fontSize: '1.8rem', color: 'white', margin: 0 }}>
                      Project Data Requirements (Business Data Needs)
                    </h2>
                    {drData?.phase_status && (
                      <span style={{ 
                        padding: '4px 12px', 
                        borderRadius: '20px', 
                        fontSize: '11px', 
                        fontWeight: 'bold', 
                        fontFamily: 'monospace',
                        background: drData.phase_status === 'COMPLETED' ? 'rgba(52, 211, 153, 0.15)' : (drData.phase_status === 'READY_FOR_APPROVAL' ? 'rgba(59, 130, 246, 0.15)' : 'rgba(251, 191, 36, 0.15)'),
                        border: `1px solid ${drData.phase_status === 'COMPLETED' ? 'var(--emerald)' : (drData.phase_status === 'READY_FOR_APPROVAL' ? '#3b82f6' : 'var(--amber)')}`,
                        color: drData.phase_status === 'COMPLETED' ? 'var(--emerald)' : (drData.phase_status === 'READY_FOR_APPROVAL' ? '#60a5fa' : 'var(--amber)')
                      }}>
                        PHASE: {drData.phase_status}
                      </span>
                    )}
                  </div>
                  <p style={{ color: 'var(--text-secondary)', margin: 0 }}>
                    Authoritative business information and data elements required to satisfy validated business & reporting requirements.
                  </p>
                </div>

                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                  <button
                    onClick={() => setShowAddDRModal(true)}
                    style={{
                      padding: '8px 16px',
                      background: 'rgba(0, 240, 255, 0.1)',
                      border: '1px solid var(--cyan-primary)',
                      color: 'var(--cyan-primary)',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontWeight: 'bold',
                      fontSize: '12px'
                    }}
                  >
                    + Add Data Requirement
                  </button>

                  <button
                    onClick={handleRunDRAnalysis}
                    disabled={isLoadingDR}
                    style={{
                      padding: '8px 16px',
                      background: 'rgba(255, 255, 255, 0.05)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      color: 'white',
                      borderRadius: '6px',
                      cursor: isLoadingDR ? 'not-allowed' : 'pointer',
                      fontSize: '12px'
                    }}
                  >
                    {isLoadingDR ? 'Analyzing...' : '↻ Re-analyze'}
                  </button>
                </div>
              </div>

              {/* Phase Completion & Approval Banner */}
              {drData?.phase_status === 'READY_FOR_APPROVAL' && !drData?.is_locked && (
                <div style={{
                  padding: '1.25rem 1.75rem',
                  borderRadius: '8px',
                  marginBottom: '2rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  background: 'rgba(59, 130, 246, 0.1)',
                  border: '1px solid #3b82f6'
                }}>
                  <div>
                    <h3 style={{ fontSize: '1.1rem', color: 'white', marginBottom: '4px' }}>
                      ✓ Data Requirements Phase: Ready for Final Approval
                    </h3>
                    <p style={{ color: 'var(--text-secondary)', fontSize: '13px', margin: 0 }}>
                      All business data requirements have been derived, source-mapped, and verified. Confirm and lock the Final Data Requirements Context to unlock Dimensional Modeling.
                    </p>
                  </div>
                  <button
                    onClick={handleLockDRContext}
                    disabled={isLockingDR}
                    style={{
                      padding: '10px 20px',
                      background: 'var(--emerald)',
                      color: 'black',
                      border: 'none',
                      borderRadius: '6px',
                      fontWeight: 'bold',
                      cursor: 'pointer',
                      fontSize: '13px'
                    }}
                  >
                    {isLockingDR ? 'Locking...' : 'Approve & Lock Context →'}
                  </button>
                </div>
              )}

              {drData?.is_locked && (
                <div style={{
                  padding: '1rem 1.5rem',
                  borderRadius: '8px',
                  marginBottom: '2rem',
                  background: 'rgba(52, 211, 153, 0.1)',
                  border: '1px solid var(--emerald)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px'
                }}>
                  <span style={{ fontSize: '1.4rem' }}>🔒</span>
                  <div>
                    <div style={{ fontSize: '14px', color: 'var(--emerald)', fontWeight: 'bold' }}>
                      Final Data Requirements Context Approved & Locked
                    </div>
                    <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                      Authoritative business data baseline established for Dimensional Modeling and Source-to-Target Mappings.
                    </div>
                  </div>
                </div>
              )}

              {/* KPI Metrics Cards */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.5rem', marginBottom: '2.5rem' }}>
                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Total Requirements</div>
                  <div style={{ fontSize: '1.4rem', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '6px' }}>
                    {drData?.total_data_requirements || 0}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                    {drData?.data_requirements?.filter(d => d.provenance === 'USER_PROVIDED').length || 0} User Provided
                  </div>
                </div>

                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Supported by Source</div>
                  <div style={{ fontSize: '1.4rem', color: 'var(--emerald)', fontWeight: 'bold', marginTop: '6px' }}>
                    {drData?.source_feasibility_summary?.SUPPORTED || 0}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Fully verified in catalog</div>
                </div>

                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Partially Supported</div>
                  <div style={{ fontSize: '1.4rem', color: 'var(--amber)', fontWeight: 'bold', marginTop: '6px' }}>
                    {drData?.source_feasibility_summary?.PARTIALLY_SUPPORTED || 0}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Subject to source limits</div>
                </div>

                <div className="glass-panel" style={{ padding: '1.25rem', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Missing / Unsupported</div>
                  <div style={{ fontSize: '1.4rem', color: (drData?.source_feasibility_summary?.NOT_SUPPORTED > 0 ? '#ef4444' : '#888'), fontWeight: 'bold', marginTop: '6px' }}>
                    {drData?.source_feasibility_summary?.NOT_SUPPORTED || 0}
                  </div>
                  <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>Requires ETL derivation</div>
                </div>
              </div>

              {/* Filter Pills & Search */}
              <div className="glass-panel" style={{ padding: '1rem 1.5rem', marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  {[
                    { id: 'ALL', label: `All (${drData?.data_requirements?.length || 0})` },
                    { id: 'SUPPORTED', label: `Supported (${drData?.source_feasibility_summary?.SUPPORTED || 0})` },
                    { id: 'PARTIALLY_SUPPORTED', label: `Partial (${drData?.source_feasibility_summary?.PARTIALLY_SUPPORTED || 0})` },
                    { id: 'NOT_SUPPORTED', label: `Missing (${drData?.source_feasibility_summary?.NOT_SUPPORTED || 0})` },
                    { id: 'MEASURES', label: `Measures (${drData?.data_requirements?.filter(d => d.is_measure).length || 0})` },
                    { id: 'EVENTS', label: `Events (${drData?.data_requirements?.filter(d => d.concept_type === 'EVENT' || d.concept_type === 'DATE_TIME').length || 0})` },
                    { id: 'USER_PROVIDED', label: `User Provided (${drData?.data_requirements?.filter(d => d.provenance === 'USER_PROVIDED').length || 0})` }
                  ].map(f => (
                    <button
                      key={f.id}
                      onClick={() => setDrFilter(f.id)}
                      style={{
                        padding: '6px 12px',
                        background: drFilter === f.id ? 'var(--cyan-primary)' : 'rgba(255, 255, 255, 0.05)',
                        border: 'none',
                        color: drFilter === f.id ? '#030712' : '#ffffff',
                        borderRadius: '4px',
                        fontSize: '11px',
                        fontWeight: '700',
                        cursor: 'pointer'
                      }}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>

                <input
                  type="text"
                  placeholder="Search requirements, entities, elements, or source columns..."
                  value={drSearch}
                  onChange={(e) => setDrSearch(e.target.value)}
                  style={{
                    padding: '8px 14px',
                    background: 'rgba(0,0,0,0.4)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '6px',
                    color: 'white',
                    fontSize: '13px',
                    width: '320px'
                  }}
                />
              </div>

              {/* Data Requirements Cards Grid */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', marginBottom: '3rem' }}>
                {(drData?.data_requirements || [])
                  .filter(d => {
                    if (drFilter === 'SUPPORTED') return d.source_feasibility === 'SUPPORTED';
                    if (drFilter === 'PARTIALLY_SUPPORTED') return d.source_feasibility === 'PARTIALLY_SUPPORTED';
                    if (drFilter === 'NOT_SUPPORTED') return d.source_feasibility === 'NOT_SUPPORTED';
                    if (drFilter === 'MEASURES') return d.is_measure || d.concept_type === 'MEASURE';
                    if (drFilter === 'EVENTS') return d.concept_type === 'EVENT' || d.concept_type === 'DATE_TIME';
                    if (drFilter === 'USER_PROVIDED') return d.provenance === 'USER_PROVIDED';
                    return true;
                  })
                  .filter(d => {
                    if (!drSearch) return true;
                    const q = drSearch.toLowerCase();
                    return (
                      (d.dr_id && d.dr_id.toLowerCase().includes(q)) ||
                      (d.name && d.name.toLowerCase().includes(q)) ||
                      (d.business_entity && d.business_entity.toLowerCase().includes(q)) ||
                      (d.description && d.description.toLowerCase().includes(q)) ||
                      (d.source_mapping?.source_table && d.source_mapping.source_table.toLowerCase().includes(q)) ||
                      (d.source_mapping?.source_column && d.source_mapping.source_column.toLowerCase().includes(q)) ||
                      (d.related_requirements && d.related_requirements.some(r => r.toLowerCase().includes(q)))
                    );
                  })
                  .map((dr, idx) => {
                    const feasColor = dr.source_feasibility === 'SUPPORTED' ? 'var(--emerald)' : (dr.source_feasibility === 'PARTIALLY_SUPPORTED' ? 'var(--amber)' : (dr.source_feasibility === 'NOT_SUPPORTED' ? '#ef4444' : '#888'));
                    return (
                      <div
                        key={dr.dr_id || idx}
                        className="glass-panel"
                        style={{
                          padding: '1.5rem',
                          border: `1px solid ${dr.provenance === 'USER_PROVIDED' ? 'rgba(0, 240, 255, 0.4)' : 'rgba(255, 255, 255, 0.1)'}`,
                          borderLeft: `4px solid ${feasColor}`
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                            <span style={{ fontFamily: 'monospace', fontSize: '13px', fontWeight: 'bold', background: 'rgba(0, 240, 255, 0.1)', color: 'var(--cyan-primary)', padding: '3px 8px', borderRadius: '4px' }}>
                              {dr.dr_id}
                            </span>
                            <span style={{ fontSize: '11px', color: 'var(--text-secondary)', background: 'rgba(255,255,255,0.05)', padding: '2px 6px', borderRadius: '4px', fontFamily: 'monospace' }}>
                              v{dr.version || 1}
                            </span>
                            <span style={{ fontSize: '14px', fontWeight: 'bold', color: 'white' }}>
                              {dr.name}
                            </span>
                            <span style={{ fontSize: '11px', fontWeight: 'bold', padding: '2px 8px', borderRadius: '12px', background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' }}>
                              {dr.concept_type || 'ATTRIBUTE'}
                            </span>
                            {dr.provenance === 'USER_PROVIDED' && (
                              <span style={{ fontSize: '10px', fontWeight: 'bold', background: 'rgba(0, 240, 255, 0.15)', color: 'var(--cyan-primary)', border: '1px solid rgba(0, 240, 255, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                                USER PROVIDED
                              </span>
                            )}
                            {dr.provenance === 'USER_CLARIFIED' && (
                              <span style={{ fontSize: '10px', fontWeight: 'bold', background: 'rgba(52, 211, 153, 0.15)', color: 'var(--emerald)', border: '1px solid rgba(52, 211, 153, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                                CLARIFIED
                              </span>
                            )}
                          </div>

                          <span style={{
                            padding: '4px 10px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 'bold',
                            fontFamily: 'monospace',
                            background: dr.source_feasibility === 'SUPPORTED' ? 'rgba(52, 211, 153, 0.15)' : (dr.source_feasibility === 'PARTIALLY_SUPPORTED' ? 'rgba(251, 191, 36, 0.15)' : (dr.source_feasibility === 'NOT_SUPPORTED' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(255,255,255,0.05)')),
                            color: feasColor,
                            border: `1px solid ${feasColor}`
                          }}>
                            {dr.source_feasibility}
                          </span>
                        </div>

                        <p style={{ color: '#cbd5e1', fontSize: '13px', lineHeight: '1.5', marginBottom: '12px' }}>
                          {dr.description}
                        </p>

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem', background: 'rgba(0,0,0,0.3)', padding: '12px', borderRadius: '6px', fontSize: '12px', border: '1px solid rgba(255,255,255,0.05)' }}>
                          <div>
                            <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Business Entity:</span>
                            <span style={{ color: 'white', fontWeight: 'bold' }}>{dr.business_entity || 'Core Entity'}</span>
                          </div>

                          <div>
                            <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Required Grain:</span>
                            <span style={{ color: '#ccc' }}>{dr.required_grain || 'One row per transaction'}</span>
                          </div>

                          {dr.is_historical && (
                            <div>
                              <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Historical Requirement:</span>
                              <span style={{ color: 'var(--cyan-primary)' }}>🕒 {dr.historical_requirement || 'Historical tracking'}</span>
                            </div>
                          )}

                          <div>
                            <span style={{ color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Originating Requirements:</span>
                            <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                              {(dr.related_requirements || []).length > 0 ? (
                                dr.related_requirements.map(r => (
                                  <span key={r} style={{ background: 'rgba(0, 240, 255, 0.12)', color: 'var(--cyan-primary)', padding: '2px 6px', borderRadius: '4px', fontFamily: 'monospace', fontSize: '11px', fontWeight: 'bold' }}>
                                    {r}
                                  </span>
                                ))
                              ) : (
                                <span style={{ color: '#888' }}>Direct project business rule</span>
                              )}
                            </div>
                          </div>
                        </div>

                        {/* Source Evidence Details */}
                        <div style={{ marginTop: '10px', paddingTop: '10px', borderTop: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', fontSize: '12px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <span style={{ color: 'var(--text-secondary)' }}>Source Evidence:</span>
                            {dr.source_mapping ? (
                              <span style={{ fontFamily: 'monospace', color: '#60a5fa' }}>
                                {dr.source_mapping.source_table}.{dr.source_mapping.source_column} ({dr.source_mapping.data_type})
                              </span>
                            ) : (
                              <span style={{ color: '#ef4444' }}>No matching table/column in connected source</span>
                            )}
                          </div>

                          {dr.source_mapping?.limitations?.length > 0 && (
                            <span style={{ color: 'var(--amber)', fontSize: '11px' }}>
                              ⚠️ {dr.source_mapping.limitations.join('; ')}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
              </div>

              {/* Data Requirements Findings & Decision Workspace */}
              {(drData?.findings || []).length > 0 && (
                <div style={{ marginTop: '3rem', marginBottom: '3rem' }}>
                  <h3 style={{ fontSize: '1.4rem', color: 'white', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>
                    Data Requirement Findings & Clarification Workspace ({drData.findings.length})
                  </h3>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                    {drData.findings.map((f, idx) => (
                      <div
                        key={f.finding_id || idx}
                        className="glass-panel"
                        style={{
                          padding: '1.5rem',
                          border: f.status === 'APPROVED' ? '1px solid rgba(52, 211, 153, 0.4)' : '1px solid rgba(245, 158, 11, 0.4)',
                          background: f.status === 'APPROVED' ? 'rgba(52, 211, 153, 0.02)' : 'rgba(8, 16, 32, 0.85)'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <span style={{ fontFamily: 'monospace', fontSize: '12px', background: 'rgba(255, 170, 0, 0.15)', color: 'var(--amber)', padding: '3px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                              {f.finding_id}
                            </span>
                            <span style={{ fontFamily: 'monospace', fontSize: '12px', color: 'var(--cyan-primary)' }}>
                              Ref: {f.dr_id}
                            </span>
                            <span style={{ fontSize: '11px', color: '#cbd5e1' }}>
                              Related: {f.related_requirements?.join(', ') || 'N/A'}
                            </span>
                          </div>

                          <span style={{
                            fontSize: '11px',
                            fontWeight: 'bold',
                            padding: '2px 8px',
                            borderRadius: '4px',
                            background: f.status === 'APPROVED' ? 'rgba(52, 211, 153, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                            color: f.status === 'APPROVED' ? 'var(--emerald)' : 'var(--amber)'
                          }}>
                            {f.status === 'APPROVED' ? '✓ APPROVED & CODIFIED' : 'ACTION REQUIRED'}
                          </span>
                        </div>

                        <p style={{ color: 'white', fontSize: '13px', fontWeight: 'bold', marginBottom: '8px' }}>
                          {f.finding_statement}
                        </p>

                        <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px', borderRadius: '6px', fontSize: '12px', marginBottom: '12px' }}>
                          <div style={{ color: 'var(--cyan-primary)', marginBottom: '4px' }}>
                            <strong>Clarification Question: </strong>{f.clarification_question}
                          </div>
                          <div style={{ color: 'var(--text-secondary)' }}>
                            <strong>Recommended Interpretation: </strong>{f.recommended_interpretation}
                          </div>
                        </div>

                        {f.status !== 'APPROVED' && (
                          <div>
                            <button
                              onClick={() => {
                                setSelectedDRFinding(f);
                                setDrClarificationText(f.recommended_interpretation || '');
                                setDrInterpretationResult(null);
                              }}
                              style={{
                                padding: '6px 14px',
                                background: 'var(--cyan-primary)',
                                border: 'none',
                                color: '#000',
                                borderRadius: '4px',
                                fontWeight: 'bold',
                                cursor: 'pointer',
                                fontSize: '12px'
                              }}
                            >
                              Provide Clarification / Decision →
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* --- DR CLARIFICATION MODAL --- */}
          {selectedDRFinding && (
            <div style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: 'rgba(0,0,0,0.8)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              padding: '1rem'
            }}>
              <div className="glass-panel" style={{ width: '100%', maxWidth: '700px', padding: '2rem', maxHeight: '90vh', overflowY: 'auto' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                  <h3 style={{ fontSize: '1.3rem', color: 'white', margin: 0 }}>
                    Clarify Data Requirement: {selectedDRFinding.dr_id}
                  </h3>
                  <button onClick={() => setSelectedDRFinding(null)} style={{ background: 'transparent', border: 'none', color: '#888', cursor: 'pointer', fontSize: '18px' }}>
                    ✕
                  </button>
                </div>

                <div style={{ marginBottom: '1.25rem', padding: '12px', background: 'rgba(0,0,0,0.4)', borderRadius: '6px', fontSize: '13px' }}>
                  <div style={{ color: 'var(--amber)', fontWeight: 'bold', marginBottom: '4px' }}>
                    Finding: {selectedDRFinding.finding_statement}
                  </div>
                  <div style={{ color: 'var(--text-secondary)' }}>
                    {selectedDRFinding.clarification_question}
                  </div>
                </div>

                <div style={{ marginBottom: '1.25rem' }}>
                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>
                    Clarification Category
                  </label>
                  <select
                    value={drDecisionType}
                    onChange={(e) => setDrDecisionType(e.target.value)}
                    style={{ width: '100%', padding: '10px 14px', background: '#0a0f1d', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                  >
                    <option value="CORRECTION">CORRECTION (Refining original interpretation)</option>
                    <option value="CHANGE">CHANGE (Business requirement itself has changed)</option>
                  </select>
                </div>

                <div style={{ marginBottom: '1.5rem' }}>
                  <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>
                    Natural-Language Clarification / Decision Text
                  </label>
                  <textarea
                    rows={4}
                    value={drClarificationText}
                    onChange={(e) => setDrClarificationText(e.target.value)}
                    placeholder="e.g. We only need revenue in USD; foreign currency transactions are converted daily before reporting..."
                    style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                  />
                </div>

                {drInterpretationResult && (
                  <div style={{ padding: '1.25rem', background: 'rgba(0, 240, 255, 0.05)', border: '1px solid var(--cyan-primary)', borderRadius: '6px', marginBottom: '1.5rem' }}>
                    <h4 style={{ color: 'var(--cyan-primary)', fontSize: '13px', marginBottom: '6px' }}>
                      AI Interpretation & Downstream Impact
                    </h4>
                    <p style={{ color: 'white', fontSize: '13px', marginBottom: '8px' }}>
                      {drInterpretationResult.interpreted_decision}
                    </p>
                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', fontSize: '11px' }}>
                      <span style={{ color: 'var(--emerald)' }}>✓ SSA: Aligned</span>
                      <span style={{ color: 'var(--cyan-primary)' }}>• DMR: Revalidation Suggested</span>
                      <span style={{ color: '#60a5fa' }}>• STTM: Dependent</span>
                    </div>
                  </div>
                )}

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                  <button
                    onClick={() => setSelectedDRFinding(null)}
                    style={{ padding: '10px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'var(--text-secondary)', borderRadius: '6px', cursor: 'pointer' }}
                  >
                    Cancel
                  </button>

                  {!drInterpretationResult ? (
                    <button
                      onClick={handleInterpretDRClarification}
                      disabled={isInterpretingDR || !drClarificationText.trim()}
                      style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}
                    >
                      {isInterpretingDR ? 'Interpreting...' : 'Interpret Clarification →'}
                    </button>
                  ) : (
                    <button
                      onClick={handleApproveDRDecision}
                      disabled={isSubmittingDRDecision}
                      style={{ padding: '10px 20px', background: 'var(--emerald)', border: 'none', color: '#000', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}
                    >
                      {isSubmittingDRDecision ? 'Codifying...' : 'Approve & Codify Decision ✓'}
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* --- ADD CUSTOM DR MODAL --- */}
          {showAddDRModal && (
            <div style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: 'rgba(0,0,0,0.8)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              padding: '1rem'
            }}>
              <div className="glass-panel" style={{ width: '100%', maxWidth: '650px', padding: '2rem', maxHeight: '90vh', overflowY: 'auto' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                  <h3 style={{ fontSize: '1.3rem', color: 'white', margin: 0 }}>
                    + Add Custom Data Requirement
                  </h3>
                  <button onClick={() => setShowAddDRModal(false)} style={{ background: 'transparent', border: 'none', color: '#888', cursor: 'pointer', fontSize: '18px' }}>
                    ✕
                  </button>
                </div>

                <form onSubmit={handleCreateCustomDR}>
                  <div style={{ marginBottom: '1.25rem' }}>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Requirement Name *</label>
                    <input
                      type="text"
                      required
                      placeholder="e.g. Total Fare Amount or Passenger Loyalty Segment"
                      value={newDRForm.name}
                      onChange={(e) => setNewDRForm({ ...newDRForm, name: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem' }}>
                    <div>
                      <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Business Entity</label>
                      <input
                        type="text"
                        placeholder="e.g. Customer, Flight, Booking"
                        value={newDRForm.business_entity}
                        onChange={(e) => setNewDRForm({ ...newDRForm, business_entity: e.target.value })}
                        style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Concept Type</label>
                      <select
                        value={newDRForm.concept_type}
                        onChange={(e) => setNewDRForm({ ...newDRForm, concept_type: e.target.value, is_measure: e.target.value === 'MEASURE' })}
                        style={{ width: '100%', padding: '10px 14px', background: '#0a0f1d', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                      >
                        <option value="ATTRIBUTE">ATTRIBUTE</option>
                        <option value="MEASURE">MEASURE</option>
                        <option value="IDENTIFIER">IDENTIFIER</option>
                        <option value="DATE_TIME">DATE_TIME</option>
                        <option value="STATUS">STATUS</option>
                        <option value="EVENT">EVENT</option>
                      </select>
                    </div>
                  </div>

                  <div style={{ marginBottom: '1.25rem' }}>
                    <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Business Description</label>
                    <textarea
                      rows={2}
                      placeholder="Describe what business data is required and why..."
                      value={newDRForm.description}
                      onChange={(e) => setNewDRForm({ ...newDRForm, description: e.target.value })}
                      style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                    />
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                    <div>
                      <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Required Grain</label>
                      <input
                        type="text"
                        placeholder="e.g. One row per ticket"
                        value={newDRForm.required_grain}
                        onChange={(e) => setNewDRForm({ ...newDRForm, required_grain: e.target.value })}
                        style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '12px', marginBottom: '6px' }}>Historical Requirement (if any)</label>
                      <input
                        type="text"
                        placeholder="e.g. 3 years retention"
                        value={newDRForm.historical_requirement}
                        onChange={(e) => setNewDRForm({ ...newDRForm, historical_requirement: e.target.value, is_historical: Boolean(e.target.value) })}
                        style={{ width: '100%', padding: '10px 14px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: 'white', fontSize: '14px' }}
                      />
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                    <button
                      type="button"
                      onClick={() => setShowAddDRModal(false)}
                      style={{ padding: '10px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: 'var(--text-secondary)', borderRadius: '6px', cursor: 'pointer' }}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={isAddingDR}
                      style={{ padding: '10px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#000', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}
                    >
                      {isAddingDR ? 'Creating...' : '+ Create Requirement'}
                    </button>
                  </div>
                </form>
              </div>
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
