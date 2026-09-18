---
domain: BUSINESS_ANALYSIS
topic: BUSINESS_UNDERSTANDING
document_type: ASSESSMENT_STANDARD
version: 1.0
status: APPROVED
---

# Business Understanding Assessment

## Purpose

Assess whether the Business Requirement Document (BRD) provides
sufficient and consistent information to understand the business
context, business problem, objectives, scope, processes, and important
business concepts relevant to the proposed solution.

The assessment must consider the complete document and must not depend
on specific section headings, document structure, or a predefined BRD
template.

The objective is not only to determine whether information exists, but
whether the available information is sufficiently clear and meaningful
for understanding the business and supporting downstream requirement
and data analysis.

---

## Assessment Objective

BlueprintIQ should determine whether the BRD provides enough information
to establish a reliable understanding of:

- Why the initiative is required
- What business problem or need is being addressed
- What the business intends to achieve
- What business processes are involved
- What is within the scope of the initiative
- What important business concepts and entities are involved
- How the requirements relate to the business context
- Whether the information is sufficiently clear and consistent to
  support further analysis

BlueprintIQ should distinguish between information that is:

- Clearly stated
- Reasonably inferred
- Ambiguous
- Contradictory
- Missing
- Insufficiently defined

Inferred information must not automatically be treated as an approved
business requirement.

---

## What to Assess

### 1. Business Context

Determine whether the BRD provides sufficient context to understand
the business situation that led to the initiative.

The assessment should identify:

- The business area involved
- The current business situation
- The business need or opportunity
- The reason the initiative is being undertaken
- Relevant background information

The context should be sufficient for a reader to understand the
initiative without relying heavily on assumptions outside the document.

---

### 2. Business Problem or Need

Determine whether the underlying business problem, need, or opportunity
is clearly described.

The assessment should determine whether the document explains:

- What problem currently exists
- What business need must be addressed
- Why the current situation is insufficient
- What business impact the problem has, where stated

A proposed technical solution alone should not be considered sufficient
evidence of the underlying business problem.

For example:

> "Build a centralized sales data warehouse."

describes a proposed solution, but does not by itself explain why the
business requires it.

---

### 3. Business Objective

Determine whether the document clearly communicates what the business
intends to achieve.

The objective should describe the expected business outcome or
improvement rather than only describing a technical implementation.

For example:

> "Improve visibility into regional sales performance."

provides business objective information.

If the BRD only describes technical deliverables without establishing
the intended business outcome, the assessment should identify this as a
gap or clarification requirement.

---

### 4. Business Processes

Identify the business processes relevant to the initiative.

Determine whether the document provides enough information to understand
the major business activities, events, or workflows involved.

Process information may appear in:

- Narrative descriptions
- Requirements
- Use cases
- User stories
- Business scenarios
- Process flows
- Diagrams
- Examples
- Business rules

A formal process diagram or a section titled "Business Processes" is not
required if the process can be understood from other parts of the
document.

---

### 5. Business Scope

Determine what business areas, processes, capabilities, or activities
are included within the initiative.

Also identify important exclusions when they are explicitly stated or
necessary to understand the scope.

The assessment should determine whether:

- The scope is understandable
- Requirements are consistent with the stated scope
- Important scope boundaries are clear
- Statements outside the stated scope are identified

The absence of an "In Scope" or "Out of Scope" heading should not
automatically be considered a deficiency.

---

### 6. Business Concepts and Entities

Identify important business concepts and entities referenced throughout
the document.

Examples may include:

- Customer
- Product
- Order
- Account
- Employee
- Store
- Transaction

Determine whether these concepts are sufficiently described or
understood within the business context.

BlueprintIQ should identify important entities even when they are not
presented under a dedicated "Business Entities" section.

Undefined or inconsistently used business concepts should be identified
as potential issues.

---

### 7. Relationship Between Business Context and Requirements

Determine whether the requirements can be understood in relation to the
business problem, objectives, processes, and scope.

BlueprintIQ should identify requirements that:

- Do not appear to support the stated business objective
- Cannot be understood in their business context
- Appear inconsistent with the stated scope
- Introduce concepts that are not otherwise explained
- Appear to contradict other business statements

The assessment should not assume that a requirement is valid simply
because it is present in the BRD.

---

## Evidence to Consider

BlueprintIQ should consider evidence from the entire BRD, including:

- Narrative descriptions
- Requirements
- Business rules
- Use cases
- User stories
- Business scenarios
- Process descriptions
- Examples
- Tables
- Diagrams
- Definitions
- Notes
- Appendices
- Other supporting content contained within the document

Evidence should be evaluated in context.

The same concept may be described in multiple locations, and BlueprintIQ
should consider those references together when establishing business
understanding.

The absence of a specific heading must not be treated as evidence that
the information is missing.

---

## Evidence Classification

### EXPLICIT

The information is directly and clearly stated in the BRD.

### INFERRED

The information is not directly stated but can be reasonably derived
from multiple consistent statements.

Inferred information must be clearly identified as an inference and must
not automatically become an approved requirement or business rule.

### AMBIGUOUS

The information is present but can reasonably be interpreted in more
than one way.

### CONFLICTING

Different parts of the BRD provide materially different or contradictory
information.

### MISSING

The information required for understanding the business is not found in
the available document.

### INSUFFICIENT

Related information exists, but it is not detailed or clear enough to
establish a reliable understanding.

---

## Assessment Criteria

### COMPLETED

Sufficient and consistent evidence exists to establish a clear
understanding of the relevant business context, problem, objectives,
processes, scope, and business concepts.

### PARTIAL

Meaningful business information is available, but one or more important
areas are incomplete, unclear, or require clarification.

### INSUFFICIENT

The BRD does not provide enough reliable information to establish the
business understanding required for downstream analysis.

### CONFLICTING

Material contradictions exist within the BRD that prevent a consistent
understanding of the business.

---

## Common Issues

BlueprintIQ should identify issues such as:

- Business context is unclear
- Business problem is not sufficiently explained
- Business objective is unclear
- Proposed solution is described without sufficient business rationale
- Business process is incomplete or unclear
- Scope cannot be reliably determined
- Important business concepts are undefined
- Business terminology is used inconsistently
- Requirements cannot be understood in their business context
- Requirements appear inconsistent with the stated business scope
- Different parts of the BRD describe the same business concept
  differently
- Important information is only implied and requires confirmation
- Contradictory statements prevent a consistent interpretation

---

## Clarification Required

BlueprintIQ should identify when user clarification is required.

Clarification should be requested when:

- Multiple reasonable interpretations exist
- A critical business concept is unclear
- The business objective is unclear
- Requirements conflict with each other
- The requirement conflicts with the stated business scope
- The business process cannot be understood sufficiently
- A business term has different meanings in different parts of the BRD
- Important information is implied but cannot be reliably determined
- The available evidence is insufficient to make a reliable interpretation

BlueprintIQ should not resolve material ambiguity or contradiction by
inventing information.

Where appropriate, BlueprintIQ may provide a recommended
interpretation, but the user must be able to review, clarify, correct,
or reject that interpretation.

---

## User Clarification and Decision

When a user provides clarification or correction in natural language,
the clarification should be captured separately from the original BRD
content.

The original BRD statement must remain unchanged.

The clarification should capture:

- Original finding
- Original BRD evidence
- User clarification
- Interpreted clarification
- Affected requirement or business concept
- Final decision
- Decision status
- Version
- User and timestamp

The interpreted clarification should be presented to the user for
confirmation where interpretation is required.

An approved clarification or decision becomes part of the project's
validated business context and should be carried forward to subsequent
phases.

---

## Reassessment and Versioning

A user must be able to reopen and edit a previously reviewed finding or
decision when new information becomes available.

Approved content must not be silently overwritten.

Changes should create a new version and retain the previous version for
traceability.

If a change affects downstream requirements, source analysis, data
modeling, or mappings, the affected downstream artifacts should be
identified for revalidation.

---

## Assessment Output

For each relevant finding, BlueprintIQ should capture:

- Assessment area
- Status
- Finding
- Evidence
- Evidence location, where available
- Interpretation
- Evidence classification
- Confidence
- Issue severity, where applicable
- Clarification required
- User clarification, where provided
- Final decision, where approved
- Version
- Downstream impact

---

## Downstream Impact

Business understanding is foundational to the subsequent phases of
BlueprintIQ.

Unresolved issues may affect:

- Requirement validation
- Business rule identification
- Data requirements
- Source System Analysis
- Data model design
- STTM validation
- Requirement satisfaction

The validated outcome of Business Understanding should contribute to the
**Final Validated Business Context**.

The Final Validated Business Context becomes the authoritative business
input for the **Data Model Review** phase.