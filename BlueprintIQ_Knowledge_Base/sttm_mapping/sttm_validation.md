---
domain: STTM_MAPPING
topic: STTM_VALIDATION
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# STTM Validation

## Purpose

Validate whether the Source-to-Target Mapping (STTM) correctly represents
the approved business requirements, data requirements, source information,
dimensional data model, business rules, and transformation logic.

STTM Validation is an independent validation step performed after STTM
Understanding and STTM Assessment.

The validation must consider the complete STTM and its supporting project
context and must not depend on a specific STTM template, column layout,
naming convention, or document structure.

The objective is to determine whether the STTM is sufficiently correct,
complete, supported, consistent, and traceable to proceed toward
Requirement Satisfaction and engineering implementation.

BlueprintIQ must not silently modify, correct, or approve the STTM during
validation.

Where issues are identified, BlueprintIQ should present the findings to
the user. The user may correct the STTM and re-upload a new version for
reassessment and revalidation.

---

## Validation Objective

BlueprintIQ should determine whether the STTM:

- Correctly represents validated business requirements
- Correctly represents approved data requirements
- Uses supported source data
- Maps to the approved dimensional data model
- Correctly represents facts and dimensions
- Respects approved fact grain
- Correctly maps measures and attributes
- Correctly handles keys and relationships
- Implements approved business rules
- Contains appropriate transformation logic
- Uses valid joins, filters, lookups, and dependencies
- Correctly handles derived and calculated values
- Correctly handles historical requirements where applicable
- Provides sufficient source-to-target coverage
- Maintains forward and reverse traceability
- Contains no unsupported or unexplained mapping logic
- Is sufficiently complete and consistent for implementation

Validation should determine whether the available evidence supports the
mapping rather than assuming correctness based on naming similarity,
technical plausibility, previous documentation, or an earlier assessment.

---

## Validation Inputs

The primary validation context should include:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Final Validated Data Model
- STTM Understanding Context
- Final STTM Assessment Result
- Current STTM version
- Approved business rules
- Approved clarifications
- Approved decisions
- Applicable modeling standards
- Applicable mapping standards
- Previous approved STTM versions where relevant

The current STTM version must be validated against the applicable
approved project context.

The validation must use the approved version of upstream artifacts that
was applicable to the STTM being validated.

---

## Validation Principles

### Evidence-Based

Every material validation result should be supported by available project
evidence.

### Requirement-Driven

The STTM must be validated against approved business and data requirements.

### Source-Aware

The STTM must be validated against available source structures and source
data characteristics.

### Model-Aligned

The STTM must be validated against the approved dimensional data model.

### Traceable

Significant mappings and validation results should be traceable to
requirements, source evidence, model elements, transformations, and
decisions.

### Independent Validation

Validation should independently determine whether the mapping satisfies
the approved project context.

A mapping should not be considered valid merely because it passed an
earlier assessment or was previously documented.

### Evidence Over Assumption

BlueprintIQ should prefer available evidence over assumptions, naming
similarity, or technical plausibility when determining whether a mapping is
supported.

### No Silent Changes

BlueprintIQ must not modify the STTM automatically during validation.

If a correction is required, the user must update the STTM and provide a
new version for reassessment and revalidation.

### Human Approval

AI may identify potential issues or recommend interpretations, but
material corrections and decisions require user review and approval.

The principle is:

> AI recommends, users decide, and BlueprintIQ validates.

---

## What to Validate

### 1. Requirement-to-STTM Validation

Determine whether validated business requirements are represented by the
STTM.

Validate whether:

- Required business concepts are represented
- Required data is mapped
- Required business rules are implemented
- Required outputs are supported
- Mapping logic reflects requirement intent
- Requirements are not unintentionally changed through transformations

A mapping may be technically valid while still failing to satisfy the
business requirement.

---

### 2. Data Requirement Validation

Determine whether approved data requirements are sufficiently represented
in the STTM.

Validate whether:

- Required data elements are mapped
- Required measures are supported
- Required attributes are supported
- Required transactions or events are represented
- Required relationships are supported
- Required granularity is achievable
- Required historical information is supported where applicable

The STTM must implement approved data requirements rather than redefine
them.

---

### 3. Source-to-Target Validation

Validate the relationship between source and target elements.

Determine whether:

- Source system is valid
- Source schema is valid
- Source table or view exists
- Source column exists
- Target table exists in the approved model
- Target column exists in the approved model
- Source-to-target relationship is supported
- Mapping direction is correct
- Multi-source mappings are appropriately defined

Source and target names alone are not sufficient evidence of mapping
correctness.

---

### 4. Source Feasibility Validation

Determine whether the available source information can support the STTM.

Validate whether:

- Required source elements exist
- Required source relationships exist
- Required data is available where evidence permits
- Required source granularity is achievable
- Required source values support the mapping
- Source limitations affect implementation
- Reference or lookup data is available where required

Source feasibility should be classified as:

- SUPPORTED
- PARTIALLY_SUPPORTED
- NOT_SUPPORTED
- UNKNOWN

`UNKNOWN` must not automatically be treated as `NOT_SUPPORTED`.

---

### 5. Data Model Alignment Validation

Validate whether the STTM correctly implements the approved dimensional
model.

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

The STTM must not introduce target structures that have not been approved
through the data modeling process.

If the STTM requires a model change, the issue should be routed for model
review rather than silently changing the model.

---

### 6. Fact Mapping Validation

Validate mappings associated with fact tables.

Determine whether:

- Required facts are mapped
- Fact grain is respected
- Measures are correctly sourced
- Aggregation behavior is appropriate
- Transaction or event data is correctly represented
- Required foreign keys are supported
- Measure calculations are consistent with approved requirements

The validation should identify mappings that may create incorrect fact
grain or measure behavior.

---

### 7. Dimension Mapping Validation

Validate mappings associated with dimension tables.

Determine whether:

- Required dimensions are populated
- Required attributes are mapped
- Business keys are correctly sourced
- Surrogate key handling is consistent with the approved model
- Descriptive attributes are correctly sourced
- Historical behavior is correct
- Default or unknown members are handled where required

---

### 8. Grain Validation

Validate whether the STTM supports the approved target grain.

Determine whether:

- Source data can support the target grain
- Joins preserve the intended grain
- Aggregations do not incorrectly change grain
- Multiple source records do not create unintended duplication
- Fact-level mappings are consistent with the approved grain
- Dimension mappings do not introduce incorrect relationships

Grain validation is critical because technically valid column mappings can
still produce an incorrect warehouse result.

---

### 9. Measure Validation

Validate target measures against:

- Approved business requirements
- Data requirements
- Source evidence
- Approved business rules
- Target model definitions
- Transformation logic

Determine whether:

- Source inputs are correct
- Calculations are correct
- Aggregation behavior is appropriate
- Units and formats are appropriate
- Null and default behavior is defined
- Measure meaning is preserved

---

### 10. Attribute Validation

Validate target dimension attributes.

Determine whether:

- Source elements correctly represent the attribute
- Business meaning is preserved
- Transformation logic is appropriate
- Code conversions are supported
- Default values are justified
- Attribute values are consistent with the approved model

---

### 11. Key Validation

Validate keys and identifiers used by the STTM.

Determine whether:

- Business keys are correctly identified
- Source identifiers are supported
- Target keys are correctly populated
- Foreign key relationships are supported
- Surrogate key handling is consistent with the approved model
- Composite keys are correctly represented where applicable

Key validation should consider both source evidence and target model
requirements.

---

### 12. Relationship and Join Validation

Validate joins and relationships required by the STTM.

Determine whether:

- Join tables are valid
- Join keys are valid
- Join conditions are correct
- Source relationships support the join
- Join cardinality is appropriate
- Lookup relationships are valid
- Multi-source relationships are supported

The validation should identify joins that may create duplicate or missing
target records.

---

### 13. Transformation Validation

Validate transformation logic used to populate target elements.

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

Transformation logic should be validated against requirements, business
rules, source evidence, and the target model.

A technically valid transformation is not sufficient if it does not satisfy
the approved business meaning.

---

### 14. Business Rule Validation

Validate whether business rules represented in the STTM are consistent with
approved business rules.

Determine whether:

- Required business rules are implemented
- Business rules are implemented consistently
- Business rules are traceable to requirements
- Transformation logic reflects approved rules
- No unsupported business rules have been introduced
- Inferred rules have appropriate user approval

An STTM must not become the source of an unapproved business rule simply
because the rule is technically implemented.

---

### 15. Filter and Condition Validation

Validate filters and conditions applied to source data.

