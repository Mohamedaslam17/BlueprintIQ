---
domain: DATA_MODELING
topic: SOURCE_DATA_PROFILING
document_type: ASSESSMENT_STANDARD
version: 1.1
status: APPROVED
---

# Source Data Profiling Assessment

## 1. Purpose

Assess the characteristics, quality, completeness, consistency, and
actual content of source data to determine whether the available data
provides sufficient evidence to support the validated business
requirements and downstream data model design.

Source Data Profiling focuses on what the actual source data
demonstrates.

It is distinct from Source System Analysis, which primarily establishes
the source structures, metadata, relationships, and documented source
context.

Profiling should be performed only when actual source data is available
for analysis.

The assessment should use controlled and read-only analysis of the
available data and should not modify the source system or source data.

The objective is not to declare the source data "good" or "bad", but to
establish evidence about its characteristics, limitations, and ability
to support the required business data.

---

## 2. Assessment Objective

BlueprintIQ should determine whether profiling evidence provides enough
understanding of the actual source data to support:

- Data requirements
- Source feasibility
- Data model design
- Fact and dimension design
- Grain determination
- Key identification
- Relationship understanding
- Historical data requirements
- Data quality assessment
- STTM development and validation
- Requirement satisfaction

BlueprintIQ should identify what the profiling evidence demonstrates
and distinguish between:

- Observed
- Profiled
- Documented
- Inferred
- Ambiguous
- Conflicting
- Missing
- Insufficient

Profiling results must not be treated as business rules or approved
requirements unless they are supported and approved through the
appropriate project decision process.

---

## 3. What to Assess

### 3.1 Profiling Availability

Determine whether actual source data is available for profiling.

The assessment should establish:

- Whether source data is accessible
- Which source structures are available
- Whether the available data is representative of the source
- Whether profiling is based on full data or a sample
- The scope and limitations of the profiling activity

If actual data is not available, BlueprintIQ should not imply that
profiling was completed.

A documented SSA may still be valid when profiling cannot be performed.

---

### 3.2 Table and Structure Profile

Assess the actual data contained within relevant source structures.

The assessment may consider:

- Row counts
- Presence or absence of data
- Data volume characteristics
- Empty or sparsely populated structures
- Relevant source structures identified during SSA

The objective is to understand whether the source structures identified
during Source System Analysis contain usable data.

---

### 3.3 Column and Data Element Profile

Assess the actual characteristics of relevant source data elements.

The assessment should consider:

- Observed data types
- Nullability
- Value population
- Distinct values
- Cardinality
- Value patterns
- Formats
- Length characteristics
- Common or unexpected values

The observed characteristics should be compared with documented source
metadata where applicable.

---

### 3.4 Completeness

Assess the completeness of the available source data.

The assessment should identify:

- Null values
- Blank values
- Missing values
- Partially populated fields
- Structures with limited data
- Data elements with significant missing information

Completeness findings should be considered in relation to the
intended business use.

A field with missing values is not automatically a failure if the
business requirement does not require the field to be populated.

---

### 3.5 Uniqueness and Duplicates

Assess whether relevant data elements demonstrate uniqueness where
uniqueness is expected or potentially required.

The assessment should identify:

- Duplicate values
- Duplicate records
- Potential unique identifiers
- Candidate keys
- Non-unique values in expected key fields
- Unexpected duplication patterns

Profiling evidence should not automatically establish that a field is
a business key.

Business meaning and approved requirements must also be considered.

---

### 3.6 Data Value Distribution

Assess the distribution and characteristics of values within relevant
data elements.

The assessment may identify:

- Common values
- Rare values
- Unexpected values
- Dominant values
- Value frequency patterns
- Potential outliers
- Unexpected categories

The purpose is to understand the actual data population and identify
patterns that may affect data modeling or requirement satisfaction.

---

### 3.7 Data Formats and Patterns

Assess whether values follow consistent and expected formats.

Examples may include:

- Date formats
- Identifier formats
- Code patterns
- Text formats
- Numeric formats
- Standardized versus inconsistent values

The assessment should identify inconsistent patterns that may require
transformation, cleansing, clarification, or business decisions.

---

### 3.8 Range and Temporal Coverage

Assess the observed range, temporal coverage, and freshness of relevant
data.

The assessment may consider:

- Minimum and maximum dates
- Available historical period
- Future-dated records
- Unexpected dates
- Gaps in date coverage
- Data recency
- Last available record date
- Last update or refresh timestamp, where available
- Periods with limited or no data
- Unexpectedly stale data

The observed data coverage and freshness should be compared with the
validated business requirements.

For example, if the business requires five years of history but the
source data demonstrates only two years of available history, the
finding should identify a source limitation rather than automatically
marking the business requirement as invalid.

---

### 3.9 Cardinality

Assess the observed relationship between values within relevant data
elements.

The assessment should consider:

- Number of distinct values
- Repetition patterns
- One-to-one patterns
- One-to-many patterns
- Many-to-many indicators
- Potential foreign-key relationships

Observed cardinality should be treated as evidence rather than an
automatic declaration of business relationships.

---

### 3.10 Keys and Identifiers

Assess actual data characteristics relevant to potential keys and
identifiers.

The assessment may identify:

- Candidate primary keys
- Candidate natural keys
- Candidate business identifiers
- Duplicate identifiers
- Null identifiers
- Composite identifier patterns
- Identifier stability where observable

A field that appears unique during profiling should not automatically
be approved as a business key.

Key decisions should consider source documentation, business meaning,
requirements, and user decisions.

---

### 3.11 Relationship and Referential Evidence

Assess the actual data for evidence supporting relationships between
source structures.

The assessment may identify:

- Matching identifier patterns
- Orphan records
- Unmatched references
- Referential integrity issues
- Unexpected relationship patterns
- Potential parent-child relationships

Observed relationships should be compared with relationships identified
during Source System Analysis.

Differences should be identified for review rather than silently
resolved.

---

### 3.12 Cross-Field Consistency

Assess consistency between related data elements within the same record
or across related records.

The assessment may identify:

- Values that contradict related fields
- Invalid combinations of field values
- Date relationships that are inconsistent
- Status values inconsistent with associated attributes
- Required fields missing when related conditions indicate they should be
  populated
- Business concepts represented inconsistently across related fields

For example:

- A record has a closed status but no close date.
- A start date occurs after an end date.
- A business customer record has no business-related identifier where
  such an identifier is expected.

Cross-field inconsistencies should be treated as profiling findings.

BlueprintIQ should not infer the correct business rule without
supporting evidence or user clarification.

---

### 3.13 Data Quality Characteristics

Identify data quality characteristics that may affect downstream data
engineering.

Examples include:

- Missing values
- Duplicate records
- Invalid values
- Unexpected formats
- Inconsistent codes
- Outliers
- Referential inconsistencies
- Unexpected data types
- Unexpected value ranges
- Inconsistent representations of the same concept

The assessment should distinguish between a source-data quality issue
and a business requirement issue.

---

### 3.14 Source Granularity Evidence

Assess the level of detail represented by the actual source data.

The assessment should determine whether the data provides evidence of:

- Record-level detail
- Transaction-level detail
- Event-level detail
- Periodic or aggregated data
- Snapshot data
- Other observable levels of detail

The observed source granularity should be compared with the required
business granularity.

If the source does not provide the required level of detail, BlueprintIQ
should identify the limitation and its potential downstream impact.

---

### 3.15 Documentation-to-Data Consistency

Compare profiling results with information established during Source
System Analysis.

The assessment should identify cases where:

- Documented data types differ from observed data
- Documented relationships are not supported by observed data
- Documented keys contain duplicates or nulls
- Documented values differ from actual values
- Documented source coverage differs from observed coverage
- Important source characteristics are not reflected in documentation

Differences should be treated as findings requiring assessment and,
where necessary, clarification.

---

### 3.16 Requirement-to-Data Alignment

Assess whether the actual source data provides evidence that the
required business data is available.

The assessment should identify whether required data is:

- Supported by observed source data
- Partially supported
- Not supported
- Unknown

The assessment should consider:

- Required business data
- Relevant source structures
- Relevant source elements
- Actual data population
- Data completeness
- Data granularity
- Historical coverage
- Data quality limitations
- Data freshness where relevant

Profiling should provide evidence for source feasibility but should not
replace business requirement validation.

---

## 4. Profiling Scope and Approach

BlueprintIQ should clearly establish the scope of each profiling
assessment.

The profiling scope should identify:

- Source system
- Database or source environment
- Structures profiled
- Data elements profiled
- Profiling period, where applicable
- Full data versus sample
- Profiling execution date
- Relevant filters or restrictions
- Known profiling limitations

