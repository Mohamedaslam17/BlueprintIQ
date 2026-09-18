---
domain: DATA_MODELING
topic: DIMENSIONAL_MODELING
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Dimensional Modeling Assessment

## Purpose

Assess whether the proposed data warehouse dimensional model provides a
clear, complete, consistent, and business-aligned representation of the
validated data requirements.

The assessment should determine whether the model appropriately represents
the business processes, business entities, required data, measures,
attributes, relationships, history, and required analytical capabilities.

The assessment should be based on the validated project context and
available evidence rather than on a predefined model template.

Dimensional Modeling determines how validated business and data
requirements should be represented in the data warehouse. It should not
redefine approved business requirements or data requirements without
identifying the required decision and downstream impact.

BlueprintIQ may assist with proposing a dimensional model when one does not
already exist. However, proposed model elements, grain, relationships,
keys, historical behavior, and dimensional design decisions must be
supported by available business, data, and source evidence.

The objective is not only to determine whether a model contains facts and
dimensions, but whether the proposed dimensional design correctly
represents the validated business and data requirements and can be
supported by available source evidence.

---

## Assessment Objective

BlueprintIQ should determine whether the dimensional model provides a
reliable representation of:

- The business processes being analyzed
- The business entities involved
- The required business data
- Required analytical measures
- Required descriptive attributes
- Fact and dimension structures
- Fact grain
- Relationships between facts and dimensions
- Keys and identifiers
- Historical data requirements
- Required dimensional behavior
- Source data feasibility
- Business and data requirement alignment
- Model completeness and consistency

The assessment should distinguish between model information that is:

- Clearly supported by evidence
- Reasonably inferred
- Ambiguous
- Contradictory
- Missing
- Insufficiently defined

BlueprintIQ must not treat inferred modeling decisions as approved design
decisions without appropriate user review.

---

## Modeling Inputs

Dimensional Modeling should use the validated outputs from the preceding
analysis stages.

Primary inputs include:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile, where profiling is available
- Existing conceptual, logical, or physical data model, where provided
- Applicable approved modeling standards
- Approved user decisions and clarifications

These inputs provide the evidence required to assess or propose the
dimensional model.

Business Requirements define what the business needs.

Data Requirements define the business information needed to satisfy those
requirements.

Dimensional Modeling determines how that information should be represented
in the warehouse.

---

## What to Assess

### 1. Modeling Scope and Context

Determine whether the model represents the business scope and subject
areas established during the Business Analysis phase.

The assessment should determine whether:

- The model addresses the approved business scope
- Included business processes are represented
- Important in-scope business concepts are represented
- Out-of-scope concepts have not been unnecessarily introduced
- Model elements can be understood within the validated business context

The model should not introduce major business concepts that are unsupported
by the validated project context without identifying them as assumptions or
requiring clarification.

---

### 2. Business Process and Subject Area

Determine which business processes and analytical subject areas the model
is intended to support.

The assessment should identify:

- Business processes represented by facts
- Major analytical subject areas
- Business events represented in the model
- Relationships between business processes where applicable

The model should provide a clear connection between the business process
and the dimensional structures used to represent it.

---

### 3. Fact Identification

Determine whether the model correctly identifies the business processes or
events that should be represented as fact structures.

A fact should represent a meaningful business process, transaction, event,
or measurable occurrence supported by the requirements.

The assessment should consider:

- Whether required business processes have corresponding fact structures
- Whether a proposed fact represents a valid business event or process
- Whether the fact is supported by business and data requirements
- Whether required measures can be represented
- Whether the fact contains inappropriate descriptive attributes
- Whether multiple facts are required to represent different business
  processes or grains

BlueprintIQ should not create a fact simply because a source table exists.

---

### 4. Dimension Identification

Determine whether the model correctly identifies the dimensions required to
describe and analyze the business processes.

The assessment should consider:

- Required business entities
- Descriptive attributes
- Analytical perspectives
- Shared or reusable dimensions
- Relationships between dimensions and facts
- Whether required business context is available through dimensions

BlueprintIQ should not assume that every source entity must become a
dimension.

A dimension should have a clear business or analytical purpose supported by
the validated requirements.

---

### 5. Fact Grain

Determine whether the grain of each fact is clearly defined and appropriate
for the business requirements.

The grain should describe exactly what one fact row represents.

The assessment should determine whether:

- The grain is explicitly stated or reliably established
- The grain represents a meaningful business event or state
- Measures are consistent with the declared grain
- Dimensions relate appropriately to the grain
- Multiple grains have not been mixed within the same fact
- The grain supports the required analysis
- The grain is supported by available source data

