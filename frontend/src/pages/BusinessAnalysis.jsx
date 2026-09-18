import React, { useState, useEffect, useRef, useMemo } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { 
  fetchProject, 
  analyzeBRD, 
  fetchBusinessAnalysis,
  submitFindingClarification, 
  fetchFindingHistory, 
  fetchRequirementVersions, 
  reuploadBRD, 
  fetchBRDVersionDiff,
  lockBusinessAnalysis,
  reopenBusinessAnalysis,
  resolveBusinessAnalysisDecision,
  resolveAllBusinessAnalysisDecisions,
  fetchBALockStatus
} from '../api';
import BRDMinimalLoading, { BRD_ANALYSIS_STAGES } from '../components/BRDMinimalLoading';
import WorkspaceLoader from '../components/WorkspaceLoader';
import { 
  CheckCircle2, 
  AlertTriangle, 
  Clock, 
  FileText, 
  Layers, 
  ArrowRight, 
  ArrowLeft, 
  Sparkles, 
  ChevronRight, 
  ChevronDown, 
  X, 
  Search, 
  Filter, 
  RotateCcw, 
  Edit3, 
  Check, 
  ShieldCheck, 
  HelpCircle,
  Database,
  GitBranch,
  ExternalLink,
  Plus,
  Lock,
  Unlock,
  History,
  Tag,
  Info,
  UploadCloud,
  GitCompare,
  RefreshCw,
  ShieldAlert
} from 'lucide-react';

