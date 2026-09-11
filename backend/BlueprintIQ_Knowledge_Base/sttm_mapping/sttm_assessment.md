---
domain: STTM_MAPPING
topic: STTM_ASSESSMENT
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# STTM Assessment

## Purpose

Assess whether an existing Source-to-Target Mapping (STTM) sufficiently
represents the approved business requirements, data requirements, source
information, and dimensional data model.

The assessment must consider the complete STTM and its supporting project
context and must not depend on a specific STTM template, column layout,
naming convention, or document structure.

The objective is to identify gaps, inconsistencies, ambiguities,
unsupported mappings, incomplete transformations, and alignment issues
that may affect the implementation of the proposed data warehouse
solution.

The assessment evaluates the existing STTM and does not automatically
modify, correct, or approve it.

BlueprintIQ may identify potential corrections or recommendations, but
material changes and decisions must be reviewed and approved by the user.

STTM Assessment is distinct from STTM Validation. Assessment identifies
and evaluates potential issues; validation determines whether the mapping
sufficiently satisfies the approved project context after required
corrections and reassessment.

---

## Assessment Objective

BlueprintIQ should determine whether the STTM:

- Provides sufficient mapping coverage
- Represents the required source-to-target relationships
- Aligns with validated business requirements
- Aligns with approved data requirements
- Aligns with the approved dimensional data model
- Uses available source data appropriately
- Contains sufficiently defined mapping and transformation logic
- Represents approved business rules
- Uses appropriate joins, filters, lookups, and dependencies
- Correctly represents derived and calculated values
- Provides appropriate data type and format handling
- Addresses historical requirements where applicable
- Maintains sufficient traceability
- Contains no unexplained or unsupported mapping logic
- Is sufficiently complete and clear for downstream validation

BlueprintIQ should distinguish between information that is:

- Explicit
- Supported
- Inferred
- Ambiguous
- Conflicting
- Missing
- Insufficient
- Unsupported

A mapping should not be considered valid simply because it exists in the
STTM.

---

## Assessment Inputs

The primary assessment context should include:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Final Validated Data Model
- STTM Understanding Context
- Existing STTM
- Approved business rules
- Approved clarifications
- Approved decisions
- Applicable modeling standards
- Applicable mapping standards
- Previous approved STTM versions where applicable

The assessment should use the applicable approved upstream context while
preserving historical versions for traceability.

---

## Assessment Principles

### Evidence-Based

Assessment findings must be supported by available project evidence.

### Requirement-Driven

Mappings should be assessed against validated business and data
requirements.

### Source-Aware

Mappings should be assessed against available source structures and source
data characteristics.

### Model-Aligned

Mappings should be assessed against the approved dimensional data model.

### Traceable

Important mappings and findings should be traceable to their relevant
requirements, source evidence, model elements, transformations, and
decisions.

### No Silent Changes

The original STTM must not be modified automatically as part of the
assessment.

### Human Approval

AI may identify issues and recommend interpretations or corrections, but
users must approve material decisions.

### Independent Assessment

STTM assessment should independently evaluate the existing mapping rather
than assuming that the mapping is correct because it was previously
documented or created by a project team.

### Evidence Over Assumption

BlueprintIQ should prefer available evidence over assumptions or naming
similarity when determining whether a mapping is supported.

---

## What to Assess

### 1. STTM Coverage

Determine whether the STTM covers the target elements required by the
approved data model and validated data requirements.

Assess whether:

- Required target tables are represented
- Required target columns are represented
- Required dimensions are represented
- Required facts are represented
- Required measures are represented
- Required attributes are represented
- Required keys are represented
- Required relationships are represented where applicable

Missing mappings should be identified as findings.

The assessment should distinguish between genuinely missing mappings and
target elements that are intentionally not populated based on an approved
decision.

---

### 2. Source Mapping Completeness

Determine whether required source elements are identified for the target
elements that need to be populated.

Assess whether:

- Source system is identified
- Source schema is identified
- Source table or view is identified
- Source column or data element is identified
- Required source elements exist
- Required source relationships are identified
- Required reference data is identified where applicable

A source element that cannot be established from available evidence should
be identified for review.

---

### 3. Source-to-Target Alignment

Determine whether source-to-target relationships are consistent with the
approved project context.

Assess whether:

- Source elements exist
- Target elements exist
- Source values are appropriate for the target
- Source relationships support the mapping
- Mapping direction is clear
- Multi-source mappings are sufficiently defined
- Mapping relationships are consistent with the data model

A mapping should not be considered supported merely because source and
target names appear similar.

---

### 4. Requirement Alignment

Determine whether the STTM supports the validated business requirements.

Assess whether:

- Required business concepts are represented
- Required data is mapped
- Required business rules are implemented
- Required outputs can be supported
- Mapping logic is consistent with requirement intent
- No requirement is unintentionally altered by mapping logic

