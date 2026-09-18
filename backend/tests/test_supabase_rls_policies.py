import unittest
import os
import re

class TestSupabaseRLSPolicies(unittest.TestCase):
    """
    Unit tests for Supabase Row Level Security (RLS) and Authorization Policies.
    Verifies that all 32 public tables have explicit RLS and security policies
    satisfying the BlueprintIQ authorization model.
    """

    @classmethod
    def setUpClass(cls):
        # Locate migration file
        cls.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.migration_path = os.path.abspath(os.path.join(cls.base_dir, "..", "supabase", "migrations", "20260916000000_enable_rls_and_policies.sql"))
        if not os.path.exists(cls.migration_path):
            raise FileNotFoundError(f"Migration file not found at: {cls.migration_path}")
        with open(cls.migration_path, "r", encoding="utf-8") as f:
            cls.sql_content = f.read()

    def test_migration_file_exists_and_non_empty(self):
        self.assertTrue(os.path.exists(self.migration_path))
        self.assertGreater(len(self.sql_content), 500)

    def test_security_definer_helper_functions_defined(self):
        """Verify is_project_member and is_project_admin functions exist and are SECURITY DEFINER."""
        self.assertIn("FUNCTION public.is_project_member", self.sql_content)
        self.assertIn("FUNCTION public.is_project_admin", self.sql_content)
        self.assertIn("SECURITY DEFINER", self.sql_content)
        self.assertIn("SET search_path = public", self.sql_content)

    def test_all_32_public_tables_protected(self):
        """Verify that all 32 public application tables are protected by RLS."""
        expected_tables = [
            "users", "projects", "project_members", "project_phases",
            "artifacts", "artifact_versions", "analysis_runs", "analysis_results",
            "findings", "evidence", "clarifications", "decisions", "decision_versions",
            "approvals", "impact_analysis", "traceability", "audit_events",
            "requirements", "requirement_versions", "business_rules", "source_metadata",
            "source_profiles", "data_models", "data_model_entities", "sttm_mappings",
            "requirement_satisfaction", "final_contexts", "analysis_queries",
            "data_requirements", "data_requirement_versions", "data_requirement_findings",
            "data_requirement_decisions"
        ]
        
        self.assertEqual(len(expected_tables), 32)
        
        for table in expected_tables:
            self.assertTrue(
                f"'{table}'" in self.sql_content or f"ALTER TABLE IF EXISTS {table}" in self.sql_content or f"ALTER TABLE IF EXISTS public.{table}" in self.sql_content,
                f"Table {table} is missing from RLS protection!"
            )

    def test_no_unrestricted_using_true_on_private_data(self):
        """Verify that USING (true) is not used for private application data."""
        self.assertNotIn("USING (true)", self.sql_content)
        self.assertNotIn("USING ( true )", self.sql_content)

    def test_user_scoped_isolation_policy(self):
        """Verify that users can only update/delete their own record."""
        self.assertIn('CREATE POLICY "users_update_policy"', self.sql_content)
        self.assertIn('CREATE POLICY "users_delete_policy"', self.sql_content)
        self.assertIn('id = auth.uid()::text', self.sql_content)

    def test_child_decision_versions_inheritance(self):
        """Verify decision_versions checks parent decision project membership."""
        self.assertIn('CREATE POLICY "decision_versions_select_policy"', self.sql_content)
        self.assertIn('d.decision_id = decision_versions.decision_id', self.sql_content)
        self.assertIn('public.is_project_member(d.project_id)', self.sql_content)

if __name__ == '__main__':
    unittest.main()
