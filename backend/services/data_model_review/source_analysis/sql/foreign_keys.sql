-- BlueprintIQ SSA SQL Extraction: Foreign Keys
-- Extracts database foreign key constraints, mapping source columns to referenced target columns.
SELECT 
    tc.table_schema AS source_schema,
    tc.table_name AS source_table,
    tc.constraint_name,
    kcu.column_name AS source_column,
    kcu.ordinal_position AS fk_column_seq,
    ccu.table_schema AS target_schema,
    ccu.table_name AS target_table,
    ccu.column_name AS target_column
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND (:schema_name IS NULL OR tc.table_schema = :schema_name)
  AND (:table_name IS NULL OR tc.table_name = :table_name)
ORDER BY tc.table_schema, tc.table_name, tc.constraint_name, kcu.ordinal_position;