A technically complete mapping may still represent a requirement gap if it
does not satisfy the approved business requirement.

---

### 5. Data Requirement Alignment

Determine whether the STTM represents the data required to satisfy the
approved data requirements.

Assess whether:

- Required data elements are mapped
- Required measures are supported
- Required attributes are supported
- Required transactions or events are represented
- Required relationships are supported
- Required granularity is achievable
- Required historical information is supported where applicable

The STTM should implement approved data requirements rather than redefine
them.

---

### 6. Data Model Alignment

Determine whether the STTM is consistent with the approved dimensional
data model.

Assess:

- Fact mappings
- Dimension mappings
- Grain
- Measures
- Attributes
- Keys
- Relationships
- Foreign keys
- Historical behavior
- Dimensional design patterns

The STTM should populate the approved model.

If the STTM requires a target structure that is not present in the
approved model, the issue should be identified rather than automatically
creating a new model element.

---

### 7. Fact Mapping Assessment

Assess mappings associated with fact tables.

Determine whether:

- Required facts are mapped
- Fact grain is respected
- Measures are populated from appropriate source data
- Aggregation logic is appropriately defined
- Transaction or event data is correctly represented
- Required foreign keys are supported
- Measure calculations are consistent with approved requirements

The assessment should identify mappings that may produce incorrect fact
grain or measure behavior.

---

### 8. Dimension Mapping Assessment

Assess mappings associated with dimension tables.

Determine whether:

- Required dimensions are populated
- Required attributes are mapped
- Business keys are appropriately sourced
- Surrogate key handling is defined where applicable
- Descriptive attributes are correctly sourced
- Historical behavior is consistent with the approved model
- Default or unknown members are appropriately handled where required

---

### 9. Transformation Assessment

Determine whether required transformation logic is sufficiently defined.

Assess:

- Calculations
- Aggregations
- Conditional logic
- Concatenations
- Splitting
- Standardization
- Type conversions
- Code conversions
- Null handling
- Default values
- Filtering
- Deduplication
- Derived values

The assessment should determine whether transformation logic is:

- Clearly defined
- Reasonably inferable
- Ambiguous
- Conflicting
- Missing
- Unsupported

BlueprintIQ must not invent transformation logic where sufficient
evidence is unavailable.

---

### 10. Business Rule Assessment

Determine whether mapping and transformation logic represents approved
business rules.

Assess whether:

- Required business rules are implemented
- Business rules are consistently applied
- Business rules are traceable to requirements
- Business rules are traceable to mappings
- The STTM introduces new business rules
- Inferred business rules require user confirmation

A business rule introduced only through transformation logic should be
identified when it does not have appropriate supporting evidence.

---

### 11. Join Assessment

Assess joins required to produce target data.

Determine whether:

- Source tables involved in the join are identified
- Join keys are defined
- Join conditions are clear
- Relationships are supported
- Join behavior is consistent with source evidence
- Join logic is consistent with the target model

Unsupported or ambiguous joins should be identified for clarification or
correction.

---

### 12. Filter and Condition Assessment

Assess filters and conditions applied to source data.

Determine whether:

- Inclusion rules are clear
- Exclusion rules are clear
- Status filters are supported
- Date filters are supported
- Business conditions are documented
- Null handling is defined where required
- Filters are consistent with requirements

A filter that materially changes the business meaning of the target data
should have appropriate supporting evidence.

---

### 13. Lookup and Reference Data Assessment

Assess mappings that depend on lookup or reference data.

Determine whether:

- Lookup source is identified
- Lookup key is defined
- Lookup relationship is supported
- Reference values are available
- Unmatched values are handled
- Default behavior is defined where required

Missing or unsupported reference-data dependencies should be identified.

---

### 14. Derived and Calculated Value Assessment

Assess target values that are calculated or derived.

Determine whether:

- Source inputs are identified
- Calculation logic is defined
- Supporting business rule is identified
- Required source data is available
- Calculation is consistent with the requirement
- Calculation is consistent with the data model
- Assumptions are identified

A derived value should not be considered sufficiently supported merely
because the calculation appears technically reasonable.

---

### 15. Data Type and Format Assessment

Assess differences between source and target data representation.

Determine whether:

- Data type conversion is defined
- Length conversion is appropriate
- Precision and scale are appropriate
- Date and timestamp handling is defined
- Format conversion is defined
- Code conversion is supported
- Null handling is defined

Potential information loss or incompatible conversions should be
identified.

---

### 16. Historical and Temporal Assessment

Where historical requirements exist, assess whether the STTM supports the
approved historical behavior.

Determine whether:

- Effective dates are mapped
- Expiration dates are mapped
- Current indicators are supported
- Historical records are represented
- Change tracking is supported
- Slowly changing dimension behavior is consistent with the model
- Transaction dates are appropriately represented
- Business dates are appropriately represented
- Load dates are distinguished where applicable

