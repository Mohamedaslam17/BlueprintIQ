---
domain: BUSINESS_ANALYSIS
topic: REQUIREMENT_ANALYSIS
document_type: ASSESSMENT_STANDARD
version: 1.0
status: APPROVED
---

# Requirement Analysis Assessment

## 1. Purpose

Assess whether the business requirements contained within the Business
Requirement Document (BRD) are sufficiently clear, complete, consistent,
and understandable to establish what the business expects the solution
to deliver.

The assessment must consider each requirement in the context of the
complete BRD and the validated business understanding.

The assessment must not depend on specific requirement numbering,
section headings, or a predefined BRD template.

The objective is not only to identify whether requirements exist, but to
determine whether they provide sufficient business meaning, data
expectations, and business rules to support reliable downstream
analysis.

BlueprintIQ should identify requirements that are unclear, incomplete,
ambiguous, contradictory, inferred, or otherwise require clarification
before they can be treated as validated requirements.

---

## 2. Assessment Objective

BlueprintIQ should determine whether the requirements provide a reliable
and sufficiently detailed understanding of what the business expects the
solution to deliver.

The assessment should determine whether each requirement:

- Clearly expresses the expected business outcome or behavior
- Can be understood within the validated business context
- Is sufficiently defined to understand the business need
- Identifies the relevant business information or data required
- Identifies applicable business rules or conditions
- Is consistent with other requirements and business rules
- Is consistent with the approved business scope and objectives
- Does not contain unresolved ambiguity or conflicting interpretations
- Provides sufficient information to support downstream data analysis

BlueprintIQ should also determine whether the requirements, when
considered together, provide a consistent and sufficiently complete
representation of the business expectations.

The assessment should distinguish between information that is:

- Clearly stated
- Reasonably inferred
- Ambiguous
- Contradictory
- Missing
- Insufficiently defined

Inferred information must remain identified as an inference and must not
automatically be treated as an approved requirement.

Where a requirement cannot be reliably understood from the available
evidence, BlueprintIQ should identify the issue and determine whether
user clarification or a business decision is required.

---

## 3. What to Assess

### 3.1 Requirement Identification

Identify the individual business requirements contained within the BRD.

Requirements may appear in:

- Requirement statements
- Business scenarios
- Use cases
- User stories
- Business rules
- Process descriptions
- Tables
- Examples
- Acceptance criteria
- Narrative descriptions
- Other supporting content

BlueprintIQ should identify requirements based on their business meaning
and intent rather than relying only on requirement labels, numbering, or
specific document sections.

Where possible, each distinct business expectation should be represented
as a separate assessment item.

---

### 3.2 Requirement Clarity

Determine whether each requirement clearly communicates what the business
expects the solution to deliver.

The assessment should identify:

- Vague or unclear statements
- Undefined terminology
- Undefined business concepts
- Multiple possible interpretations
- Missing context
- Unclear expected outcomes
- Requirements dependent on undocumented assumptions

A requirement should not be considered clear simply because it is
grammatically complete.

---

### 3.3 Requirement Completeness

Determine whether each requirement contains enough information to
understand the expected business outcome or behavior.

The assessment should consider whether important information is missing,
including:

- Required business information
- Expected business behavior
- Relevant conditions
- Required data
- Applicable business rules
- Important scenarios
- Expected results
- Relevant exceptions or conditions where necessary

Completeness should be assessed based on the meaning and purpose of the
requirement, not by checking whether a predefined set of fields exists.

---

### 3.4 Requirement Consistency

Determine whether requirements are consistent with:

- Other requirements
- Business rules
- Business processes
- Business scope
- Business objectives
- Business concepts

BlueprintIQ should identify requirements that:

- Contradict other requirements
- Define the same concept differently
- Specify incompatible behavior
- Use important terminology inconsistently
- Introduce conflicting business conditions

BlueprintIQ must not resolve a conflict automatically by assuming that
one requirement is correct based only on its position, numbering,
document location, or apparent recency.

Conflicting requirements should remain unresolved until an appropriate
business decision or authorized clarification is provided.

---

### 3.5 Requirement Alignment

Determine whether each requirement is consistent with the validated
business understanding.

BlueprintIQ should identify requirements that:

- Do not support the stated business objective
- Fall outside the approved business scope
- Introduce unexplained business concepts
- Conflict with established business processes
- Appear inconsistent with the identified business need

