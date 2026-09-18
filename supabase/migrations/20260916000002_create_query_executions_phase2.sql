-- ============================================================================
-- BlueprintIQ — Phase 2: Real Source System Analysis Query Execution
-- Migration: 20260916000002_create_query_executions_phase2.sql
-- Creates query_executions platform table with RLS policies and execution indices.
-- ============================================================================

-- 1. Create query_executions table in Platform DB
CREATE TABLE IF NOT EXISTS public.query_executions (
    id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL REFERENCES public.analysis_runs(id) ON DELETE CASCADE,
    project_id VARCHAR NOT NULL REFERENCES public.projects(project_id) ON DELETE CASCADE,
    execution_order INTEGER NOT NULL,
    query_type VARCHAR NOT NULL,
    schema_name VARCHAR NOT NULL,
    table_name VARCHAR,
    sql_text TEXT NOT NULL,
    status VARCHAR NOT NULL DEFAULT 'QUEUED',
    started_at VARCHAR,
    completed_at VARCHAR,
    duration_ms DOUBLE PRECISION,
    rows_returned INTEGER,
    result_preview_json JSON,
    error_message TEXT,
    created_at VARCHAR
);

-- 2. Indexes for execution lookup and ordering
CREATE INDEX IF NOT EXISTS idx_query_executions_run_id ON public.query_executions(run_id);
CREATE INDEX IF NOT EXISTS idx_query_executions_project_id ON public.query_executions(project_id);
CREATE INDEX IF NOT EXISTS idx_query_executions_run_order ON public.query_executions(run_id, execution_order);
CREATE INDEX IF NOT EXISTS idx_query_executions_status ON public.query_executions(status);

-- 3. Row Level Security & Access Policies
ALTER TABLE public.query_executions ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'query_executions' AND policyname = 'query_executions_project_member_select'
    ) THEN
        CREATE POLICY query_executions_project_member_select ON public.query_executions
            FOR SELECT USING (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'query_executions' AND policyname = 'query_executions_project_member_insert'
    ) THEN
        CREATE POLICY query_executions_project_member_insert ON public.query_executions
            FOR INSERT WITH CHECK (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'query_executions' AND policyname = 'query_executions_project_member_update'
    ) THEN
        CREATE POLICY query_executions_project_member_update ON public.query_executions
            FOR UPDATE USING (public.is_project_member(project_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'query_executions' AND policyname = 'query_executions_project_admin_delete'
    ) THEN
        CREATE POLICY query_executions_project_admin_delete ON public.query_executions
            FOR DELETE USING (public.is_project_admin(project_id));
    END IF;
END $$;