An unclear or conflicting grain is a material modeling issue and should
normally require clarification before the model can be approved.

A fact should not be considered fully validated until its grain is
sufficiently defined.

---

### 6. Measures

Determine whether the model contains the measures required to satisfy the
validated data requirements.

The assessment should consider:

- Required business measures
- Measure definitions
- Additivity
- Semi-additivity, where applicable
- Non-additive measures
- Units of measure
- Calculation requirements
- Source support
- Transformation requirements

A measure should not be introduced without sufficient business or data
evidence.

Where a measure is derived, BlueprintIQ should identify the required
calculation or transformation logic where that information is available.

Measures should be evaluated in relation to the fact grain.

---

### 7. Dimension Attributes

Determine whether dimensions contain the descriptive attributes required
to support the approved business analysis.

The assessment should consider:

- Required attributes
- Attribute definitions
- Business meaning
- Attribute relationships
- Source availability
- Attribute consistency
- Whether attributes belong to the appropriate dimension

Attributes should support the analytical requirements and should not be
added solely because they are available in the source system.

Unsupported attributes should be identified rather than automatically
accepted as valid model content.

---

### 8. Keys and Identifiers

Assess whether the model contains appropriate keys and identifiers for
facts and dimensions.

The assessment should consider:

- Business keys
- Surrogate keys
- Natural identifiers
- Fact foreign keys
- Dimension identifiers
- Source-system identifiers
- Key uniqueness
- Key relationships
- Required handling of unknown or unavailable keys

Keys should be supported by source evidence and modeling requirements.

BlueprintIQ should distinguish between a business identifier and a
warehouse-generated surrogate key.

Where key behavior cannot be established from available evidence, the
issue should be identified for clarification or decision.

---

### 9. Relationships

Determine whether relationships between facts, dimensions, and other model
elements are appropriate and sufficiently defined.

The assessment should consider:

- Fact-to-dimension relationships
- Dimension relationships where required
- Cardinality
- Referential expectations
- Relationship direction
- Required relationship keys
- Whether relationships are supported by source evidence

Relationships should not be invented solely from naming similarities or
assumptions.

Where relationship evidence is incomplete, BlueprintIQ should identify the
limitation and determine whether clarification is required.

---

### 10. Dimensional Design Patterns

Assess whether appropriate dimensional modeling patterns have been used
where required by the business and data requirements.

Potential patterns include:

- Conformed dimensions
- Role-playing dimensions
- Degenerate dimensions
- Bridge tables
- Junk dimensions
- Mini-dimensions
- Other appropriate dimensional structures

These patterns should only be introduced when supported by actual
requirements and modeling needs.

BlueprintIQ should not require the use of a specific pattern simply because
it is a recognized dimensional modeling technique.

The use of a dimensional pattern should be treated as a modeling decision
that can be reviewed, accepted, rejected, or changed.

---

### 11. Historical Data Representation

Determine whether the model appropriately represents the historical
requirements established during the business and data analysis stages.

The assessment should consider:

- Whether historical analysis is required
- Which business attributes require historical tracking
- Whether changes in dimensional attributes affect analysis
- Whether effective dates or other historical indicators are required
- Whether the proposed design can support the required historical view
- Whether the source system provides sufficient historical evidence

The model should not claim historical capability that cannot be supported
by the available source data or approved requirements.

Where historical requirements are unclear, BlueprintIQ should request
clarification rather than making an unsupported assumption.

---

### 12. Business-to-Model Alignment

Determine whether each important validated data requirement can be
represented by the proposed dimensional model.

BlueprintIQ should identify:

- Requirements with no corresponding model element
- Data requirements not represented by facts or dimensions
- Measures without supporting model structures
- Required attributes that are missing
- Business concepts incorrectly represented
- Model elements that do not support an identified requirement
- Model elements that appear to have no approved business purpose
- Model elements that cannot be traced to validated requirements

The assessment should establish traceability between requirements and model
elements.

A model element without an identifiable business or data requirement should
be identified for review rather than automatically accepted.

---

### 13. Source-to-Model Feasibility

Determine whether the proposed dimensional model can be supported by the
available source information and source data.

The assessment should consider:

- Source structures
- Source columns
- Source keys
- Source relationships
- Source data characteristics
- Source granularity
- Source history
- Source data quality
- Required transformations
- Known source limitations

BlueprintIQ should distinguish between:

