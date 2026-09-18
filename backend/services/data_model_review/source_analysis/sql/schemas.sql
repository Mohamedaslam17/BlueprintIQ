-- BlueprintIQ SSA SQL Extraction: Non-System User Schemas
-- Discovers available user schemas while excluding internal PostgreSQL and cloud-specific schemas.
SELECT 
    s.schema_name,
    s.schema_owner,
    CASE 
        WHEN s.schema_name = 'public' THEN 'DEFAULT_USER_SCHEMA'
        ELSE 'USER_SCHEMA'
    END AS schema_type
FROM information_schema.schemata s
WHERE s.schema_name NOT IN (
    'pg_catalog', 'information_schema', 'pg_toast',
    'auth', 'storage', 'realtime', 'vault', 'extensions',
    'pgsodium', 'pgsodium_masks', 'graphql', 'graphql_public',
    'net', 'pgtle', 'supabase_functions', 'supabase_migrations',
    '_analytics', '_realtime'
)
  AND s.schema_name NOT LIKE 'pg_temp_%'
  AND s.schema_name NOT LIKE 'pg_toast_temp_%'
  AND s.schema_name NOT LIKE '_realtime%'
ORDER BY s.schema_name;
