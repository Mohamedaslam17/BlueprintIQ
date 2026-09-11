---
domain: DATA_MODELING
topic: MODEL_VALIDATION
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Model Validation Assessment

## Purpose

Assess whether the proposed dimensional data model is sufficiently
supported, consistent, complete, traceable, and aligned with the validated
business and data requirements before it is approved for downstream
mapping and transformation activities.

Model Validation is an independent validation step following Dimensional
Modeling.

The objective is not to automatically redesign the model, but to determine
whether the model can be supported by the approved project context,
available source evidence, validated requirements, and approved modeling
decisions.

BlueprintIQ should identify gaps, inconsistencies, unsupported decisions,
traceability issues, and other conditions that may affect the reliability
of the model.

Where validation identifies a material issue, BlueprintIQ may recommend a
correction or alternative approach, but the user must review and approve
material modeling decisions.

Model Validation should validate the proposed model without silently
changing it. Any approved model change should be handled through the
defined correction, change, versioning, and revalidation process.

---

## Validation Objective

BlueprintIQ should determine whether the dimensional model:

- Represents the validated business requirements
- Represents the validated data requirements
- Correctly represents required business processes
- Has clearly defined fact grain
- Contains appropriate facts and dimensions
- Contains required measures and attributes
- Contains sufficiently defined keys
- Contains valid and supported relationships
- Addresses applicable historical requirements
- Is supported by available source evidence
- Is internally consistent
- Is sufficiently complete
- Provides bidirectional requirement traceability
- Does not contain unjustified or orphan model elements
- Is sufficiently validated for downstream STTM and transformation work

The validation should distinguish between:

- Validated
- Partially validated
- Not validated
- Unable to validate
- Conflicting

A model should not be considered fully validated simply because it exists,
has been generated, or has previously been approved.

---

## Validation Inputs

Model Validation should use the outputs and approved artifacts from the
preceding stages.

Primary inputs include:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile, where available
- Proposed or existing dimensional model
- Approved modeling decisions
- Approved clarifications
- Applicable modeling standards
- Previous model versions, where applicable

These inputs provide the evidence against which the model is validated.

---

## Validation Principles

BlueprintIQ should apply the following principles.

### Evidence-Based Validation

Validation findings should be supported by identifiable project evidence.

BlueprintIQ should not claim that a model element is incorrect without
identifying the requirement, source evidence, business rule, modeling
standard, or approved decision that supports the finding.

### Requirement-Driven Validation

The model should be validated against approved business and data
requirements rather than against unsupported assumptions.

### Source-Aware Validation

Source availability, source characteristics, and known source limitations
should be considered when validating model feasibility.

A source limitation should be distinguished from a modeling error.

### Independent Validation

Model Validation should assess the model independently of the reasoning
used to create or generate it.

An AI-generated model should not be considered valid simply because the
same AI system generated it.

### Traceable Validation

Each material validation finding should be traceable to the affected
requirement, model element, and supporting evidence.

### Human Approval

AI may identify issues and recommend actions, but users approve material
modeling decisions.

### No Silent Changes

Validation must not silently modify the model or overwrite approved
decisions.

---

## What to Validate

### 1. Business Requirement Alignment

Determine whether the dimensional model represents the approved business
requirements.

The validation should identify:

- Requirements not represented in the model
- Model elements that do not support an identified requirement
- Business requirements represented incorrectly
- Business concepts that have been omitted
- Business concepts introduced without approved justification
- Model decisions that conflict with approved business decisions

The validation should confirm that the model remains consistent with the
Final Validated Business Context.

---

### 2. Data Requirement Alignment

Determine whether the dimensional model represents the approved data
requirements.

The validation should determine whether:

- Required data concepts are represented
- Required data elements are represented
- Required measures are represented
- Required attributes are represented
- Required relationships are represented
- Required granularity is supported
- Historical data requirements are addressed
- Required data can be represented by the proposed structures

A data requirement should not be considered satisfied merely because a
related source column exists.

---

### 3. Business Process Validation

Validate whether the facts and other model structures appropriately
represent the approved business processes.

The validation should determine whether:

- Each required analytical business process is represented
- Facts represent valid business events, transactions, or states
- Business processes have appropriate fact structures
- Different business processes have not been incorrectly combined
- The model supports the required analysis of those processes

