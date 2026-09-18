---
domain: DATA_MODELING
topic: DATA_REQUIREMENTS
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Data Requirements Assessment

## 1. Purpose

Assess whether the data required to satisfy the validated business
requirements has been clearly identified, sufficiently defined, and
supported by available business and source evidence.

Data Requirements translates the validated business requirements into
the business information that the data warehouse must provide.

The assessment should establish what data is required without
prematurely determining the physical dimensional model.

The assessment should consider the:

- Final Validated Business Context
- Final Validated Requirements
- Final Source Context
- Final Source Data Profile
- Approved project decisions and clarifications

The objective is to establish a reliable **Final Data Requirements
Context** that can be used as an authoritative input to Dimensional
Modeling.

BlueprintIQ should identify what data is:

- Explicitly required
- Reasonably inferred
- Ambiguous
- Conflicting
- Missing
- Insufficient
- Supported by source evidence
- Partially supported
- Not supported
- Unknown

BlueprintIQ must not invent data requirements that are not supported by
the validated business requirements or approved project decisions.

---

## 2. Assessment Objective

BlueprintIQ should determine whether the business data required to
satisfy the validated requirements is sufficiently understood and
defined to support downstream data model design.

The assessment should determine:

- What business information is required
- Which business entities and concepts are required
- Which data elements are required
- Which measures or values are required
- Which transactions or events are required
- Which relationships are required
- What level of detail is required
- What historical information is required where applicable
- Whether required data can be supported by available source evidence
- Whether the data requirements are complete and consistent
- Whether important data requirements are missing or unclear
- Whether user clarification or decisions are required

The assessment should establish the relationship between:

Validated Business Requirement
→ Required Business Data
→ Data Requirement
→ Source Evidence
→ Source Feasibility

Data Requirements should describe the business information that must be
available to satisfy a requirement.

It should not independently determine whether that information should
be implemented as a fact, dimension, bridge, aggregate, or other
physical warehouse structure.

The principle is:

**Business Requirements define what the business needs. Data
Requirements define the business information needed to satisfy those
requirements. Dimensional Modeling determines how that information
should be represented in the warehouse.**

---

## 3. What to Assess

### 3.1 Data Requirement Identification

Identify the business data required to satisfy each validated business
requirement.

BlueprintIQ should determine:

- What information is required
- Why the information is required
- Which validated requirement requires the information
- Whether the data need is explicitly stated
- Whether the data need is reasonably inferred
- Whether the data need is ambiguous or insufficiently defined

Every important data requirement should be traceable to one or more
validated business requirements.

BlueprintIQ should not create a data requirement solely because a
particular data element exists in the source system.

---

### 3.2 Business Entities and Data Concepts

Identify the business entities and concepts that must be represented in
the required data.

Examples may include:

- Customer
- Product
- Account
- Order
- Employee
- Store
- Transaction

BlueprintIQ should determine:

- Which business entities are required
- Which concepts are associated with each requirement
- Whether the business meaning of each entity is sufficiently clear
- Whether the same business concept is described consistently
- Whether important business concepts are missing or unclear

The existence of a source entity does not automatically mean that the
entity is required in the warehouse.

Business need must be established from validated requirements and
approved decisions.

---

### 3.3 Required Data Elements

Identify the individual business data elements required to satisfy the
validated requirements.

These may include:

- Identifiers
- Descriptive attributes
- Dates
- Statuses
- Categories
- Classifications
- Amounts
- Quantities
- Counts
- Other required business values

For each important data element, BlueprintIQ should determine:

- Business meaning
- Related business concept
- Requirement supported
- Whether the element is mandatory or optional where stated
- Whether the required meaning is sufficiently clear
- Whether multiple interpretations exist

Technical source columns should not automatically become data
requirements.

The business need must be established first.

---

### 3.4 Measures and Values

Identify business measures and values that are required to satisfy the
validated requirements.

Examples may include:

- Sales amount
- Quantity
- Balance
- Count
- Price
- Duration
- Other business values

BlueprintIQ should determine:

- What value is required
- What business meaning the value represents
- The required unit or interpretation where specified
- Whether the value is additive, non-additive, or otherwise constrained
  where the business requirement provides sufficient evidence
- Whether the definition is clear
- Whether the value can be traced to a validated requirement

BlueprintIQ should not invent calculation logic when the business
requirement does not provide sufficient evidence.

Where calculation or derivation logic is unclear, the issue should be
identified for clarification.

---

### 3.5 Transactions and Events

Identify business transactions, events, or activities that must be
represented to satisfy the validated requirements.

Examples may include:

- Orders
- Sales
- Payments
- Shipments
- Returns
- Account events
- Status changes
- Other business events

BlueprintIQ should determine:

- Which business events are required
- What information about each event is required
- Whether the event represents a business activity, transaction, or
  state change
- Whether the event can be sufficiently understood
- Whether the event level of detail is clear

The assessment should focus on the business need for the event rather
than prematurely deciding how it will be physically modeled.

---

### 3.6 Relationships

Identify relationships between required business data concepts.

BlueprintIQ should determine:

- Which business concepts must be related
- Why the relationship is required
- Whether the relationship is explicitly stated
- Whether the relationship is reasonably inferred
- Whether the relationship is ambiguous or conflicting
- Whether source evidence supports the relationship

Examples may include:

- Customer to Order
- Order to Product
- Account to Customer
- Store to Sales

A relationship should not be treated as confirmed solely because a
similar relationship exists in the source system.

The business requirement and approved business context must support the
need for the relationship.

---

### 3.7 Required Granularity

Determine the level of detail required by the business requirements.

BlueprintIQ should assess whether the required data needs to represent:

- Individual entities
- Individual transactions
- Individual events
- Periodic information
- Daily information
- Monthly information
- Other explicitly required levels of detail

The required granularity should be derived from the validated business
requirements and business context.

BlueprintIQ should identify cases where:

- The required level of detail is unclear
- Multiple levels of detail appear to be required
- Different requirements specify conflicting levels of detail
- The required granularity cannot be supported by available source data

The required business granularity should be kept separate from the
physical warehouse grain.

Physical grain decisions belong to Dimensional Modeling.

---

### 3.8 Historical Data Requirements

Identify historical data requirements where they are relevant to the
validated business requirements.

BlueprintIQ should assess:

- Whether historical information is required
- What period of history is required where stated
- Whether changes over time must be represented
- Whether historical business states are required
- Whether the requirement implies comparison across time

Historical requirements should be based on business evidence.

BlueprintIQ should not invent a historical retention period or
historical behavior that is not supported by the requirements.

Where historical expectations are unclear, clarification should be
requested.

---

### 3.9 Data Availability Expectations

Determine whether the requirements establish expectations regarding the
availability of required business data.

The assessment may consider:

- Required data coverage
- Required business scope
- Required historical coverage
- Required frequency or recency where explicitly stated
- Required population or completeness expectations where stated

BlueprintIQ should distinguish between:

- Business data that is required
- Source data that is currently available
- Source limitations
- Data that may require transformation or derivation
- Data whose availability is unknown

Data availability should be validated against the Final Source Context
and Final Source Data Profile.

---

### 3.10 Data Requirement Completeness

Determine whether the identified data requirements are sufficient to
support the validated business requirements.

BlueprintIQ should identify:

- Missing required data
- Requirements with incomplete data definitions
- Business concepts without required supporting data
- Measures without sufficient supporting information
- Events without required attributes
- Relationships without required identifiers or supporting information
- Requirements that cannot be satisfied with the currently identified
  data needs

The assessment should consider the complete validated requirements and
business context rather than relying on a predefined checklist alone.

---

### 3.11 Data Requirement Consistency

Determine whether data requirements are consistent with each other and
with the validated business context.

