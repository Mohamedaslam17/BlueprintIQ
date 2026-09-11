---
domain: STTM_MAPPING
topic: STTM_UNDERSTANDING
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# STTM Understanding

## Purpose

Establish a clear understanding of the Source-to-Target Mapping (STTM) and
the relationships between source data, target data warehouse structures,
business requirements, business rules, and transformation logic.

The assessment must consider the complete STTM and its supporting context
and must not depend on a specific STTM template, column layout, naming
convention, or document structure.

The objective is to determine whether the mapping can be understood
sufficiently to support downstream STTM assessment, validation,
transformation review, and requirement satisfaction.

BlueprintIQ should understand not only what source element is mapped to what
target element, but also why the mapping exists, what business rule or
transformation is being applied, and how the mapping relates to the
approved business, data, source, and model context.

This assessment establishes understanding. It does not by itself approve
or validate the correctness of the STTM.

---

## Assessment Objective

BlueprintIQ should establish a reliable understanding of:

- What source data is being used
- What target data warehouse elements are being populated
- How source elements relate to target elements
- What mapping logic is applied
- What transformation logic is applied
- What business rules are represented in the mapping
- What joins or relationships are required
- What filters or conditions are applied
- Whether derived values are being created
- What reference or lookup data is required
- How mappings relate to validated business requirements
- How mappings relate to the approved dimensional data model
- Whether the mapping information is sufficiently clear for downstream
  assessment and validation

BlueprintIQ should distinguish between information that is:

- Clearly documented
- Supported by source evidence
- Supported by approved requirements
- Supported by the approved data model
- Reasonably inferred
- Ambiguous
- Contradictory
- Missing
- Insufficiently defined
- Unsupported by available evidence

Inferred mapping logic must not automatically be treated as approved
mapping logic.

---

## STTM Context

An STTM describes how data from one or more source systems is used to
populate elements of the target data warehouse.

The mapping may include:

- Source systems
- Source schemas
- Source tables
- Source views
- Source columns
- Source data elements
- Source keys and identifiers
- Target schemas
- Target tables
- Target columns
- Target data types
- Target keys
- Mapping relationships
- Mapping logic
- Transformation logic
- Business rules
- Join conditions
- Filter conditions
- Derived values
- Default values
- Lookup logic
- Reference data
- Historical handling
- Load or processing considerations

The STTM should be understood within the context of the approved business
requirements, data requirements, source information, source data profile,
and dimensional data model.

---

## Relationship to Previous Phases

The STTM is not an independent artifact.

BlueprintIQ should interpret the STTM using the validated outputs from
previous phases.

The primary context includes:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Final Validated Data Model
- Approved business rules
- Approved clarifications
- Approved decisions
- Applicable modeling and mapping standards

The relationship should be understood as:

Business Requirements
→ Data Requirements
→ Source Evidence
→ Data Model
→ STTM
→ Transformation Logic
→ Requirement Satisfaction

The STTM should implement the approved requirements, data requirements,
source-supported design, and dimensional model.

The STTM should not independently redefine approved business requirements,
business rules, data requirements, or the dimensional data model.

If the STTM indicates that an approved requirement, data requirement, or
model decision cannot be implemented as designed, the issue should be
identified and routed for review rather than silently changing the
upstream decision.

---

## What to Understand

### 1. Source Context

Identify the source systems and source structures referenced by the STTM.

Determine:

- Source system
- Source schema
- Source table or view
- Source column or data element
- Source key or identifier
- Source relationships
- Relevant source characteristics
- Source evidence supporting the mapping

The STTM should be interpreted against the available Final Source Context
and Final Source Data Profile where available.

---

### 2. Target Context

Identify the target data warehouse structures referenced by the STTM.

Determine:

- Target schema
- Target table
- Target column
- Target data type
- Target key
- Target dimension or fact
- Target attribute
- Target measure
- Target relationships

The target context should be understood against the approved dimensional
data model.

A target element that does not exist in the approved model should be
identified as requiring review.

---

### 3. Source-to-Target Relationship

Determine how source data elements are associated with target data
elements.

A mapping may represent:

- Direct mapping
- Renaming
- Type conversion
- Derived mapping
- Aggregation
- Conditional mapping
- Lookup-based mapping
- Multi-source mapping
- One-to-many mapping
- Many-to-one mapping
- Composite mapping
- Other documented transformation patterns

BlueprintIQ should understand the actual relationship represented by the
mapping rather than assuming that every source-to-target relationship is a
simple direct copy.

---

