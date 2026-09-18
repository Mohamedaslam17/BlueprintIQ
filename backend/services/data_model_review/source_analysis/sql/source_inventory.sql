-- BlueprintIQ SSA SQL Extraction: Source Environment & Overall Inventory
-- Gathers system identification, database engine version, active database name, current user, and aggregate catalog metrics.
SELECT 
    current_database() AS database_name,
    current_user AS session_user,
    version() AS database_version,
    (SELECT COUNT(*) FROM information_schema.schemata 
     WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast', 'auth', 'storage', 'vault', 'extensions')
       AND schema_name NOT LIKE 'pg_temp_%' 
       AND schema_name NOT LIKE 'pg_toast_temp_%') AS schemas_count,
    (SELECT COUNT(*) FROM information_schema.tables 
     WHERE table_type = 'BASE TABLE' 
       AND table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast', 'auth', 'storage', 'vault', 'extensions')
       AND table_schema NOT LIKE 'pg_temp_%') AS tables_count,
    (SELECT COUNT(*) FROM information_schema.views 
     WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast', 'auth', 'storage', 'vault', 'extensions')
       AND table_schema NOT LIKE 'pg_temp_%') AS views_count,
    (SELECT COUNT(*) FROM information_schema.columns 
     WHERE table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast', 'auth', 'storage', 'vault', 'extensions')
       AND table_schema NOT LIKE 'pg_temp_%') AS columns_count,
    (SELECT COUNT(*) FROM information_schema.table_constraints 
     WHERE constraint_type = 'FOREIGN KEY' 
       AND table_schema NOT IN ('pg_catalog', 'information_schema', 'pg_toast', 'auth', 'storage', 'vault', 'extensions')
       AND table_schema NOT LIKE 'pg_temp_%') AS foreign_keys_count;