Profiling should use controlled, read-only analysis.

For large source systems, profiling may be performed progressively or on
representative samples where full profiling is impractical.

The profiling approach must not imply that unprofiled data has been
validated.

BlueprintIQ should preserve the distinction between:

- Source metadata
- Documented source information
- Actual observed data
- Profiling results
- Inferred conclusions
- Approved business decisions

---

## 5. Evidence to Consider

BlueprintIQ should consider available evidence from:

- Actual source data
- Source database metadata
- Source System Analysis
- Data dictionaries
- Source documentation
- Data samples
- Profiling results
- Data quality results
- Source relationships
- Validated business requirements
- Approved business decisions
- Existing source mappings
- Other approved project artifacts

Evidence should be evaluated in context.

Profiling results should be connected to the relevant source structure,
data element, requirement, or business concept where possible.

---

## 6. Evidence Classification

### OBSERVED

The information is directly observed from the available source data.

### PROFILED

The information is derived through systematic analysis of the
available source data.

### DOCUMENTED

The information is stated in approved source documentation or metadata.

### INFERRED

The information is not directly established but can be reasonably
derived from available evidence.

Inferred information must be clearly identified and must not
automatically become an approved source characteristic or business
rule.

### AMBIGUOUS

The profiling evidence can reasonably support more than one
interpretation.

### CONFLICTING

Different evidence sources provide materially different or
contradictory information.

### MISSING

Required profiling evidence is not available.

### INSUFFICIENT

Some evidence exists, but it is not sufficient to establish a reliable
conclusion.

---

## 7. Assessment Criteria

### COMPLETED

Sufficient profiling evidence exists to establish the relevant
characteristics of the source data and support downstream analysis, and
no material unresolved finding prevents the assessment from being
concluded.

### PARTIAL

Meaningful profiling evidence is available, but one or more important
areas are incomplete, limited, or require clarification.

### INSUFFICIENT

Available profiling evidence is not sufficient to establish the source
data characteristics required for downstream analysis.

### CONFLICTING

Material differences or contradictions exist between profiling evidence,
source documentation, or other approved project information that
prevent a reliable interpretation.

---

## 8. Common Issues

BlueprintIQ should identify issues such as:

- Source data is not available for profiling
- Profiling scope is incomplete
- Relevant structures contain no usable data
- Important data elements are largely unpopulated
- Significant null or blank values exist
- Unexpected duplicate records exist
- Potential keys are not unique
- Identifier values are missing
- Unexpected data formats are present
- Data values are inconsistent
- Unexpected value ranges exist
- Historical coverage is insufficient
- Data contains gaps in expected periods
- Data is unexpectedly stale
- Source relationships are not supported by actual data
- Referential inconsistencies are present
- Cross-field values are inconsistent
- Observed granularity does not support the required business use
- Actual data differs from documented source information
- Required business data is only partially available
- Profiling evidence is insufficient to determine source feasibility
- Profiling results are based on limited or non-representative data

---

## 9. Profiling Limitations

BlueprintIQ should explicitly identify limitations that may affect the
interpretation of profiling results.

Examples include:

- Profiling performed on a sample rather than the complete dataset
- Limited source access
- Limited historical data availability
- Restricted source environments
- Filters applied during profiling
- Incomplete source structures
- Recently loaded or incomplete data
- Data that may not represent normal production conditions
- Profiling performed at a limited point in time

A profiling result should not be presented as a universal statement
about the source when the available evidence does not support that
conclusion.

For example, if a sample appears to contain unique values, BlueprintIQ
should not automatically conclude that the field is globally unique.

Profiling limitations should be retained as part of the assessment
evidence.

---

## 10. Clarification Required

BlueprintIQ should identify when user clarification or a project
decision is required.

Clarification may be required when:

- Profiling results conflict with source documentation
- A potential key is not consistently unique
- Source granularity is unclear
- Historical coverage does not satisfy the requirement
- Data freshness does not satisfy the requirement
- Data values have multiple reasonable interpretations
- A source field appears to represent multiple business concepts
- Unexpected values affect requirement interpretation
- Cross-field inconsistencies require business interpretation
- Source relationships are unclear
- Data quality issues may affect the proposed data model
- Profiling evidence is insufficient to determine source feasibility
- The business meaning of an observed data pattern cannot be reliably
  determined

BlueprintIQ should not invent explanations for unexpected data
characteristics.

