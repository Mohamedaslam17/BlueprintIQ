---
domain: PROJECT_READINESS
topic: PROJECT_READINESS
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Project Readiness Assessment

## Purpose

Determine whether the proposed data warehouse solution is sufficiently
defined, validated, supported, and traceable to proceed into engineering
development.

Project Readiness consolidates the approved outcomes from the preceding
BlueprintIQ phases:

- Business Analysis
- Data Model Review
- Mapping Validation
- Requirement Satisfaction

The readiness assessment applies to a specific project state and the
approved versions of the relevant project artifacts.

The assessment provides a consolidated view of the current state of the
solution, including unresolved issues, approved exceptions, requirement
satisfaction, source limitations, model validation, mapping validation,
traceability, and outstanding decisions.

Project Readiness does not replace the assessments performed in previous
phases.

Its purpose is to determine whether the combined results provide
sufficient confidence and evidence for the solution to move forward.

BlueprintIQ must not mark a project as ready simply because individual
phases are completed.

The readiness decision must consider the overall project context and the
remaining risks, issues, dependencies, and unresolved decisions.

---

## Assessment Objective

BlueprintIQ should determine whether:

- Business requirements are sufficiently understood and validated
- Data requirements are sufficiently defined
- Source systems provide sufficient support for the required data
- The dimensional data model is sufficiently defined and validated
- STTM mappings are sufficiently assessed and validated
- Requirements are sufficiently satisfied
- Business rules are understood and represented
- Important gaps and conflicts have been resolved or explicitly accepted
- Required clarifications and decisions have been completed
- Traceability exists across the solution
- Relevant artifact versions are approved
- Required revalidation has been completed
- Material source limitations are understood
- Material exceptions are documented and approved
- Remaining issues are understood
- The solution is sufficiently defined to proceed into engineering
  development

---

## Readiness Inputs

The Project Readiness assessment should include:

- Final Validated Business Context
- Final Validated Requirement Context
- Final Source Context
- Final Source Data Profile
- Final Data Requirements Context
- Final Validated Data Model
- Final STTM Assessment Result
- Final STTM Validation Result
- Final Requirement Satisfaction Result
- Approved business rules
- Approved clarifications
- Approved decisions
- Open findings
- Approved exceptions
- Version history
- Impact analysis results
- Revalidation results
- Applicable project standards

The readiness assessment must identify the versions of the artifacts used
to establish the conclusion.

Only approved or appropriately validated project context should be used to
establish the readiness conclusion.

---

## Readiness Principles

### Evidence-Based

Readiness must be based on the available validated project evidence.

### End-to-End

Readiness must consider the complete solution from business requirements
through source, model, mappings, transformations, and requirement
satisfaction.

### Requirement-Driven

The readiness decision must be driven by whether the approved business
requirements are sufficiently supported.

### Risk-Aware

Open issues, source limitations, unresolved decisions, and exceptions must
be considered based on their potential impact.

### Traceable

The readiness conclusion must be traceable to the results of the
preceding BlueprintIQ phases.

### Version-Aware

Readiness must apply to a specific project state and specific versions of
the relevant project artifacts.

### Human Approval

BlueprintIQ may recommend a readiness status, but the final readiness
decision requires appropriate user or stakeholder approval.

### No Silent Changes

Project Readiness must not modify requirements, source information, data
models, mappings, or validation results.

Changes must be handled through the appropriate phase and revalidation
process.

---

## Readiness Areas

### 1. Business Understanding Readiness

Determine whether the business context has been sufficiently understood.

Assess whether:

- Business problem is understood
- Business objectives are clear
- Business scope is understood
- Relevant business processes are understood
- Important business concepts are defined
- Material business ambiguities are resolved
- Material business conflicts are resolved
- Approved business decisions are recorded

Unresolved material business understanding issues should affect readiness.

---

### 2. Requirement Readiness

Determine whether the approved requirements are sufficiently defined.

Assess whether:

- Requirements are identified
- Requirement intent is clear
- Requirements are sufficiently complete
- Requirement conflicts are resolved
- Business rules are sufficiently understood
- Required clarifications are completed
- Requirement decisions are approved
- Requirement versions are controlled

Material unresolved requirement ambiguity or conflict should affect
readiness.

---

### 3. Data Requirement Readiness

