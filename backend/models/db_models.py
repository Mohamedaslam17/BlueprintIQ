import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, JSON, Text, ForeignKey, Index
)
from database import Base

def get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

# ==============================================================================
# 1. USERS & MEMBERS
# ==============================================================================
class DBUser(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBProjectMember(Base):
    __tablename__ = "project_members"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    user_id = Column(String, index=True, nullable=False)
    role = Column(String, default="MEMBER") # OWNER | ADMIN | MEMBER | VIEWER
    created_at = Column(String, default=get_utc_now)

# ==============================================================================
# 2. PROJECTS & PHASES
# ==============================================================================
class DBProject(Base):
    __tablename__ = "projects"
    
    project_id = Column(String, primary_key=True, index=True)
    project_name = Column(String, nullable=False)
    domain = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, default="IN_PROGRESS") # DRAFT | IN_PROGRESS | COMPLETED | ARCHIVED
    current_stage = Column(String, default="Business Analysis")
    progress = Column(Integer, default=0)
    created_by = Column(String, nullable=True)
    stages = Column(JSON, nullable=True)
    documents = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBProjectPhase(Base):
    __tablename__ = "project_phases"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    phase_name = Column(String, nullable=False) # BUSINESS_ANALYSIS | DATA_MODEL_REVIEW | MAPPING_VALIDATION | PROJECT_READINESS
    status = Column(String, default="LOCKED") # IN_PROGRESS | DECISION_REQUIRED | REVALIDATION_REQUIRED | READY_FOR_APPROVAL | COMPLETED | LOCKED
    current_version = Column(Integer, default=1)
    version = Column(Integer, default=1)
    readiness_score = Column(Integer, default=0)
    is_locked = Column(Boolean, default=False)
    approved_context = Column(JSON, nullable=True)
    approved_at = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    locked_at = Column(String, nullable=True)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

# ==============================================================================
# 3. ARTIFACTS & IMMUTABLE VERSIONS
# ==============================================================================
class DBArtifact(Base):
    __tablename__ = "artifacts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    artifact_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    artifact_type = Column(String, nullable=False) # BRD | SSA | STTM | DATA_MODEL
    name = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    current_version_id = Column(String, nullable=True)
    current_version = Column(Integer, default=1)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBArtifactVersion(Base):
    __tablename__ = "artifact_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(String, index=True, nullable=False)
    artifact_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    version_number = Column(Integer, nullable=False)
    storage_reference = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    content_type = Column(String, nullable=True)
    status = Column(String, default="ACTIVE") # ACTIVE | SUPERSEDED | ARCHIVED
    created_by = Column(String, default="Lead Business Analyst")
    uploaded_by = Column(String, default="Lead Business Analyst")
    file_size = Column(Integer, default=0)
    content_hash = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)
    uploaded_at = Column(String, default=get_utc_now)

# ==============================================================================
# 4. ANALYSIS RUNS & PERSISTED RESULTS
# ==============================================================================
class DBAnalysisRun(Base):
    __tablename__ = "analysis_runs"
    
    id = Column(String, primary_key=True, index=True) # run_id
    project_id = Column(String, index=True, nullable=False)
    source_connection_id = Column(String, nullable=True)
    schema_name = Column(String, nullable=True)
    status = Column(String, default="QUEUED") # QUEUED | RUNNING | READY_FOR_EXECUTION | COMPLETED | FAILED | PARTIAL | CANCELLED
    started_at = Column(String, default=get_utc_now)
    completed_at = Column(String, nullable=True)
    engine_version = Column(String, default="1.0.0")
    error_message = Column(Text, nullable=True)
    created_at = Column(String, default=get_utc_now)

    # Architectural compatibility fields
    phase = Column(String, default="SOURCE_SYSTEM_ANALYSIS") # BUSINESS_ANALYSIS | DATA_MODEL_REVIEW | MAPPING_VALIDATION | PROJECT_READINESS | SOURCE_SYSTEM_ANALYSIS
    artifact_version_id = Column(String, nullable=True)
    provider = Column(String, default="DETERMINISTIC") # DETERMINISTIC | LLM

    @property
    def run_id(self) -> str:
        return self.id

    @run_id.setter
    def run_id(self, value: str):
        self.id = value