Where appropriate, BlueprintIQ may recommend a possible interpretation,
but the user must be able to review, clarify, correct, or reject it.

---

## 11. User Clarification and Decision

When a user provides clarification or correction in natural language,
BlueprintIQ should capture the clarification separately from the
original profiling evidence.

The original source data and profiling evidence must remain unchanged.

The clarification should capture:

- Original finding
- Profiling evidence
- Evidence location or source reference
- User clarification
- Interpreted clarification
- Affected source structure or data element
- Affected requirement or business concept
- Final decision
- Decision status
- Version
- User and timestamp

### Natural Language Clarification

Users should be able to provide profiling clarification in natural
language.

BlueprintIQ should interpret the user's input into a structured
clarification or decision without modifying the original profiling
evidence.

The interpreted clarification should be presented to the user for
confirmation when interpretation is required.

BlueprintIQ must not treat its interpretation as an approved decision
until the user confirms it.

### Approved Decision

Once approved, the decision becomes part of the validated project
context.

It should:

- Remain linked to the original profiling evidence
- Be included in source traceability
- Be available to downstream modeling
- Remain versioned and auditable
- Be considered during model validation

---

## 12. Reassessment and Versioning

Profiling results may change when:

- New source data becomes available
- Source structures change
- Historical data is loaded
- Data quality issues are corrected
- Business requirements change
- User clarification changes the interpretation
- A new profiling scope is executed

Previously approved profiling findings must not be silently
overwritten.

Changes should create a new version while retaining the previous
version for traceability.

Where a profiling change affects downstream artifacts, BlueprintIQ
should identify the impacted:

- Requirements
- Data requirements
- Source feasibility decisions
- Data model elements
- STTMs
- Requirement satisfaction results

Affected downstream artifacts should be identified for revalidation.

### Reassessment

Profiling should be reassessed when a material change to the source
data, profiling scope, approved interpretation, or related requirement
may affect a previously validated conclusion.

The new assessment should remain traceable to the previous version.

---

## 13. Phase Completion and Approval

Source Data Profiling must not be considered complete solely because
the profiling process has finished or profiling results have been
generated.

BlueprintIQ should determine whether any findings require:

- User clarification
- User decision
- Additional profiling
- Additional evidence
- Reassessment
- Downstream revalidation

Material ambiguities, conflicts, uncertainties, and decisions that
affect downstream analysis must be resolved or formally accepted before
the assessment can be concluded.

### Phase Status

The overall Source Data Profiling phase status should be maintained
separately from individual profiling finding statuses.

The phase may use the following statuses:

### IN_PROGRESS

Profiling is still being performed or required profiling evidence has
not yet been fully evaluated.

### DECISION_REQUIRED

One or more material ambiguities, conflicts, unexpected findings, or
interpretation decisions require user review or clarification.

### REPROFILING_REQUIRED

New data, changed source conditions, changed scope, or a material
clarification requires the affected profiling analysis to be performed
again.

### REVALIDATION_REQUIRED

A clarification, decision, or profiling change has affected a
previously validated conclusion or downstream artifact and the
affected analysis must be reassessed.

### READY_FOR_APPROVAL

Required profiling activities are complete, material findings have
been addressed or formally accepted, and required re-profiling or
revalidation has been completed.

### COMPLETED

The user has approved the final profiling assessment and the resulting
Final Source Data Profile has been locked as the approved version.

---

## Completion Rules

BlueprintIQ must not allow the Source Data Profiling phase to be
concluded while:

- Material profiling ambiguities remain unresolved
- Material conflicts remain unresolved
- Required user decisions are pending
- Required clarification has not been provided
- Required additional profiling has not been completed
- Affected profiling has not been revalidated
- A material source-data change has not been assessed
- Profiling evidence is insufficient where a decision is required for
  downstream modeling
- Required profiling evidence has not been evaluated

Where an issue is determined to be non-material and does not prevent
downstream modeling, it may remain documented as an accepted exception
with an appropriate decision and rationale.

### User Approval

Before the phase is concluded, the user should be able to review:

- Profiling findings
- Profiling evidence
- Profiling scope
- Data quality findings
- Identified limitations
- User clarifications
- BlueprintIQ interpretations
- Final decisions
- Source feasibility implications
- Downstream impacts
- Outstanding accepted exceptions

The user must explicitly approve the final profiling assessment.

Once approved, the resulting Final Source Data Profile is locked as a
versioned project artifact.