Determine whether:

- Inclusion rules are correct
- Exclusion rules are correct
- Status conditions are supported
- Date conditions are supported
- Business conditions are appropriate
- Null handling is appropriate
- Filters are consistent with approved requirements

Material filters should have appropriate supporting evidence.

---

### 16. Lookup and Reference Data Validation

Validate mappings that depend on lookup or reference data.

Determine whether:

- Lookup source is correct
- Lookup key is correct
- Lookup relationship is supported
- Reference values are available
- Unmatched values are handled
- Default behavior is appropriate

---

### 17. Derived and Calculated Value Validation

Validate target values that are derived or calculated.

Determine whether:

- Source inputs are correct
- Calculation logic is supported
- Business rule is approved
- Required source data is available
- Calculation is consistent with requirements
- Calculation is consistent with the target model
- Assumptions are identified and approved where necessary

---

### 18. Data Type and Format Validation

Validate differences between source and target representations.

Determine whether:

- Data type conversions are appropriate
- Length conversions are safe
- Precision and scale are appropriate
- Date and timestamp conversions are correct
- Format conversions are supported
- Code conversions are correct
- Null handling is appropriate

Potential information loss or incompatible conversions should result in a
validation finding.

---

### 19. Historical and Temporal Validation

Where historical requirements exist, validate whether the STTM correctly
implements the approved historical behavior.

Determine whether:

- Effective dates are mapped correctly
- Expiration dates are mapped correctly
- Current indicators are handled correctly
- Historical records are preserved where required
- Change tracking is supported
- Slowly changing dimension behavior is correct
- Transaction dates are correctly represented
- Business dates are correctly represented
- Load dates are appropriately distinguished

---

### 20. Mapping Completeness Validation

Validate whether all required mappings are present.

Determine whether:

- Required target elements are mapped
- Required source elements are represented
- Required transformations are defined
- Required business rules are implemented
- Required relationships are represented
- Required historical behavior is addressed

An intentionally unmapped element should be supported by an approved
decision.

---

### 21. Mapping Consistency Validation

Validate consistency across the STTM.

Identify:

- Same source element mapped differently without explanation
- Same target element populated with conflicting logic
- Inconsistent transformation rules
- Inconsistent business rule implementation
- Conflicting join logic
- Conflicting filters
- Duplicate mappings
- Contradictory historical behavior

Material conflicts require clarification or an approved decision.

---

### 22. Unsupported and Orphan Mapping Validation

Identify mappings that cannot be adequately supported by project evidence.

Examples include:

- Target element not present in the approved model
- Source element not supported by source evidence
- Transformation without supporting requirement or business rule
- Business rule without approved source
- Mapping with no identifiable requirement relationship
- Mapping with no supporting source evidence
- Mapping dependent on an unresolved assumption

Unsupported mappings should be identified rather than automatically
accepted or deleted.

---

### 23. Traceability Validation

Validate forward and reverse traceability.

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

BlueprintIQ should identify mappings that cannot establish appropriate
traceability.

---

## Validation Evidence

BlueprintIQ should consider evidence from:

- STTM
- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Final Validated Data Model
- Business rules
- Approved decisions
- Clarifications
- Data dictionaries
- Source database metadata
- Source data
- Reference data
- Transformation specifications
- Previous approved STTM versions
- Applicable mapping standards

Validation results should identify the evidence supporting the conclusion.

---

## Evidence Classification

### EXPLICIT

The mapping or transformation is directly and clearly documented.

### SUPPORTED

The mapping is supported by approved requirements, source evidence,
business rules, data requirements, approved decisions, or the data model.

### INFERRED

The mapping or transformation can be reasonably derived from available
evidence but is not directly documented.

Inferred logic requires appropriate review where it affects material
business behavior.

### AMBIGUOUS

The mapping can reasonably be interpreted in more than one way.

### CONFLICTING

Different project artifacts or mappings provide materially different or
contradictory information.

### MISSING

Required mapping information cannot be found.

### INSUFFICIENT

Available information is not detailed or clear enough to validate the
mapping.

### UNSUPPORTED

The mapping or transformation lacks sufficient supporting evidence.

---

## Validation Status

### VALIDATED

The mapping or transformation is supported by the available evidence and
is consistent with the approved project context.

### PARTIALLY_VALIDATED

The mapping is substantially supported but one or more areas require
clarification, correction, or additional evidence.

