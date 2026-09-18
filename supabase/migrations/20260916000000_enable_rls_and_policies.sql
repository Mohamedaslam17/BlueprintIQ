-- ============================================================================
-- BlueprintIQ — Supabase Row Level Security (RLS) & Authorization Policies
-- Migration: 20260916000000_enable_rls_and_policies.sql
-- Resolves all Supabase Security Advisor "RLS Disabled in Public" findings.
-- ============================================================================

-- Ensure schema permissions
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated, service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 1. SECURITY DEFINER HELPER FUNCTIONS
-- Avoids recursive RLS evaluations when checking project membership & roles
-- ----------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.is_project_member(p_project_id text)
RETURNS boolean
LANGUAGE sql
SECURITY DEFINER
SET search_path = public
STABLE
AS $$
  SELECT EXISTS (
    SELECT 1 
    FROM projects p
    LEFT JOIN project_members pm ON pm.project_id = p.project_id
    WHERE p.project_id = p_project_id
      AND (
        p.created_by = auth.uid()::text 
        OR (pm.user_id = auth.uid()::text AND pm.role IN ('OWNER', 'ADMIN', 'MEMBER', 'VIEWER'))
      )
  );
$$;

CREATE OR REPLACE FUNCTION public.is_project_admin(p_project_id text)
RETURNS boolean
LANGUAGE sql
SECURITY DEFINER
SET search_path = public
STABLE
AS $$
  SELECT EXISTS (
    SELECT 1 
    FROM projects p
    LEFT JOIN project_members pm ON pm.project_id = p.project_id
    WHERE p.project_id = p_project_id
      AND (
        p.created_by = auth.uid()::text 
        OR (pm.user_id = auth.uid()::text AND pm.role IN ('OWNER', 'ADMIN'))
      )
  );
$$;

-- ----------------------------------------------------------------------------
-- 2. USER & PROFILE SCOPED TABLES
-- ----------------------------------------------------------------------------

-- Table: users
ALTER TABLE IF EXISTS users ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "users_select_policy" ON users;
CREATE POLICY "users_select_policy" ON users
  FOR SELECT TO authenticated
  USING (
    id = auth.uid()::text 
    OR email = (auth.jwt() ->> 'email')
    OR EXISTS (
      SELECT 1 FROM project_members pm1
      JOIN project_members pm2 ON pm1.project_id = pm2.project_id
      WHERE pm1.user_id = auth.uid()::text AND pm2.user_id = users.id
    )
  );

DROP POLICY IF EXISTS "users_insert_policy" ON users;
CREATE POLICY "users_insert_policy" ON users
  FOR INSERT TO authenticated
  WITH CHECK (id = auth.uid()::text OR email = (auth.jwt() ->> 'email'));

DROP POLICY IF EXISTS "users_update_policy" ON users;
CREATE POLICY "users_update_policy" ON users
  FOR UPDATE TO authenticated
  USING (id = auth.uid()::text)
  WITH CHECK (id = auth.uid()::text);

DROP POLICY IF EXISTS "users_delete_policy" ON users;
CREATE POLICY "users_delete_policy" ON users
  FOR DELETE TO authenticated
  USING (id = auth.uid()::text);

-- ----------------------------------------------------------------------------
-- 3. PROJECT MEMBERSHIP & ACCESS ANCHOR TABLES
-- ----------------------------------------------------------------------------

-- Table: projects
ALTER TABLE IF EXISTS projects ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "projects_select_policy" ON projects;
CREATE POLICY "projects_select_policy" ON projects
  FOR SELECT TO authenticated
  USING (public.is_project_member(project_id));

DROP POLICY IF EXISTS "projects_insert_policy" ON projects;
CREATE POLICY "projects_insert_policy" ON projects
  FOR INSERT TO authenticated
  WITH CHECK (
    auth.role() = 'authenticated'
    AND (created_by IS NULL OR created_by = auth.uid()::text)
  );

DROP POLICY IF EXISTS "projects_update_policy" ON projects;
CREATE POLICY "projects_update_policy" ON projects
  FOR UPDATE TO authenticated
  USING (public.is_project_member(project_id))
  WITH CHECK (public.is_project_member(project_id));

DROP POLICY IF EXISTS "projects_delete_policy" ON projects;
CREATE POLICY "projects_delete_policy" ON projects
  FOR DELETE TO authenticated
  USING (public.is_project_admin(project_id));

-- Table: project_members
ALTER TABLE IF EXISTS project_members ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "project_members_select_policy" ON project_members;
CREATE POLICY "project_members_select_policy" ON project_members
  FOR SELECT TO authenticated
  USING (user_id = auth.uid()::text OR public.is_project_member(project_id));

DROP POLICY IF EXISTS "project_members_insert_policy" ON project_members;
CREATE POLICY "project_members_insert_policy" ON project_members
  FOR INSERT TO authenticated
  WITH CHECK (public.is_project_admin(project_id));