### 4. Mapping Logic

Determine how the source value becomes the target value.

Mapping logic may include:

- Direct assignment
- Column conversion
- Concatenation
- Splitting
- Calculation
- Aggregation
- Conditional logic
- Lookup
- Reference-data mapping
- Defaulting
- Null handling
- Standardization
- Filtering
- Deduplication
- Other documented transformation behavior

The mapping logic should be interpreted using available evidence.

BlueprintIQ must not invent transformation logic when the available
information is insufficient.

---

### 5. Transformation Logic

Determine whether the STTM contains transformation logic required to
populate the target element.

Transformation logic should be understood in relation to:

- Business requirements
- Business rules
- Data requirements
- Source characteristics
- Target model design
- Approved decisions

A transformation that materially changes business meaning should be
traceable to an approved business rule, requirement, data requirement, or
decision where applicable.

---

### 6. Business Rules in Mapping

Identify business rules represented or implemented within the STTM.

Examples may include:

- Eligibility conditions
- Status interpretation
- Classification logic
- Calculations
- Filtering rules
- Default values
- Data selection rules
- Reference-data interpretation
- Historical treatment

BlueprintIQ should distinguish between:

- Business rules explicitly defined upstream
- Rules explicitly documented in the STTM
- Rules reasonably inferred from mapping logic
- Rules that appear unsupported

An inferred or newly introduced business rule must not automatically
become an approved business rule.

---

### 7. Joins and Relationships

Identify joins or relationships required to produce target data.

Determine:

- Source tables involved
- Join keys
- Join conditions
- Relationship type where identifiable
- Lookup relationships
- Reference-data relationships
- Multi-source dependencies

The join logic should be understood in the context of known source
relationships and the approved data model.

If the STTM requires a relationship that is not supported by available
source evidence, it should be identified for downstream assessment.

---

### 8. Filters and Conditions

Identify filters and conditions that determine which source records or
values are used.

These may include:

- Record selection
- Status conditions
- Date conditions
- Business conditions
- Exclusion rules
- Inclusion rules
- Null handling conditions

The meaning and impact of important filters should be understood before
STTM assessment and validation.

---

### 9. Derived and Calculated Values

Identify target elements whose values are derived rather than directly
sourced.

Determine:

- Source elements used
- Calculation logic
- Business rule supporting the calculation
- Target element receiving the result
- Required data availability
- Any assumptions involved

Derived values should be traceable to an approved requirement, business
rule, data requirement, or decision where applicable.

---

### 10. Data Type and Format Handling

Understand any changes between source and target data representation.

This may include:

- Data type conversion
- Length conversion
- Precision or scale changes
- Date and timestamp conversion
- Format conversion
- Code conversion
- Standardization
- Null handling

The mapping should be understood sufficiently to determine how source data
is expected to be represented in the target.

---

### 11. Historical and Temporal Handling

Where historical requirements exist, understand how the STTM represents
historical behavior.

This may include:

- Effective dates
- Expiration dates
- Current indicators
- Historical records
- Change tracking
- Slowly changing dimension behavior
- Transaction dates
- Business dates
- Load dates

Historical logic should be interpreted in the context of the approved
requirements and dimensional model.

---

### 12. Reference and Lookup Data

Identify mappings that depend on reference or lookup data.

Determine:

- Reference source
- Lookup key
- Lookup value
- Target value
- Default behavior
- Handling of unmatched values

Reference-data dependencies should be identified because they may affect
source feasibility, mapping implementation, and downstream validation.

---

### 13. Mapping Dependencies

Identify dependencies between mappings where applicable.

Examples include:

- One target element depending on another target element
- Multiple target elements using the same source data
- A derived field depending on multiple mappings
- A lookup being required before a target value can be populated
- One transformation depending on another transformation

Dependencies should be understood because changes to one mapping may affect
other mappings.

---

## Evidence to Consider

BlueprintIQ should consider evidence from all relevant project artifacts,
including:

- STTM documents
- Source System Analysis
- Source Data Profile
- Source database metadata
- Source data
- Data dictionaries
- Data model documentation
- Dimensional models
- Business requirements
- Data requirements
- Business rules
- Approved decisions
- Clarifications
- Reference data
- Transformation specifications
- Existing implementation documentation
- Examples
- Supporting tables
- Notes
- Appendices

Evidence should be evaluated in context.

Information contained in one artifact may clarify information contained in
another artifact.

The absence of a specific STTM heading or column must not automatically be
treated as evidence that the corresponding information is missing.

---

