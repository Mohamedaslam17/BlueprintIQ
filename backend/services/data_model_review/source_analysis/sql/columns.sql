-- BlueprintIQ SSA SQL Extraction: Source Columns & Data Elements
-- Extracts column-level data element definitions, types, nullability, positions, and defaults.
SELECT 
    c.table_schema AS schema_name,
    c.table_name,
    c.column_name,
    c.ordinal_position,
    c.data_type,
    c.udt_name,
    c.character_maximum_length AS max_length,
    c.numeric_precision,
    c.numeric_scale,
    CASE 
        WHEN UPPER(c.is_nullable) = 'YES' THEN TRUE 
        ELSE FALSE 
    END AS is_nullable,
    c.column_default
FROM information_schema.columns c
WHERE (:schema_name IS NULL OR c.table_schema = :schema_name)
  AND (:table_name IS NULL OR c.table_name = :table_name)
  AND c.table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY c.table_schema, c.table_name, c.ordinal_position;
