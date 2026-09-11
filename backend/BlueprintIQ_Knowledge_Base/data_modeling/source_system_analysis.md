---
domain: DATA_MODELING
topic: SOURCE_SYSTEM_ANALYSIS
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Source System Analysis Assessment

## Purpose

Assess whether the available source-system information provides a
sufficient and reliable understanding of the data available to support
the validated business requirements and downstream data modeling.

The assessment should consider source-system documentation, existing
Source System Analysis (SSA), and available source database information
where applicable.

The assessment must focus on understanding the source data and its
ability to support the business requirements. It should not assume that
source documentation is accurate without considering available data
evidence.

BlueprintIQ should identify source structures, data elements, keys,
relationships, data characteristics, limitations, and other relevant
source information required for downstream analysis.

The assessment should distinguish between information that is:

- Documented
- Observed
- Profiled
- Inferred
- Ambiguous
- Conflicting
- Missing
- Insufficient

The objective is to establish a reliable **Final Source Context** that
can be used together with the validated business context during the
Data Model Review phase.

---

## Assessment Objective

BlueprintIQ should determine whether the available source information
provides a reliable understanding of the data that can be used to
support the validated business requirements.

The assessment should determine whether the source information provides
sufficient understanding of:

- Source systems relevant to the initiative
- Source environment and availability
- Source tables, views, or other data structures
- Source columns and data elements
- Data types and characteristics
- Primary or candidate keys
- Foreign keys and relationships
- Relationships between source structures
- Business-relevant source data
- Available transactions, events, or records
- Data availability and coverage
- Historical data availability where relevant
- Data quality characteristics
- Source-system limitations
- Data granularity
- Data elements required by the validated business requirements
- Evidence that supports or limits the feasibility of downstream
  modeling

BlueprintIQ should determine whether the source information is
sufficient to support the required business data needs.

The assessment should distinguish between information that is documented
by the source system and information that is actually observed through
source analysis or profiling.

Where source information is unclear, conflicting, or insufficient,
BlueprintIQ should identify the issue and determine whether additional
source analysis or user clarification is required.

---

## What to Assess

### 1. Source System Identification

Identify the source systems that are relevant to the validated business
requirements.

The assessment should determine:

- Which source systems provide relevant information
- The purpose or business role of each source system, where known
- Whether the relevant source systems are available for analysis
- Whether multiple source systems provide overlapping information
- Whether important source systems appear to be missing

Source systems may be identified from:

- SSA documents
- Data dictionaries
- Architecture documents
- Database connections
- Project documentation
- BRD references
- Other available source evidence

The presence of a source system in documentation does not by itself
establish that the system contains the required data.

---

### 2. Source Environment

Assess the source environment relevant to the initiative.

The assessment should consider, where available:

- Source type or technology
- Database or system name
- Schema or logical grouping
- Environment
- Availability of the source for analysis
- Access limitations
- Relevant connection or access constraints

BlueprintIQ should not require technical connection information to
understand the source, but should identify whether the available access
is sufficient for the required analysis.

---

### 3. Source Structures

Identify source structures relevant to the business requirements.

These may include:

- Tables
- Views
- Files
- APIs
- Other structured source objects

BlueprintIQ should determine:

- What each structure represents
- Which structures are relevant to the requirements
- Whether the structure appears to represent a business entity,
  transaction, event, or other business information
- Whether important structures are missing or unclear

The assessment should focus on business relevance rather than simply
listing every source object.

---

### 4. Source Data Elements

Identify the source data elements that may support the validated
requirements.

The assessment should consider:

- Column or field names
- Business meaning
- Data types
- Nullable or mandatory characteristics
- Codes and values
- Identifiers
- Dates
- Measures
- Descriptive attributes
- Other relevant data elements

BlueprintIQ should determine whether the meaning of important source
elements is sufficiently understood.

A technical column name alone should not automatically be treated as a
reliable business definition.

---

### 5. Keys and Identifiers

Assess the available identifiers and potential keys within the source
data.

BlueprintIQ should identify, where supported by evidence:

- Primary keys
- Candidate keys
- Natural or business keys
- Composite keys
- Foreign keys
- Other identifiers

The assessment should determine whether identified keys appear
appropriate and whether their uniqueness or relationship characteristics
are supported by available evidence.

Where documentation identifies a key but actual data evidence suggests
otherwise, BlueprintIQ should identify the discrepancy.

---

### 6. Source Relationships

Identify relationships between relevant source structures.

BlueprintIQ should assess:

- Foreign-key relationships
- Documented relationships
- Observed relationships
- Potential relationships based on data
- Cardinality
- Relationship consistency
- Referential integrity where it can be evaluated

A relationship should not be treated as confirmed solely because two
columns have similar names or compatible data types.

Potential or inferred relationships should remain clearly identified as
such until supported by appropriate evidence or user confirmation.

---

### 7. Source Data Characteristics

Assess characteristics of the available source data that are relevant to
the business requirements and downstream modeling.

Where actual source data is available for profiling, BlueprintIQ may
consider:

- Row counts
- Null values
- Distinct values
- Duplicate values
- Value distributions
- Min/max values
- Data ranges
- Cardinality
- Date coverage
- Potential key uniqueness
- Referential integrity
- Other relevant data-quality characteristics

Profiling should be treated as conditional on the availability of
actual source data.

Manual SSA or source documentation without access to actual source data
must not be treated as a failed profiling assessment.

The objective is not to perform exhaustive data-quality testing, but to
determine whether the available data characteristics affect the
understanding or feasibility of the required solution.

---

### 8. Source Granularity

Assess whether the level of detail available in the source data is
sufficient to support the validated business requirements.

The assessment should identify cases where:

- Source data is more detailed than required
- Source data is less detailed than required
- Required transaction or event-level detail is unavailable
- Multiple source records must be combined to establish the required
  business meaning
- Source granularity is unclear

Source granularity should be considered when determining whether source
data can support downstream data requirements and dimensional model
design.

---

### 9. Business Meaning of Source Data

Determine whether relevant source data can be understood in business
terms.

BlueprintIQ should assess whether important source structures and data
elements can be associated with:

- Business entities
- Business processes
- Business events
- Business concepts
- Business requirements
- Business rules

Technical source metadata should not automatically be treated as
business meaning.

Where the business meaning cannot be reliably determined, BlueprintIQ
should identify the issue as requiring clarification or additional
evidence.

---

### 10. Source Data Coverage

Determine whether the source systems contain the data required by the
validated business requirements.

BlueprintIQ should assess:

- Whether required data elements exist
- Whether required business entities are represented
- Whether required transactions or events exist
- Whether required relationships can be established
- Whether required historical information is available where applicable
- Whether the available data covers the required business scope

The assessment should distinguish between:

- Data is available
- Data is partially available
- Data is available but insufficient
- Data is not available
- Data availability cannot yet be determined

---

### 11. Source Data Limitations

Identify limitations that may affect the ability of the source system to
support the validated business requirements.

Examples include:

- Missing data elements
- Limited historical coverage
- Incomplete records
- Missing relationships
- Inconsistent identifiers
- Poor data quality
- Source-system restrictions
- Data stored at an unsuitable level of detail
- Conflicting source definitions
- Unavailable source structures
- Data that cannot be reliably linked

A source limitation should not automatically be treated as a failure
of the business requirement.

For example, if the business requires five years of history but the
source only contains two years, BlueprintIQ should identify a
**source limitation** rather than incorrectly marking the business
requirement as invalid.

---

### 12. Source Evidence Consistency

Determine whether different sources of source-system information agree.

BlueprintIQ may compare:

- SSA documentation
- Data dictionaries
- Database metadata
- Actual source data
- Existing project documentation
- User-provided information

Where evidence conflicts, BlueprintIQ should preserve the conflicting
evidence and identify the conflict for review.

The system must not silently overwrite documented information with
observed information or vice versa.

---

### 13. Requirement-to-Source Alignment

Determine whether the source information can support the validated
business requirements.

BlueprintIQ should identify:

- Requirements with clearly supporting source data
- Requirements with partially supporting source data
- Requirements with unsupported data needs
- Requirements where source support cannot yet be determined
- Source data that appears relevant but is not associated with a
  validated requirement
- Business requirements that depend on source information with known
  limitations

This assessment provides the connection between the validated business
context and the available source evidence.

---

## Manual and Automated Source Analysis

BlueprintIQ should support two primary approaches to Source System
Analysis.

### Manual Source Analysis

Users may provide existing source documentation such as:

- SSA documents
- Data dictionaries
- Excel files
- CSV files
- Word documents
- PDFs
- Other source documentation

BlueprintIQ should analyze the provided material and establish a common
source context from the available evidence.

Manual source analysis may be performed without direct access to the
source database.

Where actual source data is unavailable, BlueprintIQ should clearly
identify that the assessment is based on documented evidence rather than
observed or profiled evidence.