Determine whether the information required to satisfy the approved
requirements is sufficiently defined.

Assess whether:

- Required data elements are identified
- Required measures are identified
- Required attributes are identified
- Required transactions or events are identified
- Required relationships are identified
- Required granularity is understood
- Historical requirements are understood where applicable
- Source support has been considered

---

### 4. Source Readiness

Determine whether the source environment provides sufficient evidence to
support the proposed solution.

Assess:

- Source system identification
- Source structures
- Source data elements
- Keys
- Relationships
- Source granularity
- Data characteristics
- Source coverage
- Source limitations
- Source feasibility
- Source data profiling where available

Source limitations should not automatically make a project not ready.

The impact of the limitation must be understood and appropriately
documented.

---

### 5. Data Model Readiness

Determine whether the dimensional data model is sufficiently defined and
validated.

Assess:

- Business process coverage
- Fact structures
- Dimension structures
- Fact grain
- Measures
- Attributes
- Keys
- Relationships
- Historical behavior
- Source feasibility
- Business-to-model alignment
- Model completeness
- Model consistency
- Model validation results

Material unresolved model validation issues should affect readiness.

---

### 6. STTM Readiness

Determine whether the Source-to-Target Mapping is sufficiently assessed
and validated.

Assess:

- Mapping coverage
- Source-to-target relationships
- Requirement alignment
- Data requirement alignment
- Model alignment
- Source feasibility
- Transformation logic
- Business rules
- Joins
- Filters
- Lookups
- Derived values
- Historical handling
- Mapping consistency
- Traceability
- STTM validation results

The current STTM version must be clearly identified.

---

### 7. Requirement Satisfaction Readiness

Determine whether the final solution sufficiently satisfies the approved
business requirements.

Assess:

- Fully satisfied requirements
- Partially satisfied requirements
- Not satisfied requirements
- Unable-to-determine requirements
- Conflicting requirements
- Source limitations
- Model limitations
- Mapping limitations
- Transformation limitations
- Requirement traceability

Requirements that are not fully satisfied must be clearly visible in the
readiness assessment.

---

### 8. Traceability Readiness

Determine whether sufficient end-to-end traceability exists.

The primary traceability chain is:

Business Requirement
→ Validated Requirement
→ Data Requirement
→ Source Evidence
→ Data Model Element
→ STTM Mapping
→ Transformation
→ Requirement Satisfaction

BlueprintIQ should identify broken or incomplete traceability.

Reverse traceability should also be supported:

Requirement Satisfaction
→ STTM Mapping
→ Data Model Element
→ Source Evidence
→ Requirement

The objective is to determine whether stakeholders can understand how the
final technical solution relates back to the original business need.

---

### 9. Decision Readiness

Determine whether material decisions required to proceed have been
resolved.

Assess:

- Pending clarifications
- Pending business decisions
- Pending source decisions
- Pending model decisions
- Pending mapping decisions
- Approved exceptions
- Rejected recommendations
- Superseded decisions
- Changed decisions

Material unresolved decisions should prevent readiness unless an
authorized exception has been explicitly approved.

---

### 10. Issue and Risk Readiness

Determine whether remaining issues and risks are sufficiently understood.

Assess:

- Open findings
- Finding severity
- Business impact
- Technical impact
- Source limitations
- Model limitations
- Mapping limitations
- Requirement gaps
- Unresolved conflicts
- Dependencies
- Approved exceptions

High-severity unresolved issues should normally prevent a READY
conclusion unless explicitly authorized.

---

### 11. Version and Revalidation Readiness

Determine whether the current solution has been assessed using consistent
artifact versions.

Assess whether:

- Current requirement version is identified
- Current source context is identified
- Current data model version is identified
- Current STTM version is identified
- Relevant decisions are incorporated
- Required impact analysis is complete
- Required revalidation is complete
- No downstream artifact is known to be stale

A project should not be considered ready based on outdated validation
results where material upstream changes have occurred.

---

## Readiness Status

### READY

The solution is sufficiently defined, validated, traceable, and supported
by evidence to proceed into engineering development.

Remaining low-impact issues or explicitly approved exceptions may exist.

### CONDITIONALLY_READY

The solution can proceed only with clearly documented limitations,
approved exceptions, or controlled follow-up actions.

The conditions must be explicitly identified and approved.

### NOT_READY

