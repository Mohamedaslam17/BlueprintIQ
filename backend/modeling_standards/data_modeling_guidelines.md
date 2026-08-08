# Data Modeling Guidelines

This document defines the structured workflow and guidelines for progressing a data modeling effort from the initial Business Requirements Document (BRD) through to the Physical Data Model (PDM) within BlueprintIQ.

## 1. Modeling Workflow Progression

The organization follows a strict progression for data modeling to ensure analytical models are both business-driven and technically sound:

**BRD → CDM → SSA → LDM → PDM**

1. **BRD (Business Requirements Document)**: The definitive source of truth for business understanding.
2. **CDM (Conceptual Data Model)**: Derived purely from the BRD.
3. **SSA (Source System Analysis)**: The definitive source of truth for operational source-system structure, quality, and availability.
4. **LDM (Logical Data Model)**: Merges the business requirements (BRD/CDM) with the reality of the source data (SSA).
5. **PDM (Physical Data Model)**: The final technical implementation specification tailored for the target data warehouse.

## 2. Conceptual Data Model (CDM)

**Focus:** The CDM captures the core business concepts, independent of source systems or technical constraints.

**Information Belonging at the CDM Level:**
- **Business Concepts**: High-level domains of data.
- **Major Business Entities**: The "Who, What, Where" of the business (e.g., Customer, Product, Location).
- **Business Relationships**: How entities interact in the real world (e.g., Customer places Order).
- **Business-Level Understanding**: The conceptual grain of the business processes being measured.

*Guideline: The BRD is the primary and sole source for CDM generation.*

## 3. Logical Data Model (LDM)

**Focus:** The LDM translates the CDM into structured entities and attributes while aligning the business view with the reality discovered during Source System Analysis (SSA).

**Information Belonging at the LDM Level:**
- **Entities**: Defined logical dimensions and facts.
- **Attributes**: The exhaustive list of descriptive fields and measurable metrics.
- **Relationships**: Logical cardinality between dimensions and facts.
- **Business Keys**: The natural identifiers used by the operational systems (identified via the SSA).
- **Logical Grain**: The precise, atomic definition of a single row in a fact or dimension.
- **Hierarchies**: Logical mapping of parent-child relationships (e.g., Region -> Country -> City).
- **Source-to-Business Alignment**: How the logical attributes map conceptually back to the business requirements.

*Guideline: The LDM is where the BRD and the SSA meet. If the SSA reveals that a required business entity does not exist in the source, the LDM must document this gap.*

## 4. Physical Data Model (PDM)

**Focus:** The PDM is the precise, database-specific blueprint used by Data Engineers to build the data warehouse.

**Information Belonging at the PDM Level:**
- **Physical Tables**: Actual table names adhering to naming conventions.
- **Columns**: Exact column names.
- **Data Types**: Database-specific data types (e.g., `VARCHAR(255)`, `DECIMAL(18,2)`).
- **Primary Keys**: Definition of physical PK constraints.
- **Foreign Keys**: Definition of relationships and referential integrity constraints.
- **Surrogate Keys**: Implementation of DW-generated integer or hash keys.
- **Fact/Dimension Implementation**: Explicit tagging of table roles.
- **SCD Implementation**: Strategy definitions for historical tracking (Type 1, Type 2, Type 3 columns).
- **Audit Columns**: Metadata columns for ETL tracking (e.g., `insert_timestamp`, `batch_id`).
- **Physical Grain**: The final implemented grain of the table.
- **Implementation Considerations**: Indexing, partitioning, and distribution strategies.

## 5. The Role of the SSA in Modeling

While the **BRD** dictates *what* the business needs, the **SSA** dictates *how* (or if) those needs can be met. 

- **Influence on LDM**: The SSA grounds the LDM in reality. It identifies the true Business Keys, exposes data quality constraints, and confirms if the logical grain requested by the business is actually supported by the source transactional data.
- **Influence on PDM**: The SSA directly informs the PDM's data types (to prevent truncation), nullability constraints, and historical tracking strategies (e.g., if a source table lacks a last-updated timestamp, the PDM/ETL strategy must account for this via full-comparisons).