- **SUPPORTED** — sufficient source evidence exists
- **PARTIALLY_SUPPORTED** — source evidence supports only part of the model requirement
- **NOT_SUPPORTED** — available source evidence does not support the requirement
- **UNKNOWN** — insufficient evidence exists to determine feasibility

A source limitation should not automatically invalidate the business
requirement or model.

The limitation should be documented and assessed for impact.

Source feasibility should be evaluated at the level of the relevant model
element or requirement where possible.

---

### 14. Model Completeness

Determine whether the model contains the structures required to represent
the validated business and data requirements.

The assessment should consider:

- Required facts
- Required dimensions
- Required measures
- Required attributes
- Required relationships
- Required keys
- Required historical behavior
- Required analytical perspectives

A model may be structurally complete while still containing unresolved
business or source feasibility issues.

Model completeness should therefore be assessed separately from model
approval.

---

### 15. Model Consistency

Determine whether the model is internally consistent.

The assessment should identify:

- Conflicting grain definitions
- Inconsistent naming or business meaning
- Duplicate representations of the same concept
- Inconsistent keys
- Conflicting relationships
- Measures inconsistent with fact grain
- Attributes assigned to inappropriate dimensions
- Inconsistent historical treatment
- Contradictions between model elements

Material inconsistencies should be identified for resolution before
approval.

---

### 16. Model Quality

Determine whether the proposed dimensional model is sufficiently clear and
structured to support downstream development and validation.

The assessment should consider:

- Clear fact and dimension definitions
- Clear grain
- Meaningful names
- Understandable relationships
- Traceable measures and attributes
- Consistent modeling decisions
- Appropriate level of detail
- Alignment with approved modeling standards

The assessment should focus on whether the model is fit for its intended
business and engineering purpose rather than enforcing unnecessary
implementation details.

---

## Evidence to Consider

BlueprintIQ should consider evidence from all approved project sources,
including:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Existing data models
- Data dictionaries
- Source schemas
- Source metadata
- Source profiling results
- Business rules
- User decisions
- Approved clarifications
- Modeling standards
- Supporting documentation
- Diagrams
- Examples
- Previous approved model versions

Evidence should be evaluated in context.

The existence of a model element should not automatically be treated as
evidence that the element is correct.

Source availability alone should not automatically determine whether a
business concept belongs in the dimensional model.

---

## Evidence Classification

### EXPLICIT

The modeling decision or supporting information is directly and clearly
established by approved project evidence.

### INFERRED

The modeling decision is reasonably derived from multiple consistent
pieces of evidence but is not explicitly defined.

Inferred decisions must be identified as inference and should not
automatically become approved model decisions.

### AMBIGUOUS

The available evidence supports more than one reasonable modeling
interpretation.

### CONFLICTING

Different approved sources or project artifacts provide materially
different information that affects the modeling decision.

### MISSING

Required evidence or modeling information cannot be found.

### INSUFFICIENT

Related evidence exists, but it is not detailed or reliable enough to
support the required modeling decision.

### SUPPORTED

Available source and project evidence adequately supports the proposed
model element or design decision.

### PARTIALLY_SUPPORTED

Available evidence supports only part of the proposed model element or
requirement.

### NOT_SUPPORTED

Available evidence does not support the proposed model element or
requirement.

### UNKNOWN

Available evidence is insufficient to determine whether the proposed
model element or requirement can be supported.

---

## Assessment Criteria

### COMPLETED

Sufficient and consistent evidence exists to establish an appropriate
dimensional model aligned with the validated business and data
requirements.

### PARTIAL

A meaningful dimensional model exists, but one or more important modeling
areas require clarification, correction, additional evidence, or
validation.

### INSUFFICIENT

The available evidence or model is not sufficient to establish a reliable
dimensional design for downstream development.

### CONFLICTING

Material contradictions exist within the requirements, source evidence,
design decisions, or model that prevent a consistent dimensional design.

---

## Common Issues

BlueprintIQ should identify issues such as:

- Fact cannot be associated with a valid business process
- Dimension has no clear business purpose
- Fact grain is missing or unclear
- Multiple grains are mixed within a fact
- Required measure is missing
- Measure is inconsistent with fact grain
- Required dimension attribute is missing
- Attribute is assigned to an inappropriate dimension
- Business key is unclear
- Surrogate key strategy is unclear
- Relationship is unsupported by source evidence
- Required relationship is missing
- Historical requirement is not represented
- Model conflicts with validated business requirements
- Model conflicts with data requirements
- Model element has no identifiable business requirement
- Required source data is unavailable
- Source granularity does not support the proposed model
- Source history is insufficient
- Model contains unsupported assumptions
- Model contains contradictory design decisions
- Same business concept is represented inconsistently
- Requirement cannot be traced to a model element
- Model element cannot be traced to an approved requirement
- Model element is supported by source data but not by a validated business need
- Model design cannot support a required analytical use case
- Fact grain does not support required measures or analysis