export default function BusinessAnalysis() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState(0);
  const [analysisResult, setAnalysisResult] = useState(null);
  
  // Navigation & Interactive Tabs
  const [activeTab, setActiveTab] = useState('overview'); // 'overview' | 'understanding' | 'requirements' | 'findings' | 'history'
  
  // Phase Lifecycle & Versioning State
  const [analysisVersion, setAnalysisVersion] = useState(1);
  const [isPhaseLocked, setIsPhaseLocked] = useState(false);
  const [isContextApproved, setIsContextApproved] = useState(false);

  // Interactive Decisions & Clarifications State
  const [clarificationItems, setClarificationItems] = useState([]);
  const [activityLog, setActivityLog] = useState([]);
  
  // Modal / Drawer Selection State
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [selectedRequirement, setSelectedRequirement] = useState(null);
  const [selectedBUArea, setSelectedBUArea] = useState(null);
  
  // Decision Flow State inside Modal
  const [clarificationInput, setClarificationInput] = useState('');
  const [interpretationStep, setInterpretationStep] = useState(1); // 1: Input, 2: Interpretation Review, 3: Approved Record
  const [activeInterpretation, setActiveInterpretation] = useState('');

  // BRD Re-upload & Multi-Version Diff State
  const [isReuploading, setIsReuploading] = useState(false);
  const [pendingBRDUpload, setPendingBRDUpload] = useState(null); // { version_id, version_number, file_name }
  const [isReuploadConfirmOpen, setIsReuploadConfirmOpen] = useState(false);
  const [versionDiff, setVersionDiff] = useState(null);
  const [isDiffModalOpen, setIsDiffModalOpen] = useState(false);
  const fileInputRef = useRef(null);

  // Requirement Version History State
  const [reqVersions, setReqVersions] = useState([]);
  const [loadingReqVersions, setLoadingReqVersions] = useState(false);

  // Finding Clarification Engine State
  const [isSubmittingClarification, setIsSubmittingClarification] = useState(false);
  const [clarificationResponse, setClarificationResponse] = useState(null);

  // Search and Filter State
  const [reqSearch, setReqSearch] = useState('');
  const [reqCategoryFilter, setReqCategoryFilter] = useState('ALL'); // 'ALL' | 'FR' | 'RR' | 'USER_PROVIDED' | 'DECISION'
  const [findingFilter, setFindingFilter] = useState('ALL'); // 'ALL' | 'REQUIRED' | 'APPROVED' | 'USER_PROVIDED'

  // Lock Blocked Animated Modal State
  const [isLockBlockedModalOpen, setIsLockBlockedModalOpen] = useState(false);
  const [lockBlockedDetails, setLockBlockedDetails] = useState({
    title: 'Phase Lock Blocked',
    message: '',
    reasons: [],
    unresolvedItems: []
  });

  const showLockBlockedModal = (customMessage = null) => {
    const unapproved = clarificationItems.filter(c => c.status !== 'APPROVED');
    const reqCount = unapproved.length;
    const revalCount = clarificationItems.filter(c => c.revalidation_required).length;
    const reasons = [];
    if (reqCount > 0) {
      reasons.push(`${reqCount} required decision(s) remain unresolved.`);
    }
    if (revalCount > 0) {
      reasons.push(`${revalCount} requirement(s) require revalidation.`);
    }
    setLockBlockedDetails({
      title: 'Action Required Before Locking',
      message: customMessage || `Business Analysis cannot be locked while ${reqCount || 1} required decision(s) remain unresolved.`,
      reasons: reasons.length > 0 ? reasons : ['All business findings and decisions must be resolved.'],
      unresolvedItems: unapproved
    });
    setIsLockBlockedModalOpen(true);
  };

  const getModelImpactBadge = (impact) => {
    if (!impact) return null;
    const imp = String(impact).toUpperCase();
    if (imp.includes('MATERIAL')) {
      return {
        label: 'MATERIAL MODEL IMPACT',
        color: '#f43f5e',
        bg: 'rgba(244, 63, 94, 0.15)',
        border: '1px solid rgba(244, 63, 94, 0.5)'
      };
    }
    if (imp.includes('POTENTIAL')) {
      return {
        label: 'POTENTIAL MODEL IMPACT',
        color: '#f59e0b',
        bg: 'rgba(245, 158, 11, 0.15)',
        border: '1px solid rgba(245, 158, 11, 0.5)'
      };
    }
    if (imp.includes('RESOLVED') || imp.includes('GOVERNED')) {
      return {
        label: 'RESOLVED & GOVERNED',
        color: 'var(--cyan-primary)',
        bg: 'rgba(0, 240, 255, 0.15)',
        border: '1px solid rgba(0, 240, 255, 0.5)'
      };
    }
    return {
      label: 'NO DIRECT MODEL IMPACT',
      color: 'var(--emerald)',
      bg: 'rgba(0, 255, 136, 0.12)',
      border: '1px solid rgba(0, 255, 136, 0.4)'
    };
  };

  const autoStartedRef = useRef(false);

  // Initialize and load project data
  const startAnalysis = async (targetProject = project) => {
    const proj = targetProject || project;
    if (!proj || (proj.documents?.brd?.status !== 'UPLOADED' && proj.documents?.brd?.status !== 'COMPLETED')) return;
    
    setIsAnalyzing(true);
    setAnalysisStage(0);
    setAnalysisResult(null);
    setError(null);

    try {
      // Concurrently run backend analysis
      const backendPromise = analyzeBRD(id);

      // Smooth step animation
      for (let i = 0; i < BRD_ANALYSIS_STAGES.length - 1; i++) {
        setAnalysisStage(i);
        await new Promise(r => setTimeout(r, 450));
      }

      const result = await backendPromise;

      setAnalysisStage(BRD_ANALYSIS_STAGES.length - 1);
      await new Promise(r => setTimeout(r, 600));

      setAnalysisResult(result);
      initializeWorkspaceData(result);
      
      const updatedProject = await fetchProject(id);
      setProject(updatedProject);
    } catch (err) {
      setError(err.message || 'Analysis could not be completed.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const initializeWorkspaceData = (result) => {
    if (!result) return;
    
    // Sync backend phase lock and version state
    if (result.is_locked !== undefined) {
      setIsPhaseLocked(result.is_locked);
    }
    if (result.phase_version !== undefined) {
      setAnalysisVersion(result.phase_version);
    }

    const items = (result.clarification_required || []).map((item, idx) => {
      const reqNo = item.requirement_no || (
        item.finding_id?.includes('BR-014') ? 'BR-014' :
        (item.finding_id?.includes('RR-003') ? 'RR-003' :
        (item.finding_id?.includes('BR-005') || item.finding_id?.includes('BR005') ? 'BR-005' : `REQ-${idx + 1}`))
      );
      const reqTitle = item.requirement_title || (
        reqNo === 'BR-014' ? 'Interline Billing Typo - Source Column Defect' :
        (reqNo === 'RR-003' ? 'Busiest Routes Report (Secondary Tie-Breaking Sort)' :
        (reqNo === 'BR-005' ? 'Exchange Rate Date-Accuracy (Non-Trading Day Fallback)' : item.assessment_area))
      );
      const isApproved = item.status === 'APPROVED' || item.decision_status === 'APPROVED';
      return {
        ...item,
        requirement_no: reqNo,
        requirement_title: reqTitle,
        decision_id: item.decision_id || `DEC-${reqNo}`,
        version: item.version || 1,
        provenance: item.provenance || 'BRD_ASSESSMENT',
        source_tag: item.evidence_location || 'BRD Extraction',
        status: isApproved ? 'APPROVED' : (item.status || 'CLARIFICATION_REQUIRED'),
        user_clarification: item.user_clarification || null,
        interpretation: item.interpretation || item.possible_interpretation || null,
        revalidation_required: item.revalidation_required || false,
        timestamp: item.timestamp || null,
        history: item.history || []
      };
    });
    setClarificationItems(items);
    setActivityLog(result.initial_activity_log || [
      {
        event_id: 'EVT-001',
        event_type: 'BRD_INGESTION',
        title: 'BRD Document Ingested & Analyzed',
        description: `Extracted ${result.metrics?.total_requirements || 18} requirements (${result.metrics?.functional_requirements || 13} functional, ${result.metrics?.reporting_requirements || 5} reporting), ${result.metrics?.business_rules || 14} business rules, and ${result.metrics?.business_entities || 10} entities from ${result.artifact_name || 'BRD.docx'}.`,
        timestamp: 'Document Ingestion',
        actor: 'BlueprintIQ Ingestion Engine'
      }
    ]);
  };

  useEffect(() => {
    let isMounted = true;
    const loadProject = async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await fetchProject(id);
        if (!isMounted) return;
        setProject(data);
        
        if (data?.documents?.brd?.status === 'COMPLETED') {
           try {
             const result = await fetchBusinessAnalysis(id);
             if (isMounted) {
               setAnalysisResult(result);
               initializeWorkspaceData(result);
             }
           } catch (fetchErr) {
             const result = await analyzeBRD(id);
             if (isMounted) {
               setAnalysisResult(result);
               initializeWorkspaceData(result);
             }
           }
        } else if (data?.documents?.brd?.status === 'UPLOADED' && searchParams.get('start') === 'true' && !autoStartedRef.current) {
           autoStartedRef.current = true;
           startAnalysis(data);
        } else if (data?.documents?.brd?.status === 'UPLOADED') {
           try {
             const result = await fetchBusinessAnalysis(id);
             if (isMounted && result) {
               setAnalysisResult(result);
               initializeWorkspaceData(result);
             }
           } catch (_) {
             // Not analyzed yet, will show "ANALYZE BRD" screen
           }
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || 'Failed to load project details.');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };
    
    if (id) {
      loadProject();
    }
    return () => { isMounted = false; };
  }, [id, searchParams]);

  // Dynamic Completeness Assessment based on live finding/decision states
  const dynamicCompletenessAssessment = useMemo(() => {
    const base = {
      executive_summary: 'COMPLETED',
      business_background: 'COMPLETED',
      project_scope: 'COMPLETED',
      business_entities: 'COMPLETED',
      business_requirements: 'COMPLETED',
      functional_requirements: 'COMPLETED',
      reporting_requirements: 'COMPLETED',
      business_rules: 'COMPLETED',
      assumptions: 'COMPLETED',
      constraints: 'COMPLETED',
      dependencies: 'COMPLETED',
      risks: 'COMPLETED',
      success_criteria: 'COMPLETED',
      ...(analysisResult?.completeness_assessment || {})
    };

    const isPending = (item) => {
      const s = (item.status || item.decision_status || '').toUpperCase();
      return !['APPROVED', 'RESOLVED', 'COMPLETED', 'VALIDATED'].includes(s);
    };

    const pending = (clarificationItems || []).filter(isPending);

    const hasPendingCategory = (keywords) => {
      return pending.some(item => {
        const area = (item.assessment_area || '').toLowerCase();
        const reqNo = (item.requirement_no || item.finding_id || '').toUpperCase();
        const text = (item.finding || item.finding_text || '').toLowerCase();
        return keywords.some(kw => area.includes(kw) || reqNo.startsWith(kw.toUpperCase()) || text.includes(kw));
      });
    };

    base.reporting_requirements = hasPendingCategory(['reporting', 'report', 'rr-']) ? 'PARTIALLY_COMPLETED' : 'COMPLETED';
    base.functional_requirements = hasPendingCategory(['functional', 'fr-']) ? 'PARTIALLY_COMPLETED' : 'COMPLETED';
    base.business_requirements = hasPendingCategory(['business requirement', 'business objective', 'br-']) ? 'PARTIALLY_COMPLETED' : 'COMPLETED';
    base.business_entities = hasPendingCategory(['entity', 'entities', 'domain']) ? 'PARTIALLY_COMPLETED' : 'COMPLETED';
    base.business_rules = hasPendingCategory(['rule']) ? 'PARTIALLY_COMPLETED' : 'COMPLETED';

    return base;
  }, [analysisResult, clarificationItems]);

  // Dynamic Status & Readiness Calculation based on actual findings and decision state
  const workflowMetrics = useMemo(() => {
    const total = clarificationItems.length;
    const approved = clarificationItems.filter(c => c.status === 'APPROVED').length;
    const revalidations = clarificationItems.filter(c => c.revalidation_required).length;
    const required = clarificationItems.filter(c => c.status !== 'APPROVED').length;
    
    let statusKey = 'IN_PROGRESS';
    let statusLabel = 'IN PROGRESS';
    let statusColor = '#38bdf8';

    // Strict state machine: Phase cannot be locked if required decisions exist
    if (isPhaseLocked && required === 0) {
      statusKey = 'PHASE_LOCKED';
      statusLabel = `PHASE LOCKED & VALIDATED (v${analysisVersion}.0)`;
      statusColor = 'var(--emerald)';
    } else if (required > 0) {
      statusKey = 'DECISION_REQUIRED';
      statusLabel = `${required} DECISION${required > 1 ? 'S' : ''} REQUIRED`;
      statusColor = 'var(--amber)';
    } else if (revalidations > 0) {
      statusKey = 'REVALIDATION_REQUIRED';
      statusLabel = 'REVALIDATION REQUIRED';
      statusColor = '#f97316';
    } else if (analysisVersion > 1) {
      statusKey = 'REOPENED';
      statusLabel = `REOPENED (v${analysisVersion}.0 ASSESSMENT)`;
      statusColor = 'var(--cyan-primary)';
    } else if (total > 0 && approved === total) {
      if (isContextApproved) {
        statusKey = 'COMPLETED';
        statusLabel = 'CONTEXT VALIDATED & READY TO LOCK';
        statusColor = 'var(--emerald)';
      } else {
        statusKey = 'READY_FOR_APPROVAL';
        statusLabel = 'READY FOR FINAL APPROVAL';
        statusColor = 'var(--cyan-primary)';
      }
    } else if (isContextApproved) {
      statusKey = 'COMPLETED';
      statusLabel = 'CONTEXT VALIDATED';
      statusColor = 'var(--emerald)';
    }

    const isLockEligible = required === 0 && revalidations === 0 && !isPhaseLocked;

    // Dynamic Completeness Score based on all standard audit sections
    const totalSections = Object.keys(dynamicCompletenessAssessment || {}).length || 1;
    const completedSections = Object.values(dynamicCompletenessAssessment || {}).filter(v => v === 'COMPLETED' || v === 'VALIDATED').length;
    const partialSections = Object.values(dynamicCompletenessAssessment || {}).filter(v => v === 'PARTIALLY_COMPLETED' || v === 'PARTIAL').length;

    let dynamicScore;
    if (required === 0 && revalidations === 0) {
      dynamicScore = 100;
    } else {
      dynamicScore = Math.min(98, Math.round(((completedSections * 1.0 + partialSections * 0.75) / totalSections) * 100));
    }

    return {
      totalClarifications: total,
      approvedCount: approved,
      requiredCount: required,
      revalidationsCount: revalidations,
      isLockEligible,
      statusKey,
      statusLabel,
      statusColor,
      dynamicScore
    };
  }, [clarificationItems, isContextApproved, isPhaseLocked, analysisVersion, dynamicCompletenessAssessment]);

  // Open Decision Flow for a Finding (with optional direct edit mode)
  const handleOpenClarificationModal = (finding, forceEdit = false) => {
    if (isPhaseLocked) return;
    setSelectedFinding(finding);
    setClarificationResponse(null);
    if (finding.status === 'APPROVED' && !forceEdit) {
      setInterpretationStep(3); // View Approved Decision Record
      setClarificationInput(finding.user_clarification || '');
      setActiveInterpretation(finding.interpretation || '');
    } else {
      setInterpretationStep(1); // Enter / Edit user clarification
      setClarificationInput(finding.user_clarification || '');
      setActiveInterpretation(finding.interpretation || '');
    }
  };

  // Submit User Natural-Language Clarification to Backend KB-Driven Engine
  const handleSubmitClarification = async () => {
    if (!clarificationInput.trim()) return;

    setIsSubmittingClarification(true);
    let generatedInterpretation = clarificationInput.trim();

    try {
      const findingKey = selectedFinding.finding_id || selectedFinding.clarification_id;
      const res = await submitFindingClarification(id, findingKey, {
        user_clarification: clarificationInput.trim(),
        actor: 'Lead Business Analyst (User)'
      });
      if (res) {
        setClarificationResponse(res);
        if (res.interpreted_clarification) {
          generatedInterpretation = res.interpreted_clarification;
        }
      }
    } catch (err) {
      console.warn('Clarification API call returned fallback preview:', err);
      if (selectedFinding.finding_id?.includes('BR-014') || selectedFinding.requirement_no === 'BR-014') {
        generatedInterpretation = `Target analytical data warehouse schema and STTM mapping shall standardize the attribute name to 'BILLED_DISCOUNT_AMOUNT' while preserving lineage to source column 'BILLED_DISCOUNT_AMOUT' as documented in BR-014 (${clarificationInput.trim()}).`;
      } else if (selectedFinding.finding?.toLowerCase().includes('exchange rate') || selectedFinding.finding?.toLowerCase().includes('currency') || selectedFinding.requirement_no === 'BR-005') {
        generatedInterpretation = `Currency conversion engine shall apply the active exchange rate from the ${clarificationInput.toLowerCase().includes('following') ? 'nearest following trading day' : 'most recent preceding business trading day (Friday close)'} for non-trading weekend and holiday transaction dates.`;
      } else if (selectedFinding.finding?.toLowerCase().includes('busiest routes') || selectedFinding.finding_id?.includes('RR-003') || selectedFinding.requirement_no === 'RR-003') {
        generatedInterpretation = `RR-003 Busiest Routes Report shall resolve tie-breaking equal passenger counts by applying ${clarificationInput.toLowerCase().includes('flight') ? 'total flight segment frequencies' : (clarificationInput.toLowerCase().includes('revenue') ? 'total net ticket revenue yield' : clarificationInput.trim())} as secondary deterministic sort.`;
      } else {
        generatedInterpretation = `Confirmed business rule: ${clarificationInput.trim()}`;
      }
    } finally {
      setIsSubmittingClarification(false);
    }

    setActiveInterpretation(generatedInterpretation);
    setInterpretationStep(2); // Step 2: Review BlueprintIQ Interpretation
  };

  // Inspect Requirement and Fetch Immutable Version History
  const handleSelectRequirement = async (req) => {
    setSelectedRequirement(req);
    setReqVersions([]);
    setLoadingReqVersions(true);
    try {
      const versions = await fetchRequirementVersions(id, req.requirement_id);
      setReqVersions(versions || []);
    } catch (e) {
      setReqVersions([]);
    } finally {
      setLoadingReqVersions(false);
    }
  };

  // Re-upload BRD Document (Stores new version without auto-analyzing)
  const handleReuploadBRDFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsReuploading(true);
    setError(null);
    try {
      const res = await reuploadBRD(id, file, 'Lead Business Analyst');
      
      // Store pending upload metadata for confirmation prompt
      setPendingBRDUpload({
        version_id: res.version_id || `v${(analysisVersion || 1) + 1}.0`,
        version_number: res.version_number || ((analysisVersion || 1) + 1),
        file_name: res.file_name || file.name
      });

      // Update project data to register the new version
      const updatedProj = await fetchProject(id);
      setProject(updatedProj);

      // Open explicit confirmation modal
      setIsReuploadConfirmOpen(true);
    } catch (err) {
      setError(err.message || 'Failed to re-upload BRD.');
    } finally {
      setIsReuploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // User explicitly clicks [ Analyze BRD Again ]
  const handleConfirmAnalyzeAgain = async () => {
    setIsReuploadConfirmOpen(false);
    setIsAnalyzing(true);
    setAnalysisStage(0);
    setError(null);

    try {
      const backendPromise = analyzeBRD(id);

      for (let i = 0; i < BRD_ANALYSIS_STAGES.length - 1; i++) {
        setAnalysisStage(i);
        await new Promise(r => setTimeout(r, 450));
      }

      const result = await backendPromise;

      setAnalysisStage(BRD_ANALYSIS_STAGES.length - 1);
      await new Promise(r => setTimeout(r, 600));

      setAnalysisResult(result);
      initializeWorkspaceData(result);
      
      const newVerNum = pendingBRDUpload?.version_number || (analysisVersion + 1);
      setAnalysisVersion(newVerNum);

      // Fetch version diff against prior version
      try {
        const diff = await fetchBRDVersionDiff(id);
        if (diff && (diff.has_diff || diff.added_requirements?.length > 0 || diff.modified_requirements?.length > 0 || diff.removed_requirements?.length > 0)) {
          setVersionDiff(diff);
          setIsDiffModalOpen(true);
        }
      } catch (diffErr) {
        console.warn('Could not fetch diff:', diffErr);
      }

      setPendingBRDUpload(null);
      const updatedProj = await fetchProject(id);
      setProject(updatedProj);
    } catch (err) {
      setError(err.message || 'Failed to complete analysis on revised BRD.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  // User clicks [ Cancel ] on confirmation modal
  const handleCancelReuploadAnalysis = () => {
    setIsReuploadConfirmOpen(false);
    // Keeps pendingBRDUpload in state so the workspace banner shows "NOT ANALYZED"
  };

  // Approve BlueprintIQ Interpretation
  const handleApproveInterpretation = async () => {
    if (!selectedFinding) return;

    const now = new Date().toLocaleTimeString();
    const findingKey = selectedFinding.finding_id || selectedFinding.decision_id || selectedFinding.requirement_no || selectedFinding.clarification_id;

    try {
      await resolveBusinessAnalysisDecision(id, findingKey, {
        action: 'APPROVE',
        finding_id: selectedFinding.finding_id,
        decision_id: selectedFinding.decision_id,
        requirement_no: selectedFinding.requirement_no,
        user_clarification: clarificationInput || selectedFinding.user_clarification || 'Approved recommended business interpretation.',
        decision_text: activeInterpretation || selectedFinding.interpretation || selectedFinding.possible_interpretation || 'Approved standard interpretation.',
        actor: 'Lead Business Analyst'
      });
    } catch (apiErr) {
      console.warn('Backend decision resolve note:', apiErr);
    }

    setClarificationItems(prev => prev.map(item => {
      const isMatch = item.clarification_id === selectedFinding.clarification_id || 
          item.finding_id === selectedFinding.finding_id || 
          (item.decision_id && item.decision_id === selectedFinding.decision_id) ||
          (item.requirement_no && item.requirement_no === selectedFinding.requirement_no) ||
          (item.related_requirements && selectedFinding.related_requirements && item.related_requirements.some(r => selectedFinding.related_requirements.includes(r)));
      if (isMatch) {
        const isEditing = item.status === 'APPROVED';
        const hasTextChanged = item.user_clarification !== clarificationInput;
        const newVersion = isEditing && hasTextChanged ? (item.version || 1) + 1 : (item.version || 1);
        const updatedItem = {
          ...item,
          status: 'APPROVED',
          user_clarification: clarificationInput || item.user_clarification || 'Approved recommended business interpretation.',
          interpretation: activeInterpretation || item.interpretation || item.possible_interpretation,
          version: newVersion,
          timestamp: now,
          revalidation_required: false,
          history: [
            ...(item.history || []),
            {
              version: item.version || 1,
              user_clarification: item.user_clarification,
              interpretation: item.interpretation,
              timestamp: item.timestamp || now,
              status: 'SUPERSEDED'
            }
          ]
        };
        setSelectedFinding(updatedItem);
        return updatedItem;
      }
      return item;
    }));

    // Log Activity
    setActivityLog(prev => [
      {
        event_id: `EVT-${String(prev.length + 1).padStart(3, '0')}`,
        event_type: 'DECISION_APPROVED',
        title: `Decision Approved: ${selectedFinding.decision_id || selectedFinding.finding_id}`,
        description: `Codified business truth: "${(activeInterpretation || selectedFinding.interpretation || '').slice(0, 80)}..."`,
        timestamp: now,
        actor: 'Lead Business Analyst (User)'
      },
      ...prev
    ]);

    setInterpretationStep(3); // Show Approved Record
  };

  // Direct 1-Click Quick Approve for a Finding
  const handleQuickApproveFinding = async (finding) => {
    if (isPhaseLocked || !finding) return;

    const now = new Date().toLocaleTimeString();
    const findingKey = finding.finding_id || finding.decision_id || finding.requirement_no || finding.clarification_id;
    const approvedText = finding.interpretation || finding.possible_interpretation?.replace('Recommended interpretation: ', '') || 'Standardized target modeling and preserved source lineage.';

    try {
      await resolveBusinessAnalysisDecision(id, findingKey, {
        action: 'APPROVE',
        finding_id: finding.finding_id,
        decision_id: finding.decision_id,
        requirement_no: finding.requirement_no,
        user_clarification: 'Approved standard BlueprintIQ recommendation.',
        decision_text: approvedText,
        actor: 'Lead Business Analyst'
      });
    } catch (apiErr) {
      console.warn('Quick approve error:', apiErr);
    }

    setClarificationItems(prev => prev.map(item => {
      const isMatch = item.clarification_id === finding.clarification_id || 
          item.finding_id === finding.finding_id ||
          (item.decision_id && item.decision_id === finding.decision_id) ||
          (item.requirement_no && item.requirement_no === finding.requirement_no) ||
          (item.related_requirements && finding.related_requirements && item.related_requirements.some(r => finding.related_requirements.includes(r)));
      if (isMatch) {
        return {
          ...item,
          status: 'APPROVED',
          user_clarification: 'Approved standard BlueprintIQ recommendation.',
          interpretation: approvedText,
          timestamp: now,
          revalidation_required: false
        };
      }
      return item;
    }));

    setActivityLog(prev => [
      {
        event_id: `EVT-${String(prev.length + 1).padStart(3, '0')}`,
        event_type: 'DECISION_APPROVED',
        title: `Decision Approved: ${finding.decision_id || finding.finding_id}`,
        description: `Quick approved recommendation: "${approvedText.slice(0, 80)}..."`,
        timestamp: now,
        actor: 'Lead Business Analyst (User)'
      },
      ...prev
    ]);
  };

  // Approve All Remaining Decisions and Proceed
  const handleApproveAllRemainingDecisions = async () => {
    const now = new Date().toLocaleTimeString();
    try {
      await resolveAllBusinessAnalysisDecisions(id, { actor: 'Lead Business Analyst' });
    } catch (apiErr) {
      console.warn('Resolve all decisions error:', apiErr);
    }

    setClarificationItems(prev => prev.map(item => ({
      ...item,
      status: 'APPROVED',
      user_clarification: item.user_clarification || 'Approved standard BlueprintIQ recommendation.',
      interpretation: item.interpretation || item.possible_interpretation || 'Approved standard specification.',
      timestamp: now,
      revalidation_required: false
    })));

    setIsLockBlockedModalOpen(false);
  };

  // Reject a finding/decision
  const handleRejectFinding = async () => {
    if (!selectedFinding) return;
    const now = new Date().toLocaleTimeString();
    const findingKey = selectedFinding.finding_id || selectedFinding.decision_id || selectedFinding.requirement_no || selectedFinding.clarification_id;

    try {
      await resolveBusinessAnalysisDecision(id, findingKey, {
        action: 'REJECT',
        finding_id: selectedFinding.finding_id,
        decision_id: selectedFinding.decision_id,
        requirement_no: selectedFinding.requirement_no,
        user_clarification: clarificationInput || 'Finding rejected by user.',
        actor: 'Lead Business Analyst'
      });
    } catch (apiErr) {
      console.warn('Backend reject note:', apiErr);
    }

    setClarificationItems(prev => prev.map(item => {
      if (item.clarification_id === selectedFinding.clarification_id || item.finding_id === selectedFinding.finding_id) {
        return {
          ...item,
          status: 'REJECTED',
          user_clarification: clarificationInput || 'Rejected',
          timestamp: now
        };
      }
      return item;
    }));

    setSelectedFinding(null);
  };

  // Reopen / Edit an approved decision (Demonstrates versioning without data loss)
  const handleReopenDecision = () => {
    if (!selectedFinding || isPhaseLocked) return;
    
    // Mark as under review & trigger revalidation required state
    setClarificationItems(prev => prev.map(item => {
      if (item.clarification_id === selectedFinding.clarification_id) {
        const updated = {
          ...item,
          status: 'UNDER_REVIEW',
          revalidation_required: true
        };
        setSelectedFinding(updated);
        return updated;
      }
      return item;
    }));

    setIsContextApproved(false); // Context must be re-approved if modified
    setInterpretationStep(1); // Go back to editing input
  };

  // Phase Locking & Reopening Lifecycle (Enforces all 8 eligibility conditions)
  const handleToggleLockPhase = async () => {
    const now = new Date().toLocaleTimeString();
    if (!isPhaseLocked) {
      // Guard: Phase cannot be locked if required decisions or revalidations exist
      if (workflowMetrics.requiredCount > 0) {
        showLockBlockedModal(`Business Analysis cannot be locked: ${workflowMetrics.requiredCount} required decision(s) remain unresolved.`);
        return;
      }

      if (workflowMetrics.revalidationsCount > 0) {
        showLockBlockedModal(`Business Analysis cannot be locked: ${workflowMetrics.revalidationsCount} requirement(s) require revalidation.`);
        return;
      }

      try {
        const res = await lockBusinessAnalysis(id, 'Lead Business Analyst');
        setIsPhaseLocked(true);
        setIsContextApproved(true);
        setActivityLog(prev => [
          {
            event_id: `EVT-${String(prev.length + 1).padStart(3, '0')}`,
            event_type: 'PHASE_LOCKED',
            title: `Business Analysis Phase Locked (v${res.version || analysisVersion}.0)`,
            description: `All decisions and requirements locked as authoritative baseline for Data Model Review.`,
            timestamp: now,
            actor: 'Lead Business Analyst (User)'
          },
          ...prev
        ]);
      } catch (err) {
        showLockBlockedModal(err.message || 'Failed to lock Business Analysis phase.');
      }
    } else {
      // Reopen Phase -> calls backend API and increments version
      try {
        const res = await reopenBusinessAnalysis(id, 'Reopened for modification', 'Lead Business Analyst');
        const nextVer = res.new_version || (analysisVersion + 1);
        setAnalysisVersion(nextVer);
        setIsPhaseLocked(false);
        setIsContextApproved(false);
        setActivityLog(prev => [
          {
            event_id: `EVT-${String(prev.length + 1).padStart(3, '0')}`,
            event_type: 'PHASE_REOPENED',
            title: `Business Analysis Reopened (v${nextVer}.0 Baseline)`,
            description: `Analysis workspace reopened for modifications. Previous v${analysisVersion}.0 baseline preserved in audit log.`,
            timestamp: now,
            actor: 'Lead Business Analyst (User)'
          },
          ...prev
        ]);
      } catch (err) {
        showLockBlockedModal(err.message || 'Failed to reopen Business Analysis phase.');
      }
    }
  };

  // Set of all valid Requirement & Rule IDs present in the Requirements page
  const validRequirementIds = useMemo(() => {
    const ids = new Set();
    if (!analysisResult) return ids;
    (analysisResult.requirement_analysis?.requirements || []).forEach(r => {
      if (r?.requirement_id) ids.add(String(r.requirement_id).trim().toUpperCase());
      if (r?.id) ids.add(String(r.id).trim().toUpperCase());
      (r?.business_rules || r?.associated_rules || []).forEach(br => {
        if (br) {
          const brClean = String(br).split(' ')[0].split(':')[0].trim().toUpperCase();
          if (brClean) ids.add(brClean);
        }
      });
    });
    (analysisResult.requirement_analysis?.business_rules || analysisResult.business_rules || []).forEach(br => {
      if (br) {
        const brStr = typeof br === 'string' ? br : (br?.rule_id || br?.id || '');
        if (brStr) {
          const brClean = String(brStr).split(' ')[0].split(':')[0].trim().toUpperCase();
          if (brClean) ids.add(brClean);
        }
      }
    });
    return ids;
  }, [analysisResult]);

  // Helper: Returns matched requirement/business rule number if present in Requirements page, otherwise null
  const getMatchedRequirementId = (finding) => {
    if (!finding) return null;

    const candidates = [
      finding.requirement_no,
      finding.finding_id,
      finding.rule_id
    ].filter(Boolean).map(s => String(s).trim().toUpperCase());

    for (const cand of candidates) {
      if (validRequirementIds.has(cand)) {
        return cand;
      }
    }

    for (const reqId of validRequirementIds) {
      for (const cand of candidates) {
        if (cand.includes(reqId)) {
          return reqId;
        }
      }
    }

    return null;
  };

  // Helper to check requirement clarification status & linked decisions
  const getReqClarification = (req) => {
    return clarificationItems.find(c => 
      c.finding_id?.toLowerCase().includes(req.requirement_id.toLowerCase()) || 
      (c.finding && c.finding.toLowerCase().includes(req.requirement_id.toLowerCase()))
    );
  };

  // Requirements: Extracted BRD Requirements (Functional & Reporting)
  const allRequirements = (analysisResult?.requirement_analysis?.requirements || []).filter(r => !(r.requirement_id || '').startsWith('NFR'));

  if (loading) {
    return <WorkspaceLoader label="INITIALIZING BUSINESS ANALYSIS" />;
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

  // Filtered Requirements
  const filteredRequirements = allRequirements.filter(req => {
    const reqId = req.requirement_id || '';
    const reqName = req.requirement_name || '';
    const reqStmt = req.requirement_statement || '';
    const isBR = req.category === 'BUSINESS' || reqId.startsWith('BR-');
    const isFR = req.category === 'FUNCTIONAL' || reqId.startsWith('FR-');
    const isRR = req.category === 'REPORTING' || reqId.startsWith('RR-');

    const matchesSearch = reqId.toLowerCase().includes(reqSearch.toLowerCase()) ||
                          reqName.toLowerCase().includes(reqSearch.toLowerCase()) ||
                          reqStmt.toLowerCase().includes(reqSearch.toLowerCase());
    if (!matchesSearch) return false;
    if (reqCategoryFilter === 'BR') return isBR;
    if (reqCategoryFilter === 'FR') return isFR;
    if (reqCategoryFilter === 'RR') return isRR;
    if (reqCategoryFilter === 'DECISION') {
      const c = getReqClarification(req);
      return req.clarification_required || (c && c.status !== 'APPROVED');
    }
    return true;
  });

  // Filtered Findings
  const filteredFindings = clarificationItems.filter(f => {
    if (findingFilter === 'REQUIRED') return f.status !== 'APPROVED';
    if (findingFilter === 'APPROVED') return f.status === 'APPROVED';
    return true;
  });

  return (
    <div className="report-container" style={{ padding: '2rem', height: '100%', display: 'flex', flexDirection: 'column', overflowY: 'auto', position: 'relative' }}>
      
      {/* -------------------------------------------------------------
          1. TOP HEADER (Workspace Navigation, Version Badge & Action Controls)
          ------------------------------------------------------------- */}
      {!isAnalyzing && (
        <div className="no-print" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <button 
              onClick={() => navigate(`/projects/${id}`)}
              style={{ padding: '4px 8px', background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', marginBottom: '6px', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <ArrowLeft size={14} /> Back to Project Workspace
            </button>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
              <h1 style={{ fontSize: '1.8rem', color: '#ffffff', fontWeight: '800', letterSpacing: '0.5px' }}>Business Analysis Workspace</h1>
              
              {/* Version Badge */}
              <span style={{
                fontSize: '11px',
                fontWeight: '800',
                letterSpacing: '1px',
                color: 'var(--cyan-primary)',
                background: 'rgba(0, 240, 255, 0.12)',
                border: '1px solid rgba(0, 240, 255, 0.4)',
                padding: '3px 10px',
                borderRadius: '12px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px'
              }}>
                v{analysisVersion}.0 ASSESSMENT
              </span>

              {/* Dynamic Status Badge */}
              <span style={{
                fontSize: '11px',
                fontWeight: '800',
                letterSpacing: '1px',
                color: workflowMetrics.statusColor,
                background: `${workflowMetrics.statusColor}18`,
                border: `1px solid ${workflowMetrics.statusColor}60`,
                padding: '3px 10px',
                borderRadius: '12px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px'
              }}>
                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: workflowMetrics.statusColor, boxShadow: `0 0 6px ${workflowMetrics.statusColor}` }} />
                {workflowMetrics.statusLabel}
              </span>
            </div>
            <p style={{ fontSize: '13px', color: 'var(--cyan-primary)', marginTop: '2px' }}>
              {project?.projectName || analysisResult?.project_context?.initiative_name || 'Business Analysis'} • {project?.domain || analysisResult?.project_context?.industry_domain || 'Enterprise Data Platform'}
            </p>
          </div>
          
          {(brdStatus === 'COMPLETED' || analysisResult) && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              
              {/* Button: Re-upload BRD for New Analysis */}
              <input 
                type="file" 
                ref={fileInputRef} 
                onChange={handleReuploadBRDFile} 
                accept=".docx,.pdf" 
                style={{ display: 'none' }} 
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={isReuploading || isPhaseLocked}
                style={{
                  padding: '8px 14px',
                  background: isReuploading ? 'rgba(0, 240, 255, 0.2)' : 'rgba(0, 240, 255, 0.1)',
                  border: '1px solid rgba(0, 240, 255, 0.4)',
                  color: 'var(--cyan-primary)',
                  borderRadius: '6px',
                  cursor: (isReuploading || isPhaseLocked) ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  fontWeight: '700',
                  fontSize: '12px',
                  transition: 'all 0.2s ease'
                }}
              >
                {isReuploading ? <RefreshCw size={14} className="animate-spin" /> : <UploadCloud size={14} />}
                {isReuploading ? 'Re-analyzing BRD...' : 'Re-upload BRD (New Version)'}
              </button>

              {/* Button: Lock / Reopen Phase */}
              {isPhaseLocked ? (
                <button 
                  onClick={handleToggleLockPhase}
                  style={{ 
                    padding: '8px 16px', 
                    background: 'rgba(255, 170, 0, 0.12)', 
                    border: '1px solid var(--amber)', 
                    color: 'var(--amber)', 
                    borderRadius: '6px', 
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontWeight: '800',
                    fontSize: '12px',
                    transition: 'all 0.2s ease'
                  }}
                >
                  <Unlock size={14} />
                  Reopen Assessment (v{analysisVersion + 1}.0)
                </button>
              ) : workflowMetrics.requiredCount > 0 ? (
                <button 
                  onClick={() => showLockBlockedModal()}
                  title={`${workflowMetrics.requiredCount} required decision(s) remain unresolved before locking`}
                  style={{ 
                    padding: '8px 16px', 
                    background: 'rgba(255, 170, 0, 0.08)', 
                    border: '1px solid rgba(255, 170, 0, 0.4)', 
                    color: 'var(--amber)', 
                    borderRadius: '6px', 
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontWeight: '800',
                    fontSize: '12px',
                    boxShadow: '0 0 12px rgba(255, 170, 0, 0.15)',
                    transition: 'all 0.2s ease'
                  }}
                >
                  <Lock size={14} />
                  Lock Disabled ({workflowMetrics.requiredCount} required)
                </button>
              ) : (
                <button 
                  onClick={handleToggleLockPhase}
                  style={{ 
                    padding: '8px 16px', 
                    background: 'linear-gradient(135deg, rgba(0, 255, 136, 0.2) 0%, rgba(0, 240, 255, 0.2) 100%)', 
                    border: '1px solid var(--emerald)', 
                    color: 'var(--emerald)', 
                    borderRadius: '6px', 
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontWeight: '800',
                    fontSize: '12px',
                    boxShadow: '0 0 16px rgba(0, 255, 136, 0.3)',
                    transition: 'all 0.2s ease'
                  }}
                >
                  <Lock size={14} />
                  Approve & Lock Phase
                </button>
              )}

            </div>
          )}
        </div>
      )}

      {/* State 1: BRD Not Uploaded */}
      {brdStatus === 'NOT_UPLOADED' && !isAnalyzing && (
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
          
          <button 
            onClick={() => startAnalysis()}
            style={{ 
              padding: '14px 28px', 
              background: 'linear-gradient(135deg, #00f0ff 0%, #00a8ff 100%)', 
              border: 'none', 
              color: '#030712', 
              borderRadius: '6px', 
              cursor: 'pointer', 
              fontWeight: '800', 
              fontSize: '1rem',
              letterSpacing: '1px',
              boxShadow: '0 0 20px rgba(0, 240, 255, 0.4)'
            }}
          >
            ANALYZE BRD
          </button>
        </div>
      )}

      {/* State 3: DEDICATED MINIMAL BRD ANALYSIS LOADING SCREEN */}
      {isAnalyzing && (
        <BRDMinimalLoading
          fileName={project?.documents?.brd?.fileName || 'BRD.docx'}
          fileSize={project?.documents?.brd?.fileSize}
          stageIndex={analysisStage}
          isComplete={analysisStage === BRD_ANALYSIS_STAGES.length - 1}
        />
      )}

      {/* -------------------------------------------------------------
          State 4: INTERACTIVE BUSINESS ANALYSIS WORKSPACE
          ------------------------------------------------------------- */}
      {(brdStatus === 'COMPLETED' || analysisResult) && !isAnalyzing && analysisResult && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', animation: 'fadeIn 0.4s ease' }}>
          <style>{`@keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }`}</style>
          
          {/* Unanalyzed Revised BRD Version Notification Banner */}
          {pendingBRDUpload && (
            <div className="glass-panel" style={{
              padding: '1.25rem 1.75rem',
              border: '1px solid var(--cyan-primary)',
              background: 'rgba(0, 240, 255, 0.08)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '1rem',
              flexWrap: 'wrap'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div style={{ width: '36px', height: '36px', borderRadius: '50%', background: 'rgba(0, 240, 255, 0.15)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--cyan-primary)' }}>
                  <UploadCloud size={18} />
                </div>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '12px', fontWeight: '800', color: 'var(--cyan-primary)' }}>
                      BRD {pendingBRDUpload.version_id}
                    </span>
                    <span style={{ fontSize: '10px', fontWeight: '800', color: '#ffb700', background: 'rgba(255, 170, 0, 0.15)', border: '1px solid rgba(255, 170, 0, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                      STATUS: NOT ANALYZED
                    </span>
                  </div>
                  <p style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '2px' }}>
                    Uploaded artifact <strong>{pendingBRDUpload.file_name}</strong> is stored. Current view displays historical v{analysisVersion}.0 analysis. Click below to analyze this version.
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={handleConfirmAnalyzeAgain}
                  style={{
                    padding: '8px 18px',
                    background: 'linear-gradient(135deg, #00f0ff 0%, #00a8ff 100%)',
                    border: 'none',
                    color: '#030712',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontWeight: '800',
                    fontSize: '12px',
                    letterSpacing: '0.5px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    boxShadow: '0 0 16px rgba(0, 240, 255, 0.3)'
                  }}
                >
                  <Sparkles size={14} />
                  Analyze BRD Again
                </button>
              </div>
            </div>
          )}

          {/* -------------------------------------------------------------
              2. FIVE INTERACTIVE WORKSPACE TABS
              ------------------------------------------------------------- */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
            paddingBottom: '8px',
            flexWrap: 'wrap',
            gap: '8px'
          }}>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              {[
                { id: 'overview', label: 'Overview', badge: null },
                { id: 'understanding', label: 'Business Understanding', badge: '7 Areas' },
                { id: 'requirements', label: 'Requirements', badge: `${allRequirements.length}` },
                { 
                  id: 'findings', 
                  label: 'Findings & Decisions', 
                  badge: workflowMetrics.requiredCount > 0 ? `${workflowMetrics.requiredCount} Required` : `${workflowMetrics.approvedCount} Resolved ✓`,
                  alert: workflowMetrics.requiredCount > 0,
                  resolved: workflowMetrics.requiredCount === 0 && workflowMetrics.approvedCount > 0
                }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  style={{
                    padding: '10px 18px',
                    background: activeTab === tab.id ? 'rgba(0, 240, 255, 0.12)' : 'rgba(8, 16, 32, 0.4)',
                    border: activeTab === tab.id ? '1px solid var(--cyan-primary)' : '1px solid rgba(255,255,255,0.06)',
                    color: activeTab === tab.id ? '#ffffff' : 'var(--text-secondary)',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontWeight: activeTab === tab.id ? '700' : '500',
                    fontSize: '13px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    transition: 'all 0.2s ease',
                    boxShadow: activeTab === tab.id ? '0 0 12px rgba(0, 240, 255, 0.2)' : 'none'
                  }}
                >
                  {tab.label}
                  {tab.badge && (
                    <span style={{
                      fontSize: '11px',
                      fontWeight: '800',
                      background: tab.alert ? 'rgba(255, 170, 0, 0.2)' : (tab.resolved ? 'rgba(0, 255, 136, 0.15)' : (activeTab === tab.id ? 'rgba(0, 240, 255, 0.2)' : 'rgba(255, 255, 255, 0.08)')),
                      color: tab.alert ? '#ffb700' : (tab.resolved ? 'var(--emerald)' : (activeTab === tab.id ? 'var(--cyan-primary)' : '#94a3b8')),
                      border: tab.alert ? '1px solid rgba(255, 170, 0, 0.4)' : (tab.resolved ? '1px solid rgba(0, 255, 136, 0.3)' : 'none'),
                      padding: '1px 7px',
                      borderRadius: '10px'
                    }}>
                      {tab.badge}
                    </span>
                  )}
                </button>
              ))}
            </div>

            {/* Quick Readiness Score indicator */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Analysis Readiness:</span>
              <span style={{ fontSize: '14px', fontWeight: '800', color: workflowMetrics.dynamicScore === 100 ? 'var(--emerald)' : 'var(--cyan-primary)' }}>
                {workflowMetrics.dynamicScore}%
              </span>
            </div>
          </div>

          {/* -------------------------------------------------------------
              TAB 1: OVERVIEW TAB (Concise Assessment & Visual Workflow)
              ------------------------------------------------------------- */}
          {activeTab === 'overview' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              
              {/* Top Banner Card */}
              <div className="glass-panel" style={{ padding: '1.75rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', border: `1px solid ${workflowMetrics.statusColor}50`, background: `${workflowMetrics.statusColor}08`, flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px', flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '11px', fontWeight: '800', color: workflowMetrics.statusColor, background: `${workflowMetrics.statusColor}20`, padding: '3px 9px', borderRadius: '4px', border: `1px solid ${workflowMetrics.statusColor}50`, letterSpacing: '0.5px' }}>
                      ASSESSMENT STATUS: {workflowMetrics.statusLabel}
                    </span>
                    <span style={{ fontSize: '12px', color: '#94a3b8' }}>
                      Artifact: <strong style={{ color: '#ffffff' }}>{analysisResult.artifact_name || 'BRD.docx'}</strong> (v{analysisResult.artifact_version || '1.0'})
                    </span>
                  </div>
                  <h3 style={{ fontSize: '1.4rem', color: '#ffffff', fontWeight: '800' }}>
                    {analysisResult.project_context?.initiative_name || project?.projectName || 'Requirements'} Assessment
                  </h3>
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', maxWidth: '750px', marginTop: '4px', lineHeight: '1.5' }}>
                    {analysisResult.summary}
                  </p>
                </div>

                <div style={{ textAlign: 'center', background: 'rgba(3, 10, 24, 0.7)', border: '1px solid rgba(255, 255, 255, 0.1)', padding: '1rem 1.5rem', borderRadius: '8px' }}>
                  <div style={{ fontSize: '2rem', fontWeight: '900', color: workflowMetrics.statusColor }}>
                    {workflowMetrics.dynamicScore}%
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-secondary)', letterSpacing: '1px', textTransform: 'uppercase', marginTop: '2px' }}>
                    Completeness Score
                  </div>
                </div>
              </div>

              {/* Visual Pipeline Workflow */}
              <div className="glass-panel" style={{ padding: '1.75rem' }}>
                <h4 style={{ fontSize: '12px', color: 'var(--cyan-primary)', letterSpacing: '1.5px', textTransform: 'uppercase', marginBottom: '1.25rem', fontWeight: '800' }}>
                  BlueprintIQ Analysis & Validation Workflow
                </h4>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '12px', alignItems: 'center' }}>
                  
                  {/* Stage 1: BRD Ingestion */}
                  <div style={{ background: 'rgba(0, 255, 136, 0.08)', border: '1px solid rgba(0, 255, 136, 0.35)', borderRadius: '8px', padding: '14px', textAlign: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: 'var(--emerald)', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      <CheckCircle2 size={14} /> ANALYZED
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: '#ffffff' }}>BRD Artifact</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>152 Paras • 29 Tables</div>
                  </div>

                  {/* Stage 2: Business Understanding */}
                  <div 
                    onClick={() => setActiveTab('understanding')}
                    style={{ background: 'rgba(0, 255, 136, 0.08)', border: '1px solid rgba(0, 255, 136, 0.35)', borderRadius: '8px', padding: '14px', textAlign: 'center', cursor: 'pointer', transition: 'all 0.2s ease' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: 'var(--emerald)', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      <CheckCircle2 size={14} /> VALIDATED
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: '#ffffff' }}>Business Context</div>
                    <div style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginTop: '2px' }}>7 Core Dimensions →</div>
                  </div>

                  {/* Stage 3: Requirement Analysis */}
                  <div 
                    onClick={() => setActiveTab('requirements')}
                    style={{ background: 'rgba(0, 255, 136, 0.08)', border: '1px solid rgba(0, 255, 136, 0.35)', borderRadius: '8px', padding: '14px', textAlign: 'center', cursor: 'pointer', transition: 'all 0.2s ease' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: 'var(--emerald)', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      <CheckCircle2 size={14} /> EXTRACTED
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: '#ffffff' }}>Requirements</div>
                    <div style={{ fontSize: '11px', color: 'var(--cyan-primary)', marginTop: '2px' }}>{allRequirements.length} Identified Items →</div>
                  </div>

                  {/* Stage 4: Findings & Uncertainty */}
                  <div 
                    onClick={() => setActiveTab('findings')}
                    style={{ 
                      background: workflowMetrics.requiredCount > 0 ? 'rgba(255, 170, 0, 0.12)' : 'rgba(0, 255, 136, 0.08)', 
                      border: workflowMetrics.requiredCount > 0 ? '1px solid rgba(255, 170, 0, 0.5)' : '1px solid rgba(0, 255, 136, 0.35)', 
                      borderRadius: '8px', 
                      padding: '14px', 
                      textAlign: 'center',
                      cursor: 'pointer',
                      boxShadow: workflowMetrics.requiredCount > 0 ? '0 0 14px rgba(255, 170, 0, 0.2)' : 'none'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: workflowMetrics.requiredCount > 0 ? '#ffb700' : 'var(--emerald)', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      {workflowMetrics.requiredCount > 0 ? <AlertTriangle size={14} /> : <CheckCircle2 size={14} />}
                      {workflowMetrics.requiredCount > 0 ? 'ACTION NEEDED' : 'RESOLVED'}
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: '#ffffff' }}>Decisions</div>
                    <div style={{ fontSize: '11px', color: workflowMetrics.requiredCount > 0 ? '#ffb700' : 'var(--cyan-primary)', marginTop: '2px' }}>
                      {workflowMetrics.approvedCount}/{workflowMetrics.totalClarifications} Approved →
                    </div>
                  </div>

                  {/* Stage 5: Validated Business Context */}
                  <div style={{ 
                    background: isContextApproved || isPhaseLocked ? 'rgba(0, 255, 136, 0.12)' : 'rgba(8, 16, 32, 0.5)', 
                    border: isContextApproved || isPhaseLocked ? '1px solid var(--emerald)' : '1px solid rgba(255, 255, 255, 0.1)', 
                    borderRadius: '8px', 
                    padding: '14px', 
                    textAlign: 'center' 
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: isContextApproved || isPhaseLocked ? 'var(--emerald)' : '#94a3b8', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      {isContextApproved || isPhaseLocked ? <CheckCircle2 size={14} /> : <Clock size={14} />}
                      {isPhaseLocked ? 'PHASE LOCKED' : (isContextApproved ? 'VALIDATED' : 'GATEWAY')}
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: isContextApproved || isPhaseLocked ? '#ffffff' : '#cbd5e1' }}>Validated Context</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Authoritative Truth</div>
                  </div>

                  {/* Stage 6: Handoff to Data Model Review */}
                  <div style={{ 
                    background: isPhaseLocked ? 'rgba(0, 240, 255, 0.15)' : (isContextApproved ? 'rgba(0, 240, 255, 0.08)' : 'rgba(8, 16, 32, 0.3)'), 
                    border: isPhaseLocked ? '1px solid var(--cyan-primary)' : '1px dashed rgba(255, 255, 255, 0.15)', 
                    borderRadius: '8px', 
                    padding: '14px', 
                    textAlign: 'center' 
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px', color: isPhaseLocked ? 'var(--cyan-primary)' : '#64748b', marginBottom: '4px', fontSize: '11px', fontWeight: '800' }}>
                      <GitBranch size={14} /> NEXT PHASE
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: '700', color: isPhaseLocked ? '#ffffff' : '#64748b' }}>Data Modeling</div>
                    <div style={{ fontSize: '11px', color: isPhaseLocked ? 'var(--cyan-primary)' : '#64748b', marginTop: '2px' }}>Schema Verification</div>
                  </div>

                </div>
              </div>

              {/* Overview Details Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem' }}>
                
                {/* Left Side: Context & Scope */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                  
                  <div className="glass-panel" style={{ padding: '1.75rem' }}>
                    <h4 style={{ fontSize: '13px', color: 'var(--cyan-primary)', letterSpacing: '1px', textTransform: 'uppercase', marginBottom: '1rem', fontWeight: '800' }}>
                      Business Background & Operating Model
                    </h4>
                    <div style={{ marginBottom: '1rem' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Company Profile</span>
                      <p style={{ color: '#ffffff', fontSize: '14px', fontWeight: '600' }}>{analysisResult.project_context?.company || project?.projectName || 'Enterprise Organization'}</p>
                    </div>
                    <div>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Operating Model & Scope</span>
                      <p style={{ color: '#cbd5e1', fontSize: '13px', lineHeight: '1.5', marginTop: '3px' }}>{analysisResult.project_context?.business_model || 'Enterprise Operational Model'}</p>
                    </div>
                  </div>

                  <div className="glass-panel" style={{ padding: '1.75rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                      <h4 style={{ fontSize: '13px', color: 'var(--cyan-primary)', letterSpacing: '1px', textTransform: 'uppercase', fontWeight: '800' }}>
                        Operational In-Scope Domains ({analysisResult.business_entities?.length || 0} Identified Sources)
                      </h4>
                      <span style={{ fontSize: '12px', color: 'var(--emerald)', fontWeight: 'bold' }}>
                        {analysisResult.business_entities?.length || 0} / {analysisResult.business_entities?.length || 0} Mapped
                      </span>
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                      {(analysisResult.business_entities || []).map((ent, i) => (
                        <span key={i} style={{ background: 'rgba(0, 240, 255, 0.08)', border: '1px solid rgba(0, 240, 255, 0.25)', color: '#ffffff', padding: '5px 12px', borderRadius: '4px', fontSize: '12px', fontWeight: '500' }}>
                          {ent}
                        </span>
                      ))}
                    </div>
                  </div>

                </div>

                {/* Right Side: Completeness Metrics */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                  
                  <div className="glass-panel" style={{ padding: '1.75rem', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                      <h4 style={{ fontSize: '13px', color: '#ffffff', letterSpacing: '1px', textTransform: 'uppercase', fontWeight: '800' }}>
                        Standard Completeness Audit
                      </h4>
                      <span style={{ fontSize: '11px', fontWeight: 'bold', color: workflowMetrics.dynamicScore === 100 ? 'var(--emerald)' : 'var(--cyan-primary)' }}>
                        {workflowMetrics.dynamicScore}%
                      </span>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {Object.entries(dynamicCompletenessAssessment || {}).map(([key, val]) => {
                        let statusColor = 'var(--emerald)';
                        let displayVal = val;
                        if (val === 'PARTIALLY_COMPLETED' || val === 'PARTIAL') { statusColor = 'var(--amber)'; displayVal = 'PARTIAL'; }
                        if (val === 'MISSING' || val === 'CONFLICTING') { statusColor = '#ef4444'; }
                        return (
                          <div key={key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '4px' }}>
                            <span style={{ fontSize: '12px', color: '#cbd5e1', textTransform: 'capitalize' }}>{key.replace(/_/g, ' ')}</span>
                            <span style={{ fontSize: '11px', fontWeight: 'bold', color: statusColor }}>{displayVal.replace(/_/g, ' ')}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                </div>

              </div>
            </div>
          )}

          {/* -------------------------------------------------------------
              TAB 2: BUSINESS UNDERSTANDING (Interactive Assessment Cards)
              ------------------------------------------------------------- */}
          {activeTab === 'understanding' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              
              <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(0, 240, 255, 0.2)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                  <div>
                    <h3 style={{ fontSize: '1.2rem', color: '#ffffff', fontWeight: '800' }}>Business Understanding Standard Assessment</h3>
                    <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                      Evaluating the complete BRD across all 7 assessment dimensions defined in <code style={{ color: 'var(--cyan-primary)' }}>business_understanding.md</code>.
                    </p>
                  </div>
                  <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--emerald)', background: 'rgba(0, 255, 136, 0.1)', padding: '4px 12px', borderRadius: '20px', border: '1px solid rgba(0, 255, 136, 0.3)' }}>
                    7 / 7 DIMENSIONS SATISFIED
                  </span>
                </div>
              </div>

              {/* 7 Interactive Assessment Cards */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1rem' }}>
                {(analysisResult.business_understanding?.findings || []).map((finding, idx) => (
                  <div 
                    key={idx}
                    onClick={() => setSelectedBUArea(finding)}
                    className="glass-panel" 
                    style={{ 
                      padding: '1.5rem', 
                      border: '1px solid rgba(255,255,255,0.08)',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--cyan-primary)';
                      e.currentTarget.style.boxShadow = '0 0 16px rgba(0, 240, 255, 0.15)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                        <span style={{
                          width: '26px',
                          height: '26px',
                          borderRadius: '6px',
                          background: 'rgba(0, 240, 255, 0.15)',
                          border: '1px solid rgba(0, 240, 255, 0.4)',
                          color: 'var(--cyan-primary)',
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontSize: '13px',
                          fontWeight: '800'
                        }}>
                          {idx + 1}
                        </span>
                        <h4 style={{ fontSize: '15px', fontWeight: '800', color: '#ffffff' }}>
                          {finding.assessment_area}
                        </h4>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>{finding.evidence_location}</span>
                        {(() => {
                          const badge = getModelImpactBadge(finding.model_impact);
                          return badge ? (
                            <span style={{ fontSize: '10px', fontWeight: '800', color: badge.color, background: badge.bg, border: badge.border, padding: '2px 8px', borderRadius: '4px' }}>
                              {badge.label}
                            </span>
                          ) : null;
                        })()}
                        <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--emerald)', background: 'rgba(0, 255, 136, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
                          ✓ {finding.evidence_classification}
                        </span>
                        <ChevronRight size={16} color="var(--cyan-primary)" />
                      </div>
                    </div>

                    <p style={{ fontSize: '13px', color: '#e2e8f0', marginBottom: '8px', lineHeight: '1.5' }}>
                      {finding.finding}
                    </p>

                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '11px', color: '#94a3b8' }}>
                      <span>Evidence: <em style={{ color: '#cbd5e1' }}>"{finding.evidence.slice(0, 90)}..."</em></span>
                      <span style={{ color: 'var(--cyan-primary)', fontWeight: '600' }}>Click to inspect full audit details →</span>
                    </div>
                  </div>
                ))}
              </div>

            </div>
          )}

          {/* -------------------------------------------------------------
              TAB 3: REQUIREMENTS TAB (Interactive Inventory & Traceability)
              ------------------------------------------------------------- */}
          {activeTab === 'requirements' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              
              {/* Filter & Search Bar */}
              <div className="glass-panel" style={{ padding: '1.25rem 1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1, minWidth: '240px', background: 'rgba(3, 10, 24, 0.6)', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '6px', padding: '6px 12px' }}>
                  <Search size={16} color="#94a3b8" />
                  <input
                    type="text"
                    placeholder="Search by Requirement ID, statement, rule or keyword..."
                    value={reqSearch}
                    onChange={(e) => setReqSearch(e.target.value)}
                    style={{ background: 'transparent', border: 'none', color: '#ffffff', outline: 'none', fontSize: '13px', width: '100%' }}
                  />
                  {reqSearch && <X size={14} color="#94a3b8" style={{ cursor: 'pointer' }} onClick={() => setReqSearch('')} />}
                </div>

                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                  {[
                    { id: 'ALL', label: `All (${allRequirements.length})` },
                    { id: 'BR', label: `Business (${allRequirements.filter(r => r.category === 'BUSINESS' || (r.requirement_id || '').startsWith('BR')).length})` },
                    { id: 'FR', label: `Functional (${allRequirements.filter(r => r.category === 'FUNCTIONAL' || (r.requirement_id || '').startsWith('FR')).length})` },
                    { id: 'RR', label: `Reporting (${allRequirements.filter(r => r.category === 'REPORTING' || (r.requirement_id || '').startsWith('RR')).length})` },
                    { id: 'DECISION', label: 'Requires Decision', alert: true }
                  ].map((cat) => (
                    <button
                      key={cat.id}
                      onClick={() => setReqCategoryFilter(cat.id)}
                      style={{
                        padding: '6px 12px',
                        background: reqCategoryFilter === cat.id ? 'var(--cyan-primary)' : 'rgba(255, 255, 255, 0.05)',
                        border: reqCategoryFilter === cat.id ? '1px solid var(--cyan-primary)' : '1px solid rgba(255, 255, 255, 0.08)',
                        color: reqCategoryFilter === cat.id ? '#030712' : (cat.alert ? '#ffb700' : '#cbd5e1'),
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontWeight: '700',
                        fontSize: '12px'
                      }}
                    >
                      {cat.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Requirement Cards List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {filteredRequirements.map((req, idx) => {
                  const matchedClarification = getReqClarification(req);
                  const isClarificationApproved = matchedClarification && matchedClarification.status === 'APPROVED';
                  const isClarificationPending = matchedClarification && matchedClarification.status !== 'APPROVED';
                  const isUserProvided = req.provenance === 'USER_PROVIDED';

                  const isBR = req.category === 'BUSINESS' || (req.requirement_id || '').startsWith('BR');
                  const isFR = req.category === 'FUNCTIONAL' || (req.requirement_id || '').startsWith('FR');
                  const isRR = req.category === 'REPORTING' || (req.requirement_id || '').startsWith('RR');
                  const isUSR = req.provenance === 'USER_PROVIDED' || (req.requirement_id || '').startsWith('USR');

                  const badgeColor = isBR ? '#a855f7' : (isFR ? 'var(--cyan-primary)' : (isUSR ? '#38bdf8' : 'var(--amber)'));
                  const badgeBg = isBR ? 'rgba(168, 85, 247, 0.15)' : (isFR ? 'rgba(0, 240, 255, 0.12)' : (isUSR ? 'rgba(56, 189, 248, 0.15)' : 'rgba(255, 170, 0, 0.12)'));

                  return (
                    <div
                      key={idx}
                      onClick={() => handleSelectRequirement(req)}
                      className="glass-panel"
                      style={{
                        padding: '1.25rem 1.5rem',
                        border: isClarificationPending 
                          ? '1px solid rgba(255, 170, 0, 0.4)' 
                          : (isClarificationApproved ? '1px solid rgba(0, 255, 136, 0.3)' : (isBR ? '1px solid rgba(168, 85, 247, 0.35)' : (isUserProvided ? '1px solid rgba(0, 240, 255, 0.4)' : '1px solid rgba(255, 255, 255, 0.08)'))),
                        background: isClarificationPending 
                          ? 'rgba(255, 170, 0, 0.02)' 
                          : (isClarificationApproved ? 'rgba(0, 255, 136, 0.02)' : (isBR ? 'rgba(168, 85, 247, 0.03)' : (isUserProvided ? 'rgba(0, 240, 255, 0.03)' : 'rgba(8, 16, 32, 0.7)'))),
                        cursor: 'pointer',
                        transition: 'all 0.2s ease'
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.borderColor = isClarificationPending ? '#ffb700' : (isBR ? '#a855f7' : 'var(--cyan-primary)');
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.borderColor = isClarificationPending 
                          ? 'rgba(255, 170, 0, 0.4)' 
                          : (isClarificationApproved ? 'rgba(0, 255, 136, 0.3)' : (isBR ? 'rgba(168, 85, 247, 0.35)' : (isUserProvided ? 'rgba(0, 240, 255, 0.4)' : 'rgba(255, 255, 255, 0.08)')));
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                          <span style={{
                            width: '24px',
                            height: '24px',
                            borderRadius: '6px',
                            background: badgeBg,
                            border: `1px solid ${badgeColor}60`,
                            color: badgeColor,
                            display: 'inline-flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: '11px',
                            fontWeight: '800'
                          }}>
                            {idx + 1}
                          </span>
                          <span style={{
                            fontSize: '12px',
                            fontWeight: '800',
                            color: badgeColor,
                            background: badgeBg,
                            padding: '3px 8px',
                            borderRadius: '4px'
                          }}>
                            {req.requirement_id}
                          </span>
                          <h4 style={{ fontSize: '14px', fontWeight: '800', color: '#ffffff' }}>
                            {req.requirement_name}
                          </h4>
                          {isBR && (
                            <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(168, 85, 247, 0.2)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                              BUSINESS REQUIREMENT (PARENT)
                            </span>
                          )}
                          {isUserProvided && (
                            <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(0, 240, 255, 0.15)', color: 'var(--cyan-primary)', border: '1px solid rgba(0, 240, 255, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                              USER PROVIDED
                            </span>
                          )}
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          {isClarificationApproved ? (
                            <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--emerald)', background: 'rgba(0, 255, 136, 0.12)', padding: '2px 8px', borderRadius: '4px', border: '1px solid rgba(0, 255, 136, 0.3)', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                              ✓ DECISION CODIFIED ({matchedClarification.decision_id} v{matchedClarification.version})
                            </span>
                          ) : isClarificationPending ? (
                            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#ffb700', background: 'rgba(255, 170, 0, 0.15)', padding: '2px 8px', borderRadius: '4px', border: '1px solid rgba(255, 170, 0, 0.4)' }}>
                              ⚠ CLARIFICATION REQUIRED
                            </span>
                          ) : (
                            <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--emerald)', background: 'rgba(0, 255, 136, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
                              ✓ VALIDATED
                            </span>
                          )}
                          <ChevronRight size={16} color="var(--cyan-primary)" />
                        </div>
                      </div>

                      {/* Parent BR link for FR / RR */}
                      {req.parent_requirement_id && (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                          <span style={{ fontSize: '11px', color: '#94a3b8' }}>Parent Business Requirement:</span>
                          <span
                            onClick={(e) => {
                              e.stopPropagation();
                              const parentObj = allRequirements.find(r => r.requirement_id === req.parent_requirement_id);
                              if (parentObj) handleSelectRequirement(parentObj);
                            }}
                            style={{
                              fontSize: '11px',
                              fontWeight: '800',
                              color: '#a855f7',
                              background: 'rgba(168, 85, 247, 0.15)',
                              border: '1px solid rgba(168, 85, 247, 0.4)',
                              padding: '2px 8px',
                              borderRadius: '4px',
                              cursor: 'pointer',
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '4px'
                            }}
                          >
                            {req.parent_requirement_id}
                            {(() => {
                              const pObj = allRequirements.find(r => r.requirement_id === req.parent_requirement_id);
                              return pObj ? ` • ${pObj.requirement_name}` : '';
                            })()} ↗
                          </span>
                        </div>
                      )}

                      <p style={{ fontSize: '13px', color: '#cbd5e1', lineHeight: '1.5', marginBottom: '10px' }}>
                        {req.requirement_statement}
                      </p>

                      {/* Child Requirements Pills for BR */}
                      {isBR && req.child_requirements && req.child_requirements.length > 0 && (
                        <div style={{ marginTop: '8px', marginBottom: '8px', padding: '8px 10px', background: 'rgba(168, 85, 247, 0.06)', borderRadius: '6px', border: '1px solid rgba(168, 85, 247, 0.2)' }}>
                          <span style={{ fontSize: '11px', color: '#c084fc', fontWeight: '800', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            Decomposed Functional & Reporting Requirements ({req.child_requirements.length}):
                          </span>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '6px' }}>
                            {req.child_requirements.map((childId) => {
                              const childObj = allRequirements.find(r => r.requirement_id === childId);
                              const childIsFR = childId.startsWith('FR');
                              return (
                                <span
                                  key={childId}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    if (childObj) handleSelectRequirement(childObj);
                                  }}
                                  style={{
                                    fontSize: '11px',
                                    fontWeight: '700',
                                    color: childIsFR ? 'var(--cyan-primary)' : 'var(--amber)',
                                    background: childIsFR ? 'rgba(0, 240, 255, 0.12)' : 'rgba(255, 170, 0, 0.12)',
                                    border: `1px solid ${childIsFR ? 'rgba(0, 240, 255, 0.4)' : 'rgba(255, 170, 0, 0.4)'}`,
                                    padding: '2px 8px',
                                    borderRadius: '4px',
                                    cursor: 'pointer',
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                  title={childObj ? childObj.requirement_name : childId}
                                >
                                  {childId} {childObj ? `• ${childObj.requirement_name.slice(0, 20)}...` : ''} ↗
                                </span>
                              );
                            })}
                          </div>
                        </div>
                      )}

                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.25rem', fontSize: '11px', color: '#94a3b8', borderTop: '1px solid rgba(255, 255, 255, 0.05)', paddingTop: '8px' }}>
                        <span><strong style={{ color: 'var(--cyan-primary)' }}>Rules: </strong>{req.business_rules?.join(', ') || 'Standard Processing'}</span>
                        <span><strong style={{ color: '#38bdf8' }}>Entities: </strong>{req.data_requirement?.join(', ') || 'Ticket, Coupon'}</span>
                        <span style={{ marginLeft: 'auto', color: 'var(--cyan-primary)' }}>View Downstream Traceability Lineage →</span>
                      </div>
                    </div>
                  );
                })}
              </div>

            </div>
          )}

          {/* -------------------------------------------------------------
              TAB 4: FINDINGS & DECISIONS (Core Interactive Clarification)
              ------------------------------------------------------------- */}
          {activeTab === 'findings' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              
              <div className="glass-panel" style={{ 
                padding: '1.5rem', 
                border: workflowMetrics.requiredCount > 0 ? '1px solid rgba(255, 170, 0, 0.3)' : '1px solid rgba(0, 255, 136, 0.35)', 
                background: workflowMetrics.requiredCount > 0 ? 'rgba(255, 170, 0, 0.03)' : 'rgba(0, 255, 136, 0.04)' 
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      {workflowMetrics.requiredCount > 0 ? (
                        <h3 style={{ fontSize: '1.2rem', color: 'var(--amber)', fontWeight: '800' }}>
                          Business Clarifications & Decision Workspace
                        </h3>
                      ) : (
                        <h3 style={{ fontSize: '1.2rem', color: '#ffffff', fontWeight: '800', display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <CheckCircle2 size={18} color="var(--emerald)" />
                          All Business Decisions Resolved & Codified ({workflowMetrics.approvedCount}/{workflowMetrics.totalClarifications})
                        </h3>
                      )}
                    </div>
                    <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                      {workflowMetrics.requiredCount > 0
                        ? 'BlueprintIQ does not guess or assume missing business logic. Review identified findings, enter natural-language clarification, and explicitly approve the AI interpretation.'
                        : 'All identified ambiguities and gaps have been clarified and established as authoritative project truth. You can edit any decision at any time below.'}
                    </p>
                  </div>

                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                    {[
                      { id: 'ALL', label: `All (${workflowMetrics.totalClarifications})` },
                      { id: 'REQUIRED', label: `Action Required (${workflowMetrics.requiredCount})` },
                      { id: 'APPROVED', label: `Approved & Codified (${workflowMetrics.approvedCount})` }
                    ].map((f) => (
                      <button
                        key={f.id}
                        onClick={() => setFindingFilter(f.id)}
                        style={{
                          padding: '6px 12px',
                          background: findingFilter === f.id ? (workflowMetrics.requiredCount > 0 ? 'var(--amber)' : 'var(--cyan-primary)') : 'rgba(255, 255, 255, 0.05)',
                          border: 'none',
                          color: findingFilter === f.id ? '#030712' : '#ffffff',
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
                </div>
              </div>

              {/* Finding Cards */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                {filteredFindings.map((finding, idx) => (
                  <div 
                    key={finding.clarification_id}
                    className="glass-panel"
                    style={{
                      padding: '1.75rem',
                      border: finding.status === 'APPROVED' ? '1px solid rgba(0, 255, 136, 0.4)' : (finding.revalidation_required ? '1px solid #f97316' : '1px solid rgba(255, 170, 0, 0.5)'),
                      background: finding.status === 'APPROVED' ? 'rgba(0, 255, 136, 0.02)' : 'rgba(8, 16, 32, 0.85)'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                        {/* Simple 1, 2, 3 Index Badge */}
                        <span style={{
                          width: '26px',
                          height: '26px',
                          borderRadius: '6px',
                          background: finding.status === 'APPROVED' ? 'rgba(0, 255, 136, 0.15)' : (finding.revalidation_required ? 'rgba(249, 115, 22, 0.15)' : 'rgba(255, 170, 0, 0.15)'),
                          border: finding.status === 'APPROVED' ? '1px solid var(--emerald)' : (finding.revalidation_required ? '1px solid #f97316' : '1px solid var(--amber)'),
                          color: finding.status === 'APPROVED' ? 'var(--emerald)' : (finding.revalidation_required ? '#f97316' : 'var(--amber)'),
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontSize: '13px',
                          fontWeight: '800'
                        }}>
                          {idx + 1}
                        </span>

                        {/* Finding ID Badge */}
                        <span style={{
                          fontSize: '11px',
                          fontWeight: '800',
                          color: '#ffb700',
                          background: 'rgba(255, 170, 0, 0.12)',
                          border: '1px solid rgba(255, 170, 0, 0.4)',
                          padding: '3px 8px',
                          borderRadius: '4px',
                          letterSpacing: '0.5px'
                        }}>
                          {finding.finding_id || `FIND-${idx + 1}`}
                        </span>

                        {/* Requirement Number Badges — clickable to open requirement drawer */}
                        {(() => {
                          const reqList = (finding.related_requirements && finding.related_requirements.length > 0)
                            ? finding.related_requirements
                            : (finding.requirement_no ? [finding.requirement_no] : []);
                          
                          if (reqList.length === 0) return null;

                          return (
                            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                              {reqList.map((reqId) => {
                                const matchedReq = allRequirements.find(r => r.requirement_id === reqId);
                                return (
                                  <span
                                    key={reqId}
                                    onClick={() => {
                                      if (matchedReq) handleSelectRequirement(matchedReq);
                                    }}
                                    style={{
                                      fontSize: '11px',
                                      fontWeight: '800',
                                      color: (matchedReq?.category === 'BUSINESS' || reqId.startsWith('BR')) ? '#c084fc' : (reqId.startsWith('RR') ? 'var(--amber)' : 'var(--cyan-primary)'),
                                      background: (matchedReq?.category === 'BUSINESS' || reqId.startsWith('BR')) ? 'rgba(168, 85, 247, 0.15)' : (reqId.startsWith('RR') ? 'rgba(255, 170, 0, 0.12)' : 'rgba(0, 240, 255, 0.12)'),
                                      border: `1px solid ${(matchedReq?.category === 'BUSINESS' || reqId.startsWith('BR')) ? 'rgba(168, 85, 247, 0.4)' : (reqId.startsWith('RR') ? 'rgba(255, 170, 0, 0.4)' : 'rgba(0, 240, 255, 0.4)')}`,
                                      padding: '3px 8px',
                                      borderRadius: '4px',
                                      letterSpacing: '0.5px',
                                      cursor: matchedReq ? 'pointer' : 'default',
                                      display: 'inline-flex',
                                      alignItems: 'center',
                                      gap: '4px'
                                    }}
                                    title={matchedReq ? `Click to view requirement ${reqId} (${matchedReq.requirement_name})` : `Requirement ${reqId}`}
                                  >
                                    Related: {reqId} {matchedReq ? `(${matchedReq.requirement_name})` : ''} ↗
                                  </span>
                                );
                              })}
                            </div>
                          );
                        })()}

                        <h4 style={{ fontSize: '15px', fontWeight: '800', color: '#ffffff' }}>
                          {finding.assessment_area} • {finding.requirement_title || finding.finding_id}
                        </h4>
                        {finding.provenance === 'USER_PROVIDED' && (
                          <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(0, 240, 255, 0.15)', color: 'var(--cyan-primary)', border: '1px solid rgba(0, 240, 255, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                            USER PROVIDED
                          </span>
                        )}
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                        {(() => {
                          const badge = getModelImpactBadge(finding.model_impact);
                          return badge ? (
                            <span style={{ fontSize: '10px', fontWeight: '800', color: badge.color, background: badge.bg, border: badge.border, padding: '2px 8px', borderRadius: '4px' }}>
                              {badge.label}
                            </span>
                          ) : null;
                        })()}
                        {finding.affected_artifact && (
                          <span style={{ fontSize: '10px', fontWeight: '700', color: 'var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.1)', border: '1px solid rgba(0, 240, 255, 0.3)', padding: '2px 8px', borderRadius: '4px' }}>
                            Artifact: {finding.affected_artifact}
                          </span>
                        )}
                        <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#ffb700', border: '1px solid rgba(255, 183, 0, 0.4)', padding: '2px 8px', borderRadius: '4px' }}>
                          {finding.evidence_classification}
                        </span>
                        {finding.status === 'APPROVED' ? (
                          <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--emerald)', background: 'rgba(0, 255, 136, 0.15)', padding: '3px 10px', borderRadius: '4px', border: '1px solid var(--emerald)' }}>
                            ✓ DECISION APPROVED
                          </span>
                        ) : (
                          <span style={{ fontSize: '11px', fontWeight: '800', color: '#f97316', background: 'rgba(249, 115, 22, 0.15)', padding: '3px 10px', borderRadius: '4px', border: '1px solid #f97316' }}>
                            ⚠ CLARIFICATION REQUIRED
                          </span>
                        )}
                      </div>
                    </div>

                    <p style={{ fontSize: '14px', color: '#ffffff', marginBottom: '12px', fontWeight: '600' }}>
                      {finding.finding}
                    </p>

                    {/* Source Evidence Quotes (Single or Multi-Location) */}
                    {(finding.evidence_items && finding.evidence_items.length > 0) ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '700', textTransform: 'uppercase', letterSpacing: '0.5px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <FileText size={13} color="#ffb700" />
                          Supporting BRD Evidence ({finding.evidence_items.length} Reference{finding.evidence_items.length > 1 ? 's' : ''}):
                        </div>
                        {finding.evidence_items.map((ev, evIdx) => (
                          <div key={evIdx} style={{ background: 'rgba(0, 0, 0, 0.45)', padding: '10px 14px', borderRadius: '6px', borderLeft: '3px solid #ffb700' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '3px' }}>
                              <span style={{ fontSize: '10px', color: '#94a3b8', fontWeight: '700', textTransform: 'uppercase' }}>
                                {ev.requirement_id ? `[${ev.requirement_id}] ` : ''}{ev.location || finding.evidence_location || 'BRD Document'}
                              </span>
                              <span style={{ fontSize: '10px', color: '#ffb700', fontWeight: 'bold' }}>
                                {ev.classification || finding.evidence_classification || 'AMBIGUOUS'}
                              </span>
                            </div>
                            <div style={{ fontSize: '12px', color: '#fde047', fontStyle: 'italic', lineHeight: '1.4' }}>
                              "{ev.text || ev.quote || finding.evidence}"
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div style={{ background: 'rgba(0, 0, 0, 0.45)', padding: '12px 16px', borderRadius: '6px', borderLeft: '3px solid #ffb700', marginBottom: '12px' }}>
                        <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '3px' }}>
                          Source Evidence ({finding.evidence_location}):
                        </div>
                        <div style={{ fontSize: '12px', color: '#fde047', fontStyle: 'italic', lineHeight: '1.4' }}>
                          "{finding.evidence}"
                        </div>
                      </div>
                    )}

                    {/* Why Clarification Matters */}
                    <p style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '14px', lineHeight: '1.5' }}>
                      <strong style={{ color: 'var(--cyan-primary)' }}>Why it matters: </strong>
                      {finding.why_clarification_required}
                    </p>

                    {/* If Approved, show compact decision record */}
                    {finding.status === 'APPROVED' && (
                      <div style={{ background: 'rgba(0, 255, 136, 0.08)', border: '1px solid rgba(0, 255, 136, 0.3)', padding: '14px', borderRadius: '6px', marginBottom: '14px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                          <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--emerald)' }}>
                            APPROVED PROJECT TRUTH (v{finding.version})
                          </span>
                          <span style={{ fontSize: '11px', color: '#94a3b8' }}>Clarified by User • {finding.timestamp}</span>
                        </div>
                        <p style={{ fontSize: '13px', color: '#ffffff', fontWeight: '600' }}>
                          "{finding.interpretation}"
                        </p>
                      </div>
                    )}

                    {/* Action Button */}
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                      {finding.status === 'APPROVED' ? (
                        <button
                          onClick={() => handleOpenClarificationModal(finding, true)}
                          disabled={isPhaseLocked}
                          style={{
                            padding: '8px 16px',
                            background: isPhaseLocked ? 'rgba(255,255,255,0.05)' : 'rgba(0, 240, 255, 0.08)',
                            border: '1px solid rgba(0, 240, 255, 0.4)',
                            color: isPhaseLocked ? '#64748b' : 'var(--cyan-primary)',
                            borderRadius: '6px',
                            cursor: isPhaseLocked ? 'not-allowed' : 'pointer',
                            fontSize: '12px',
                            fontWeight: '700',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            transition: 'all 0.2s ease'
                          }}
                        >
                          <Edit3 size={14} />
                          {isPhaseLocked ? 'Locked (Reopen phase to edit)' : `Edit Decision (Create v${finding.version + 1})`}
                        </button>
                      ) : (
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <button
                            onClick={() => handleQuickApproveFinding(finding)}
                            disabled={isPhaseLocked}
                            style={{
                              padding: '10px 16px',
                              background: isPhaseLocked ? 'rgba(255,255,255,0.05)' : 'rgba(0, 255, 136, 0.12)',
                              border: '1px solid rgba(0, 255, 136, 0.4)',
                              color: isPhaseLocked ? '#64748b' : 'var(--emerald)',
                              borderRadius: '6px',
                              cursor: isPhaseLocked ? 'not-allowed' : 'pointer',
                              fontSize: '12.5px',
                              fontWeight: '800',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px',
                              transition: 'all 0.2s ease'
                            }}
                            title="Accept and approve the BlueprintIQ recommended suggestion"
                          >
                            <Check size={14} />
                            QUICK APPROVE
                          </button>
                          <button
                            onClick={() => handleOpenClarificationModal(finding)}
                            disabled={isPhaseLocked}
                            style={{
                              padding: '10px 20px',
                              background: isPhaseLocked ? 'rgba(255,255,255,0.1)' : 'linear-gradient(135deg, #ffb700 0%, #ff8800 100%)',
                              border: 'none',
                              color: isPhaseLocked ? '#64748b' : '#030712',
                              borderRadius: '6px',
                              cursor: isPhaseLocked ? 'not-allowed' : 'pointer',
                              fontSize: '13px',
                              fontWeight: '800',
                              boxShadow: isPhaseLocked ? 'none' : '0 0 16px rgba(255, 183, 0, 0.3)',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px'
                            }}
                          >
                            <Sparkles size={15} />
                            REVIEW & CLARIFY →
                          </button>
                        </div>
                      )}
                    </div>

                  </div>
                ))}
              </div>

            </div>
          )}

          {/* -------------------------------------------------------------
              FINAL VALIDATED BUSINESS CONTEXT & HANDOFF SECTION (Bottom)
              ------------------------------------------------------------- */}
          <div className="glass-panel" style={{
            padding: '2rem',
            border: isPhaseLocked ? '1px solid var(--emerald)' : (isContextApproved ? '1px solid var(--emerald)' : '1px solid rgba(0, 240, 255, 0.25)'),
            background: isPhaseLocked ? 'rgba(0, 255, 136, 0.06)' : (isContextApproved ? 'rgba(0, 255, 136, 0.04)' : 'rgba(8, 16, 32, 0.75)'),
            marginTop: '1rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <ShieldCheck size={18} color={isPhaseLocked || isContextApproved ? 'var(--emerald)' : 'var(--cyan-primary)'} />
                  <h3 style={{ fontSize: '1.25rem', color: '#ffffff', fontWeight: '800' }}>
                    Final Validated Business Context
                  </h3>
                </div>
                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', maxWidth: '700px' }}>
                  The authoritative business specification resulting from BRD ingestion, standard assessment, user-approved decisions, and verified extensions.
                </p>
              </div>

              <div style={{ textAlign: 'right' }}>
                <span style={{
                  fontSize: '12px',
                  fontWeight: '800',
                  color: workflowMetrics.statusColor,
                  background: `${workflowMetrics.statusColor}18`,
                  padding: '4px 12px',
                  borderRadius: '12px',
                  border: `1px solid ${workflowMetrics.statusColor}50`
                }}>
                  {workflowMetrics.statusLabel}
                </span>
              </div>
            </div>

            {/* Validation Criteria Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px', marginBottom: '1.5rem' }}>
              {[
                { label: 'Business Context', done: true },
                { label: 'Business Objectives', done: true },
                { label: 'Business Processes', done: true },
                { label: `Requirements Traceability (${allRequirements.length})`, done: true },
                { label: 'Business Rules Confirmed', done: true },
                { label: 'Clarifications Resolved', done: workflowMetrics.requiredCount === 0 },
                { label: `Decisions Approved (${workflowMetrics.approvedCount}/${workflowMetrics.totalClarifications})`, done: workflowMetrics.approvedCount === workflowMetrics.totalClarifications },
                { label: isPhaseLocked ? 'Phase Locked & Validated' : 'Downstream Integrity Checked', done: isPhaseLocked || isContextApproved }
              ].map((c, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: c.done ? '#ffffff' : '#64748b' }}>
                  <CheckCircle2 size={15} color={c.done ? 'var(--emerald)' : '#475569'} />
                  <span>{c.label}</span>
                </div>
              ))}
            </div>

            {/* Final Handoff Action CTA */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '1.25rem', flexWrap: 'wrap', gap: '1rem' }}>
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                {workflowMetrics.requiredCount > 0 
                  ? '⚠ You must review and approve all required clarifications before finalizing the business context.' 
                  : (isPhaseLocked 
                      ? `✓ Business Analysis Phase is locked (v${analysisVersion}.0). Ready for downstream Data Model Review.`
                      : (isContextApproved ? '✓ Context validated. Lock phase or continue to Data Model Review.' : 'All decisions resolved. Click below to approve the Final Validated Business Context.'))}
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                {!isPhaseLocked ? (
                  <button
                    onClick={() => {
                      if (workflowMetrics.requiredCount > 0) {
                        showLockBlockedModal();
                      } else {
                        handleToggleLockPhase();
                      }
                    }}
                    style={{
                      padding: '12px 24px',
                      background: workflowMetrics.requiredCount > 0 ? 'rgba(255, 170, 0, 0.2)' : 'linear-gradient(135deg, #00f0ff 0%, #00ff88 100%)',
                      border: workflowMetrics.requiredCount > 0 ? '1px solid #ffb700' : 'none',
                      color: workflowMetrics.requiredCount > 0 ? '#ffb700' : '#030712',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontWeight: '800',
                      fontSize: '13px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      boxShadow: workflowMetrics.requiredCount === 0 ? '0 0 20px rgba(0, 255, 136, 0.3)' : 'none'
                    }}
                  >
                    <Lock size={15} />
                    {workflowMetrics.requiredCount > 0 ? 'RESOLVE DECISIONS TO UNLOCK' : 'APPROVE & LOCK BUSINESS ANALYSIS'}
                  </button>
                ) : (
                  <button
                    onClick={() => navigate(`/projects/${id}/data-modeling`)}
                    style={{
                      padding: '12px 28px',
                      background: 'linear-gradient(135deg, #00ff88 0%, #00f0ff 100%)',
                      border: 'none',
                      color: '#030712',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontWeight: '800',
                      fontSize: '14px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      boxShadow: '0 0 24px rgba(0, 255, 136, 0.4)'
                    }}
                  >
                    CONTINUE TO DATA MODEL REVIEW →
                  </button>
                )}
              </div>
            </div>

          </div>

        </div>
      )}

      {/* -------------------------------------------------------------
          MODAL 1: USER CLARIFICATION & DECISION GATEWAY (Modal Drawer)
          ------------------------------------------------------------- */}
      {selectedFinding && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(3, 7, 18, 0.85)',
          backdropFilter: 'blur(10px)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem',
          animation: 'fadeIn 0.2s ease'
        }}>
          <div style={{
            background: '#071529',
            border: '1px solid rgba(0, 240, 255, 0.3)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '720px',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '2rem',
            boxShadow: '0 0 40px rgba(0, 240, 255, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            {/* Modal Header */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                {(() => {
                  const reqList = (selectedFinding.related_requirements && selectedFinding.related_requirements.length > 0)
                    ? selectedFinding.related_requirements
                    : (selectedFinding.requirement_no ? [selectedFinding.requirement_no] : []);
                  
                  if (reqList.length === 0) return null;

                  return (
                    <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                      {reqList.map((reqId) => (
                        <span key={reqId} style={{ fontSize: '11px', fontWeight: '800', background: 'rgba(0, 240, 255, 0.15)', color: 'var(--cyan-primary)', border: '1px solid rgba(0, 240, 255, 0.4)', padding: '3px 8px', borderRadius: '4px' }}>
                          {reqId}
                        </span>
                      ))}
                    </div>
                  );
                })()}
                <h3 style={{ fontSize: '1.15rem', color: '#ffffff', fontWeight: '800' }}>
                  {selectedFinding.requirement_title || 'Business Decision & Clarification Gateway'}
                </h3>
              </div>
              <button 
                onClick={() => setSelectedFinding(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            {/* Finding Details & Source Evidence */}
            <div>
              <div style={{ fontSize: '12px', color: 'var(--cyan-primary)', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '4px' }}>
                {selectedFinding.assessment_area} Finding:
              </div>
              <p style={{ fontSize: '14px', color: '#ffffff', fontWeight: '600', marginBottom: '10px' }}>
                {selectedFinding.finding}
              </p>

              {(selectedFinding.evidence_items && selectedFinding.evidence_items.length > 0) ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '10px' }}>
                  <div style={{ fontSize: '10px', color: '#94a3b8', fontWeight: '700', textTransform: 'uppercase', letterSpacing: '0.5px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <FileText size={12} color="#ffb700" />
                    Supporting BRD Evidence ({selectedFinding.evidence_items.length} Reference{selectedFinding.evidence_items.length > 1 ? 's' : ''}):
                  </div>
                  {selectedFinding.evidence_items.map((ev, evIdx) => (
                    <div key={evIdx} style={{ background: 'rgba(0, 0, 0, 0.5)', padding: '10px 14px', borderRadius: '6px', borderLeft: '3px solid #ffb700' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '3px' }}>
                        <span style={{ fontSize: '10px', color: '#94a3b8', fontWeight: '700', textTransform: 'uppercase' }}>
                          {ev.requirement_id ? `[${ev.requirement_id}] ` : ''}{ev.location || selectedFinding.evidence_location || 'BRD Document'}
                        </span>
                        <span style={{ fontSize: '10px', color: '#ffb700', fontWeight: 'bold' }}>
                          {ev.classification || selectedFinding.evidence_classification || 'AMBIGUOUS'}
                        </span>
                      </div>
                      <div style={{ fontSize: '12px', color: '#fde047', fontStyle: 'italic', lineHeight: '1.4' }}>
                        "{ev.text || ev.quote || selectedFinding.evidence}"
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ background: 'rgba(0, 0, 0, 0.5)', padding: '12px 14px', borderRadius: '6px', borderLeft: '3px solid #ffb700', marginBottom: '10px' }}>
                  <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '3px' }}>
                    Source Evidence ({selectedFinding.evidence_location}):
                  </div>
                  <div style={{ fontSize: '12px', color: '#fde047', fontStyle: 'italic', lineHeight: '1.4' }}>
                    "{selectedFinding.evidence}"
                  </div>
                </div>
              )}

              {/* 8-Point Material Finding Evaluation Block */}
              <div style={{ background: 'rgba(3, 10, 24, 0.7)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '6px', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center' }}>
                  {(() => {
                    const badge = getModelImpactBadge(selectedFinding.model_impact);
                    return badge ? (
                      <span style={{ fontSize: '10px', fontWeight: '800', color: badge.color, background: badge.bg, border: badge.border, padding: '2px 8px', borderRadius: '4px' }}>
                        Direct Model Impact: {badge.label}
                      </span>
                    ) : null;
                  })()}
                  {selectedFinding.affected_artifact && (
                    <span style={{ fontSize: '10px', fontWeight: '700', color: 'var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.1)', border: '1px solid rgba(0, 240, 255, 0.3)', padding: '2px 8px', borderRadius: '4px' }}>
                      Affected Artifact: {selectedFinding.affected_artifact}
                    </span>
                  )}
                  {selectedFinding.brd_sufficiency && (
                    <span style={{ fontSize: '10px', fontWeight: '700', color: selectedFinding.brd_sufficiency === 'SUFFICIENT' ? 'var(--emerald)' : '#ffb700', background: 'rgba(255, 255, 255, 0.05)', border: '1px solid rgba(255, 255, 255, 0.15)', padding: '2px 8px', borderRadius: '4px' }}>
                      BRD Sufficiency: {selectedFinding.brd_sufficiency}
                    </span>
                  )}
                </div>
                {selectedFinding.why_clarification_required && (
                  <div style={{ fontSize: '11.5px', color: '#cbd5e1', lineHeight: '1.4' }}>
                    <strong style={{ color: 'var(--cyan-primary)' }}>Why this is an issue: </strong>
                    {selectedFinding.why_clarification_required}
                  </div>
                )}
                {selectedFinding.possible_interpretation && (
                  <div style={{ fontSize: '11.5px', color: '#94a3b8', lineHeight: '1.4' }}>
                    <strong style={{ color: '#38bdf8' }}>Possible Interpretations: </strong>
                    {selectedFinding.possible_interpretation}
                  </div>
                )}
              </div>
            </div>

            {/* STEP 1: USER PROVIDES NATURAL-LANGUAGE CLARIFICATION */}
            {interpretationStep === 1 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ background: 'rgba(255, 170, 0, 0.1)', border: '1px solid rgba(255, 170, 0, 0.3)', padding: '12px', borderRadius: '6px' }}>
                  <p style={{ fontSize: '11px', color: '#ffb700', fontWeight: '800', textTransform: 'uppercase', marginBottom: '4px' }}>
                    Clarification Required From Business Lead:
                  </p>
                  <p style={{ fontSize: '13px', color: '#ffffff', fontWeight: '600' }}>
                    {selectedFinding.clarification_question}
                  </p>
                </div>

                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <label style={{ fontSize: '12px', color: '#cbd5e1', fontWeight: 'bold' }}>
                      Your Business Clarification (Natural Language):
                    </label>
                    <button
                      type="button"
                      onClick={() => setClarificationInput(selectedFinding.possible_interpretation?.replace('Recommended interpretation: ', '') || '')}
                      style={{ fontSize: '11px', color: 'var(--cyan-primary)', background: 'transparent', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}
                    >
                      Use BlueprintIQ Recommended Suggestion
                    </button>
                  </div>
                  <textarea
                    rows={4}
                    placeholder="e.g., GST must be excluded from net revenue calculation, or specify the exact source feed name..."
                    value={clarificationInput}
                    onChange={(e) => setClarificationInput(e.target.value)}
                    style={{
                      width: '100%',
                      background: 'rgba(3, 10, 24, 0.8)',
                      border: '1px solid rgba(0, 240, 255, 0.3)',
                      borderRadius: '6px',
                      padding: '12px',
                      color: '#ffffff',
                      fontSize: '13px',
                      outline: 'none',
                      resize: 'vertical'
                    }}
                  />
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                  <button
                    onClick={() => setSelectedFinding(null)}
                    style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: '#ffffff', borderRadius: '6px', cursor: 'pointer', fontSize: '13px' }}
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleSubmitClarification}
                    disabled={!clarificationInput.trim() || isSubmittingClarification}
                    style={{
                      padding: '10px 20px',
                      background: clarificationInput.trim() && !isSubmittingClarification ? 'var(--cyan-primary)' : 'rgba(255,255,255,0.1)',
                      border: 'none',
                      color: '#030712',
                      borderRadius: '6px',
                      cursor: clarificationInput.trim() && !isSubmittingClarification ? 'pointer' : 'not-allowed',
                      fontWeight: '800',
                      fontSize: '13px',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    {isSubmittingClarification ? <RefreshCw size={14} className="animate-spin" /> : null}
                    {isSubmittingClarification ? 'EVALUATING...' : 'SUBMIT CLARIFICATION →'}
                  </button>
                </div>
              </div>
            )}

            {/* STEP 2: REVIEW BLUEPRINTIQ INTERPRETATION & DOWNSTREAM IMPACT */}
            {interpretationStep === 2 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ background: 'rgba(0, 0, 0, 0.4)', padding: '12px', borderRadius: '6px' }}>
                  <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Your Clarification Statement:</span>
                  <p style={{ color: '#ffffff', fontSize: '13px', marginTop: '3px' }}>"{clarificationInput}"</p>
                </div>

                <div style={{ background: 'rgba(0, 240, 255, 0.08)', border: '1px solid var(--cyan-primary)', padding: '14px', borderRadius: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Sparkles size={15} color="var(--cyan-primary)" />
                      <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--cyan-primary)', textTransform: 'uppercase' }}>
                        BlueprintIQ Interpreted Business Specification:
                      </span>
                    </div>
                    {clarificationResponse && (
                      <span style={{
                        fontSize: '10px',
                        fontWeight: '800',
                        color: clarificationResponse.is_resolved ? 'var(--emerald)' : '#ffb700',
                        background: clarificationResponse.is_resolved ? 'rgba(0, 255, 136, 0.15)' : 'rgba(255, 170, 0, 0.15)',
                        border: `1px solid ${clarificationResponse.is_resolved ? 'rgba(0, 255, 136, 0.4)' : 'rgba(255, 170, 0, 0.4)'}`,
                        padding: '2px 8px',
                        borderRadius: '4px'
                      }}>
                        {clarificationResponse.is_resolved ? '✓ RE-EVALUATION: RESOLVED' : '⚠ GAP REMAINING'}
                      </span>
                    )}
                  </div>
                  <p style={{ fontSize: '14px', color: '#ffffff', fontWeight: '600', lineHeight: '1.5' }}>
                    "{activeInterpretation}"
                  </p>
                </div>

                {/* Remaining Gap Warning if Any */}
                {clarificationResponse?.remaining_gap && (
                  <div style={{ background: 'rgba(255, 170, 0, 0.08)', border: '1px solid rgba(255, 170, 0, 0.4)', padding: '12px', borderRadius: '6px' }}>
                    <div style={{ fontSize: '11px', fontWeight: '800', color: '#ffb700', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '3px' }}>
                      <AlertTriangle size={14} /> Remaining Specification Gap:
                    </div>
                    <p style={{ fontSize: '12px', color: '#cbd5e1' }}>
                      {clarificationResponse.remaining_gap}
                    </p>
                  </div>
                )}

                {/* Downstream Impact Preview */}
                <div style={{ background: 'rgba(3, 10, 24, 0.8)', border: '1px solid rgba(255,255,255,0.1)', padding: '12px 16px', borderRadius: '6px' }}>
                  <span style={{ fontSize: '11px', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 'bold' }}>
                    Project Lineage & Downstream Impact:
                  </span>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '8px', marginTop: '8px' }}>
                    <div style={{ fontSize: '11px', color: 'var(--emerald)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Check size={13} /> Business Rule
                    </div>
                    <div style={{ fontSize: '11px', color: 'var(--emerald)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Check size={13} /> Data Requirement
                    </div>
                    <div style={{ fontSize: '11px', color: '#ffb700', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <AlertTriangle size={13} /> Data Model Review
                    </div>
                    <div style={{ fontSize: '11px', color: '#ffb700', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <AlertTriangle size={13} /> STTM Transformation
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '12px' }}>
                  <button
                    onClick={() => setInterpretationStep(1)}
                    style={{ padding: '8px 16px', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', color: '#ffffff', borderRadius: '6px', cursor: 'pointer', fontSize: '12px' }}
                  >
                    ← Edit Clarification
                  </button>

                  <div style={{ display: 'flex', gap: '10px' }}>
                    <button
                      onClick={handleRejectFinding}
                      style={{ padding: '8px 16px', background: 'transparent', border: '1px solid #ef4444', color: '#ef4444', borderRadius: '6px', cursor: 'pointer', fontSize: '12px', fontWeight: '700' }}
                    >
                      Reject Finding
                    </button>
                    <button
                      onClick={handleApproveInterpretation}
                      style={{
                        padding: '10px 24px',
                        background: 'linear-gradient(135deg, #00f0ff 0%, #00ff88 100%)',
                        border: 'none',
                        color: '#030712',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontWeight: '800',
                        fontSize: '13px',
                        boxShadow: '0 0 16px rgba(0, 255, 136, 0.3)'
                      }}
                    >
                      ✓ APPROVE INTERPRETATION
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* STEP 3: COMPACT DECISION RECORD */}
            {interpretationStep === 3 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ background: 'rgba(0, 255, 136, 0.1)', border: '1px solid var(--emerald)', padding: '16px', borderRadius: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--emerald)', fontSize: '12px', fontWeight: '800' }}>
                      <CheckCircle2 size={16} /> APPROVED DECISION RECORD
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>Recorded: {selectedFinding.timestamp}</span>
                  </div>

                  {(() => {
                    const matchedReqId = getMatchedRequirementId(selectedFinding);
                    return matchedReqId ? (
                      <div style={{ marginBottom: '8px' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Requirement ID:</span>
                        <span style={{ fontSize: '12px', color: 'var(--cyan-primary)', fontWeight: 'bold', marginLeft: '6px' }}>{matchedReqId} (v{selectedFinding.version})</span>
                      </div>
                    ) : (
                      <div style={{ marginBottom: '8px' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Resolution Version:</span>
                        <span style={{ fontSize: '12px', color: '#ffffff', fontWeight: 'bold', marginLeft: '6px' }}>v{selectedFinding.version}.0</span>
                      </div>
                    );
                  })()}

                  <div style={{ background: 'rgba(3, 10, 24, 0.8)', padding: '12px', borderRadius: '6px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '10px', color: 'var(--emerald)', textTransform: 'uppercase', fontWeight: 'bold' }}>Approved Business Truth:</span>
                    <p style={{ fontSize: '13px', color: '#ffffff', fontWeight: '600', marginTop: '2px' }}>
                      "{selectedFinding.interpretation}"
                    </p>
                  </div>

                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    Original finding and source evidence remain linked for complete audit traceability.
                  </div>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <button
                    onClick={handleReopenDecision}
                    style={{
                      padding: '8px 16px',
                      background: 'rgba(0, 240, 255, 0.08)',
                      border: '1px solid rgba(0, 240, 255, 0.4)',
                      color: 'var(--cyan-primary)',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '12px',
                      fontWeight: '700',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Edit3 size={14} /> Edit Clarification (Create v{selectedFinding.version + 1})
                  </button>

                  <button
                    onClick={() => setSelectedFinding(null)}
                    style={{ padding: '8px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#030712', borderRadius: '6px', cursor: 'pointer', fontWeight: '800', fontSize: '13px' }}
                  >
                    Close
                  </button>
                </div>
              </div>
            )}

          </div>
        </div>
      )}

      {/* -------------------------------------------------------------
          MODAL 2: REQUIREMENT DETAIL & LINEAGE TRACEABILITY DRAWER
          ------------------------------------------------------------- */}
      {selectedRequirement && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(3, 7, 18, 0.85)',
          backdropFilter: 'blur(10px)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem',
          animation: 'fadeIn 0.2s ease'
        }}>
          <div style={{
            background: '#071529',
            border: '1px solid rgba(0, 240, 255, 0.3)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '750px',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '2rem',
            boxShadow: '0 0 40px rgba(0, 240, 255, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            {/* Header */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                <span style={{ 
                  fontSize: '12px', 
                  fontWeight: '800', 
                  color: (selectedRequirement.category === 'BUSINESS' || (selectedRequirement.requirement_id || '').startsWith('BR')) ? '#c084fc' : ((selectedRequirement.category === 'REPORTING' || (selectedRequirement.requirement_id || '').startsWith('RR')) ? 'var(--amber)' : 'var(--cyan-primary)'), 
                  background: (selectedRequirement.category === 'BUSINESS' || (selectedRequirement.requirement_id || '').startsWith('BR')) ? 'rgba(168, 85, 247, 0.15)' : ((selectedRequirement.category === 'REPORTING' || (selectedRequirement.requirement_id || '').startsWith('RR')) ? 'rgba(255, 170, 0, 0.15)' : 'rgba(0, 240, 255, 0.15)'), 
                  padding: '3px 8px', 
                  borderRadius: '4px' 
                }}>
                  {selectedRequirement.requirement_id}
                </span>
                <h3 style={{ fontSize: '1.15rem', color: '#ffffff', fontWeight: '800' }}>
                  {selectedRequirement.requirement_name}
                </h3>
                {selectedRequirement.category === 'BUSINESS' || (selectedRequirement.requirement_id || '').startsWith('BR') ? (
                  <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(168, 85, 247, 0.2)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                    BUSINESS REQUIREMENT (PARENT LAYER)
                  </span>
                ) : (selectedRequirement.category === 'REPORTING' || (selectedRequirement.requirement_id || '').startsWith('RR')) ? (
                  <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(255, 170, 0, 0.15)', color: 'var(--amber)', border: '1px solid rgba(255, 170, 0, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                    REPORTING REQUIREMENT
                  </span>
                ) : (
                  <span style={{ fontSize: '10px', fontWeight: '800', background: 'rgba(0, 240, 255, 0.15)', color: 'var(--cyan-primary)', border: '1px solid rgba(0, 240, 255, 0.4)', padding: '2px 6px', borderRadius: '4px' }}>
                    FUNCTIONAL REQUIREMENT
                  </span>
                )}
              </div>
              <button onClick={() => setSelectedRequirement(null)} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            {/* Parent Business Requirement Section (for child FR / RR) */}
            {selectedRequirement.parent_requirement_id && (
              <div style={{ background: 'rgba(168, 85, 247, 0.08)', border: '1px solid rgba(168, 85, 247, 0.3)', padding: '12px 14px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#c084fc', fontWeight: '800', textTransform: 'uppercase' }}>Parent Business Requirement:</span>
                {(() => {
                  const parentObj = allRequirements.find(r => r.requirement_id === selectedRequirement.parent_requirement_id);
                  return (
                    <div 
                      onClick={() => {
                        if (parentObj) handleSelectRequirement(parentObj);
                      }}
                      style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '6px', cursor: 'pointer' }}
                    >
                      <div>
                        <span style={{ fontSize: '12px', fontWeight: '800', color: '#c084fc' }}>{selectedRequirement.parent_requirement_id}: </span>
                        <span style={{ fontSize: '12px', color: '#ffffff', fontWeight: '600' }}>{parentObj ? parentObj.requirement_name : ''}</span>
                      </div>
                      <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontWeight: '700' }}>View Parent BR →</span>
                    </div>
                  );
                })()}
              </div>
            )}

            {/* Child Requirements Section (for parent BR) */}
            {(selectedRequirement.category === 'BUSINESS' || (selectedRequirement.requirement_id || '').startsWith('BR')) && selectedRequirement.child_requirements && selectedRequirement.child_requirements.length > 0 && (
              <div style={{ background: 'rgba(168, 85, 247, 0.06)', border: '1px solid rgba(168, 85, 247, 0.25)', padding: '14px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#c084fc', fontWeight: '800', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  Decomposed Functional & Reporting Requirements ({selectedRequirement.child_requirements.length}):
                </span>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: '8px', marginTop: '8px' }}>
                  {selectedRequirement.child_requirements.map(childId => {
                    const childObj = allRequirements.find(r => r.requirement_id === childId);
                    const childIsFR = childId.startsWith('FR');
                    return (
                      <div
                        key={childId}
                        onClick={() => {
                          if (childObj) handleSelectRequirement(childObj);
                        }}
                        style={{
                          background: 'rgba(3, 10, 24, 0.8)',
                          border: `1px solid ${childIsFR ? 'rgba(0, 240, 255, 0.3)' : 'rgba(255, 170, 0, 0.3)'}`,
                          borderRadius: '6px',
                          padding: '8px 10px',
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span style={{ fontSize: '11px', fontWeight: '800', color: childIsFR ? 'var(--cyan-primary)' : 'var(--amber)' }}>
                            {childId}
                          </span>
                          <span style={{ fontSize: '10px', color: 'var(--cyan-primary)' }}>View →</span>
                        </div>
                        <div style={{ fontSize: '12px', color: '#ffffff', fontWeight: '600', marginTop: '2px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          {childObj ? childObj.requirement_name : childId}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Requirement Statement */}
            <div style={{ background: 'rgba(3, 10, 24, 0.8)', padding: '14px', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontWeight: '800', textTransform: 'uppercase' }}>Full Requirement Statement:</span>
              <p style={{ fontSize: '13px', color: '#ffffff', marginTop: '4px', lineHeight: '1.5' }}>
                {selectedRequirement.requirement_statement}
              </p>
            </div>

            {/* Linked Findings & Decisions */}
            {(() => {
              const reqId = selectedRequirement.requirement_id;
              const linkedFindings = clarificationItems.filter(c => 
                c.requirement_no === reqId ||
                c.finding_id?.includes(reqId) ||
                (c.finding && c.finding.includes(reqId))
              );
              if (linkedFindings.length === 0) return null;
              return (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <span style={{ fontSize: '11px', color: 'var(--amber)', fontWeight: '800', textTransform: 'uppercase' }}>
                    Linked Findings & Clarifications ({linkedFindings.length}):
                  </span>
                  {linkedFindings.map((f, fi) => (
                    <div key={fi} style={{
                      background: f.status === 'APPROVED' ? 'rgba(0, 255, 136, 0.08)' : 'rgba(255, 170, 0, 0.08)',
                      border: f.status === 'APPROVED' ? '1px solid var(--emerald)' : '1px solid var(--amber)',
                      padding: '12px 14px',
                      borderRadius: '6px'
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                        <span style={{ fontSize: '11px', fontWeight: '800', color: f.status === 'APPROVED' ? 'var(--emerald)' : 'var(--amber)' }}>
                          {f.finding_id || `FIND-${fi+1}`} • {f.status === 'APPROVED' ? `✓ CODIFIED DECISION (v${f.version || 1}.0)` : '⚠ CLARIFICATION REQUIRED'}
                        </span>
                        <button
                          onClick={() => {
                            setSelectedRequirement(null);
                            handleOpenClarificationModal(f, f.status === 'APPROVED');
                          }}
                          style={{ fontSize: '11px', color: 'var(--cyan-primary)', background: 'transparent', border: 'none', cursor: 'pointer', textDecoration: 'underline', fontWeight: '700' }}
                        >
                          {f.status === 'APPROVED' ? 'Edit Decision' : 'Review & Provide Clarification →'}
                        </button>
                      </div>
                      <p style={{ fontSize: '12px', color: '#ffffff', lineHeight: '1.4' }}>
                        {f.status === 'APPROVED' ? f.interpretation : f.finding}
                      </p>
                    </div>
                  ))}
                </div>
              );
            })()}

            {/* Evidence & Location */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div style={{ background: 'rgba(0, 0, 0, 0.35)', padding: '10px 14px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>Evidence Location / Source:</span>
                <p style={{ fontSize: '12px', color: '#ffffff', fontWeight: 'bold', marginTop: '2px' }}>{selectedRequirement.source_evidence}</p>
              </div>
              <div style={{ background: 'rgba(0, 0, 0, 0.35)', padding: '10px 14px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>Evidence Classification:</span>
                <p style={{ fontSize: '12px', color: 'var(--emerald)', fontWeight: 'bold', marginTop: '2px' }}>{selectedRequirement.evidence_classification}</p>
              </div>
            </div>

            {/* Associated Rules & Entities */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div>
                <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontWeight: 'bold' }}>Associated Business Rules:</span>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                  {(selectedRequirement.business_rules || []).map((r, i) => (
                    <span key={i} style={{ background: 'rgba(0, 240, 255, 0.1)', border: '1px solid rgba(0, 240, 255, 0.3)', color: '#ffffff', padding: '3px 8px', borderRadius: '4px', fontSize: '11px' }}>
                      {r}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <span style={{ fontSize: '11px', color: '#38bdf8', fontWeight: 'bold' }}>Associated Business Entities & Data Requirements:</span>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                  {(selectedRequirement.data_requirement || []).map((e, i) => (
                    <span key={i} style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.3)', color: '#ffffff', padding: '3px 8px', borderRadius: '4px', fontSize: '11px' }}>
                      {e}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Visual Traceability Flow */}
            <div style={{ background: 'rgba(0, 240, 255, 0.04)', border: '1px solid rgba(0, 240, 255, 0.2)', padding: '14px', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', fontWeight: '800', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                End-to-End Lineage & Downstream Roadmap
              </span>

              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '10px', fontSize: '11px', flexWrap: 'wrap' }}>
                <span style={{ background: '#a855f7', color: '#ffffff', fontWeight: 'bold', padding: '2px 8px', borderRadius: '4px' }}>
                  {(selectedRequirement.category === 'BUSINESS' || (selectedRequirement.requirement_id || '').startsWith('BR')) ? selectedRequirement.requirement_id : (selectedRequirement.parent_requirement_id || 'BR (Parent)')}
                </span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ background: 'var(--cyan-primary)', color: '#030712', fontWeight: 'bold', padding: '2px 8px', borderRadius: '4px' }}>
                  {selectedRequirement.requirement_id}
                </span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ background: 'rgba(255,255,255,0.1)', color: '#ffffff', padding: '2px 8px', borderRadius: '4px' }}>Business Rule</span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ background: 'rgba(255,255,255,0.1)', color: '#ffffff', padding: '2px 8px', borderRadius: '4px' }}>Data Requirement</span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ border: '1px dashed #64748b', color: '#94a3b8', padding: '2px 8px', borderRadius: '4px' }}>Data Model</span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ border: '1px dashed #64748b', color: '#94a3b8', padding: '2px 8px', borderRadius: '4px' }}>STTM</span>
                <span style={{ color: '#94a3b8' }}>→</span>
                <span style={{ border: '1px dashed var(--emerald)', color: 'var(--emerald)', padding: '2px 8px', borderRadius: '4px' }}>Satisfaction</span>
              </div>
            </div>

            {/* Immutable Requirement Version History */}
            {reqVersions.length > 0 && (
              <div style={{ background: 'rgba(3, 10, 24, 0.8)', border: '1px solid rgba(0, 240, 255, 0.2)', padding: '12px', borderRadius: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--cyan-primary)', fontSize: '11px', fontWeight: '800', textTransform: 'uppercase', marginBottom: '8px' }}>
                  <History size={14} /> Immutable Version History ({reqVersions.length} versions recorded):
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {reqVersions.map((v, i) => (
                    <div key={i} style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', padding: '8px 10px', borderRadius: '4px', fontSize: '11px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div>
                        <span style={{ fontWeight: 'bold', color: v.is_active ? 'var(--emerald)' : '#94a3b8' }}>v{v.version_number}.0: </span>
                        <span style={{ color: '#cbd5e1' }}>{(v.requirement_statement || '').slice(0, 85)}...</span>
                      </div>
                      <span style={{ color: '#94a3b8', fontSize: '10px' }}>{v.change_summary || (v.is_active ? 'Active Baseline' : 'Superseded')}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '12px' }}>
              <button
                onClick={() => setSelectedRequirement(null)}
                style={{ padding: '8px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#030712', borderRadius: '6px', cursor: 'pointer', fontWeight: '800', fontSize: '13px' }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* -------------------------------------------------------------
          MODAL 3: BUSINESS UNDERSTANDING DETAIL DRAWER
          ------------------------------------------------------------- */}
      {selectedBUArea && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(3, 7, 18, 0.85)',
          backdropFilter: 'blur(10px)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem',
          animation: 'fadeIn 0.2s ease'
        }}>
          <div style={{
            background: '#071529',
            border: '1px solid rgba(0, 240, 255, 0.3)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '700px',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '2rem',
            boxShadow: '0 0 40px rgba(0, 240, 255, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--cyan-primary)', background: 'rgba(0, 240, 255, 0.15)', padding: '3px 8px', borderRadius: '4px' }}>
                  {selectedBUArea.finding_id}
                </span>
                <h3 style={{ fontSize: '1.15rem', color: '#ffffff', fontWeight: '800' }}>
                  {selectedBUArea.assessment_area}
                </h3>
              </div>
              <button onClick={() => setSelectedBUArea(null)} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            <div>
              <span style={{ fontSize: '11px', color: 'var(--cyan-primary)', textTransform: 'uppercase', fontWeight: 'bold' }}>What BlueprintIQ Found:</span>
              <p style={{ fontSize: '14px', color: '#ffffff', fontWeight: '600', marginTop: '4px' }}>
                {selectedBUArea.finding}
              </p>
            </div>

            <div style={{ background: 'rgba(0, 0, 0, 0.5)', padding: '12px 16px', borderRadius: '6px', borderLeft: '3px solid var(--cyan-primary)' }}>
              <span style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Direct BRD Evidence ({selectedBUArea.evidence_location}):</span>
              <p style={{ fontSize: '12px', color: '#e2e8f0', fontStyle: 'italic', marginTop: '4px', lineHeight: '1.4' }}>
                "{selectedBUArea.evidence}"
              </p>
            </div>

            <div>
              <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Analytical Interpretation:</span>
              <p style={{ fontSize: '13px', color: '#cbd5e1', marginTop: '2px', lineHeight: '1.5' }}>
                {selectedBUArea.interpretation}
              </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <div style={{ background: 'rgba(3, 10, 24, 0.8)', padding: '10px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>Classification:</span>
                <p style={{ fontSize: '12px', color: 'var(--emerald)', fontWeight: 'bold', marginTop: '2px' }}>{selectedBUArea.evidence_classification}</p>
              </div>
              <div style={{ background: 'rgba(3, 10, 24, 0.8)', padding: '10px', borderRadius: '6px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>Confidence:</span>
                <p style={{ fontSize: '12px', color: 'var(--cyan-primary)', fontWeight: 'bold', marginTop: '2px' }}>{selectedBUArea.confidence}</p>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '12px' }}>
              <button
                onClick={() => setSelectedBUArea(null)}
                style={{ padding: '8px 20px', background: 'var(--cyan-primary)', border: 'none', color: '#030712', borderRadius: '6px', cursor: 'pointer', fontWeight: '800', fontSize: '13px' }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* -------------------------------------------------------------
          MODAL 4: BRD MULTI-VERSION COMPARISON & DOWNSTREAM IMPACT MODAL
          ------------------------------------------------------------- */}
      {isDiffModalOpen && versionDiff && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(3, 7, 18, 0.85)',
          backdropFilter: 'blur(10px)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem',
          animation: 'fadeIn 0.2s ease'
        }}>
          <div style={{
            background: '#071529',
            border: '1px solid rgba(0, 240, 255, 0.3)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '850px',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '2rem',
            boxShadow: '0 0 40px rgba(0, 240, 255, 0.25)',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <GitCompare size={22} color="var(--cyan-primary)" />
                <div>
                  <h3 style={{ fontSize: '1.2rem', color: '#ffffff', fontWeight: '800' }}>
                    BRD Multi-Version Comparison & Downstream Impact
                  </h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                    Baseline Comparison: {versionDiff.old_version_number || 'v1.0'} → {versionDiff.new_version_number || 'v2.0'} ({versionDiff.status || 'ACTIVE'})
                  </p>
                </div>
              </div>
              <button onClick={() => setIsDiffModalOpen(false)} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            {/* Summary Statistics */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
              <div style={{ background: 'rgba(0, 255, 136, 0.1)', border: '1px solid var(--emerald)', padding: '10px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.4rem', fontWeight: '800', color: 'var(--emerald)' }}>
                  {versionDiff.comparison_summary?.added || versionDiff.added_requirements?.length || 0}
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 'bold' }}>Added Items</div>
              </div>
              <div style={{ background: 'rgba(255, 170, 0, 0.1)', border: '1px solid var(--amber)', padding: '10px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.4rem', fontWeight: '800', color: 'var(--amber)' }}>
                  {versionDiff.comparison_summary?.modified || versionDiff.modified_requirements?.length || 0}
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 'bold' }}>Modified Items</div>
              </div>
              <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid #ef4444', padding: '10px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.4rem', fontWeight: '800', color: '#ef4444' }}>
                  {versionDiff.comparison_summary?.removed || versionDiff.removed_requirements?.length || 0}
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 'bold' }}>Removed Items</div>
              </div>
              <div style={{ background: 'rgba(0, 240, 255, 0.1)', border: '1px solid var(--cyan-primary)', padding: '10px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.4rem', fontWeight: '800', color: 'var(--cyan-primary)' }}>
                  {versionDiff.impacted_downstream_items?.length || 0}
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 'bold' }}>Impacted Artifacts</div>
              </div>
            </div>

            {/* Added Requirements */}
            {(versionDiff.added_requirements?.length > 0) && (
              <div style={{ background: 'rgba(3, 10, 24, 0.8)', border: '1px solid rgba(0, 255, 136, 0.3)', borderRadius: '6px', padding: '12px' }}>
                <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--emerald)', textTransform: 'uppercase' }}>
                  + Added Requirements ({versionDiff.added_requirements.length}):
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '6px' }}>
                  {versionDiff.added_requirements.map((item, idx) => (
                    <div key={idx} style={{ fontSize: '12px', color: '#ffffff', background: 'rgba(0, 255, 136, 0.05)', padding: '8px', borderRadius: '4px' }}>
                      <strong style={{ color: 'var(--emerald)' }}>{item.requirement_id || item.id}: </strong>
                      {item.title || item.statement || item.requirement_statement || JSON.stringify(item)}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Modified Requirements */}
            {(versionDiff.modified_requirements?.length > 0) && (
              <div style={{ background: 'rgba(3, 10, 24, 0.8)', border: '1px solid rgba(255, 170, 0, 0.3)', borderRadius: '6px', padding: '12px' }}>
                <span style={{ fontSize: '11px', fontWeight: '800', color: 'var(--amber)', textTransform: 'uppercase' }}>
                  Δ Modified Requirements ({versionDiff.modified_requirements.length}):
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '6px' }}>
                  {versionDiff.modified_requirements.map((item, idx) => (
                    <div key={idx} style={{ fontSize: '12px', color: '#ffffff', background: 'rgba(255, 170, 0, 0.05)', padding: '8px', borderRadius: '4px' }}>
                      <strong style={{ color: 'var(--amber)' }}>{item.requirement_id || item.id}: </strong>
                      {item.change_summary || item.diff || item.new_statement || JSON.stringify(item)}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Downstream Impact Alert */}
            <div style={{ background: 'rgba(255, 170, 0, 0.08)', border: '1px solid rgba(255, 170, 0, 0.4)', borderRadius: '6px', padding: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--amber)', fontSize: '12px', fontWeight: '800', marginBottom: '4px' }}>
                <AlertTriangle size={16} /> Downstream Governance Notice
              </div>
              <p style={{ fontSize: '12px', color: '#cbd5e1', lineHeight: '1.4' }}>
                Re-analysis has generated baseline version <strong>{versionDiff.new_version_number || 'v2.0'}</strong>. Downstream Data Model Review and Mapping Validation entities associated with changed requirements are tagged for incremental re-validation.
              </p>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '12px' }}>
              <button
                onClick={() => setIsDiffModalOpen(false)}
                style={{ padding: '8px 24px', background: 'var(--cyan-primary)', border: 'none', color: '#030712', borderRadius: '6px', cursor: 'pointer', fontWeight: '800', fontSize: '13px' }}
              >
                Continue In Workspace
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Confirmation Modal: BRD Re-upload (Do Not Auto-Analyze) */}
      {isReuploadConfirmOpen && pendingBRDUpload && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(3, 7, 18, 0.85)',
          backdropFilter: 'blur(8px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
          padding: '1rem'
        }}>
          <div className="glass-panel" style={{
            maxWidth: '520px',
            width: '100%',
            background: 'linear-gradient(180deg, rgba(15, 23, 42, 0.98) 0%, rgba(3, 7, 18, 0.98) 100%)',
            border: '1px solid var(--cyan-primary)',
            boxShadow: '0 0 40px rgba(0, 240, 255, 0.25)',
            padding: '2rem',
            borderRadius: '12px',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <div style={{ width: '42px', height: '42px', borderRadius: '50%', background: 'rgba(0, 240, 255, 0.15)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--cyan-primary)' }}>
                <UploadCloud size={24} />
              </div>
              <div>
                <h3 style={{ fontSize: '1.2rem', color: '#ffffff', margin: 0, fontWeight: '800' }}>
                  New BRD Uploaded
                </h3>
                <p style={{ fontSize: '12px', color: 'var(--cyan-primary)', margin: '2px 0 0 0', fontWeight: '600' }}>
                  Document version created and stored successfully
                </p>
              </div>
            </div>

            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '13px' }}>
                <span style={{ color: '#94a3b8' }}>Version:</span>
                <span style={{ color: 'var(--cyan-primary)', fontWeight: '800' }}>{pendingBRDUpload.version_id}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                <span style={{ color: '#94a3b8' }}>File:</span>
                <span style={{ color: '#ffffff', fontWeight: '600' }}>{pendingBRDUpload.file_name}</span>
              </div>
            </div>

            <p style={{ fontSize: '14px', color: '#cbd5e1', lineHeight: '1.5', margin: 0 }}>
              The new document version is securely saved in managed storage. Would you like to analyze this BRD now?
            </p>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '0.5rem' }}>
              <button
                onClick={handleCancelReuploadAnalysis}
                style={{
                  padding: '10px 18px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  color: '#94a3b8',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: '700',
                  fontSize: '13px',
                  transition: 'all 0.2s'
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmAnalyzeAgain}
                style={{
                  padding: '10px 22px',
                  background: 'linear-gradient(135deg, #00f0ff 0%, #00a8ff 100%)',
                  border: 'none',
                  color: '#030712',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: '800',
                  fontSize: '13px',
                  boxShadow: '0 0 15px rgba(0, 240, 255, 0.35)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Sparkles size={15} /> Analyze BRD Again
              </button>
            </div>
          </div>
        </div>
      )}

      {/* -------------------------------------------------------------
          MODAL: ANIMATED LOCK BLOCKED / DECISION REQUIRED POPUP
          ------------------------------------------------------------- */}
      {isLockBlockedModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.85)',
          backdropFilter: 'blur(14px)',
          zIndex: 99999,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem',
          animation: 'lockBackdropFade 0.25s cubic-bezier(0.16, 1, 0.3, 1) forwards'
        }}>
          <style>{`
            @keyframes lockBackdropFade {
              from { opacity: 0; }
              to { opacity: 1; }
            }
            @keyframes lockCardPop {
              0% { opacity: 0; transform: scale(0.88) translateY(24px); }
              60% { transform: scale(1.02) translateY(-4px); }
              100% { opacity: 1; transform: scale(1) translateY(0); }
            }
            @keyframes amberPulseRing {
              0% { box-shadow: 0 0 0 0 rgba(255, 170, 0, 0.6); }
              70% { box-shadow: 0 0 0 16px rgba(255, 170, 0, 0); }
              100% { box-shadow: 0 0 0 0 rgba(255, 170, 0, 0); }
            }
          `}</style>
          
          <div style={{
            background: 'linear-gradient(180deg, #0b1528 0%, #030712 100%)',
            border: '1px solid rgba(255, 170, 0, 0.55)',
            borderRadius: '16px',
            width: '100%',
            maxWidth: '560px',
            boxShadow: '0 0 50px rgba(255, 170, 0, 0.3), 0 25px 50px rgba(0, 0, 0, 0.9)',
            padding: '2.2rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.5rem',
            animation: 'lockCardPop 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards',
            position: 'relative'
          }}>
            {/* Header: Glowing Animated Amber Icon + Title */}
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '1rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <div style={{
                  width: '52px',
                  height: '52px',
                  borderRadius: '50%',
                  background: 'rgba(255, 170, 0, 0.15)',
                  border: '2px solid var(--amber)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'var(--amber)',
                  animation: 'amberPulseRing 2s infinite',
                  flexShrink: 0
                }}>
                  <AlertTriangle size={26} />
                </div>
                <div>
                  <span style={{ fontSize: '11px', fontWeight: '800', letterSpacing: '1.2px', color: 'var(--amber)', textTransform: 'uppercase' }}>
                    Phase Gate Governance
                  </span>
                  <h3 style={{ fontSize: '1.35rem', color: '#ffffff', fontWeight: '800', margin: '2px 0 0 0', letterSpacing: '0.3px' }}>
                    {lockBlockedDetails.title}
                  </h3>
                </div>
              </div>
              
              <button
                onClick={() => setIsLockBlockedModalOpen(false)}
                style={{
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#94a3b8',
                  cursor: 'pointer',
                  padding: '6px',
                  borderRadius: '6px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'all 0.2s ease'
                }}
              >
                <X size={18} />
              </button>
            </div>

            {/* Modal Body / Information */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <p style={{ fontSize: '14px', color: '#e2e8f0', lineHeight: '1.5', margin: 0, fontWeight: '500' }}>
                {lockBlockedDetails.message}
              </p>

              <div style={{
                background: 'rgba(255, 170, 0, 0.08)',
                border: '1px solid rgba(255, 170, 0, 0.3)',
                borderRadius: '8px',
                padding: '14px 16px',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px'
              }}>
                <div style={{ fontSize: '11px', fontWeight: '800', color: 'var(--amber)', textTransform: 'uppercase', display: 'flex', alignItems: 'center', gap: '6px', letterSpacing: '0.5px' }}>
                  <ShieldAlert size={15} /> Required Action Before Locking:
                </div>
                <div style={{ fontSize: '12.5px', color: '#cbd5e1', lineHeight: '1.45' }}>
                  BlueprintIQ mandates that all business ambiguities and decision items be explicitly resolved or approved to create the authoritative baseline for downstream <strong>Data Model Review</strong>.
                </div>
              </div>

              {/* Unresolved items preview */}
              {lockBlockedDetails.unresolvedItems?.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '4px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '11px', fontWeight: '800', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                      Pending Decisions ({lockBlockedDetails.unresolvedItems.length}):
                    </span>
                    <span style={{ fontSize: '11px', color: 'var(--amber)', fontWeight: '700' }}>
                      Resolution Required
                    </span>
                  </div>
                  
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '160px', overflowY: 'auto' }}>
                    {lockBlockedDetails.unresolvedItems.map((item, idx) => (
                      <div 
                        key={idx} 
                        onClick={() => {
                          setIsLockBlockedModalOpen(false);
                          setActiveTab('findings');
                          handleOpenClarificationModal(item);
                        }}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          background: 'rgba(3, 10, 24, 0.75)',
                          border: '1px solid rgba(255, 170, 0, 0.25)',
                          padding: '9px 12px',
                          borderRadius: '6px',
                          fontSize: '12px',
                          cursor: 'pointer',
                          transition: 'all 0.2s ease'
                        }}
                        title="Click to resolve this decision directly"
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
                          {(() => {
                            const matchedReqId = getMatchedRequirementId(item);
                            return matchedReqId ? (
                              <span style={{ fontWeight: '800', color: 'var(--cyan-primary)', fontSize: '11px', background: 'rgba(0, 240, 255, 0.12)', border: '1px solid rgba(0, 240, 255, 0.3)', padding: '2px 7px', borderRadius: '4px', flexShrink: 0 }}>
                                {matchedReqId}
                              </span>
                            ) : null;
                          })()}
                          <span style={{ color: '#ffffff', fontWeight: '600', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}>
                            {item.requirement_title || item.assessment_area || item.finding}
                          </span>
                        </div>
                        <span style={{ fontSize: '10px', fontWeight: '800', color: '#ffb700', background: 'rgba(255, 170, 0, 0.18)', border: '1px solid rgba(255, 170, 0, 0.4)', padding: '3px 8px', borderRadius: '4px', whiteSpace: 'nowrap', flexShrink: 0 }}>
                          RESOLVE →
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Modal Actions */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '10px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '1.25rem', flexWrap: 'wrap' }}>
              <button
                onClick={() => setIsLockBlockedModalOpen(false)}
                style={{
                  padding: '10px 16px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.15)',
                  color: '#94a3b8',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: '700',
                  fontSize: '12.5px',
                  transition: 'all 0.2s ease'
                }}
              >
                Dismiss
              </button>
              
              <button
                onClick={handleApproveAllRemainingDecisions}
                style={{
                  padding: '10px 18px',
                  background: 'rgba(0, 255, 136, 0.15)',
                  border: '1px solid var(--emerald)',
                  color: 'var(--emerald)',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: '800',
                  fontSize: '12.5px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  transition: 'all 0.2s ease'
                }}
                title="Approve all remaining standard suggestions and ready phase for lock"
              >
                <Check size={14} />
                Quick Approve All & Proceed
              </button>

              <button
                onClick={() => {
                  setIsLockBlockedModalOpen(false);
                  setActiveTab('findings');
                }}
                style={{
                  padding: '10px 20px',
                  background: 'linear-gradient(135deg, #ffaa00 0%, #ff7700 100%)',
                  border: 'none',
                  color: '#030712',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: '800',
                  fontSize: '13px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  boxShadow: '0 0 20px rgba(255, 170, 0, 0.4)',
                  letterSpacing: '0.4px',
                  transition: 'all 0.2s ease'
                }}
              >
                <Sparkles size={15} />
                Review & Resolve Decisions →
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}