Historical requirements should be assessed against both the approved model
and available source evidence.

---

### 17. Source Feasibility Assessment

Determine whether the source system can support the mappings defined in
the STTM.

Assess whether:

- Source elements exist
- Required source relationships exist
- Required data is available where evidence permits
- Required source granularity is achievable
- Required source values support the mapping
- Source limitations affect the mapping
- Reference or lookup data is available where required

Source feasibility should be classified as:

- SUPPORTED
- PARTIALLY_SUPPORTED
- NOT_SUPPORTED
- UNKNOWN

`UNKNOWN` must not automatically be treated as `NOT_SUPPORTED`.

---

### 18. Mapping Consistency

Determine whether mapping logic is consistent across the STTM.

Identify:

- Same source element mapped differently without explanation
- Same target element mapped using conflicting logic
- Inconsistent transformation rules
- Inconsistent business rule implementation
- Conflicting join logic
- Conflicting filters
- Duplicate mapping definitions
- Contradictory historical behavior

Material conflicts should require clarification or an approved decision.

---

### 19. Mapping Quality

Assess whether the STTM provides sufficient information for downstream
implementation and validation.

Determine whether mappings are:

- Clear
- Complete
- Consistent
- Understandable
- Traceable
- Supported by evidence
- Sufficiently detailed
- Free from unexplained assumptions

The assessment should focus on whether the mapping can be reliably
understood and progressed to validation.

---

### 20. Unsupported and Orphan Mappings

Identify mappings that do not have sufficient supporting context.

Examples include:

- Mapping to a target element not in the approved model
- Mapping from a source element not supported by source evidence
- Transformation without a supporting requirement or business rule
- Business rule with no approved source
- Mapping with no identifiable requirement relationship
- Mapping with no supporting source evidence
- Mapping dependent on an unresolved assumption

These mappings should be identified for review rather than automatically
rejected.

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

Information from multiple artifacts may collectively support a mapping.

The absence of a specific STTM heading, field, or column must not
automatically be treated as evidence that the corresponding information
is missing.

---

## Evidence Classification

### EXPLICIT

The mapping or transformation is directly and clearly documented.

### SUPPORTED

The mapping is supported by available source evidence, approved
requirements, data requirements, approved decisions, business rules, or
the approved data model.

### INFERRED

The mapping or transformation can be reasonably derived from available
evidence but is not directly documented.

Inferred logic must remain identified as an inference until appropriately
reviewed and approved.

### AMBIGUOUS

The mapping can reasonably be interpreted in more than one way.

### CONFLICTING

Different mappings or project artifacts provide materially different or
contradictory information.

### MISSING

Required mapping information cannot be found.

### INSUFFICIENT

Information exists but is not detailed or clear enough to determine
whether the mapping is appropriate.

### UNSUPPORTED

The mapping or transformation lacks sufficient supporting evidence from
the available project context.

---

## Assessment Criteria

### COMPLETED

The STTM provides sufficient and consistent mapping information and is
substantially aligned with the approved requirements, source context, and
data model.

### PARTIAL

The STTM provides meaningful mapping coverage but contains one or more
gaps, ambiguities, incomplete transformations, or alignment issues that
require resolution.

### INSUFFICIENT

The STTM does not provide enough reliable information to determine whether
the mapping solution adequately represents the approved requirements,
source context, and data model.

### CONFLICTING

Material contradictions exist within the STTM or between the STTM and
approved project artifacts that prevent a consistent assessment.

---

## Finding Severity

Severity should be assigned independently from the overall assessment
status.

### HIGH

A material issue that may prevent the requirement, model, or target data
from being correctly implemented.

Examples:

- Required target data has no supported source
- Mapping conflicts with an approved business requirement
- Mapping violates approved fact grain
- Critical transformation logic is missing
- Required source relationship is unsupported

### MEDIUM

An issue that may affect correctness, completeness, maintainability, or
downstream implementation but does not necessarily prevent the entire
solution from proceeding.

### LOW

A minor issue, documentation gap, or clarification that does not
materially affect the mapping solution.

Severity should be based on business and implementation impact rather than
simply on the presence of an issue.

---

## Common Issues

BlueprintIQ should identify issues such as:

- Required target element has no mapping
- Source element cannot be identified
- Source element does not exist
- Source or target context is unclear
- Mapping relationship is ambiguous
- Mapping conflicts with requirements
- Mapping conflicts with the data model
- Transformation logic is missing
- Transformation logic is unsupported
- Business rule is missing
- Business rule is inconsistent
- Join logic is unclear
- Join key is unsupported
- Filter logic is unclear
- Lookup dependency is missing
- Derived calculation is insufficiently defined
- Data type conversion may cause data loss
- Historical logic is incomplete
- Multiple mappings conflict
- Source data cannot support the mapping
- Mapping has no clear requirement traceability
- Mapping introduces an unapproved business rule
- Mapping depends on undocumented assumptions