### NOT_VALIDATED

The mapping does not satisfy the required validation criteria.

### UNABLE_TO_VALIDATE

Available evidence is insufficient to determine whether the mapping is
valid.

### CONFLICTING

Material contradictions prevent a reliable validation conclusion.

---

## Validation Severity

Severity is independent from validation status.

### HIGH

A material issue that may prevent the requirement, model, or target data
from being correctly implemented.

Examples:

- Required target data has no supported mapping
- Mapping violates approved fact grain
- Critical transformation logic is incorrect or missing
- Mapping conflicts with an approved business requirement
- Source data cannot support a required mapping
- Critical business rule is incorrectly implemented

### MEDIUM

An issue that may affect correctness, completeness, maintainability, or
downstream implementation but does not necessarily prevent the entire
solution from proceeding.

### LOW

A minor issue, documentation gap, or clarification that does not
materially affect the mapping solution.

High-severity findings should normally be resolved before approval unless
an explicitly authorized exception is recorded.

---

## Common Validation Issues

BlueprintIQ should identify issues such as:

- Requirement has no supporting mapping
- Data requirement has no supporting mapping
- Target element has no mapping
- Source element does not exist
- Source data does not support the mapping
- Target element does not exist in the approved model
- Mapping conflicts with the approved model
- Mapping violates fact grain
- Measure calculation is incorrect
- Attribute mapping is incorrect
- Key relationship is unsupported
- Join creates potential duplication
- Transformation logic is incorrect
- Business rule is incorrectly implemented
- Filter logic is incorrect
- Lookup logic is unsupported
- Historical handling is incorrect
- Data type conversion may cause data loss
- Multiple mappings conflict
- Mapping lacks requirement traceability
- Mapping introduces an unsupported business rule
- Mapping depends on unresolved assumptions

---

## Clarification Required

BlueprintIQ should identify when user clarification is required.

Clarification should be requested when:

- Validation cannot determine the intended mapping
- Multiple reasonable interpretations exist
- Transformation logic is unclear
- Business rule interpretation is unclear
- Source feasibility is uncertain
- Mapping conflicts with an approved requirement
- Mapping conflicts with the approved data model
- Join logic is ambiguous
- Historical behavior is unclear
- Reference-data behavior is unclear
- A mapping is based on an inference requiring confirmation
- Material conflicts exist between project artifacts

BlueprintIQ should not resolve material ambiguity or contradiction by
inventing mapping logic.

Where appropriate, BlueprintIQ may recommend an interpretation, but the
user must be able to review, clarify, correct, or reject it.

---

## User Clarification and Decision

When a user provides clarification or correction in natural language, the
clarification must be captured separately from the original STTM.

The original STTM version must remain unchanged.

The decision record should capture:

- Validation finding
- Original STTM evidence
- Supporting evidence
- User clarification
- Interpreted clarification
- Affected source element
- Affected target element
- Affected mapping
- Affected transformation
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

A correction resolves a validation issue where the existing STTM does not
correctly represent an already approved requirement, data requirement,
source relationship, model element, or business rule.

### Change

A change modifies the previously approved solution.

Examples include:

- New source mapping
- New target element
- Changed transformation logic
- Changed business rule
- Changed model relationship
- Changed historical behavior

Changes may require upstream review and downstream revalidation.

---

## Conflict Resolution

Conflicting information must not be resolved using a simple latest-wins
approach.

When conflicts exist between:

- Requirements
- Business rules
- Data requirements
- Source evidence
- Data model
- STTM
- Approved decisions

the conflict must be identified and routed for authorized resolution.

The resolution should be recorded as an approved decision and should
identify affected artifacts.

---

## Reassessment and Revalidation

STTM validation must support reassessment and revalidation when the STTM
or relevant project context changes.

Reassessment or revalidation may be triggered by:

- Business requirement changes
- Business rule changes
- Data requirement changes
- Source structure changes
- Source data changes
- Data model changes
- Approved decision changes
- STTM changes
- Transformation changes
- New source evidence
- New business clarification

Only affected mappings and downstream artifacts should be invalidated
where the impact can be determined.

Changes to upstream approved artifacts must trigger impact analysis before
the existing validation result remains considered current.

---

## STTM Re-upload and Versioning

When validation findings require changes to the STTM, the user may correct
the STTM outside BlueprintIQ and re-upload the revised document.