The original source data and original profiling evidence remain
unchanged.

---

## 14. Assessment Output

For each relevant profiling finding, BlueprintIQ should capture:

- Profiling assessment area
- Source system
- Source structure
- Data element
- Assessment status
- Finding
- Profiling evidence
- Evidence location or source reference
- Profiling scope
- Evidence classification
- Interpretation
- Confidence
- Issue severity, where applicable
- Profiling limitation, where applicable
- Clarification required
- User clarification
- Interpreted clarification
- Final decision
- Decision status
- Version
- Downstream impact

### Final Source Data Profile

The completed Source Data Profiling assessment should produce a
**Final Source Data Profile** containing the validated understanding
of the actual source data characteristics.

The Final Source Data Profile should summarize, where applicable:

- Data availability
- Data completeness
- Data uniqueness
- Data distributions
- Data formats
- Data ranges
- Temporal coverage
- Data freshness
- Cardinality
- Key evidence
- Relationship evidence
- Cross-field consistency
- Data quality characteristics
- Source granularity
- Source limitations
- Requirement-to-data alignment
- Approved profiling decisions
- Accepted exceptions, where applicable

Only approved and validated conclusions should be treated as
authoritative profiling context for downstream processing.

---

## 15. Traceability

BlueprintIQ should maintain traceability between:

Validated Requirement
→ Required Business Data
→ Source Evidence
→ Source Structure
→ Data Element
→ Profiling Evidence
→ Finding
→ Clarification
→ Decision
→ Source Feasibility
→ Data Model Element

This traceability should allow users to understand how actual source
data supports or limits the validated business requirements.

It should also allow BlueprintIQ to identify downstream impact when
profiling findings or approved decisions change.

---

## 16. Downstream Impact

Source Data Profiling provides evidence that supports subsequent data
modeling activities.

Profiling findings may affect:

- Data requirements
- Source feasibility
- Grain determination
- Fact design
- Dimension design
- Key selection
- Relationship design
- Historical design
- Data quality handling
- Transformation requirements
- STTM development
- Requirement satisfaction

The profiling assessment should not independently approve the data
model.

Its validated findings should contribute to the overall source context
used during Data Model Review.

The **Final Source Data Profile**, together with the **Final Source
Context** and **Final Validated Business Context**, provides evidence
for data model design and validation.

### Profiling Change Impact

When a material profiling finding or approved profiling decision
changes, BlueprintIQ should determine which downstream artifacts may be
affected.

Potentially affected artifacts should be identified for review and
revalidation.

BlueprintIQ should not automatically modify the data model or STTM as a
result of a profiling change.

The affected artifact should be reviewed through the appropriate
downstream phase.

### Unresolved Profiling Issues

Profiling issues that remain ambiguous, conflicting, insufficient, or
unresolved should remain visible.

BlueprintIQ should not treat unresolved profiling conclusions as
confirmed source characteristics.

Where downstream processing continues despite an unresolved profiling
issue, the issue and associated risk should remain visible.

---

## 17. Final Review

Before Source Data Profiling is considered complete, BlueprintIQ should
verify that:

- Profiling scope is clearly established
- Actual data availability is documented
- Profiling evidence is distinguished from documentation
- Relevant data characteristics have been assessed
- Data completeness has been considered
- Uniqueness and duplicate patterns have been assessed where relevant
- Data formats and value patterns have been considered
- Temporal coverage and freshness have been assessed where relevant
- Source granularity has been assessed
- Relationship and key evidence has been considered
- Cross-field consistency has been considered where relevant
- Documentation-to-data inconsistencies have been identified
- Requirement-to-data alignment has been assessed
- Profiling limitations are documented
- Ambiguities and conflicts are identified
- Required user clarifications are captured
- User interpretations are not treated as approved until confirmed
- Approved decisions are versioned
- Downstream impacts are identified
- Required additional profiling has been completed
- Required revalidation has been completed
- Required user decisions have been concluded
- Any accepted exceptions have been explicitly recorded
- The final assessment has been reviewed and approved by the user
- The approved Final Source Data Profile has been versioned and locked

The final outcome should provide a reliable and traceable understanding
of what the actual source data demonstrates.

The validated profiling outcome contributes to the **Final Source Data
Profile** and supports the subsequent **Data Model Review**.

The Final Source Data Profile should be considered together with the
**Final Source Context** and **Final Validated Business Context** when
evaluating the proposed data model.