---

## Clarification Required

BlueprintIQ should identify when user clarification or an explicit modeling
decision is required.

Clarification should be requested when:

- Fact grain is ambiguous
- Multiple reasonable fact designs exist
- A business process could be represented by multiple modeling approaches
- A required measure is not clearly defined
- A business entity could reasonably belong to different dimensions
- Relationships cannot be reliably determined
- Historical behavior is unclear
- Source evidence does not support an important modeling decision
- Requirements and source evidence conflict
- Existing model decisions conflict with approved requirements
- A proposed model introduces an unsupported business concept
- Multiple model interpretations would materially affect downstream STTM
  mappings
- A material modeling decision cannot be established from available
  evidence

BlueprintIQ must not silently choose a material modeling interpretation
when the available evidence does not support a reliable decision.

Where appropriate, BlueprintIQ may provide a recommended modeling approach,
but the user must be able to review, clarify, correct, accept, or reject
the recommendation.

---

## User Clarification and Decision

When a user provides clarification or correction in natural language, the
original model and supporting evidence must remain unchanged.

BlueprintIQ should capture:

- Original finding
- Original model element or decision
- Supporting evidence
- User clarification or correction
- Interpreted modeling decision
- Affected fact, dimension, measure, attribute, relationship, or grain
- Final decision
- Decision status
- Version
- User
- Timestamp
- Downstream impact

Where BlueprintIQ interprets a natural-language clarification, the
interpreted decision should be presented to the user for confirmation
before it becomes an approved modeling decision.

An approved decision becomes part of the project's validated model context
and should be carried forward to Mapping Validation.

---

## Decision Status

BlueprintIQ should support the following decision statuses:

- DETECTED
- CLARIFICATION_REQUIRED
- USER_UPDATED
- UNDER_REVIEW
- VALIDATED
- APPROVED
- REJECTED
- SUPERSEDED
- CHANGED

A decision should not be considered final merely because an AI-generated
recommendation exists.

Only an approved user decision should establish an authoritative modeling
decision.

---

## Correction vs Change

BlueprintIQ should distinguish between correcting an identified modeling
issue and intentionally changing an approved design.

### Correction

A correction fixes an error or misunderstanding while preserving the
approved business intent.

Examples include:

- Correcting an incorrectly assigned attribute
- Correcting a relationship based on confirmed source evidence
- Correcting a measure definition
- Correcting an incorrectly interpreted requirement
- Correcting an incorrectly identified dimension

### Change

A change intentionally modifies an approved modeling decision.

Examples include:

- Changing the fact grain
- Adding or removing a dimension
- Changing historical behavior
- Changing a measure definition
- Changing a business process representation
- Changing a major relationship or dimensional design pattern

Changes should create a new model version and trigger downstream impact
assessment.

---

## Conflict Resolution

BlueprintIQ must not resolve conflicting modeling decisions using a simple
"latest decision wins" approach.

When material conflicts exist, BlueprintIQ should:

1. Identify the conflicting decisions
2. Preserve the original evidence
3. Identify the affected model elements
4. Present the conflict to the appropriate user
5. Capture the user's resolution
6. Record the approved decision
7. Reassess affected model elements
8. Identify downstream impact
9. Revalidate affected downstream artifacts

The final decision should be traceable to the authorized resolution.

---

## Reassessment and Versioning

A user must be able to reopen and review a previously assessed model when
new information becomes available.

Approved model versions must not be silently overwritten.

Changes to an approved model should create a new version while preserving
the previous version for traceability.

A model reassessment may be triggered by:

- Requirement changes
- Business rule changes
- Data requirement changes
- Source structure changes
- Source data changes
- Source profiling changes
- User corrections
- New business decisions
- New modeling standards
- Identified validation issues

When a model change affects downstream artifacts, BlueprintIQ should
identify the affected:

- STTM mappings
- Transformation logic
- Requirement satisfaction results
- Traceability relationships
- Project readiness assessment

Affected downstream artifacts should be flagged for revalidation.

---

## Model Generation and User Approval

BlueprintIQ may assist with generating a proposed dimensional model when no
approved model exists.

Generated models should be treated as **proposed designs**, not approved
solutions.

The generation process should use:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Approved modeling standards
- Approved user decisions