Material gaps, unresolved issues, unsupported requirements, validation
failures, or unresolved decisions prevent the solution from safely
proceeding into engineering development.

### UNABLE_TO_DETERMINE

Available evidence is insufficient to establish whether the project is
ready.

Additional analysis, evidence, clarification, or validation is required.

---

## Readiness Evidence Classification

### SUPPORTED

The readiness conclusion is supported by validated project evidence.

### PARTIALLY_SUPPORTED

The readiness conclusion is supported in most areas but one or more
limitations remain.

### INSUFFICIENT

Available evidence is not sufficient to establish readiness.

### CONFLICTING

Material contradictions exist between project artifacts or phase results.

### MISSING

Required evidence is unavailable.

### INFERRED

The readiness conclusion depends partly on reasonable inference.

Inferred information must not be treated as approved project truth without
appropriate review.

---

## Readiness Decision Rules

BlueprintIQ should consider the following when determining readiness.

### READY should normally require:

- Business Analysis completed
- Data Model Review completed
- Mapping Validation completed
- Requirement Satisfaction completed
- Material requirements sufficiently satisfied
- Material conflicts resolved
- Critical validation issues resolved
- Required decisions approved
- Required revalidation completed
- Traceability sufficiently established
- Current artifact versions identified
- Material source limitations understood
- No known critical unsupported dependency

### CONDITIONALLY_READY may be appropriate when:

- Remaining issues are understood
- Limitations are explicitly documented
- Appropriate stakeholders approve the conditions
- No uncontrolled critical issue remains
- Follow-up actions are defined
- Impact is understood
- The project can safely proceed under the approved conditions

### NOT_READY should normally apply when:

- Material requirements are not satisfied
- Critical business ambiguity remains
- Critical model validation issues remain
- Critical STTM validation issues remain
- Required source evidence is unavailable
- Critical transformations are unsupported
- Material conflicts remain unresolved
- Required decisions are pending
- Required revalidation is incomplete

### UNABLE_TO_DETERMINE should apply when:

- Required evidence is missing
- Validation results are incomplete
- Artifact versions cannot be reliably established
- Material dependencies cannot be evaluated

---

## Exceptions

BlueprintIQ should support explicitly approved exceptions.

An exception should capture:

- Exception ID
- Related requirement or artifact
- Issue
- Impact
- Reason for exception
- Risk
- Mitigation
- Approver
- Approval date
- Expiration or review date where applicable
- Version

An exception must not silently convert an unresolved issue into a
successful validation result.

Exceptions should remain visible in the Project Readiness result.

---

## Open Issues

Project Readiness should consolidate open issues from the preceding
phases.

For each material issue, capture:

- Issue ID
- Source phase
- Description
- Severity
- Affected artifact
- Business impact
- Technical impact
- Current status
- Owner where applicable
- Decision status
- Exception status
- Required action
- Downstream impact

Issues already resolved through approved decisions should be clearly
distinguished from active issues.

---

## User Clarification and Decision

If a readiness finding requires clarification, the user should be able to
provide the clarification in natural language.

BlueprintIQ should capture:

- Original finding
- Supporting evidence
- User clarification
- Interpreted clarification
- Final decision
- Decision status
- User
- Timestamp
- Version
- Downstream impact

The original project evidence must remain unchanged.

Material readiness decisions must be explicitly approved.

---

## Reassessment and Versioning

Project Readiness must be reassessed when material changes occur in the
project context.

Reassessment may be triggered by:

- Requirement changes
- Business rule changes
- Source changes
- Source data changes
- Data requirement changes
- Data model changes
- STTM changes
- Transformation changes
- Approved decision changes
- New source evidence
- New clarification
- New validation findings

A previously approved readiness result must not be silently overwritten.

A new readiness assessment version should be created when the underlying
project context materially changes.

If a material change invalidates evidence supporting the existing readiness
result, the affected phases and artifacts must be identified and
revalidated before a new readiness conclusion can be approved.

---

## Impact Analysis

When a material change occurs, BlueprintIQ should determine which
readiness inputs and downstream conclusions may be affected.

Potential impacts include:

- Business understanding
- Requirements
- Data requirements
- Source analysis
- Source profiling
- Data model
- STTM
- Requirement Satisfaction
- Project Readiness

Affected phases or artifacts should be identified for revalidation.