class DBAnalysisResult(Base):
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_run_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    phase = Column(String, nullable=False)
    result_json = Column(JSON, nullable=False)
    created_at = Column(String, default=get_utc_now)

class DBQueryExecution(Base):
    __tablename__ = "query_executions"
    
    id = Column(String, primary_key=True, index=True) # query_execution_id
    run_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    execution_order = Column(Integer, nullable=False, default=1)
    query_type = Column(String, nullable=False) # e.g. '01. SCHEMA DISCOVERY', '02. TABLE DISCOVERY', etc.
    schema_name = Column(String, nullable=False)
    table_name = Column(String, nullable=True)
    sql_text = Column(Text, nullable=False) # exact executed SQL statement
    status = Column(String, default="QUEUED") # QUEUED | RUNNING | COMPLETED | FAILED
    started_at = Column(String, nullable=True)
    completed_at = Column(String, nullable=True)
    duration_ms = Column(Float, nullable=True)
    rows_returned = Column(Integer, nullable=True)
    result_preview_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(String, default=get_utc_now)

    @property
    def query_execution_id(self) -> str:
        return self.id

    @query_execution_id.setter
    def query_execution_id(self, value: str):
        self.id = value

# ==============================================================================
# 5. FINDINGS, EVIDENCE & CLARIFICATIONS
# ==============================================================================
class DBFinding(Base):
    __tablename__ = "findings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    finding_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    phase = Column(String, default="BUSINESS_ANALYSIS")
    analysis_run_id = Column(String, nullable=True)
    finding_type = Column(String, default="ANALYSIS")
    classification = Column(String, default="EXPLICIT") # EXPLICIT | INFERRED | AMBIGUOUS | CONFLICTING | MISSING | INSUFFICIENT
    evidence_classification = Column(String, default="EXPLICIT")
    severity = Column(String, default="LOW") # LOW | MEDIUM | HIGH | CRITICAL
    title = Column(String, nullable=True)
    requirement_title = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    finding_text = Column(Text, nullable=False)
    status = Column(String, default="DETECTED") # DETECTED | UNDER_REVIEW | DECISION_REQUIRED | RESOLVED | SUPERSEDED | REVALIDATION_REQUIRED
    requirement_no = Column(String, index=True, nullable=True)
    decision_id = Column(String, nullable=True)
    assessment_area = Column(String, nullable=False, default="General")
    evidence_text = Column(Text, nullable=True)
    evidence_location = Column(String, nullable=True)
    interpretation = Column(Text, nullable=True)
    confidence = Column(String, default="HIGH")
    clarification_required = Column(Boolean, default=False)
    clarification_question = Column(Text, nullable=True)
    model_id = Column(String, nullable=True)
    model_version = Column(Integer, nullable=True)
    model_element = Column(String, nullable=True)
    model_element_type = Column(String, nullable=True)
    source_feasibility = Column(String, nullable=True)
    traceability_status = Column(String, nullable=True)
    resolved_at = Column(String, nullable=True)
    resolved_by = Column(String, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    reanalysis_run_id = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBEvidence(Base):
    __tablename__ = "evidence"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    finding_id = Column(String, index=True, nullable=True)
    artifact_version_id = Column(String, nullable=True)
    evidence_type = Column(String, default="DOCUMENT_SECTION")
    source_location = Column(String, nullable=True)
    evidence_text = Column(Text, nullable=False)
    classification = Column(String, default="EXPLICIT")
    created_at = Column(String, default=get_utc_now)

class DBClarification(Base):
    __tablename__ = "clarifications"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    finding_id = Column(String, index=True, nullable=True)
    user_id = Column(String, nullable=True)
    clarification_text = Column(Text, nullable=False)
    created_at = Column(String, default=get_utc_now)

# ==============================================================================
# 6. DECISIONS & DECISION VERSIONS
# ==============================================================================
class DBDecision(Base):
    __tablename__ = "decisions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    phase = Column(String, default="BUSINESS_ANALYSIS")
    finding_id = Column(String, nullable=True)
    requirement_no = Column(String, index=True, nullable=True)
    model_id = Column(String, nullable=True)
    model_version = Column(Integer, nullable=True)
    decision_type = Column(String, nullable=True) # ACCEPT | REJECT | EXCEPTION | CLARIFY | CORRECT_MODEL
    decision_text = Column(Text, nullable=True)
    rationale = Column(Text, nullable=True)
    version = Column(Integer, default=1)
    status = Column(String, default="DETECTED") # DETECTED | UNDER_REVIEW | APPROVED | SUPERSEDED | REVALIDATION_REQUIRED
    user_clarification = Column(Text, nullable=True)
    interpretation = Column(Text, nullable=True)
    actor = Column(String, default="Lead Business Analyst")
    approved_by = Column(String, nullable=True)
    approved_at = Column(String, nullable=True)
    timestamp = Column(String, nullable=True)
    history_json = Column(JSON, nullable=True)
    revalidation_required = Column(Boolean, default=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBDecisionVersion(Base):
    __tablename__ = "decision_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String, index=True, nullable=False)
    version_number = Column(Integer, nullable=False)
    decision_type = Column(String, nullable=True)
    decision_text = Column(Text, nullable=True)
    rationale = Column(Text, nullable=True)
    status = Column(String, default="APPROVED")
    metadata_json = Column(JSON, nullable=True)
    created_by = Column(String, default="Lead Business Analyst")
    created_at = Column(String, default=get_utc_now)

# ==============================================================================
# 7. APPROVALS, IMPACT ANALYSIS & TRACEABILITY
# ==============================================================================
class DBApproval(Base):
    __tablename__ = "approvals"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    phase = Column(String, nullable=False)
    version = Column(Integer, default=1)
    approved_by = Column(String, nullable=False)
    approval_type = Column(String, default="PHASE_GATE_LOCK") # PHASE_GATE_LOCK | INTERPRETATION_SIGN_OFF
    created_at = Column(String, default=get_utc_now)

class DBImpactAnalysis(Base):
    __tablename__ = "impact_analysis"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    source_entity_type = Column(String, nullable=False)
    source_entity_id = Column(String, nullable=False)
    impacted_entity_type = Column(String, nullable=False)
    impacted_entity_id = Column(String, nullable=False)
    impact_type = Column(String, nullable=False) # DOWNSTREAM_MODIFICATION | SCHEMA_REVISION | REVALIDATION
    status = Column(String, default="IDENTIFIED")
    description = Column(Text, nullable=True)
    created_at = Column(String, default=get_utc_now)

class DBTraceability(Base):
    __tablename__ = "traceability"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    source_type = Column(String, nullable=False) # REQUIREMENT | BUSINESS_RULE | SOURCE_TABLE | PDM_TABLE
    source_id = Column(String, nullable=False)
    target_type = Column(String, nullable=False) # PDM_TABLE | PDM_COLUMN | STTM_MAPPING | REPORT
    target_id = Column(String, nullable=False)
    relationship_type = Column(String, nullable=False) # SATISFIES | MAPS_TO | DERIVES_FROM | CONSTRAINS
    created_at = Column(String, default=get_utc_now)

# ==============================================================================
# 8. AUDIT EVENTS
# ==============================================================================
class DBAuditEvent(Base):
    __tablename__ = "audit_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    user_id = Column(String, nullable=True)
    entity_type = Column(String, default="PROJECT")
    entity_id = Column(String, nullable=True)
    event_type = Column(String, default="GENERAL")
    phase = Column(String, default="GENERAL")
    action = Column(String, nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    actor = Column(String, default="User / Business Lead")
    timestamp = Column(String, default=get_utc_now)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)

# ==============================================================================
# 9. SPECIALIZED PHASE ARTIFACT ENTITIES (Preserved from Domain Engines)
# ==============================================================================
class DBRequirement(Base):
    __tablename__ = "requirements"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    requirement_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    phase = Column(String, default="BUSINESS_ANALYSIS")
    requirement_name = Column(String, nullable=False)
    requirement_statement = Column(Text, nullable=False)
    category = Column(String, default="FUNCTIONAL") # BUSINESS | FUNCTIONAL | REPORTING | DATA | USER_PROVIDED
    parent_requirement_id = Column(String, index=True, nullable=True) # Linked Business Requirement (e.g. BR-001)
    business_context = Column(Text, nullable=True)
    associated_rules = Column(JSON, nullable=True)
    data_requirements = Column(JSON, nullable=True)
    source_evidence = Column(Text, nullable=True)
    assessment_status = Column(String, default="COMPLETED")
    satisfaction_status = Column(String, default="UNABLE_TO_DETERMINE") # FULLY_SATISFIED | PARTIALLY_SATISFIED | NOT_SATISFIED | CONFLICTING | UNABLE_TO_DETERMINE
    provenance = Column(String, default="BRD_EXTRACTION") # BRD_EXTRACTION | USER_PROVIDED | SYSTEM_DERIVED
    version = Column(Integer, default=1)
    order_index = Column(Integer, default=0)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBRequirementVersion(Base):
    __tablename__ = "requirement_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    requirement_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    version_number = Column(Integer, nullable=False)
    requirement_name = Column(String, nullable=False)
    requirement_statement = Column(Text, nullable=False)
    category = Column(String, default="FUNCTIONAL") # BUSINESS | FUNCTIONAL | REPORTING | DATA | USER_PROVIDED
    parent_requirement_id = Column(String, index=True, nullable=True)
    business_context = Column(Text, nullable=True)
    associated_rules = Column(JSON, nullable=True)
    data_requirements = Column(JSON, nullable=True)
    source_evidence = Column(Text, nullable=True)
    provenance = Column(String, default="BRD_EXTRACTION") # BRD_EXTRACTION | USER_CLARIFICATION | USER_PROVIDED
    change_reason = Column(Text, nullable=True)
    clarification_id = Column(String, nullable=True)
    actor = Column(String, default="Lead Business Analyst")
    created_at = Column(String, default=get_utc_now)

class DBBusinessRule(Base):
    __tablename__ = "business_rules"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    rule_name = Column(String, nullable=False)
    rule_definition = Column(Text, nullable=False)
    location = Column(String, nullable=True)
    provenance = Column(String, default="BRD_EXTRACTION") # BRD_EXTRACTION | USER_PROVIDED
    status = Column(String, default="ACTIVE")
    created_at = Column(String, default=get_utc_now)

class DBSourceMetadata(Base):
    __tablename__ = "source_metadata"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True, nullable=False)
    schema_name = Column(String, default="public")
    table_name = Column(String, nullable=False, index=True)
    column_name = Column(String, nullable=False)
    data_type = Column(String, nullable=False)
    is_nullable = Column(Boolean, default=True)
    is_primary_key = Column(Boolean, default=False)
    is_foreign_key = Column(Boolean, default=False)
    foreign_table = Column(String, nullable=True)
    foreign_column = Column(String, nullable=True)

class DBSourceProfile(Base):
    __tablename__ = "source_profiles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    profile_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    table_name = Column(String, nullable=False, index=True)
    column_name = Column(String, nullable=False)
    row_count = Column(Integer, default=0)
    null_count = Column(Integer, default=0)
    null_percentage = Column(Float, default=0.0)
    distinct_count = Column(Integer, default=0)
    cardinality_ratio = Column(Float, default=0.0)
    min_value = Column(String, nullable=True)
    max_value = Column(String, nullable=True)
    data_pattern = Column(String, nullable=True)
    distribution_json = Column(JSON, nullable=True)

class DBDataModel(Base):
    __tablename__ = "data_models"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    model_name = Column(String, nullable=False)
    model_version = Column(Integer, nullable=False, default=1)
    model_type = Column(String, nullable=False, default="PROPOSED") # EXISTING | PROPOSED | GENERATED_PROPOSAL
    description = Column(Text, nullable=True)
    source_format = Column(String, nullable=False, default="JSON") # JSON | DDL | GENERATED
    status = Column(String, nullable=False, default="PROPOSED") # DRAFT | PROPOSED | UNDER_REVIEW | ACTIVE | SUPERSEDED
    model_definition = Column(JSON, nullable=False)
    is_active = Column(Boolean, default=True)
    created_by = Column(String, default="Data Architect")
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBDataModelEntity(Base):
    __tablename__ = "data_model_entities"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    entity_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    entity_name = Column(String, nullable=False)
    entity_type = Column(String, nullable=False) # FACT | DIMENSION | BRIDGE | OUTRIGGER
    primary_key = Column(String, nullable=True)
    grain = Column(Text, nullable=True)
    business_description = Column(Text, nullable=True)
    scd_type = Column(String, nullable=True)
    relationships_json = Column(JSON, nullable=True)
    attributes_json = Column(JSON, nullable=True)

class DBSTTMMapping(Base):
    __tablename__ = "sttm_mappings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    mapping_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    target_table = Column(String, nullable=False, index=True)
    target_column = Column(String, nullable=False)
    source_table = Column(String, nullable=False)
    source_column = Column(String, nullable=False)
    transformation_rule = Column(Text, nullable=True)
    business_rule_id = Column(String, nullable=True)
    status = Column(String, default="VALIDATED") # VALIDATED | WARNING | ERROR | REVALIDATION_REQUIRED
    confidence = Column(String, default="HIGH")

class DBRequirementSatisfaction(Base):
    __tablename__ = "requirement_satisfaction"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    satisfaction_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    requirement_id = Column(String, index=True, nullable=False)
    status = Column(String, default="FULLY_SATISFIED") # FULLY_SATISFIED | PARTIALLY_SATISFIED | NOT_SATISFIED | CONFLICTING | UNABLE_TO_DETERMINE
    data_requirement = Column(Text, nullable=True)
    source_evidence = Column(Text, nullable=True)
    model_element = Column(Text, nullable=True)
    sttm_mapping = Column(Text, nullable=True)
    rationale = Column(Text, nullable=True)

class DBFinalContext(Base):
    __tablename__ = "final_contexts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    context_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    phase_name = Column(String, nullable=False) # BUSINESS_ANALYSIS | DATA_MODEL_REVIEW | MAPPING_VALIDATION | PROJECT_READINESS
    version = Column(Integer, default=1)
    context_type = Column(String, nullable=False)
    context_data = Column(JSON, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(String, default=get_utc_now)

class DBAnalysisQuery(Base):
    __tablename__ = "analysis_queries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    query_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    analysis_run_id = Column(String, index=True, nullable=True)
    phase = Column(String, default="DATA_MODEL_REVIEW")
    schema_name = Column(String, nullable=False)
    table_name = Column(String, nullable=False)
    column_name = Column(String, nullable=True)
    check_name = Column(String, nullable=False)
    query_purpose = Column(String, nullable=False)
    sql_text = Column(Text, nullable=False)
    status = Column(String, default="PENDING") # PENDING | EXECUTING | SUCCESS | FAILED | NON_APPLICABLE
    execution_duration_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    result_summary_json = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)
    executed_at = Column(String, nullable=True)

# ==============================================================================
# 10. PROJECT DATA REQUIREMENTS ENTITIES
# ==============================================================================
class DBDataRequirement(Base):
    __tablename__ = "data_requirements"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    dr_id = Column(String, index=True, nullable=False) # Stable identifier e.g. DR-001
    project_id = Column(String, index=True, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    business_entity = Column(String, nullable=True)
    data_elements = Column(JSON, nullable=True) # List of required data attributes
    concept_type = Column(String, default="ATTRIBUTE") # ATTRIBUTE | MEASURE | IDENTIFIER | EVENT | STATUS | DATE_TIME
    is_measure = Column(Boolean, default=False)
    is_historical = Column(Boolean, default=False)
    historical_requirement = Column(Text, nullable=True)
    required_grain = Column(Text, nullable=True)
    source_grain = Column(Text, nullable=True)
    related_requirements = Column(JSON, nullable=True) # [BR-001, FR-001, RR-001]
    related_rules = Column(JSON, nullable=True) # [BR-Rule-001]
    source_mapping = Column(JSON, nullable=True) # { table, column, data_type, profile_evidence }
    source_feasibility = Column(String, default="UNKNOWN") # SUPPORTED | PARTIALLY_SUPPORTED | NOT_SUPPORTED | UNKNOWN
    assessment_status = Column(String, default="COMPLETED") # COMPLETED | PARTIAL | INSUFFICIENT | CONFLICTING
    evidence_classification = Column(String, default="EXPLICIT") # EXPLICIT | INFERRED | AMBIGUOUS | CONFLICTING | MISSING | INSUFFICIENT
    provenance = Column(String, default="BRD_DERIVED") # BRD_DERIVED | USER_PROVIDED | USER_CLARIFIED
    confidence = Column(String, default="HIGH") # HIGH | MEDIUM | LOW
    version = Column(Integer, default=1)
    order_index = Column(Integer, default=0)
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBDataRequirementVersion(Base):
    __tablename__ = "data_requirement_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(String, index=True, nullable=False)
    dr_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    version_number = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    business_entity = Column(String, nullable=True)
    data_elements = Column(JSON, nullable=True)
    concept_type = Column(String, default="ATTRIBUTE")
    is_measure = Column(Boolean, default=False)
    is_historical = Column(Boolean, default=False)
    historical_requirement = Column(Text, nullable=True)
    required_grain = Column(Text, nullable=True)
    related_requirements = Column(JSON, nullable=True)
    related_rules = Column(JSON, nullable=True)
    source_mapping = Column(JSON, nullable=True)
    source_feasibility = Column(String, default="UNKNOWN")
    assessment_status = Column(String, default="COMPLETED")
    evidence_classification = Column(String, default="EXPLICIT")
    provenance = Column(String, default="BRD_DERIVED")
    change_reason = Column(Text, nullable=True)
    clarification_id = Column(String, nullable=True)
    actor = Column(String, default="Lead Business Analyst")
    downstream_impact = Column(JSON, nullable=True)
    created_at = Column(String, default=get_utc_now)

class DBDataRequirementFinding(Base):
    __tablename__ = "data_requirement_findings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    finding_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    dr_id = Column(String, index=True, nullable=True)
    related_requirements = Column(JSON, nullable=True) # [BR-001, FR-001, etc.]
    finding_type = Column(String, nullable=False) # UNCLEAR_ELEMENT | MISSING_ENTITY | UNDEFINED_MEASURE | UNCLEAR_GRAIN | UNSPECIFIED_HISTORY | SOURCE_LIMITATION | INFERRED_REQUIREMENT | CONFLICTING_DATA
    severity = Column(String, default="MEDIUM") # HIGH | MEDIUM | LOW
    finding_statement = Column(Text, nullable=False)
    evidence_classification = Column(String, default="AMBIGUOUS") # AMBIGUOUS | CONFLICTING | MISSING | INSUFFICIENT | INFERRED
    source_feasibility = Column(String, default="UNKNOWN")
    clarification_question = Column(Text, nullable=True)
    recommended_interpretation = Column(Text, nullable=True)
    status = Column(String, default="DETECTED") # DETECTED | CLARIFICATION_REQUIRED | UNDER_REVIEW | APPROVED | REJECTED | SUPERSEDED | CHANGED
    created_at = Column(String, default=get_utc_now)
    updated_at = Column(String, default=get_utc_now)

class DBDataRequirementDecision(Base):
    __tablename__ = "data_requirement_decisions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String, index=True, nullable=False)
    finding_id = Column(String, index=True, nullable=False)
    project_id = Column(String, index=True, nullable=False)
    dr_id = Column(String, index=True, nullable=True)
    user_clarification = Column(Text, nullable=False)
    interpreted_decision = Column(Text, nullable=False)
    decision_type = Column(String, default="CORRECTION") # CORRECTION | CHANGE | ACCEPT_RECOMMENDATION | REJECT
    status = Column(String, default="APPROVED") # PENDING_REVIEW | APPROVED | REJECTED | SUPERSEDED
    actor = Column(String, default="User / Business Lead")
    downstream_impact = Column(JSON, nullable=True) # { ssa: true, dmr: true, sttm: true, readiness: true }
    version = Column(Integer, default=1)
    created_at = Column(String, default=get_utc_now)