BlueprintIQ should identify the evidence supporting each major modeling
decision.

AI-generated model elements should be distinguishable from user-approved
model elements until approval occurs.

Users should be able to:

- Review the proposed model
- Accept a recommendation
- Reject a recommendation
- Modify a model element
- Provide a natural-language correction
- Request reassessment
- Approve the final model

The approved model becomes the authoritative model only after user
approval.

---

## Phase Completion and Approval

BlueprintIQ should maintain an explicit phase status for Dimensional
Modeling.

Supported phase statuses are:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

### IN_PROGRESS

The model is being assessed, designed, or reviewed.

### DECISION_REQUIRED

One or more material modeling decisions require user clarification or
approval.

### REVALIDATION_REQUIRED

A requirement, source, data, or modeling decision has changed and affected
model elements must be reassessed.

### READY_FOR_APPROVAL

Required modeling assessments are complete, material issues have been
resolved, and the model is ready for user approval.

### COMPLETED

The user has explicitly approved the final model version and the approved
version has been locked.

The phase must not be marked `COMPLETED` when material unresolved issues
remain.

Material issues may include:

- Unresolved fact grain
- Unresolved fact or dimension identification
- Unresolved measure definition
- Unresolved relationship
- Unresolved key decision
- Unresolved historical requirement
- Material requirement-to-model gap
- Material source feasibility issue requiring a decision
- Conflicting modeling decisions
- Pending user clarification
- Required revalidation that has not been completed

---

## Assessment Output

For each relevant model finding or decision, BlueprintIQ should capture:

- Model element
- Model element type
- Assessment area
- Status
- Finding
- Evidence
- Evidence location, where available
- Evidence classification
- Interpretation
- Confidence
- Issue severity, where applicable
- Source feasibility
- Clarification required
- User clarification
- Interpreted decision
- Final decision
- Decision status
- Model version
- Downstream impact

The assessment should produce a consolidated:

**Final Validated Data Model**

The final model context should include, where applicable:

- Business process
- Subject area
- Fact
- Fact grain
- Measures
- Dimensions
- Attributes
- Keys
- Relationships
- Historical behavior
- Dimensional design decisions
- Source support
- Requirement traceability
- Approved assumptions
- Approved exceptions
- Known limitations
- Decision history
- Model version

The Final Validated Data Model becomes the authoritative modeling input
for the **Mapping Validation** phase.

---

## Traceability

BlueprintIQ should maintain bidirectional traceability between business
requirements, data requirements, source evidence, and model elements.

### Forward Traceability

The system should support:

Validated Requirement
→ Data Requirement
→ Model Element
→ Fact / Dimension
→ Grain / Measure / Attribute
→ Source Evidence
→ STTM Mapping
→ Transformation
→ Requirement Satisfaction

### Reverse Traceability

The system should also support:

Model Element
→ Data Requirement
→ Validated Requirement
→ Business Context
→ Source Evidence

This allows users to understand both:

- Why a model element exists
- Which requirements are not yet represented in the model

Every material model decision should be traceable to the evidence and
decision that established it.

---

## Downstream Impact

The dimensional model is a key dependency for subsequent BlueprintIQ
phases.

Model decisions may affect:

- STTM design
- Source-to-target mappings
- Transformation logic
- Requirement satisfaction
- Data validation
- Testing expectations
- Project readiness

Changes to the following should trigger downstream impact assessment:

- Fact grain
- Facts
- Dimensions
- Measures
- Attributes
- Keys
- Relationships
- Historical behavior
- Major dimensional design decisions

BlueprintIQ should identify which downstream artifacts require
revalidation rather than assuming that every change affects the entire
project.

---

## Final Review

Before the Dimensional Modeling phase can be completed, BlueprintIQ should
confirm that:

- The model aligns with the validated business context
- Required data requirements are represented
- Facts are appropriately identified
- Dimensions are appropriately identified
- Fact grain is clearly defined
- Measures are appropriate for the defined grain
- Required attributes are represented
- Keys are sufficiently defined
- Relationships are supported
- Historical requirements are addressed
- Source feasibility has been assessed
- Material modeling issues are resolved
- Required user clarifications are completed
- Approved decisions are recorded
- Requirement-to-model traceability is established
- Model elements have appropriate business or data justification
- Required downstream impacts are identified
- The final model version is ready for user approval

The user must explicitly approve the final model before the phase is marked
as `COMPLETED`.

The approved model is then locked as the:

**Final Validated Data Model**

and becomes the authoritative input for the **Mapping Validation** phase.