## Evidence Classification

### EXPLICIT

The mapping information is directly and clearly documented.

### SUPPORTED

The mapping is supported by available source evidence, approved
requirements, data requirements, approved decisions, or the approved data
model.

### INFERRED

The mapping behavior or logic is not directly documented but can be
reasonably derived from available evidence.

Inferred information must remain identified as an inference and must not
automatically become approved mapping logic.

### AMBIGUOUS

The mapping information can reasonably be interpreted in more than one
way.

### CONFLICTING

Different project artifacts or different parts of the STTM provide
materially different or contradictory mapping information.

### MISSING

Required mapping information cannot be found in the available artifacts.

### INSUFFICIENT

Related information exists but is not detailed or clear enough to
establish reliable mapping understanding.

### UNSUPPORTED

A mapping or transformation is proposed but sufficient supporting evidence
cannot be established from the available project context.

---

## Mapping Understanding Criteria

### COMPLETED

Sufficient and consistent evidence exists to establish a clear
understanding of the source-to-target mappings, transformation logic,
business rules, and relevant dependencies.

### PARTIAL

Meaningful mapping information is available, but one or more important
areas require clarification or additional evidence.

### INSUFFICIENT

The available information does not provide enough understanding to
reliably establish the intended mapping.

### CONFLICTING

Material contradictions exist that prevent a consistent understanding of
the mapping or transformation logic.

---

## Common Issues

BlueprintIQ should identify issues such as:

- Source element cannot be identified
- Target element cannot be identified
- Source or target context is unclear
- Mapping relationship is unclear
- Transformation logic is missing
- Transformation logic is ambiguous
- Business rule is not sufficiently explained
- Mapping introduces an unsupported business rule
- Source evidence does not support the mapping
- Target element does not exist in the approved model
- Mapping conflicts with the approved model
- Mapping conflicts with an approved requirement
- Join logic is unclear
- Join key is not supported
- Filter logic is unclear
- Derived calculation is insufficiently defined
- Lookup dependency is unclear
- Data type conversion is unclear
- Historical handling is unclear
- Multiple mappings provide conflicting logic
- Important mapping dependencies are not documented
- Mapping is inferred but requires user confirmation

---

## Clarification Required

BlueprintIQ should identify when user clarification is required.

Clarification should be requested when:

- Multiple reasonable mapping interpretations exist
- Transformation logic is unclear
- A business rule cannot be reliably determined
- Source-to-target relationships conflict with available evidence
- Mapping conflicts with the approved data model
- Mapping conflicts with validated requirements
- A required source element cannot be identified
- A target element cannot be associated with the approved model
- Join logic cannot be reliably determined
- Derived logic is insufficiently defined
- Historical handling is unclear
- An important mapping is based on an inference that requires confirmation
- Available evidence is insufficient to establish the intended mapping

BlueprintIQ should not resolve material ambiguity or contradiction by
inventing mapping logic.

Where appropriate, BlueprintIQ may provide a recommended interpretation,
but the user must be able to review, clarify, correct, or reject the
interpretation.

---

## User Clarification and Decision

When a user provides clarification or correction in natural language, the
clarification must be captured separately from the original STTM content.

The original STTM must remain unchanged.

The clarification should capture:

- Original finding
- Original STTM evidence
- Supporting source or model evidence
- User clarification
- Interpreted clarification
- Affected source element
- Affected target element
- Affected mapping or transformation
- Final decision
- Decision status
- Version
- User and timestamp

The interpreted clarification should be presented to the user for
confirmation where interpretation is required.

An approved clarification or decision becomes part of the project's
validated mapping context and should be carried forward to subsequent
assessment, validation, and requirement satisfaction.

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

A decision should not be considered approved solely because an AI-generated
interpretation exists.

---

## Correction and Change

BlueprintIQ should distinguish between a correction and a change.

### Correction

A correction resolves an issue where the existing STTM does not correctly
represent an already approved requirement, data requirement, source
relationship, model element, or business rule.

### Change

A change introduces a new or modified business, data, model, mapping, or
transformation decision that changes the previously approved solution.

Changes may require impact analysis and revalidation of affected
downstream artifacts.

---

## Conflict Resolution

Conflicting information must not be resolved using a simple latest-wins
approach.

When material conflicts exist between:

- Requirements
- Business rules
- Data requirements
- Source evidence
- Data model
- STTM
- Approved decisions

the conflict must be identified and routed for authorized resolution.

The resolution should be recorded as an approved decision and should
identify the affected artifacts.

---