---

### 4. Fact Validation

Validate the proposed fact structures.

The assessment should consider:

- Fact business purpose
- Fact relationship to a business process
- Fact grain
- Measures
- Foreign keys
- Required dimensions
- Source support
- Requirement coverage

A fact should have an identifiable business or analytical purpose.

A source table should not be treated as sufficient justification for a
warehouse fact.

---

### 5. Grain Validation

Validate the declared grain of each fact.

The validation should determine whether:

- The grain is explicitly defined
- The grain is understandable
- The grain is consistent with the business process
- The grain is consistent with the data requirements
- Measures are valid at that grain
- Dimension relationships are valid at that grain
- Source data can support that grain
- Multiple grains have not been mixed

An unresolved or contradictory fact grain should be treated as a material
validation issue.

A fact should not be considered fully validated until its grain is
sufficiently defined and supported.

---

### 6. Measure Validation

Validate measures against business requirements, data requirements, and
fact grain.

The validation should consider:

- Measure definition
- Business meaning
- Required measures
- Measure availability
- Additivity
- Semi-additivity
- Non-additivity
- Units
- Calculation requirements
- Source support
- Grain compatibility

Derived measures should have sufficient information to establish how they
are calculated or transformed.

Where calculation logic is not available, BlueprintIQ should identify the
limitation rather than inventing the logic.

---

### 7. Dimension Validation

Validate whether dimensions appropriately represent the required business
entities and analytical perspectives.

The validation should consider:

- Business purpose
- Requirement support
- Required attributes
- Relationships to facts
- Source support
- Key structure
- Historical behavior
- Reuse or conformance where applicable

BlueprintIQ should identify dimensions that:

- Have no identifiable business purpose
- Are missing required information
- Conflict with validated business concepts
- Cannot be supported by available evidence

---

### 8. Attribute Validation

Validate dimension attributes against the approved requirements and
available source evidence.

The validation should determine whether:

- Required attributes are present
- Attribute definitions are appropriate
- Attributes belong to the correct dimension
- Attribute values can be sourced
- Attribute meaning is consistent
- Historical requirements are appropriately represented

Attributes available in the source should not automatically be considered
required warehouse attributes.

---

### 9. Key Validation

Validate keys and identifiers used by facts and dimensions.

The validation should consider:

- Business keys
- Surrogate keys
- Natural identifiers
- Source identifiers
- Foreign keys
- Uniqueness expectations
- Key relationships
- Unknown or unavailable key handling

The validation should identify key decisions that are:

- Clearly supported
- Partially supported
- Unsupported
- Ambiguous
- Conflicting

BlueprintIQ should not infer key behavior solely from column names.

---

### 10. Relationship Validation

Validate relationships between facts, dimensions, and other model
elements.

The validation should consider:

- Relationship existence
- Relationship correctness
- Cardinality
- Referential expectations
- Relationship keys
- Source relationship evidence
- Business relationship evidence
- Grain compatibility

A relationship should be supported by business, source, or approved
modeling evidence.

Naming similarity alone should not be treated as sufficient evidence.

---

### 11. Historical Behavior Validation

Validate whether historical behavior in the model is consistent with the
approved historical requirements and available source evidence.

The validation should consider:

- Required historical analysis
- Attributes requiring history
- Effective dating
- Historical relationships
- Source historical availability
- Proposed historical behavior
- Consistency of historical treatment across the model

BlueprintIQ should identify situations where the model claims historical
support that cannot be supported by the available evidence.

---

### 12. Dimensional Pattern Validation

Validate the use of dimensional modeling patterns where applicable.

Potential patterns include:

- Conformed dimensions
- Role-playing dimensions
- Degenerate dimensions
- Bridge tables
- Junk dimensions
- Mini-dimensions
- Other approved dimensional patterns

The validation should determine whether the selected pattern:

- Has a valid business purpose
- Supports an identified requirement
- Is consistent with the model grain
- Is supported by available evidence
- Does not introduce unnecessary complexity

BlueprintIQ should not mark a model as invalid simply because a particular
dimensional pattern is not used.

---

### 13. Source Feasibility Validation

Validate whether the source system can support the proposed model.

The validation should consider:

- Source structures
- Source data elements
- Source keys
- Source relationships
- Source granularity
- Source data characteristics
- Source history
- Source data quality
- Known source limitations

Source feasibility should be classified as:

- **SUPPORTED**
- **PARTIALLY_SUPPORTED**
- **NOT_SUPPORTED**
- **UNKNOWN**

A source limitation should be identified separately from a modeling
error.

For example, if the business requires five years of history but the source
only contains two years, the model may still correctly represent the
requirement while source feasibility is identified as limited.

A source limitation should not automatically invalidate the model.

---

### 14. Model Completeness Validation

Determine whether the model contains all structures required to satisfy the
validated requirements.

The validation should identify:

- Missing facts
- Missing dimensions
- Missing measures
- Missing attributes
- Missing relationships
- Missing keys
- Missing historical behavior
- Missing analytical perspectives

Completeness should be evaluated against approved requirements rather than
against a generic dimensional modeling template.

---

### 15. Model Consistency Validation

Determine whether the model is internally consistent.

The validation should identify:

- Conflicting grain definitions
- Measures inconsistent with grain
- Conflicting keys
- Conflicting relationships
- Duplicate concepts
- Inconsistent business meanings
- Inconsistent historical behavior
- Inconsistent naming that affects meaning
- Conflicting dimensional decisions

Material inconsistencies should be resolved before approval.

---

### 16. Unsupported and Orphan Model Elements

Determine whether every material model element has a valid justification.

BlueprintIQ should identify model elements that:

- Cannot be traced to a validated requirement
- Cannot be traced to an approved business concept
- Have no identifiable analytical purpose
- Are unsupported by source evidence where source support is required
- Were introduced through inference without user approval
- Conflict with approved project decisions

An orphan model element should be flagged for review.

The element may be retained if the user provides and approves a valid
business or modeling justification.

---

## Validation Evidence

BlueprintIQ should consider evidence from:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Data Requirements Context
- Final Source Context
- Final Source Data Profile
- Dimensional model
- Previous approved model version
- Business rules
- Source metadata
- Source structures
- Source relationships
- Source profiling results
- Approved clarifications
- Approved decisions
- Modeling standards
- Supporting documentation

Validation findings should identify the evidence supporting the finding
where possible.

The original project artifacts and source evidence must remain unchanged.

---

## Evidence Classification

### EXPLICIT

The validation conclusion is directly supported by approved project
evidence.

### INFERRED

The validation conclusion is reasonably derived from multiple consistent
pieces of evidence but is not explicitly stated.

### AMBIGUOUS

The evidence supports more than one reasonable validation conclusion.

### CONFLICTING

Different approved sources or decisions provide materially conflicting
evidence.

### MISSING

Required validation evidence cannot be found.

### INSUFFICIENT

Related evidence exists but is not sufficient to establish a reliable
validation conclusion.

### SUPPORTED

The available evidence supports the model element or decision.

### PARTIALLY_SUPPORTED

The available evidence supports only part of the model element or
requirement.

### NOT_SUPPORTED

The available evidence does not support the model element or decision.

### UNKNOWN

Available evidence is insufficient to determine whether the model element
or decision is valid.

---

## Validation Status

BlueprintIQ should support the following validation statuses:

- VALIDATED
- PARTIALLY_VALIDATED
- NOT_VALIDATED
- UNABLE_TO_VALIDATE
- CONFLICTING

### VALIDATED

The model element or decision is sufficiently supported and consistent
with the approved project context.

### PARTIALLY_VALIDATED

The model element or decision is supported in part, but additional evidence,
clarification, or resolution is required.

### NOT_VALIDATED

The available evidence identifies a material issue or does not support the
model element or decision.

### UNABLE_TO_VALIDATE

Insufficient evidence is available to establish whether the model element
or decision is valid.

### CONFLICTING

Materially conflicting evidence or approved decisions prevent a reliable
validation conclusion.

---

## Validation Finding Severity

BlueprintIQ should support severity levels for validation findings.

### HIGH

The issue materially affects requirements, fact grain, core model
structures, source feasibility, or downstream mapping and must be resolved
before model approval unless explicitly accepted by an authorized user.

### MEDIUM

The issue may affect model correctness, completeness, or downstream
processing and should be resolved before or during approval.

### LOW