The presence of a requirement in the BRD does not by itself establish
that the requirement is valid.

---

### 3.6 Business Rules

Identify business rules expressed within or associated with requirements.

BlueprintIQ should determine whether relevant rules are:

- Clearly stated
- Understandable
- Consistent
- Associated with the appropriate requirement
- Sufficiently defined for downstream analysis

Where a requirement depends on an unclear or conflicting business rule,
BlueprintIQ should identify the issue and determine whether clarification
is required.

A business rule inferred from the BRD must remain identified as an
inference until it is confirmed or approved through the appropriate
decision process.

---

### 3.7 Data Requirements

Determine whether the requirements provide sufficient information to
understand the business data needed to satisfy the requirement.

BlueprintIQ should identify relevant information such as:

- Business data elements
- Business entities
- Required attributes
- Relationships
- Measures or values
- Transactions or events
- Historical information where explicitly required
- Other business information required by the requirement

The assessment should establish the business data need without designing
the physical data model at this stage.

The purpose is to establish **what business data is required**, not how
that data should be physically stored or transformed.

---

### 3.8 Requirement Relationships

Determine how requirements relate to one another.

BlueprintIQ should identify:

- Related requirements
- Dependent requirements
- Duplicate or overlapping requirements
- Requirements that refine another requirement
- Requirements that introduce conflicting expectations
- Requirements that depend on unresolved decisions

These relationships should be maintained so that changes to a
requirement can be evaluated for downstream impact.

---

### 3.9 Requirement Quality

Determine whether each requirement is sufficiently defined to become a
reliable input to downstream analysis.

A sufficiently defined requirement should be:

- Understandable
- Meaningful from a business perspective
- Consistent with the validated business context
- Supported by relevant business rules
- Sufficiently defined for understanding the required data
- Free of unresolved material ambiguity or contradiction

BlueprintIQ should identify requirements that appear technically
complete but still lack sufficient business meaning.

---

## 4. Evidence to Consider

BlueprintIQ should evaluate each requirement using evidence from the
complete BRD.

Relevant evidence may be located within the requirement itself or in
other parts of the document.

Evidence may include:

- Requirement statements
- Business rules
- Business processes
- Business scenarios
- Use cases
- User stories
- Examples
- Tables
- Definitions
- Notes
- Diagrams
- Acceptance criteria
- Appendices
- Other supporting content within the BRD

BlueprintIQ should consider related information across the document when
determining the meaning, completeness, and consistency of a requirement.

For example, a requirement may not explicitly define a business term,
condition, or data element because it is defined elsewhere in the BRD.
That information should be considered as supporting evidence.

Evidence should be evaluated in its business context rather than in
isolation.

Where multiple pieces of evidence describe the same requirement,
business concept, or rule, BlueprintIQ should consider them together and
identify whether they provide consistent, conflicting, or insufficient
information.

The absence of a specific requirement heading, field, format, or
template structure must not automatically be treated as evidence that
the requirement or supporting information is missing.

BlueprintIQ should retain the source evidence supporting each assessment
finding so that the finding can be traced back to the original BRD
content.

---

## 5. Evidence Classification

BlueprintIQ should classify the evidence supporting each requirement or
assessment finding based on how clearly the information can be
established from the BRD.

### EXPLICIT

The requirement or supporting information is directly and clearly stated
in the BRD.

The meaning can be established without requiring significant
interpretation.

---

### INFERRED

The information is not directly stated but can be reasonably derived from
multiple consistent statements within the BRD.

Inferred information must be clearly identified as an inference.

BlueprintIQ must not convert inferred information into an approved
requirement, business rule, or decision without appropriate user
confirmation.

---

### AMBIGUOUS

The requirement or supporting information is present, but it can
reasonably be interpreted in more than one way.

BlueprintIQ should identify the possible interpretations and determine
whether user clarification is required.

---

### CONFLICTING

Different parts of the BRD provide materially different or contradictory
information about the requirement, business rule, business concept, or
expected behavior.

BlueprintIQ should preserve the conflicting evidence and should not
silently select one interpretation as correct.

---

### MISSING

Information required to understand or evaluate the requirement cannot be
found in the available BRD.

BlueprintIQ should identify what information is missing and why it is
needed.

---

### INSUFFICIENT

Related information exists in the BRD, but it is not detailed or clear
enough to establish a reliable understanding of the requirement.