---

## Clarification Required

BlueprintIQ should identify when user clarification is required.

Clarification should be requested when:

- Multiple reasonable mapping interpretations exist
- A transformation cannot be reliably determined
- A mapping conflicts with an approved requirement
- A mapping conflicts with the approved data model
- Source feasibility is unclear
- Business rule interpretation is unclear
- Join logic is ambiguous
- Derived logic is unclear
- Historical handling is unclear
- Reference-data behavior is unclear
- A mapping appears unsupported
- An inferred mapping requires confirmation
- A material conflict exists between project artifacts

BlueprintIQ should not resolve material ambiguity or contradiction by
inventing mapping logic.

Where appropriate, BlueprintIQ may recommend an interpretation or
correction, but the user must be able to review, clarify, correct, or
reject it.

---

## User Clarification and Decision

When a user provides clarification or correction in natural language, the
clarification must be captured separately from the original STTM.

The original STTM must remain unchanged.

The decision record should capture:

- Finding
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
- User
- Timestamp
- Downstream impact

The interpreted clarification should be presented to the user for
confirmation where interpretation is required.

An approved clarification or decision becomes part of the validated
project context.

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

A recommendation generated by BlueprintIQ must not automatically become an
approved decision.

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

## Assessment Output

For each finding, BlueprintIQ should capture:

- Finding ID
- Source element
- Target element
- Mapping type
- Assessment area
- Assessment status
- Finding
- Evidence
- Evidence location, where available
- Evidence classification
- Interpretation
- Confidence
- Severity
- Clarification required
- User clarification
- Interpreted clarification
- Final decision
- Decision status
- STTM version
- Downstream impact

The overall assessment should provide:

- STTM coverage
- Requirement coverage
- Data requirement coverage
- Data model alignment
- Source feasibility
- Transformation assessment
- Business rule assessment
- Mapping consistency
- Traceability status
- Open issues
- Approved decisions
- Overall assessment status

---

## Traceability

BlueprintIQ should maintain bidirectional traceability.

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

The assessment should identify mappings that cannot establish appropriate
traceability.

---

## Downstream Impact

STTM assessment findings may affect:

- STTM Validation
- Transformation implementation
- Data model consistency
- Requirement Satisfaction
- Data quality expectations
- Testing
- Engineering development
- Project Readiness

A material STTM issue should be evaluated for downstream impact before
approval.

---

## Phase Completion and Approval

STTM Assessment should support the following phase statuses:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

The assessment should not be considered ready for approval when material
issues remain unresolved, including:

- Critical missing mappings
- Material requirement gaps
- Unsupported source mappings
- Material model conflicts
- Critical transformation gaps
- Unresolved business rule conflicts
- Pending decisions
- Required revalidation

Where an authorized exception is allowed, it must be explicitly recorded
and approved.

The user must explicitly approve the assessment outcome before the phase
can be marked COMPLETED.

The original STTM must remain unchanged.

---

## Final STTM Assessment Result

The final output should establish a **Final STTM Assessment Result**
containing:

- Overall assessment status
- Mapping coverage
- Requirement alignment
- Data requirement alignment
- Data model alignment
- Source feasibility
- Transformation assessment
- Business rule assessment
- Mapping consistency
- Identified gaps
- Severity
- Clarifications
- Approved decisions
- Traceability
- Downstream impact
- STTM version information

The Final STTM Assessment Result becomes the basis for:

- STTM correction
- STTM re-upload and reassessment
- STTM Validation
- Requirement Satisfaction
- Project Readiness

The Final STTM Assessment Result does not by itself constitute STTM
Validation.

---

## Final Review

Before approval, BlueprintIQ should confirm that:

- The complete STTM has been assessed
- Required target elements have been considered
- Source mappings have been assessed
- Requirement alignment has been assessed
- Data requirement alignment has been assessed
- Data model alignment has been assessed
- Transformation logic has been assessed
- Business rules have been assessed
- Joins and filters have been assessed
- Lookups and reference data have been assessed
- Derived values have been assessed
- Historical handling has been assessed where applicable
- Source feasibility has been assessed
- Mapping inconsistencies have been identified
- Unsupported mappings have been identified
- Traceability has been established
- Evidence classifications are recorded
- Findings have appropriate severity
- Required clarifications have been addressed
- Decisions are recorded
- Version information is maintained
- Re-uploaded STTM versions are tracked where applicable
- Required downstream impact is identified
- Material unresolved issues are identified
- The user has explicitly approved the final assessment

The approved Final STTM Assessment Result should provide a clear and
traceable basis for correcting and re-uploading the STTM and progressing
to STTM Validation.