### Automated Source Analysis

Where a source database is available, BlueprintIQ may analyze the source
through a controlled, read-only connection.

The analysis may identify:

- Schemas
- Tables
- Views
- Columns
- Data types
- Keys
- Relationships
- Metadata
- Data characteristics
- Relevant profiling information

BlueprintIQ should not modify source data or source structures as part
of the analysis.

### Common Source Context

Manual and automated analysis should produce a common **Final Source
Context** so that downstream Data Model Review does not depend on how
the source information was obtained.

---

## Evidence to Consider

BlueprintIQ should evaluate source information using all relevant
available evidence.

Evidence may include:

- Existing SSA documents
- Data dictionaries
- Database metadata
- Table definitions
- Column definitions
- Primary and foreign key information
- Source database structures
- Actual source data
- Data profiling results
- Architecture documentation
- Source-system documentation
- BRD references to source information
- User-provided clarification
- Other approved project information

Evidence should be evaluated in context.

Where multiple sources describe the same source structure, data element,
key, relationship, or business concept, BlueprintIQ should consider the
evidence together.

The absence of a specific SSA heading or documentation format must not
automatically be treated as evidence that the source information is
missing.

BlueprintIQ should retain the source evidence supporting each finding
so that the assessment can be traced back to its origin.

---

## Evidence Classification

BlueprintIQ should classify source evidence based on how the
information was established.

### DOCUMENTED

The information is explicitly provided in source documentation, SSA,
data dictionaries, or other approved project documentation.

### OBSERVED

The information is directly observed from source-system metadata or
source structures through automated or controlled source analysis.

### PROFILED

The information is supported by analysis of actual source data, such as
data profiling or quality analysis.

### INFERRED

The information is not directly established but can be reasonably
derived from multiple consistent pieces of evidence.

Inferred information must remain clearly identified as an inference and
must not automatically be treated as confirmed source information.

### AMBIGUOUS

The available source information can reasonably be interpreted in more
than one way.

### CONFLICTING

Different sources or pieces of evidence provide materially different
or contradictory information.

BlueprintIQ should preserve the conflicting evidence and should not
silently choose one interpretation.

### MISSING

Required source information cannot be found or established from the
available evidence.

### INSUFFICIENT

Some source information exists, but it is not detailed or reliable
enough to establish the required understanding.

---

## Assessment Criteria

BlueprintIQ should assign an assessment status based on the quality and
sufficiency of the available source evidence.

### COMPLETED

Sufficient and consistent source evidence exists to establish a
reliable understanding of the relevant source structures, data,
relationships, and limitations, and no material unresolved finding
prevents the assessment from being concluded.

### PARTIAL

Meaningful source information is available, but one or more important
areas require additional analysis, evidence, or clarification.

### INSUFFICIENT

The available source information is not sufficient to establish the
understanding required for downstream data modeling.

### CONFLICTING

Material conflicts exist between source documentation, source metadata,
actual data, or other relevant evidence that prevent a reliable
interpretation.

---

## Source Feasibility

BlueprintIQ should determine whether the available source information
can support the validated business requirements.

Source feasibility should consider:

- Availability of required data
- Availability of required business entities
- Availability of required attributes
- Availability of required transactions or events
- Ability to establish required relationships
- Data granularity
- Historical coverage
- Data quality limitations
- Source-system limitations

Source feasibility should be classified based on the available
evidence.

### SUPPORTED

The required source data is available and sufficient to support the
business requirement.

### PARTIALLY_SUPPORTED

Some required source information is available, but limitations or
missing information exist.

### NOT_SUPPORTED

The required source information is not available or cannot support the
business requirement based on available evidence.

### UNKNOWN

There is insufficient evidence to determine whether the source can
support the requirement.

BlueprintIQ should distinguish between **NOT_SUPPORTED** and
**UNKNOWN**.

A lack of evidence should not automatically be interpreted as evidence
that the source cannot support the requirement.

---

## Common Issues

BlueprintIQ should identify issues such as:

- Relevant source system cannot be identified
- Source environment or availability is unclear
- Required source structure is missing
- Source structure purpose is unclear
- Important source data element is missing
- Source data element meaning is unclear
- Source key is undefined
- Key uniqueness is questionable
- Expected relationship is not established
- Documented relationship is not supported by data evidence
- Source relationships are ambiguous
- Referential integrity issues exist
- Source granularity is insufficient or unclear
- Required data has limited historical coverage
- Required data exists at an unsuitable level of detail
- Source data contains significant quality limitations
- Source documentation conflicts with actual source data
- Multiple source systems provide conflicting information
- Required source data cannot be located
- Source feasibility cannot be determined
- Source data supports only part of a business requirement
- Important source information is inferred rather than confirmed
- Source information requires user clarification