BlueprintIQ should identify:

- Conflicting data definitions
- Conflicting granularity
- Conflicting business meanings
- Conflicting data expectations
- Duplicate or overlapping data requirements
- Requirements that require incompatible data
- Data requirements that conflict with approved business decisions

BlueprintIQ should preserve conflicting evidence and should not silently
choose one interpretation.

Material conflicts should require appropriate user review and decision.

A conflict must not be resolved simply because one statement is newer
than another. Where conflicting requirements or decisions exist, the
appropriate authorized user or stakeholder must determine the valid
outcome.

---

### 3.12 Requirement-to-Source Alignment

Determine whether the required business data is supported by available
source evidence.

BlueprintIQ should assess each important data requirement as:

- SUPPORTED
- PARTIALLY_SUPPORTED
- NOT_SUPPORTED
- UNKNOWN

The assessment should consider:

- Final Source Context
- Final Source Data Profile
- Source structures
- Source data elements
- Source relationships
- Source granularity
- Historical coverage
- Data quality
- Source limitations

A source limitation should not automatically invalidate the business
data requirement.

The limitation and its potential impact should instead be recorded.

---

### 3.13 Data Requirement-to-Model Alignment

Assess whether the identified data requirements provide sufficient
information to support downstream dimensional modeling.

BlueprintIQ should determine whether:

- Required business entities are understood
- Required data elements are identified
- Required measures are defined sufficiently
- Required events or transactions are understood
- Required relationships are identified
- Required granularity is understood
- Historical requirements are understood where applicable
- Source feasibility has been considered

This assessment should determine whether the data requirements are
ready to be used for dimensional modeling.

It should not make the physical dimensional design itself.

---

## 4. Evidence to Consider

BlueprintIQ should evaluate data requirements using all relevant
approved project evidence.

Evidence may include:

- Final Validated Business Context
- Final Validated Requirements
- Approved business rules
- Business processes
- Business concepts
- BRD evidence
- User clarifications
- Approved business decisions
- Final Source Context
- Final Source Data Profile
- Source structures
- Source data elements
- Source relationships
- Source granularity
- Source feasibility findings
- Other approved project artifacts

Evidence should be evaluated in context.

The absence of a particular data element in one document should not
automatically be treated as evidence that the data is not required.

BlueprintIQ should consider the complete available business and source
evidence.

---

## 5. Evidence Classification

### EXPLICIT

The data requirement is directly and clearly established by the
validated business requirements or approved business decisions.

### INFERRED

The data requirement is not directly stated but can be reasonably
derived from multiple consistent pieces of approved business evidence.

Inferred requirements must remain clearly identified and must not
automatically become approved data requirements.

### AMBIGUOUS

The available business evidence can reasonably support more than one
interpretation of the required data.

### CONFLICTING

Different approved project evidence provides materially different or
contradictory definitions of the required data.

BlueprintIQ should preserve the conflicting evidence and require an
appropriate decision where necessary.

### MISSING

Required business data cannot be established from the available
validated requirements and approved project information.

### INSUFFICIENT

Some information exists, but it is not detailed or clear enough to
establish the required data need.

### SUPPORTED

The identified data requirement is supported by sufficient source
evidence.

### PARTIALLY_SUPPORTED

The identified data requirement is only partially supported by
available source evidence or is subject to known source limitations.

### NOT_SUPPORTED

Available source evidence demonstrates that the required data is not
available or cannot support the identified requirement.

### UNKNOWN

There is insufficient source evidence to determine whether the
required data can be supported.

---

## 6. Assessment Criteria

### COMPLETED

The required business data has been sufficiently identified and
defined, is consistent with the validated business context and
requirements, and no material unresolved finding prevents the
assessment from being concluded.

### PARTIAL

Meaningful data requirements have been identified, but one or more
important areas require additional clarification, evidence, or
analysis.

### INSUFFICIENT

