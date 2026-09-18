-- BlueprintIQ SSA SQL Extraction: Table Metadata & Operational Stats
-- Extracts table comments, row counts, total bytes, and operational statistics.
SELECT 
    schemaname AS schema_name,
    relname AS table_name,
    COALESCE(n_live_tup, 0) AS live_tuples,
    COALESCE(n_dead_tup, 0) AS dead_tuples,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze,
    obj_description((quote_ident(schemaname) || '.' || quote_ident(relname))::regclass, 'pg_class') AS table_comment
FROM pg_stat_user_tables
WHERE (:schema_name IS NULL OR schemaname = :schema_name)
  AND (:table_name IS NULL OR relname = :table_name)
ORDER BY schemaname, relname;