DROP POLICY IF EXISTS "project_members_update_policy" ON project_members;
CREATE POLICY "project_members_update_policy" ON project_members
  FOR UPDATE TO authenticated
  USING (public.is_project_admin(project_id))
  WITH CHECK (public.is_project_admin(project_id));

DROP POLICY IF EXISTS "project_members_delete_policy" ON project_members;
CREATE POLICY "project_members_delete_policy" ON project_members
  FOR DELETE TO authenticated
  USING (public.is_project_admin(project_id));

-- ----------------------------------------------------------------------------
-- 4. PROJECT-SCORED APPLICATION & GOVERNANCE TABLES (28 TABLES)
-- ----------------------------------------------------------------------------

DO $$
DECLARE
  tbl_name text;
  project_scoped_tables text[] := ARRAY[
    'project_phases',
    'artifacts',
    'artifact_versions',
    'analysis_runs',
    'analysis_results',
    'findings',
    'evidence',
    'clarifications',
    'decisions',
    'approvals',
    'impact_analysis',
    'traceability',
    'audit_events',
    'requirements',
    'requirement_versions',
    'business_rules',
    'source_metadata',
    'source_profiles',
    'data_models',
    'data_model_entities',
    'sttm_mappings',
    'requirement_satisfaction',
    'final_contexts',
    'analysis_queries',
    'data_requirements',
    'data_requirement_versions',
    'data_requirement_findings',
    'data_requirement_decisions'
  ];
BEGIN
  FOREACH tbl_name IN ARRAY project_scoped_tables
  LOOP
    -- 1. Enable RLS
    EXECUTE format('ALTER TABLE IF EXISTS public.%I ENABLE ROW LEVEL SECURITY;', tbl_name);

    -- 2. Drop existing policies if any
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I;', tbl_name || '_select_policy', tbl_name);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I;', tbl_name || '_insert_policy', tbl_name);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I;', tbl_name || '_update_policy', tbl_name);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I;', tbl_name || '_delete_policy', tbl_name);

    -- 3. Create SELECT policy (Member access)
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR SELECT TO authenticated USING (public.is_project_member(project_id));',
      tbl_name || '_select_policy', tbl_name
    );

    -- 4. Create INSERT policy (Member access)
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR INSERT TO authenticated WITH CHECK (public.is_project_member(project_id));',
      tbl_name || '_insert_policy', tbl_name
    );

    -- 5. Create UPDATE policy (Member access)
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR UPDATE TO authenticated USING (public.is_project_member(project_id)) WITH CHECK (public.is_project_member(project_id));',
      tbl_name || '_update_policy', tbl_name
    );

    -- 6. Create DELETE policy (Admin access)
    EXECUTE format(
      'CREATE POLICY %I ON public.%I FOR DELETE TO authenticated USING (public.is_project_admin(project_id));',
      tbl_name || '_delete_policy', tbl_name
    );
  END LOOP;
END $$;

-- ----------------------------------------------------------------------------
-- 5. CHILD-SCORED / REFERENCED TABLES (WITHOUT DIRECT project_id)
-- ----------------------------------------------------------------------------

-- Table: decision_versions (inherits access through decisions table)
ALTER TABLE IF EXISTS decision_versions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "decision_versions_select_policy" ON decision_versions;
CREATE POLICY "decision_versions_select_policy" ON decision_versions
  FOR SELECT TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM decisions d
      WHERE d.decision_id = decision_versions.decision_id
        AND public.is_project_member(d.project_id)
    )
  );

DROP POLICY IF EXISTS "decision_versions_insert_policy" ON decision_versions;
CREATE POLICY "decision_versions_insert_policy" ON decision_versions
  FOR INSERT TO authenticated
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM decisions d
      WHERE d.decision_id = decision_versions.decision_id
        AND public.is_project_member(d.project_id)
    )
  );

DROP POLICY IF EXISTS "decision_versions_update_policy" ON decision_versions;
CREATE POLICY "decision_versions_update_policy" ON decision_versions
  FOR UPDATE TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM decisions d
      WHERE d.decision_id = decision_versions.decision_id
        AND public.is_project_member(d.project_id)
    )
  )
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM decisions d
      WHERE d.decision_id = decision_versions.decision_id
        AND public.is_project_member(d.project_id)
    )
  );

DROP POLICY IF EXISTS "decision_versions_delete_policy" ON decision_versions;
CREATE POLICY "decision_versions_delete_policy" ON decision_versions
  FOR DELETE TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM decisions d
      WHERE d.decision_id = decision_versions.decision_id
        AND public.is_project_admin(d.project_id)
    )
  );

-- ============================================================================
-- END OF MIGRATION — 32 Public Application Tables Protected by RLS Policies
-- ============================================================================