---

## Clarification Required

BlueprintIQ should identify when additional clarification or source
investigation is required.

Clarification should be requested when:

- Source structures have unclear business meaning
- Multiple possible source relationships exist
- A source key is uncertain
- Documentation and actual source data conflict
- Required data cannot be reliably located
- Required source data is only partially available
- Source data limitations affect a business requirement
- Historical coverage is unclear
- Source granularity is insufficient or unclear
- Important business concepts cannot be mapped reliably to source data
- Multiple source systems provide conflicting definitions
- Source feasibility cannot be determined from available evidence
- A source-system decision is required before downstream modeling

BlueprintIQ must not invent source-system meaning or relationships.

Where sufficient evidence exists to propose an interpretation, BlueprintIQ
may provide a recommended interpretation for user review.

The user should be able to review, clarify, correct, reject, or approve
the interpretation.

---

## User Clarification and Decision

When a user provides clarification or correction regarding source-system
information, BlueprintIQ should capture the user input separately from
the original source evidence.

The original source documentation, metadata, and observed evidence must
remain unchanged.

BlueprintIQ should capture:

- Original finding
- Original source evidence
- Evidence location, where available
- User clarification or correction
- BlueprintIQ interpretation
- Affected source structure, data element, relationship, or requirement
- Final decision
- Decision status
- User
- Timestamp
- Version
- Downstream impact

### Natural Language Clarification

Users should be able to provide source-system clarification in natural
language.

BlueprintIQ should interpret the user's input into a structured
clarification or decision without modifying the original source
evidence.

The interpreted clarification should be presented to the user for
confirmation when interpretation is required.

BlueprintIQ must not treat its interpretation as an approved source
decision until the user confirms it.

### Approved Source Decision

Once approved, the decision becomes part of the validated project
context.

It should:

- Remain linked to the original source evidence
- Be included in source traceability
- Be available to downstream modeling
- Remain versioned and auditable
- Be considered during model validation

---

## Reassessment and Versioning

BlueprintIQ should allow source findings, clarifications, and decisions
to be reassessed when new source information becomes available.

Previously approved information must not be silently overwritten.

When source information or an approved source decision changes,
BlueprintIQ should:

- Create a new version
- Preserve the previous version
- Record what changed
- Record who made the change
- Record when the change occurred
- Maintain the relationship to the original evidence
- Identify affected downstream artifacts

### Reassessment

A source assessment should be reassessed when:

- New source documentation is provided
- A source database changes
- New profiling results become available
- A source relationship is corrected
- A source limitation changes
- A user provides new clarification
- A downstream modeling phase identifies a source issue

The latest approved source context should be used for downstream
processing while historical versions remain available for traceability.

---

## Phase Completion and Approval

Source System Analysis must not be considered complete solely because
the source analysis has finished or because BlueprintIQ has generated a
Final Source Context.

BlueprintIQ should evaluate whether any findings require:

- User clarification
- User decision
- Additional source evidence
- Additional source analysis
- Reassessment
- Downstream revalidation

Material ambiguities, conflicts, uncertainties, and source decisions
must be resolved or formally accepted before the phase can be concluded.

### Phase Status

The overall SSA phase status should be maintained separately from the
status of individual findings.

The phase may use the following statuses:

### IN_PROGRESS

The assessment is still being performed or required evidence has not
yet been fully evaluated.

### DECISION_REQUIRED

One or more material ambiguities, conflicts, uncertainties, or source
decisions require user review or clarification.

### REVALIDATION_REQUIRED

A clarification, source change, or approved decision has affected
previously assessed information and the affected analysis must be
reassessed.

### READY_FOR_APPROVAL

Required assessment activities are complete, material findings have
been addressed or formally accepted, and required revalidation has been
completed.

### COMPLETED

The user has approved the final source assessment and the resulting
Final Source Context has been locked as the approved version.

---

## Completion Rules

BlueprintIQ must not allow the SSA phase to be concluded while:

- Material ambiguities remain unresolved
- Material conflicts remain unresolved
- Required user decisions are pending
- Required clarification has not been provided
- Affected analysis has not been revalidated
- A material source change has not been assessed
- Source feasibility remains unknown where a decision is required for
  downstream modeling