The available business and source information is not sufficient to
establish the data requirements needed for downstream modeling.

### CONFLICTING

Material contradictions exist within the data requirements or between
the requirements and approved business context that prevent a reliable
interpretation.

---

## 7. Common Issues

BlueprintIQ should identify issues such as:

- Required business data cannot be identified
- Required business entity is unclear
- Required data element is undefined
- Data element has multiple meanings
- Required measure is unclear
- Required event or transaction is unclear
- Required relationship is unclear
- Required granularity is unclear
- Different requirements specify conflicting granularity
- Historical requirement is unclear
- Required data coverage is unclear
- Required data is missing from the identified source evidence
- Required data is only partially supported by the source
- Required data is not supported by the source
- Source feasibility is unknown
- Data requirement conflicts with an approved business decision
- Multiple requirements define the same data differently
- Important data needs are inferred but not confirmed
- Data requirements are incomplete
- Data requirements cannot support downstream modeling
- A data requirement requires user clarification or decision

---

## 8. Clarification Required

BlueprintIQ should identify when user clarification or a project
decision is required.

Clarification should be requested when:

- A required data element has multiple reasonable meanings
- A required measure is unclear
- A required business entity is ambiguous
- A required relationship is unclear
- Required granularity is ambiguous
- Historical requirements are unclear
- Different requirements conflict
- A required data element is implied but not sufficiently established
- Source evidence supports multiple possible interpretations
- Source limitations affect the ability to satisfy the data requirement
- The required data cannot be reliably identified
- A decision is required before dimensional modeling can proceed

BlueprintIQ must not invent data requirements or business meanings.

Where sufficient evidence exists to propose an interpretation, BlueprintIQ
may provide a recommended interpretation for user review.

The user should be able to:

- Clarify
- Correct
- Approve
- Reject
- Provide an alternative decision
- Mark the finding as not applicable where appropriate

---

## 9. User Clarification and Decision

When a user provides clarification or correction in natural language,
BlueprintIQ should capture the user input separately from the original
business and source evidence.

The original evidence must remain unchanged.

BlueprintIQ should capture:

- Original finding
- Original business evidence
- Source evidence, where applicable
- User clarification
- BlueprintIQ interpretation
- Affected data requirement
- Affected business requirement
- Final decision
- Decision status
- User
- Timestamp
- Version
- Downstream impact

### Natural Language Clarification

Users should be able to provide clarification in natural language.

BlueprintIQ should interpret the user's input into a structured data
requirement clarification or decision without modifying the original
project evidence.

The interpreted clarification should be presented to the user for
confirmation when interpretation is required.

BlueprintIQ must not treat its interpretation as an approved decision
until the user confirms it.

### Decision Status

BlueprintIQ should maintain a decision status for findings requiring
clarification or resolution.

Recommended decision statuses include:

- DETECTED
- CLARIFICATION_REQUIRED
- USER_UPDATED
- UNDER_REVIEW
- VALIDATED
- APPROVED
- REJECTED
- SUPERSEDED
- CHANGED

A decision status should reflect the state of the decision and should
not replace the assessment status of the associated data requirement.

### Correction and Change

BlueprintIQ should distinguish between a correction and a business
change.

A **correction** occurs when the original requirement or documented
information was incorrect, incomplete, or miscommunicated and is being
corrected to represent the intended requirement.

A **change** occurs when the original requirement was valid but the
business requirement has subsequently changed.

BlueprintIQ should preserve the original requirement and record the
reason and nature of the change.

### Approved Data Requirement Decision

Once approved, the decision becomes part of the validated data
requirements context.

It should:

- Remain linked to the original evidence
- Be traceable to the affected requirement
- Be available to dimensional modeling
- Remain versioned and auditable
- Be considered during model validation

---

## 10. Reassessment and Versioning

Data requirements should be reassessed when:

- A validated business requirement changes
- A business rule changes
- A user clarification changes an interpretation
- New source evidence becomes available
- Source limitations change
- Source profiling identifies new evidence
- Dimensional modeling identifies an unresolved data requirement
- A downstream phase identifies a requirement gap

Previously approved data requirements must not be silently overwritten.

Changes should create a new version while retaining the previous
version for traceability.

BlueprintIQ should record:

- What changed
- Why it changed
- Who made the change
- When the change occurred
- Previous version
- New version
- Affected requirements
- Affected source evidence
- Affected downstream artifacts

### Downstream Revalidation

If a data requirement change affects downstream model design,
BlueprintIQ should identify the affected data model elements and
require appropriate revalidation.

BlueprintIQ should not automatically modify the dimensional model as a
result of a data requirement change.

Affected downstream artifacts should remain clearly identified until
their required revalidation is completed.

### Reassessment Trigger

A previously approved data requirement should be reopened when new
information materially affects its meaning, source support,
granularity, relationship, historical expectation, or downstream model
impact.

The previous approved version must remain available for audit and
traceability.

---

## 11. Phase Completion and Approval

Data Requirements must not be considered complete solely because
BlueprintIQ has identified a set of data requirements.

The phase must also establish that material ambiguities, conflicts,
missing information, and required decisions have been appropriately
addressed.

BlueprintIQ should determine whether any finding requires:

- User clarification
- User decision
- Additional business evidence
- Additional source evidence
- Reassessment
- Downstream revalidation

Material unresolved issues that affect downstream modeling must prevent
the phase from being concluded.

### Phase Status

The overall Data Requirements phase status should be maintained
separately from individual findings.

The phase may use the following statuses:

### IN_PROGRESS

The assessment is still being performed or required business and
source evidence has not yet been fully evaluated.

### DECISION_REQUIRED

One or more material ambiguities, conflicts, missing definitions, or
data requirement decisions require user review or clarification.

### REVALIDATION_REQUIRED

A clarification, requirement change, source change, or approved
decision has affected previously assessed data requirements and the
affected analysis must be reassessed.

### READY_FOR_APPROVAL

Required assessment activities are complete, material findings have
been addressed or formally accepted, and required revalidation has
been completed.

### COMPLETED

The user has approved the final Data Requirements assessment and the
resulting Final Data Requirements Context has been locked as the
approved version.

---

## Completion Rules

BlueprintIQ must not allow the Data Requirements phase to be concluded
while:

- Material ambiguities remain unresolved
- Material conflicts remain unresolved
- Required data definitions are missing
- Required user decisions are pending
- Required clarification has not been provided
- Affected data requirements have not been revalidated
- A material source or business requirement change has not been assessed
- Required source feasibility is unknown where a decision is necessary
  for downstream modeling
- Required evidence has not been evaluated

Where an issue is determined to be non-material and does not prevent
downstream modeling, it may remain documented as an accepted exception
with an appropriate decision and rationale.

### User Approval

Before the phase is concluded, the user should be able to review:

- Identified data requirements
- Supporting business evidence
- Supporting source evidence
- Data requirement findings
- Ambiguities and conflicts
- Source feasibility
- User clarifications
- BlueprintIQ interpretations
- Final decisions
- Downstream impacts
- Accepted exceptions

The user must explicitly approve the final assessment.

Once approved, the resulting **Final Data Requirements Context** is
locked as a versioned project artifact.

Original business and source evidence remain unchanged.

---

## 12. Assessment Output

For each relevant data requirement, BlueprintIQ should capture:

- Data Requirement ID
- Business Requirement ID
- Business entity or concept
- Data element
- Measure or value, where applicable
- Transaction or event, where applicable
- Relationship, where applicable
- Required granularity
- Historical requirement, where applicable
- Data availability expectation, where applicable
- Assessment area
- Assessment status
- Finding
- Supporting business evidence
- Supporting source evidence
- Evidence location, where available
- Evidence classification
- BlueprintIQ interpretation
- Confidence
- Issue severity, where applicable
- Source feasibility
- Clarification required
- User clarification
- Interpreted clarification
- Final decision
- Decision status
- Version
- Downstream impact