The re-uploaded STTM must be treated as a new STTM version.

BlueprintIQ should:

- Preserve the previous STTM version
- Preserve the previous assessment and validation results
- Register the re-uploaded STTM as a new version
- Identify changes between versions where possible
- Associate the new version with a new assessment cycle
- Reassess affected mappings
- Revalidate affected mappings
- Identify downstream impact
- Trigger additional validation where required
- Maintain traceability between STTM versions

A new STTM version must not overwrite the previous version.

The new version becomes the active STTM only after the required
assessment, validation, and approval steps are completed.

Previous versions remain available for audit and traceability.

---

## Validation Output

For each validated mapping, BlueprintIQ should capture:

- Mapping ID
- Source system
- Source schema
- Source table or view
- Source column or data element
- Target schema
- Target table
- Target column
- Mapping type
- Mapping logic
- Transformation logic
- Business rule
- Evidence
- Evidence location
- Evidence classification
- Validation status
- Validation finding
- Confidence
- Severity
- Clarification required
- User clarification
- Interpreted clarification
- Final decision
- Decision status
- STTM version
- Downstream impact

The overall validation result should provide:

- Requirement coverage
- Data requirement coverage
- Source feasibility
- Data model alignment
- Fact and dimension validation
- Grain validation
- Measure validation
- Attribute validation
- Key and relationship validation
- Transformation validation
- Business rule validation
- Historical handling validation
- Mapping completeness
- Mapping consistency
- Traceability status
- Open findings
- Approved decisions
- Overall validation status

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

Validation should confirm that significant mappings have appropriate
upstream and downstream traceability.

---

## Downstream Impact

STTM validation results may affect:

- Requirement Satisfaction
- Transformation implementation
- Data model validation
- Data quality expectations
- Engineering development
- Testing
- Project Readiness

A material validation failure should be evaluated for downstream impact
before approval.

---

## Phase Completion and Approval

STTM Validation should support the following phase statuses:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

The validation should not be considered ready for approval when material
issues remain unresolved, including:

- Critical validation failures
- Unsupported mappings
- Material requirement gaps
- Material model conflicts
- Critical transformation issues
- Unresolved business rule conflicts
- Pending decisions
- Required revalidation

Where an authorized exception is permitted, it must be explicitly
recorded and approved.

The user must explicitly approve the validation outcome before the phase
can be marked COMPLETED.

Approval must apply to a specific STTM version and validation result.

---

## Final STTM Validation Result

The final output should establish a **Final STTM Validation Result**
containing:

- Overall validation status
- Mapping validation results
- Requirement coverage
- Data requirement coverage
- Source feasibility
- Data model alignment
- Fact and dimension validation
- Grain validation
- Measure and attribute validation
- Key and relationship validation
- Transformation validation
- Business rule validation
- Historical validation where applicable
- Mapping completeness
- Mapping consistency
- Traceability
- Findings
- Severity
- Clarifications
- Approved decisions
- STTM version
- Downstream impact

The approved Final STTM Validation Result becomes the basis for:

- Requirement Satisfaction
- Project Readiness
- Engineering implementation
- Testing and downstream validation

The Final STTM Validation Result does not modify the STTM itself.

---

## Final Review

Before approval, BlueprintIQ should confirm that:

- The complete STTM has been validated
- Requirements have been validated against mappings
- Data requirements have been validated
- Source feasibility has been validated
- Data model alignment has been validated
- Fact mappings have been validated
- Dimension mappings have been validated
- Grain has been validated
- Measures have been validated
- Attributes have been validated
- Keys and relationships have been validated
- Transformations have been validated
- Business rules have been validated
- Joins and filters have been validated
- Lookups and reference data have been validated
- Historical handling has been validated where applicable
- Mapping completeness has been validated
- Mapping consistency has been validated
- Unsupported mappings have been identified
- Traceability has been validated
- Findings have appropriate severity
- Required clarifications have been addressed
- Approved decisions are recorded
- STTM version history is maintained
- Re-uploaded versions are correctly assessed and validated
- Downstream impact is identified
- Material unresolved issues are identified
- The user has explicitly approved the final validation result

The approved Final STTM Validation Result should provide a clear and
traceable basis for determining whether the STTM correctly implements the
approved data warehouse solution and can proceed to Requirement
Satisfaction.