-- BlueprintIQ SSA SQL Extraction: Primary Keys & Identifiers
-- Extracts primary key constraint metadata, preserving exact column ordering for composite primary keys.
SELECT 
    tc.table_schema AS schema_name,
    tc.table_name,
    tc.constraint_name,
    kcu.column_name,
    kcu.ordinal_position AS key_seq
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
WHERE tc.constraint_type = 'PRIMARY KEY'
  AND (:schema_name IS NULL OR tc.table_schema = :schema_name)
  AND (:table_name IS NULL OR tc.table_name = :table_name)
ORDER BY tc.table_schema, tc.table_name, kcu.ordinal_position;