A project should not remain marked READY when a material change has
invalidated the evidence supporting that readiness decision.

---

## Readiness Output

The Project Readiness result should capture:

- Project ID
- Assessment version
- Artifact versions
- Overall readiness status
- Business Analysis status
- Requirement status
- Data Requirement status
- Source readiness
- Data Model readiness
- STTM readiness
- Requirement Satisfaction status
- Traceability status
- Open issues
- High-severity findings
- Approved exceptions
- Pending decisions
- Revalidation requirements
- Key risks
- Conditions
- Required actions
- Overall readiness conclusion
- User approval
- Approval timestamp

---

## Readiness Summary

BlueprintIQ should provide a consolidated summary showing:

- Total requirements
- Fully satisfied requirements
- Partially satisfied requirements
- Not satisfied requirements
- Unable-to-determine requirements
- Conflicting requirements
- Critical open issues
- High-severity issues
- Approved exceptions
- Pending decisions
- Source limitations
- Model validation status
- STTM validation status
- Traceability status
- Overall readiness status

The summary should allow stakeholders to quickly understand the current
state of the project.

---

## Traceability

Project Readiness should maintain traceability back to the results of the
preceding phases.

### Readiness Traceability

Project Readiness
→ Requirement Satisfaction
→ STTM Validation
→ STTM Mapping
→ Data Model
→ Source Evidence
→ Data Requirement
→ Validated Requirement
→ Business Requirement

The reverse relationship should also be supported.

A stakeholder should be able to trace a readiness concern back to the
specific requirement, artifact, evidence, or decision that caused the
concern.

---

## Downstream Impact

Project Readiness is the final assessment within the BlueprintIQ project
workflow.

The result may affect:

- Engineering development
- Implementation planning
- Testing
- Data quality activities
- Business acceptance
- Project governance
- Outstanding remediation activities

A READY conclusion indicates that the solution has sufficient definition
and validation to proceed into engineering development.

It does not mean that engineering implementation, testing, or production
deployment has been completed.

---

## Phase Completion and Approval

Project Readiness should support the following phase statuses:

- IN_PROGRESS
- DECISION_REQUIRED
- REVALIDATION_REQUIRED
- READY_FOR_APPROVAL
- COMPLETED

The phase should not be marked READY_FOR_APPROVAL when:

- Material requirements remain unresolved
- Critical validation findings remain
- Required decisions are pending
- Required revalidation is incomplete
- Material conflicts remain unresolved
- Current artifact versions cannot be established

The user or authorized stakeholder must explicitly approve the final
Project Readiness result.

Approval must apply to a specific project state and artifact versions.

Once approved, the readiness result should be locked as a versioned
assessment.

---

## Final Project Readiness Result

The final output should establish a **Final Project Readiness Result**
containing:

- Overall readiness status
- Business Analysis status
- Requirement readiness
- Data Requirement readiness
- Source readiness
- Data Model readiness
- STTM readiness
- Requirement Satisfaction status
- Traceability status
- Open issues
- Risks
- Exceptions
- Pending decisions
- Required actions
- Revalidation requirements
- Artifact versions
- Approval information

The Final Project Readiness Result should provide stakeholders with a
clear and evidence-based answer to:

> Is the proposed data warehouse solution sufficiently defined,
> supported, validated, and traceable to proceed into engineering
> development?

---

## Final Review

Before approval, BlueprintIQ should confirm that:

- Business Analysis is completed
- Requirements are sufficiently validated
- Data requirements are sufficiently defined
- Source analysis is completed
- Source limitations are understood
- Source feasibility has been assessed
- Data profiling has been considered where available
- Data model is validated
- STTM has been assessed
- STTM has been validated
- Requirement Satisfaction is completed
- Requirement coverage is understood
- Material requirements are satisfied or explicitly approved as exceptions
- Traceability is established
- Material conflicts are resolved
- Required decisions are approved
- Required revalidation is complete
- Current artifact versions are identified
- Open issues are documented
- High-severity issues are resolved or explicitly excepted
- Risks are understood
- Conditions are documented where applicable
- Downstream impact is understood
- The user or authorized stakeholder has explicitly approved the final
  readiness result

The approved Final Project Readiness Result represents the final
evidence-based assessment of whether the proposed data warehouse solution
is ready to proceed into engineering development.