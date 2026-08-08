# Dimensional Modeling Principles

This document outlines the core dimensional modeling principles adopted by the organization. These principles act as the baseline standard for evaluating and designing Data Engineering solutions within BlueprintIQ.

## 1. Data Modeling Abstraction Levels

### Conceptual Data Model (CDM) Principles
- Focus strictly on business concepts and rules, completely independent of technology.
- Identify major business entities and their high-level relationships.
- Use business terminology exclusively.

### Logical Data Model (LDM) Principles
- Expand the CDM by adding logical attributes, business keys, and defining the logical grain.
- Document logical hierarchies and cardinalities.
- Remain independent of specific database technology, but begin aligning with source system realities.

### Physical Data Model (PDM) Principles
- Translate the LDM into a technology-specific schema optimized for analytics.
- Implement surrogate keys, physical data types, foreign key constraints, and slowly changing dimensions (SCDs).
- Incorporate audit columns and performance-oriented structures (e.g., partitions, indexes).

## 2. Core Dimensional Concepts

### Fact vs Dimension Principles
- **Dimensions**: Provide the "who, what, where, when, and why" of a business event. They contain descriptive, textual, and categorical attributes.
- **Facts**: Store the quantitative measurements, metrics, and facts of a business process (the "how much" and "how many").

### Grain Definition
- Always declare the grain before choosing dimensions or facts.
- The grain represents the lowest, most atomic level of detail captured by a business process (e.g., "one row per individual item line on a sales invoice").
- Do not mix grains within a single fact table.

### Business Entity and Relationship Identification
- Entities must represent distinct business concepts (e.g., Customer, Product, Store).
- Relationships must map directly to business processes and rules (e.g., A Customer purchases a Product at a Store).

### Measures and Dimensions
- **Measures** should be additive wherever possible. Semi-additive or non-additive measures require careful documentation.
- **Dimensions** should be conformed across the enterprise to ensure consistency across multiple business processes (Star Schemas).

## 3. Keys and Tracking

### Business Keys
- The natural key assigned by the operational source system.
- Captured in the LDM and stored in the PDM for traceability, but never used as the physical Primary Key in the Data Warehouse.

### Surrogate Keys
- An integer or UUID assigned by the Data Warehouse.
- Shields the Data Warehouse from source system key reassignments, recycling, or type changes.
- Used exclusively for joining Facts to Dimensions.

### Primary and Foreign Key Concepts
- **Dimensions** use a Surrogate Key as the Primary Key.
- **Facts** use a composite Primary Key made of Foreign Keys pointing to the surrounding Dimensions.

### Slowly Changing Dimensions (SCD)
- **SCD Type 1 (Overwrite)**: Overwrite old data with new data. No history is kept. Use for error corrections or non-critical attributes.
- **SCD Type 2 (Add Row)**: Create a new row for each change, using effective start/end dates and a current flag. Use when historical context must be preserved for accurate reporting.
- **SCD Type 3 (Add Column)**: Add a column to track previous and current values. Rarely used, but applicable for specific "before and after" reporting needs.

## 4. Advanced Modeling

### Hierarchies
- **Fixed-depth hierarchies** (e.g., Country -> State -> City) should be flattened into a single dimension table.
- **Variable-depth hierarchies** (e.g., Employee Org Chart) may require a bridge table or specialized hierarchy traversal structures depending on the target database capabilities.

### Transaction and Event Modeling
- **Transaction Facts**: Record an event at a point in time (e.g., a sale).
- **Periodic Snapshot Facts**: Record cumulative performance over a standard period (e.g., monthly account balance).
- **Accumulating Snapshot Facts**: Record multiple milestones of a single workflow/entity (e.g., order lifecycle).

### Master and Reference Data Modeling
- Master data forms the basis of conformed dimensions.
- Reference data (e.g., status codes, country codes) can be modeled as outrigger dimensions or flattened directly into the primary dimension to reduce joins.

### Star Schema Principles
- Design for analytical query performance and simplicity for business users.
- Facts are at the center, surrounded by un-normalized (flattened) dimensions.
- Avoid snowflaking (normalizing dimensions) unless explicitly required to handle massive, rapidly changing hierarchical data that severely impacts performance.
