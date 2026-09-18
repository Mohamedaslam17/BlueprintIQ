-- BlueprintIQ SSA SQL Extraction: Tables & Structures
-- Extracts tables and structures within specified schemas, including estimated row count and relation size.
SELECT 
    t.table_schema AS schema_name,
    t.table_name,
    CASE 
        WHEN t.table_type = 'VIEW' THEN 'VIEW'
        WHEN t.table_type = 'FOREIGN' THEN 'FOREIGN TABLE'
        ELSE 'BASE TABLE'
    END AS table_type,
    COALESCE(c.reltuples::BIGINT, 0) AS estimated_rows,
    COALESCE(pg_total_relation_size(quote_ident(t.table_schema) || '.' || quote_ident(t.table_name)), 0) AS total_bytes,
    pg_size_pretty(COALESCE(pg_total_relation_size(quote_ident(t.table_schema) || '.' || quote_ident(t.table_name)), 0)) AS pretty_size
FROM information_schema.tables t
LEFT JOIN pg_class c 
    ON c.relname = t.table_name 
   AND c.relnamespace = (SELECT oid FROM pg_namespace WHERE nspname = t.table_schema)
WHERE (:schema_name IS NULL OR t.table_schema = :schema_name)
  AND t.table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY t.table_schema, t.table_name;
