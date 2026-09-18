-- BlueprintIQ SSA SQL Extraction: Views
-- Discovers views, their schemas, and view definitions.
SELECT 
    table_schema AS schema_name,
    table_name AS view_name,
    view_definition,
    is_updatable,
    is_insertable_into
FROM information_schema.views
WHERE (:schema_name IS NULL OR table_schema = :schema_name)
  AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name;
