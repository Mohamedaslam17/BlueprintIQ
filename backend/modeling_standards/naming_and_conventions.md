# Naming and Conventions

This document outlines the standard naming conventions to be applied across all Physical Data Models (PDM) generated or evaluated by BlueprintIQ. Strict adherence to these conventions ensures consistency, readability, and maintainability across the data platform.

## 1. General Principles
- Use lowercase letters exclusively.
- Use underscores (`_`) to separate words (snake_case).
- Avoid abbreviations unless they are widely recognized standard industry terms (e.g., `id`, `usd`, `qty`).
- Ensure names are descriptive but concise.

## 2. Table Naming

Tables must be prefixed according to their architectural role in the dimensional model.

- **Dimensions**: Prefix with `dim_`
  - *Format*: `dim_<entity>`
  - *Example*: `dim_customer`, `dim_product`, `dim_airport`
- **Facts**: Prefix with `fct_`
  - *Format*: `fct_<business_process>`
  - *Example*: `fct_sales`, `fct_interline_billing`, `fct_inventory_snapshot`
- **Bridge Tables**: Prefix with `brg_`
  - *Format*: `brg_<relationship>`
  - *Example*: `brg_customer_account`

## 3. Column Naming

Column names must clearly describe the attribute or measure they contain.

- **Standard Attributes**: Use descriptive snake_case.
  - *Example*: `first_name`, `booking_status`, `airport_name`
- **Flags/Booleans**: Prefix with `is_`, `has_`, or `flag_`.
  - *Example*: `is_active`, `has_loyalty`, `flag_international`
- **Amounts/Metrics**: Suffix with `_amt`, `_qty`, `_pct`, or `_val`.
  - *Example*: `sales_amt`, `ticket_qty`, `discount_pct`

## 4. Key Naming

Strict conventions apply to all keys to immediately identify their purpose in the schema.

- **Surrogate Keys (Primary Key in Dimensions)**:
  - *Format*: `<entity>_sk`
  - *Example*: `customer_sk`, `product_sk`
- **Business Keys (Natural Key from Source)**:
  - *Format*: `<entity>_bk` or use the exact operational name if standard (e.g., `ticket_number`).
  - *Example*: `customer_bk`, `airport_code`
- **Foreign Keys (In Fact Tables)**:
  - *Format*: Must exactly match the Surrogate Key name of the referenced dimension.
  - *Example*: `customer_sk`, `airport_sk`
  - *Role-Playing Exception*: Prefix with the role. *Example*: `origin_airport_sk`, `destination_airport_sk`

## 5. Date and Time Naming

Dates and times must be clearly distinguishable.

- **Date Columns (YYYY-MM-DD)**: Suffix with `_date`.
  - *Example*: `sale_date`, `flight_date`
- **Timestamp Columns (YYYY-MM-DD HH:MM:SS)**: Suffix with `_ts` or `_timestamp`.
  - *Example*: `transaction_ts`, `departure_timestamp`
- **Date Dimension Foreign Keys**: Suffix with `_date_sk`.
  - *Example*: `sale_date_sk`, `invoice_date_sk`

## 6. Slowly Changing Dimension (SCD) Naming

For SCD Type 2 dimensions, standard control columns must be included to track history.

- **Effective Start Date**: `effective_start_date`
- **Effective End Date**: `effective_end_date`
- **Current Row Indicator**: `is_current` (Boolean or 'Y'/'N')
- **Version Number** (Optional): `version_num`

## 7. Audit Column Naming

Every table (Fact and Dimension) must include standard audit columns to track ETL operations and data lineage.

- **Insert Timestamp**: `etl_insert_ts` (When the row was first written to the data warehouse)
- **Update Timestamp**: `etl_update_ts` (When the row was last updated in the data warehouse)
- **Batch/Run ID**: `etl_batch_id` (Identifier linking to the ETL pipeline run)
- **Source System Identifier**: `source_system_cd` (Code identifying the originating source system, critical for multi-source integrations)
