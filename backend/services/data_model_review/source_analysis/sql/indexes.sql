-- BlueprintIQ SSA SQL Extraction: Table Indexes
-- Discovers table indexes, uniqueness properties, and indexed column definitions.
SELECT 
    schemaname AS schema_name,
    tablename AS table_name,
    indexname AS index_name,
    indexdef AS index_definition,
    CASE 
        WHEN indexdef LIKE 'CREATE UNIQUE INDEX%' THEN TRUE
        ELSE FALSE 
    END AS is_unique
FROM pg_indexes
WHERE (:schema_name IS NULL OR schemaname = :schema_name)
  AND (:table_name IS NULL OR tablename = :table_name)
  AND schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY schemaname, tablename, indexname;