This is different from MISSING because some supporting information is
available, but it is not sufficient for reliable interpretation or
downstream analysis.

---

## 6. Assessment Criteria

BlueprintIQ should assign an overall assessment status to each
requirement based on the quality and sufficiency of the available
evidence.

### COMPLETED

The requirement is sufficiently clear, complete, and consistent to
establish what the business expects.

The available evidence supports a reliable understanding of the
requirement, and no material clarification is required before
downstream analysis.

---

### PARTIAL

The requirement provides meaningful business information, but one or
more aspects require additional clarification or definition.

The requirement may be usable for some analysis, but it should not be
considered fully validated until the identified issues are addressed.

---

### INSUFFICIENT

The available information does not provide enough reliable evidence to
understand the requirement or determine what the business expects.

Additional information or clarification is required before the
requirement can be reliably used for downstream analysis.

---

### CONFLICTING

The requirement or its supporting evidence contains a material
contradiction with another requirement, business rule, business context,
or other relevant BRD content.

The conflict prevents BlueprintIQ from establishing a single reliable
interpretation.

The requirement should remain unresolved until the conflict is reviewed
and an appropriate business decision is made.

---

## 7. Common Issues

BlueprintIQ should identify issues that may prevent a requirement from
being clearly understood, validated, or reliably used for downstream
analysis.

Common issues include:

- Requirement is unclear or difficult to interpret
- Requirement is too vague to establish the expected business outcome
- Requirement contains undefined terminology
- Requirement contains an undefined or unclear business concept
- Requirement is incomplete
- Required business information or data is not sufficiently defined
- Expected business behavior or outcome is unclear
- Applicable business rule is missing or unclear
- Requirement contains multiple reasonable interpretations
- Requirement conflicts with another requirement
- Requirement conflicts with a business rule
- Requirement conflicts with the validated business context
- Requirement is inconsistent with the approved business scope
- Multiple requirements describe the same business concept differently
- Requirement introduces an unexplained business concept
- Requirement depends on an unresolved assumption or decision
- Requirement relies on information that is only implied
- Supporting evidence is insufficient to validate the requirement
- Requirement appears technically complete but lacks sufficient business
  meaning
- Requirement cannot be reliably used for downstream data analysis
- Requirement changes the interpretation of another requirement
- Requirement contains information that requires user confirmation

---

## 8. Clarification Required

BlueprintIQ should identify when user clarification is required to
establish a reliable interpretation of a requirement.

Clarification should be requested when:

- Multiple reasonable interpretations exist
- The requirement contains ambiguous language
- A critical business concept is unclear
- Required business data is not sufficiently defined
- The expected business outcome or behavior is unclear
- A business rule is unclear or contradictory
- Requirements conflict with each other
- The requirement conflicts with the validated business context
- The requirement is inconsistent with the approved business scope
- The requirement depends on an unresolved assumption or decision
- Important information is only implied and cannot be reliably determined
- Supporting evidence is insufficient to establish the intended meaning
- A material interpretation could affect downstream data analysis or
  design

BlueprintIQ must not resolve material ambiguity or contradiction by
inventing information or treating an assumption as an approved
requirement.

Where sufficient evidence exists to propose an interpretation,
BlueprintIQ may provide a recommended interpretation for user review.

The user should be able to:

- Review the original finding
- Review the supporting BRD evidence
- Provide clarification or correction in natural language
- Review BlueprintIQ's interpreted clarification
- Accept, reject, or modify the interpretation
- Provide a final business decision

A clarification should remain identified as user-provided information
and must not overwrite the original BRD content.

Once approved, the clarification or decision becomes part of the
validated project context and should be available to subsequent phases.

---

## 9. User Clarification and Decision

When a user provides clarification or correction in response to an
assessment finding, BlueprintIQ should capture the user input separately
from the original BRD content.

The original requirement and supporting BRD evidence must remain
unchanged.

BlueprintIQ should capture:

- Original finding
- Original requirement
- Original BRD evidence
- Evidence location, where available
- User clarification or correction
- BlueprintIQ interpretation of the user input
- Affected requirement or business concept
- Final decision
- Decision status
- User who provided the clarification
- Timestamp
- Version
- Downstream impact

### Natural Language Clarification

Users should be able to provide clarification or correction using
natural language.