- Required evidence has not been evaluated

Where an issue is determined to be non-material and does not prevent
downstream modeling, it may remain documented as an accepted exception
with an appropriate decision and rationale.

### User Approval

Before the phase is concluded, the user should be able to review:

- Assessment findings
- Source evidence
- Identified issues
- User clarifications
- BlueprintIQ interpretations
- Final decisions
- Source feasibility
- Downstream impacts
- Outstanding accepted exceptions

The user must explicitly approve the final assessment.

Once approved, the resulting Final Source Context is locked as a
versioned project artifact.

The original source evidence remains unchanged.

---

## Assessment Output

For each relevant source finding, BlueprintIQ should capture:

- Source system
- Source environment, where applicable
- Source structure
- Data element, where applicable
- Assessment area
- Assessment status
- Finding
- Supporting evidence
- Evidence location, where available
- Evidence classification
- BlueprintIQ interpretation
- Confidence
- Issue severity, where applicable
- Source feasibility
- Clarification required
- User clarification, where provided
- Final decision, where approved
- Decision status
- Version
- Downstream impact

### Final Source Context

The completed Source System Analysis should produce a **Final Source
Context** containing the approved and validated understanding of the
relevant source environment.

The Final Source Context should include, where available:

- Relevant source systems
- Source environment information
- Relevant source structures
- Data elements
- Keys
- Relationships
- Business meaning
- Data characteristics
- Source granularity
- Data coverage
- Source limitations
- Source feasibility findings
- Approved source decisions
- Accepted exceptions, where applicable
- Reference to unresolved items that do not prevent phase completion

The Final Source Context should distinguish between confirmed,
documented, observed, profiled, inferred, ambiguous, conflicting, and
unresolved information.

Only approved and validated information should be treated as
authoritative source context for downstream processing.

---

## Traceability

BlueprintIQ should maintain traceability between:

Validated Requirement
→ Required Business Data
→ Source Evidence
→ Source Structure
→ Data Element
→ Key / Relationship
→ Source Feasibility
→ Data Model Element

This traceability should allow users to understand how business
requirements are supported by available source data.

It should also allow BlueprintIQ to identify downstream impact when
source information changes.

---

## Downstream Impact

Source System Analysis provides a foundational input to the Data Model
Review phase.

Source findings may affect:

- Data requirements
- Data model design
- Fact design
- Dimension design
- Grain
- Relationships
- Historical design
- Data model validation
- STTM generation
- STTM validation
- Requirement satisfaction

### Source Change Impact

When source structures, relationships, data availability, or approved
source decisions change, BlueprintIQ should determine which downstream
artifacts may be affected.

Potentially affected artifacts should be identified for review and
revalidation.

BlueprintIQ should not automatically modify the data model or STTM as a
result of a source change.

The affected artifact should be reviewed through the appropriate
downstream phase.

### Unresolved Source Issues

Source issues that remain ambiguous, conflicting, insufficient, or
unresolved should remain visible.

BlueprintIQ should not treat unresolved source information as confirmed
source context.

Where downstream processing continues despite an unresolved source
issue, the issue and associated risk should remain visible.

---

## Final Review

Before Source System Analysis is considered complete, BlueprintIQ should
verify that:

- Relevant source systems have been identified
- Source environment and availability have been considered where
  applicable
- Relevant source structures have been identified
- Important source data elements have been assessed
- Keys and identifiers have been evaluated where evidence is available
- Relevant source relationships have been assessed
- Source data characteristics have been considered where actual source
  data is available
- Source granularity has been assessed
- Business meaning of relevant source data is understood
- Source coverage for validated business requirements has been assessed
- Source limitations have been identified
- Conflicting source evidence has been preserved and identified
- Manual and automated source analysis can contribute to a common source
  context
- Findings are supported by traceable source evidence
- Inferred information is clearly identified
- Clarification is requested where source evidence is insufficient
- User decisions are captured separately from original source evidence
- Approved decisions are versioned and traceable
- Unresolved material issues are not treated as confirmed information
- Potential downstream impacts are identified
- Required revalidation has been completed
- Required user decisions have been concluded
- Any accepted exceptions have been explicitly recorded
- The final assessment has been reviewed and approved by the user
- The approved Final Source Context has been versioned and locked

The final output of Source System Analysis should provide a clear and
traceable **Final Source Context** that can be used during the Data Model
Review phase.

The Final Source Context should be considered together with the
**Final Validated Business Context** when evaluating the proposed data
model.