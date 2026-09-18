-- BlueprintIQ SSA SQL Extraction: Explicit Inter-Table Relationships
-- Extracts catalog-defined foreign key relationships across tables.
SELECT 
    tc.constraint_name,
    tc.table_schema AS from_schema,
    tc.table_name AS from_table,
    kcu.column_name AS from_column,
    ccu.table_schema AS to_schema,
    ccu.table_name AS to_table,
    ccu.column_name AS to_column,
    'OBSERVED' AS relationship_evidence_type,
    'FOREIGN_KEY_CONSTRAINT' AS relationship_type
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND (:schema_name IS NULL OR tc.table_schema = :schema_name)
ORDER BY tc.table_name, kcu.column_name;