BlueprintIQ should interpret the user's input and translate it into a
structured clarification or decision without changing the original
requirement.

For example:

User input:

> "Use the account status definition. The 12-month order condition is
> old."

BlueprintIQ may interpret this as:

> "Customer eligibility should be determined using account status. The
> previous 12-month order condition is superseded."

The interpreted clarification should be presented to the user for review
when interpretation is required.

The user should be able to:

- Approve the interpretation
- Reject the interpretation
- Correct the interpretation
- Provide additional clarification

BlueprintIQ must not treat its interpretation as an approved business
decision until the user confirms it.

### Decision Status

A clarification or decision may progress through statuses such as:

- DETECTED
- CLARIFICATION_REQUIRED
- USER_UPDATED
- UNDER_REVIEW
- VALIDATED
- APPROVED
- REJECTED
- SUPERSEDED
- CHANGED

The status should reflect the current state of the finding or decision.

### Approved Decision

Once a user approves a clarification or decision, it becomes part of
the project's validated requirement context.

The approved decision should:

- Remain linked to the original requirement
- Preserve the original BRD evidence
- Be available to subsequent phases
- Be included in traceability
- Be considered during downstream validation
- Remain versioned and auditable

An approved decision must not silently overwrite the original BRD
requirement.

### Correction and Change

BlueprintIQ should distinguish between a correction and a later business
change.

A **correction** occurs when the original BRD information was incorrect,
miscommunicated, or clarified to represent the intended business meaning.

A **change** occurs when the original requirement was valid but the
business expectation is subsequently changed.

Both must preserve the historical requirement and decision versions.

The distinction should be retained because it provides important context
for project history, impact analysis, and auditability.

### Conflict Resolution

When multiple users provide conflicting clarifications or decisions,
BlueprintIQ must not resolve the conflict using a latest-wins approach.

The conflicting inputs should remain visible and the requirement should
remain unresolved until an authorized user or appropriate business
authority provides the final decision.

### Reopening a Decision

A user should be able to reopen a previously approved requirement
clarification or decision when new information becomes available.

Reopening or changing an approved decision must create a new version
rather than modifying the historical version.

Where the change affects downstream artifacts, BlueprintIQ should identify
those artifacts for impact analysis and revalidation.

---

## 10. Reassessment and Versioning

BlueprintIQ should allow requirements, findings, clarifications, and
decisions to be reviewed again when new information becomes available
or when a previous interpretation needs to be changed.

Previously approved content must not be silently overwritten.

When a requirement, clarification, or decision is changed, BlueprintIQ
should:

- Create a new version
- Preserve the previous version
- Record what changed
- Record who made the change
- Record when the change was made
- Maintain the relationship to the original requirement and evidence
- Identify affected downstream artifacts

The original BRD content must remain unchanged regardless of subsequent
clarifications, corrections, or decisions.

### Reassessment

A requirement should be reassessed when:

- New BRD information is provided
- A user provides a new clarification
- A previous clarification is corrected
- A business decision changes
- Conflicting information is identified
- A downstream phase identifies an issue that requires the requirement
  to be revisited

Reassessment should use the latest approved project context while
preserving the historical assessment and decision.

### Impact Analysis

When a requirement or approved decision changes, BlueprintIQ should
determine whether the change may affect:

- Related requirements
- Business rules
- Data requirements
- Source System Analysis
- Data model design
- STTM mappings
- Transformations
- Requirement satisfaction

Affected downstream artifacts should be identified for review or
revalidation where necessary.

BlueprintIQ should not automatically modify downstream artifacts as a
result of a requirement change.

The affected artifact should be reviewed and updated through the
appropriate downstream phase.

### Version Status

BlueprintIQ should distinguish between the current approved version and
historical versions.

Historical versions must remain available for traceability and audit
purposes.

A previous version may be marked as:

- SUPERSEDED
- REJECTED
- CHANGED

but must not be deleted as a result of normal requirement revision.

The current approved version should be clearly identifiable as the
authoritative version for downstream processing.

---

## 11. Assessment Output

For each identified requirement, BlueprintIQ should produce a structured
assessment that explains the current understanding of the requirement,
the evidence supporting it, and any issues that require attention.

The assessment should capture:

- Requirement ID, where available
- Requirement statement
- Assessment area
- Assessment status
- Finding
- Supporting evidence
- Evidence location, where available
- Evidence classification
- BlueprintIQ interpretation
- Confidence
- Issue severity, where applicable
- Clarification required
- User clarification or correction, where provided
- Interpreted user clarification
- Final decision, where approved
- Decision status
- Version
- Downstream impact

### Requirement Assessment

The assessment should clearly communicate:

- What the requirement means based on the available evidence
- Whether the requirement is sufficiently defined
- What information supports the interpretation
- What information is unclear, missing, or conflicting
- Whether user clarification is required
- Whether the requirement is approved for downstream use

### Finding Evidence

Each finding should retain the evidence that led to the assessment.

Where available, BlueprintIQ should identify the location of the evidence
within the original BRD so that the user can review the source content.

The original BRD evidence must remain unchanged.

### Validated Requirement

Once a requirement and any required clarification or decision have been
approved, BlueprintIQ should identify the approved version as the
validated requirement.

The validated requirement should include the approved interpretation,
supporting evidence, and applicable business decisions required for
downstream processing.

Validated requirements should be available to subsequent BlueprintIQ
phases as authoritative project context.

### Traceability

Each assessment should maintain traceability between:

Requirement
→ BRD Evidence
→ Finding
→ Clarification
→ Decision
→ Validated Requirement
→ Downstream Artifact

This traceability should allow users to understand how a requirement was
interpreted and how it contributes to subsequent data engineering
activities.

---

## 12. Downstream Impact

Requirement Analysis provides a foundational input to the subsequent
phases of BlueprintIQ.

Approved requirements and decisions should be carried forward as
authoritative project context for downstream assessment and validation.

Unresolved requirement issues may affect:

- Source System Analysis
- Data requirements
- Data model design
- Data model validation
- STTM generation
- STTM validation
- Business rule implementation
- Requirement satisfaction

### Requirement Change Impact

When a requirement, clarification, or approved decision is changed,
BlueprintIQ should determine whether the change may affect downstream
artifacts.

Potentially affected artifacts should be identified for review and
revalidation.

BlueprintIQ should not automatically modify downstream artifacts as a
result of a requirement change.

The affected artifact should be reviewed and updated through the
appropriate downstream phase.

### Traceability

BlueprintIQ should maintain traceability between the validated
requirement and the downstream artifacts that depend on it.

Where applicable, traceability should include:

Validated Requirement
→ Business Rule
→ Data Requirement
→ Source Evidence
→ Data Model Element
→ STTM Mapping
→ Transformation
→ Requirement Satisfaction

This allows BlueprintIQ to determine where a requirement is represented
and what may be affected when the requirement changes.

### Unresolved Requirements

Requirements that remain ambiguous, conflicting, insufficient, or
otherwise unresolved should be clearly identified.

BlueprintIQ should prevent unresolved requirements from being treated as
fully validated project truth.

Where downstream processing is allowed to continue with an unresolved
requirement, the unresolved status and associated risk should remain
visible.

### Final Validated Requirement Context

The approved requirements, business rules, clarifications, and decisions
from Requirement Analysis should contribute to the **Final Validated
Business Context**.

This validated context becomes an authoritative input to the
**Data Model Review** phase.

Changes to the Final Validated Business Context should be versioned and
evaluated for downstream impact.

---

## 13. Final Review

Before a Requirement Analysis assessment is considered complete,
BlueprintIQ should verify that:

- All relevant business requirements have been identified
- Requirements have been assessed using evidence from the complete BRD
- Requirements are evaluated in the context of the validated business
  understanding
- Ambiguous, conflicting, missing, and insufficient information has been
  identified
- Business rules associated with requirements have been considered
- Required business data has been identified where supported by the BRD
- Requirement relationships have been identified where relevant
- Findings are supported by traceable BRD evidence
- Material assumptions or inferences are clearly identified
- Clarification is requested where the available evidence is insufficient
- User clarifications and decisions are captured separately from the
  original BRD
- Conflicting user inputs are not resolved using a latest-wins approach
- Corrections and later business changes are distinguishable
- Approved decisions are versioned and traceable
- Unresolved requirements are not treated as fully validated
- Potential downstream impacts are identified when requirements change

The final output of Requirement Analysis should provide a clear and
traceable set of validated requirements, unresolved findings,
clarifications, and approved decisions.

The validated requirement context should be carried forward to the
**Data Model Review** phase as an authoritative project input.