The issue has limited impact but should be addressed for model quality,
clarity, or maintainability.

Severity should be based on the potential business and downstream impact
of the finding.

Validation status and finding severity are separate concepts.

A LOW finding may still require resolution, while a HIGH finding may be
explicitly accepted only through an authorized decision.

---

## Common Validation Issues

BlueprintIQ should identify issues such as:

- Requirement has no corresponding model element
- Model element has no identifiable requirement
- Fact does not represent a valid business process
- Fact grain is unclear
- Fact grain conflicts with requirements
- Multiple grains are mixed
- Measure is inconsistent with fact grain
- Required measure is missing
- Required dimension is missing
- Required attribute is missing
- Attribute is assigned to the wrong dimension
- Key is unsupported or ambiguous
- Relationship is unsupported
- Required relationship is missing
- Historical requirement is not represented
- Source data cannot support the required model element
- Source granularity conflicts with the model
- Source history is insufficient
- Model contains unsupported assumptions
- Model contains conflicting decisions
- Model contains duplicate business concepts
- Dimensional pattern is unjustified
- Model element cannot be traced to approved requirements
- Requirement-to-model traceability is incomplete
- Model decision conflicts with an approved user decision

---

## Clarification Required

BlueprintIQ should request user clarification when:

- Validation cannot establish whether a material model decision is correct
- Multiple reasonable interpretations exist
- Fact grain remains ambiguous
- A measure definition is unclear
- A relationship cannot be reliably established
- Historical behavior is unclear
- Requirements and model conflict
- Source evidence and model conflict
- An unsupported model element may have a valid business purpose
- A modeling decision materially affects downstream mappings
- Existing approved decisions conflict
- Available evidence is insufficient to make a reliable validation
  conclusion

BlueprintIQ should not resolve material validation uncertainty by
inventing information.

Where appropriate, BlueprintIQ may provide a recommended interpretation or
correction, but the user must be able to review, accept, reject, or modify
the recommendation.

---

## User Clarification and Decision

When a validation finding requires user clarification, BlueprintIQ should
preserve the original model and evidence.

The system should capture:

- Original validation finding
- Affected model element
- Original model definition
- Supporting evidence
- User clarification or correction
- Interpreted clarification
- Final decision
- Decision status
- User
- Timestamp
- Model version
- Downstream impact

Where BlueprintIQ interprets natural-language clarification, the
interpretation should be presented to the user for confirmation.

The original validation finding must remain available for traceability.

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

An AI recommendation alone must not establish an approved validation
decision.

Only an authorized user decision can establish the final outcome of a
material modeling issue.

---

## Correction vs Change

BlueprintIQ should distinguish between correcting a validation issue and
intentionally changing the approved model.

### Correction

A correction resolves an error while preserving the approved business
intent.

Examples include:

- Correcting a measure assignment
- Correcting an incorrectly assigned attribute
- Correcting a relationship based on confirmed evidence
- Correcting an incorrectly interpreted modeling decision
- Correcting an incorrectly identified dimension

### Change

A change intentionally modifies the approved model or its design.

Examples include:

- Changing fact grain
- Adding or removing a fact
- Adding or removing a dimension
- Changing historical behavior
- Changing a major relationship
- Changing a major dimensional design decision

Changes should create a new model version and trigger downstream impact
assessment.

---

## Revalidation

Validation should be repeated when material changes occur.

Revalidation may be triggered by:

- Requirement changes
- Business rule changes
- Data requirement changes
- Source structure changes
- Source data changes
- Source profiling changes
- Model changes
- User corrections
- Approved modeling decisions
- New evidence
- Resolution of previously unresolved findings

BlueprintIQ should identify the specific validation areas affected by the
change.

A change to fact grain, for example, should trigger validation of affected
measures, dimensions, relationships, source feasibility, and downstream
mappings.

Unrelated areas should not be unnecessarily invalidated.

Previously validated findings should not be assumed to remain valid when
their supporting evidence or affected model elements have changed.

---

## Conflict Resolution

BlueprintIQ must not resolve validation conflicts using a simple
"latest decision wins" approach.

When conflicting evidence or decisions exist, BlueprintIQ should:

1. Identify the conflicting evidence or decisions
2. Preserve the original artifacts
3. Identify affected model elements
4. Present the conflict to the appropriate user
5. Capture the authorized resolution
6. Record the decision
7. Revalidate affected model elements
8. Assess downstream impact
9. Revalidate affected downstream artifacts

The final validation conclusion should be traceable to the approved
resolution.

---

## Versioning and Impact Analysis

Approved model versions must not be silently overwritten.

When an approved model is changed:

1. A new model version should be created
2. The previous version should remain available
3. The changed elements should be identified
4. Affected validation findings should be identified
5. Downstream impact should be assessed
6. Affected STTM mappings should be identified
7. Requirement satisfaction should be reassessed where applicable
8. Project readiness should be reassessed where applicable

BlueprintIQ should maintain the relationship between:

Previous Model Version
→ Change
→ New Model Version
→ Revalidation
→ Downstream Impact

---

## Traceability Validation

BlueprintIQ should validate both forward and reverse traceability.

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

The system should support:

Model Element
→ Data Requirement
→ Validated Requirement
→ Business Context
→ Source Evidence

Validation should identify broken or incomplete traceability links.

A model should not be considered fully validated when material model
elements cannot be traced to approved requirements or when material
requirements cannot be traced to model elements.

---

## Assessment Output

For each validation finding, BlueprintIQ should capture:

- Validation ID
- Model version
- Model element
- Model element type
- Validation area
- Validation status
- Finding
- Evidence
- Evidence location, where available
- Evidence classification
- Interpretation
- Confidence
- Severity
- Source feasibility
- Clarification required
- User clarification
- Interpreted decision
- Final decision
- Decision status
- Requirement traceability
- Downstream impact

The validation should produce a consolidated:

**Final Model Validation Result**

The result should provide:

- Overall validation status
- Validation findings
- Resolved findings
- Unresolved findings
- Requirement coverage
- Data requirement coverage
- Source feasibility
- Traceability status
- Approved exceptions
- Known limitations
- Decision history
- Model version
- Revalidation requirements

The validation result should support the determination of whether the model
is ready for approval and downstream Mapping Validation.

---

## Phase Completion and Approval

BlueprintIQ should maintain an explicit phase status for Model Validation.

Supported phase statuses are:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

### IN_PROGRESS

Validation activities are being performed.

### DECISION_REQUIRED

One or more material validation findings require user clarification or
decision.

### REVALIDATION_REQUIRED

A model, requirement, source, or decision change has affected previously
validated areas.

### READY_FOR_APPROVAL

Required validation activities are complete, material findings have been
resolved or explicitly accepted, and the model is ready for final approval.

### COMPLETED

The user has explicitly approved the validated model outcome and the
validated model version has been locked.

The phase must not be marked `COMPLETED` when material validation issues
remain unresolved.

Material issues may include:

- Unresolved fact grain
- Unresolved requirement-to-model gap
- Unresolved measure validation issue
- Unresolved dimension issue
- Unresolved relationship issue
- Unresolved key issue
- Unresolved historical requirement
- Material source feasibility issue requiring a decision
- Conflicting validation conclusions
- Pending user clarification
- Required revalidation that has not been completed
- Broken material traceability

Explicitly accepted exceptions must have an approved decision and remain
visible in the final validation result.

---

## Final Review

Before Model Validation can be completed, BlueprintIQ should confirm that:

- Business requirements have been validated against the model
- Data requirements have been validated against the model
- Required business processes are represented
- Facts are appropriately validated
- Fact grain is clearly defined and validated
- Measures are appropriate for the fact grain
- Dimensions are appropriately validated
- Required attributes are represented
- Keys are sufficiently validated
- Relationships are supported
- Historical requirements are addressed
- Source feasibility has been assessed
- Model completeness has been assessed
- Model consistency has been assessed
- Unsupported or orphan model elements have been reviewed
- Requirement-to-model traceability is established
- Reverse traceability is available
- Material validation findings are resolved or explicitly accepted
- Required user clarifications are completed
- Approved decisions are recorded
- Required revalidation is completed
- Downstream impacts are identified
- The final model version is ready for approval

The user must explicitly approve the final validated model outcome before
the phase is marked as `COMPLETED`.

The completed outcome becomes the:

**Final Validated Data Model**

and is passed to the **Mapping Validation** phase as the authoritative
model input.