### Final Data Requirements Context

The completed assessment should produce a **Final Data Requirements
Context** containing the approved and validated understanding of the
business data required by the solution.

The Final Data Requirements Context should include, where applicable:

- Required business entities
- Required business concepts
- Required data elements
- Required measures
- Required transactions and events
- Required relationships
- Required granularity
- Historical data requirements
- Data availability expectations
- Source feasibility
- Approved data requirement decisions
- Accepted exceptions
- Known limitations
- Traceability to validated business requirements

Only approved and validated information should be treated as
authoritative data requirements for downstream modeling.

---

## 13. Traceability

BlueprintIQ should maintain bidirectional traceability between:

Validated Business Requirement
→ Required Business Data
→ Data Requirement
→ Business Entity / Concept
→ Data Element / Measure / Event
→ Source Evidence
→ Source Structure / Data Element
→ Source Feasibility
→ Data Model Element

Traceability should allow users to determine:

- Why a data element is required
- Which business requirement requires it
- What source evidence supports it
- Whether the source can provide it
- Which data model element will satisfy it

The traceability should also support downstream impact analysis when a
business requirement, data requirement, or source finding changes.

---

## 14. Downstream Impact

Data Requirements provides a direct input to Dimensional Modeling.

Data requirement findings may affect:

- Fact identification
- Dimension identification
- Model grain
- Measures
- Attributes
- Relationships
- Historical design
- Key requirements
- Source-to-model alignment
- STTM development
- Requirement satisfaction

BlueprintIQ should not automatically determine the dimensional design
from the data requirements.

The validated Data Requirements Context should instead provide the
business data needs that the dimensional model must satisfy.

### Data Requirement Change Impact

When an approved data requirement changes, BlueprintIQ should identify
potentially affected:

- Data model elements
- Fact or dimension requirements
- Grain decisions
- Measures
- Relationships
- Historical design
- STTMs
- Requirement satisfaction results

Affected artifacts should be identified for review and revalidation.

### Unresolved Data Requirements

Data requirements that remain ambiguous, conflicting, insufficient, or
unresolved should remain visible.

BlueprintIQ should not treat unresolved data requirements as approved
business data needs.

Where downstream processing continues despite an unresolved issue, the
issue and associated risk should remain visible.

---

## 15. Final Review

Before Data Requirements is considered complete, BlueprintIQ should
verify that:

- Validated business requirements have been reviewed
- Required business data has been identified
- Required business entities and concepts have been assessed
- Required data elements have been identified
- Required measures and values have been assessed
- Required transactions and events have been assessed
- Required relationships have been assessed
- Required granularity has been established where supported
- Historical data requirements have been assessed where applicable
- Data availability expectations have been assessed where applicable
- Data requirement completeness has been assessed
- Data requirement consistency has been assessed
- Requirement-to-source alignment has been assessed
- Source feasibility has been considered
- Data requirement-to-model readiness has been assessed
- Important inferred requirements are clearly identified
- Ambiguities and conflicts have been identified
- Required clarifications are captured
- User decisions are captured separately from original evidence
- User interpretations are not treated as approved until confirmed
- Correction and change decisions are distinguished where applicable
- Approved decisions are versioned and traceable
- Downstream impacts have been identified
- Required revalidation has been completed
- Required user decisions have been concluded
- Accepted exceptions have been explicitly recorded
- No material unresolved issue prevents phase completion
- The final assessment has been reviewed and approved by the user
- The Final Data Requirements Context has been versioned and locked

The final output of Data Requirements should provide a clear and
traceable definition of the business data required by the solution.

The **Final Data Requirements Context** becomes an authoritative input
to **Dimensional Modeling** and should be considered together with the
**Final Source Context** and **Final Source Data Profile** when
designing and validating the data warehouse model.