## Reassessment and Versioning

A user must be able to reopen and review a previously assessed mapping or
decision when new information becomes available.

Approved STTM content must not be silently overwritten.

Changes should create a new version while retaining the previous version
for traceability.

Reassessment may be required when:

- A business requirement changes
- A business rule changes
- A data requirement changes
- Source structures change
- Source data characteristics change
- The dimensional model changes
- An approved decision changes
- Mapping logic changes
- Transformation logic changes
- New source evidence becomes available

Only affected mappings and downstream artifacts should be invalidated where
the impact can be determined.

---

## STTM Re-upload and Reassessment

When issues are identified in an STTM, the user may correct the STTM
outside BlueprintIQ and re-upload the revised document.

The re-uploaded STTM should be treated as a new STTM version.

BlueprintIQ should:

- Preserve the original STTM version
- Preserve the assessment results associated with the previous version
- Register the re-uploaded STTM as a new version
- Identify changes between the previous and new versions where possible
- Reassess the affected mappings
- Identify downstream impact
- Require revalidation where applicable
- Maintain traceability between STTM versions

A corrected STTM must not overwrite the previous STTM version.

The latest STTM version becomes the active version only after the required
assessment, validation, and approval steps are completed.

---

## STTM Understanding Output

For each relevant mapping, BlueprintIQ should be able to establish:

- Source system
- Source schema
- Source table or view
- Source column or data element
- Target schema
- Target table
- Target column
- Target data type
- Mapping type
- Mapping logic
- Transformation logic
- Business rule
- Join logic
- Filter logic
- Lookup dependency
- Historical handling
- Supporting evidence
- Evidence location, where available
- Evidence classification
- Interpretation
- Confidence
- Clarification required
- User clarification
- Final decision
- Decision status
- Version
- Downstream impact

---

## Traceability

BlueprintIQ should maintain bidirectional traceability between mappings
and the project context.

### Forward Traceability

Validated Requirement
→ Data Requirement
→ Source Evidence
→ Source Element
→ Target Model Element
→ STTM Mapping
→ Transformation
→ Requirement Satisfaction

### Reverse Traceability

STTM Mapping
→ Target Model Element
→ Data Requirement
→ Validated Requirement

and:

STTM Mapping
→ Source Element
→ Source Evidence
→ Source System Context

Every significant mapping should be traceable to its relevant upstream
context where such traceability is applicable.

---

## Downstream Impact

STTM understanding provides the foundation for subsequent STTM Assessment,
STTM Validation, and Requirement Satisfaction.

Issues identified during STTM understanding may affect:

- Mapping assessment
- Transformation validation
- Source feasibility
- Data model consistency
- Requirement satisfaction
- Implementation
- Testing
- Project readiness

Changes to approved mappings or transformations may require downstream
revalidation.

---

## Phase Completion and Approval

STTM Understanding should support the following phase statuses:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

The phase should not be considered ready for approval when material
mapping ambiguities, conflicts, unsupported logic, pending decisions, or
required revalidation remain unresolved.

The user must explicitly approve the resulting STTM understanding before
the phase can be marked COMPLETED.

Once approved, the resulting context should be locked as the validated
STTM understanding for the current version.

The original STTM and supporting evidence must remain unchanged.

---

## Final STTM Understanding Context

The final output of this assessment should establish a **Final STTM
Understanding Context** containing the approved understanding of:

- Source-to-target relationships
- Mapping logic
- Transformation logic
- Business rules represented in mappings
- Source and target context
- Mapping dependencies
- Supporting evidence
- Approved clarifications
- Approved decisions
- Relevant version information

The Final STTM Understanding Context becomes the foundation for:

- STTM Assessment
- STTM Validation
- Requirement Satisfaction
- Project Readiness

---

## Final Review

Before approval, BlueprintIQ should confirm that:

- The relevant STTM content has been considered
- Source and target elements are understood
- Mapping relationships are understood
- Transformation logic is understood
- Business rules represented by mappings are identified
- Relevant joins and dependencies are understood
- Evidence has been identified
- Inferred information is clearly distinguished
- Ambiguities and conflicts have been identified
- Unsupported logic has been identified
- Required clarifications have been addressed
- Approved decisions are recorded
- Traceability is established
- Version information is maintained
- STTM re-upload and version history are maintained where applicable
- Required downstream impact is identified
- No material unresolved issue prevents approval

The final approved STTM Understanding Context should provide a reliable
foundation for assessing whether the STTM correctly represents and
implements the approved data warehouse solution.