-- ============================================================================
-- BlueprintIQ — Phase 1: Source System Analysis Run Foundation
-- Migration: 20260916000001_update_analysis_runs_phase1.sql
-- Adds Phase 1 lifecycle fields to the analysis_runs platform table.
-- ============================================================================

-- 1. Ensure analysis_runs table exists with required fields
CREATE TABLE IF NOT EXISTS public.analysis_runs (
    id VARCHAR PRIMARY KEY,
    project_id VARCHAR NOT NULL REFERENCES public.projects(project_id) ON DELETE CASCADE,
    source_connection_id VARCHAR,
    schema_name VARCHAR,
    status VARCHAR NOT NULL DEFAULT 'QUEUED',
    started_at VARCHAR,
    completed_at VARCHAR,
    engine_version VARCHAR DEFAULT '1.0.0',
    error_message TEXT,
    created_at VARCHAR,
    phase VARCHAR DEFAULT 'SOURCE_SYSTEM_ANALYSIS',
    artifact_version_id VARCHAR,
    provider VARCHAR DEFAULT 'DETERMINISTIC'
);

-- 2. Add columns if table already exists (idempotent ALTER)
ALTER TABLE public.analysis_runs ADD COLUMN IF NOT EXISTS source_connection_id VARCHAR;
ALTER TABLE public.analysis_runs ADD COLUMN IF NOT EXISTS schema_name VARCHAR;
ALTER TABLE public.analysis_runs ADD COLUMN IF NOT EXISTS engine_version VARCHAR DEFAULT '1.0.0';
ALTER TABLE public.analysis_runs ADD COLUMN IF NOT EXISTS created_at VARCHAR;

-- 3. Indexes for fast lookup by project and status
CREATE INDEX IF NOT EXISTS idx_analysis_runs_project_id ON public.analysis_runs(project_id);
CREATE INDEX IF NOT EXISTS idx_analysis_runs_status ON public.analysis_runs(status);

-- 4. Ensure RLS is active and policies are applied
ALTER TABLE public.analysis_runs ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'analysis_runs' AND policyname = 'analysis_runs_project_member_select'
    ) THEN
        CREATE POLICY analysis_runs_project_member_select ON public.analysis_runs
            FOR SELECT USING (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'analysis_runs' AND policyname = 'analysis_runs_project_member_insert'
    ) THEN
        CREATE POLICY analysis_runs_project_member_insert ON public.analysis_runs
            FOR INSERT WITH CHECK (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'analysis_runs' AND policyname = 'analysis_runs_project_member_update'
    ) THEN
        CREATE POLICY analysis_runs_project_member_update ON public.analysis_runs
            FOR UPDATE USING (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'analysis_runs' AND policyname = 'analysis_runs_project_admin_delete'
    ) THEN
        CREATE POLICY analysis_runs_project_admin_delete ON public.analysis_runs
            FOR DELETE USING (public.is_project_admin(project_id));
    END IF;
END $$;
