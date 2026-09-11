"""
BlueprintIQ Test Suite: Redesigned Automated Source System Analysis (SSA) Workflow

Covers:
1. Schema discovery and system schema exclusion.
2. Table & view discovery with explicit 0-table detection and warning.
3. Core Governance Gate: NO VERIFIED SOURCE OBJECTS = NO AUTOMATED SSA REPORT (blocks plan/execution, raises ValueError).
4. Canonical 5-check SQL generation for TEXT and INTEGER data types.
5. Analysis Plan generation & DBAnalysisQuery registry persistence.
6. Read-only query execution, timing, and real evidence recording.
7. Failure isolation and error sanitization (credentials never leaked).
"""

import os
import sys
import unittest
import uuid
from unittest.mock import patch, MagicMock

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import SessionLocal, Base, engine
from models.db_models import DBProject, DBAnalysisQuery, DBFinalContext
from models.source_connection import SourceConnectionConfig
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter, sanitize_error
from services.data_model_review.ssa_discovery_service import (
    discover_source_schemas,
    discover_source_tables,
    generate_analysis_plan,
    get_source_analysis_queries,
    execute_analysis_plan,
    discover_and_profile_source
)


class TestSSAWorkflowRedesign(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_id = f"test_proj_ssa_{uuid.uuid4().hex[:8]}"

        # Create test project in database
        with SessionLocal() as db:
            project = DBProject(
                project_id=self.project_id,
                project_name="SSA Redesign Test Project",
                domain="Retail",
                documents={"ssa": {"status": "NOT_UPLOADED"}},
                status="DRAFT"
            )
            db.add(project)
            db.commit()

        self.valid_conn_config = SourceConnectionConfig(
            host="aws-0-ap-southeast-2.pooler.supabase.com",
            port=5432,
            database="postgres",
            username="postgres.pozenbdtkflahgduhual",
            password="TestSecretPassword123!",
            ssl_mode="require",
            schema_name="public"
        )

    def tearDown(self):
        # Clean up test project and queries
        with SessionLocal() as db:
            db.query(DBAnalysisQuery).filter(DBAnalysisQuery.project_id == self.project_id).delete()
            db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

    # ----------------------------------------------------------------------
    # 1. Schema Discovery & System Schema Exclusion
    # ----------------------------------------------------------------------
    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_discover_source_schemas_excludes_system_schemas(self, mock_get_adapter):
        """Verify schema discovery filters out postgres/supabase internal schemas."""
        mock_adapter = MagicMock()
        mock_adapter.get_schemas.return_value = ["public", "sales", "analytics"]
        mock_get_adapter.return_value = mock_adapter

        res = discover_source_schemas(self.valid_conn_config, project_id=self.project_id)

        self.assertEqual(res["database"], "postgres")
        self.assertEqual(res["schemas"], ["public", "sales", "analytics"])
        self.assertIn("public", res["schemas"])
        self.assertNotIn("auth", res["schemas"])
        self.assertNotIn("storage", res["schemas"])

    # ----------------------------------------------------------------------
    # 2. Table Discovery & Empty Schema Warning
    # ----------------------------------------------------------------------
    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_discover_source_tables_empty_schema(self, mock_get_adapter):
        """Verify discover_source_tables on an empty schema returns 0 tables and a clear warning."""
        mock_adapter = MagicMock()
        mock_adapter.get_tables.return_value = []
        mock_get_adapter.return_value = mock_adapter

        res = discover_source_tables(self.valid_conn_config, schema_name="public", project_id=self.project_id)

        self.assertEqual(res["tables_count"], 0)
        self.assertEqual(len(res["tables"]), 0)
        self.assertIsNotNone(res["message"])
        self.assertIn("No source tables or views were found in this schema", res["message"])
        self.assertIn("Select another schema or add source data before running Source System Analysis.", res["message"])

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_discover_source_tables_populated_schema(self, mock_get_adapter):
        """Verify discover_source_tables on a populated schema returns table summaries."""
        mock_adapter = MagicMock()
        mock_adapter.get_tables.return_value = [
            {"table_name": "customers", "table_type": "BASE TABLE"},
            {"table_name": "orders", "table_type": "BASE TABLE"},
            {"table_name": "v_recent_sales", "table_type": "VIEW"}
        ]
        mock_adapter.get_columns.side_effect = lambda s, t: [
            {"column_name": "id", "data_type": "integer"},
            {"column_name": "name", "data_type": "varchar(100)"}
        ]
        mock_get_adapter.return_value = mock_adapter

        res = discover_source_tables(self.valid_conn_config, schema_name="public", project_id=self.project_id)

        self.assertEqual(res["tables_count"], 3)
        self.assertEqual(len(res["tables"]), 3)
        self.assertIsNone(res["message"])
        self.assertEqual(res["tables"][0]["table_name"], "customers")
        self.assertEqual(res["tables"][0]["columns_count"], 2)
        self.assertEqual(res["tables"][2]["table_type"], "VIEW")

    # ----------------------------------------------------------------------
    # 3. Governance Gate: Empty Schema Blocks Plan & Execution
    # ----------------------------------------------------------------------
    def test_generate_analysis_plan_empty_tables_raises_error(self):
        """Verify generate_analysis_plan raises ValueError when 0 tables are selected."""
        with self.assertRaises(ValueError) as ctx:
            generate_analysis_plan(
                project_id=self.project_id,
                config=self.valid_conn_config,
                schema_name="public",
                selected_tables=[]
            )
        self.assertIn("No source tables or views were selected", str(ctx.exception))

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_execute_analysis_plan_empty_tables_raises_error(self, mock_get_adapter):
        """Verify execute_analysis_plan strictly blocks execution on empty schema."""
        mock_adapter = MagicMock()
        mock_adapter.get_tables.return_value = []
        mock_get_adapter.return_value = mock_adapter

        with self.assertRaises(ValueError) as ctx:
            execute_analysis_plan(
                project_id=self.project_id,
                config=self.valid_conn_config,
                schema_name="public",
                selected_tables=[]
            )
        self.assertIn("No source tables or views were found in this schema", str(ctx.exception))

        # Ensure no final context was created
        with SessionLocal() as db:
            final_ctx = db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).first()
            self.assertIsNone(final_ctx)

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_discover_and_profile_source_wrapper_blocks_empty_schema(self, mock_get_adapter):
        """Verify discover_and_profile_source wrapper rejects 0 tables and does not fall back."""
        mock_adapter = MagicMock()
        mock_adapter.get_tables.return_value = []
        mock_get_adapter.return_value = mock_adapter

        with self.assertRaises(ValueError) as ctx:
            discover_and_profile_source(
                project_id=self.project_id,
                config=self.valid_conn_config,
                selected_schemas=["public"],
                sample_limit=1000
            )
        self.assertIn("No source tables or views were found in this schema", str(ctx.exception))

    # ----------------------------------------------------------------------
    # 4. Canonical 5-Check SQL Generation
    # ----------------------------------------------------------------------
    def test_postgres_adapter_profiling_sql_generation(self):
        """Verify canonical profiling SQL generation for TEXT and INTEGER."""
        # TEXT column checks
        text_query = PostgreSQLSourceAdapter.get_profiling_sql("public", "customers", "customer_name", "varchar(255)")
        self.assertIsNotNone(text_query)
        self.assertEqual(text_query["check_name"], "TEXT_CANONICAL_PROFILING")
        self.assertTrue(text_query["sql"].strip().upper().startswith("SELECT"))
        self.assertIn('"public"."customers"', text_query["sql"])
        self.assertIn('"customer_name"', text_query["sql"])
        self.assertIn("MIN(LENGTH", text_query["sql"])
        self.assertIn("MAX(LENGTH", text_query["sql"])
        self.assertIn("COUNT(DISTINCT", text_query["sql"])
        self.assertIn("null_count", text_query["sql"])
        self.assertIn("record_count", text_query["sql"])

        # INTEGER column checks
        int_query = PostgreSQLSourceAdapter.get_profiling_sql("public", "orders", "total_amount", "integer")
        self.assertIsNotNone(int_query)
        self.assertEqual(int_query["check_name"], "INTEGER_CANONICAL_PROFILING")
        self.assertTrue(int_query["sql"].strip().upper().startswith("SELECT"))
        self.assertIn('"public"."orders"', int_query["sql"])
        self.assertIn('"total_amount"', int_query["sql"])
        self.assertIn("MIN(", int_query["sql"])
        self.assertIn("MAX(", int_query["sql"])
        self.assertIn("COUNT(DISTINCT", int_query["sql"])
        self.assertIn("null_count", int_query["sql"])
        self.assertIn("record_count", int_query["sql"])

    # ----------------------------------------------------------------------
    # 5. Analysis Plan Persistence & Registry
    # ----------------------------------------------------------------------
    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_generate_analysis_plan_persists_queries(self, mock_get_adapter):
        """Verify generate_analysis_plan persists queries to DBAnalysisQuery."""
        mock_adapter = MagicMock()
        mock_adapter.get_columns.return_value = [
            {"column_name": "product_name", "data_type": "varchar(200)", "is_nullable": True},
            {"column_name": "unit_price", "data_type": "integer", "is_nullable": False}
        ]
        mock_adapter.get_primary_keys.return_value = []
        mock_adapter.get_foreign_keys.return_value = []
        mock_adapter.get_profiling_sql = PostgreSQLSourceAdapter.get_profiling_sql
        mock_get_adapter.return_value = mock_adapter

        res = generate_analysis_plan(
            project_id=self.project_id,
            config=self.valid_conn_config,
            schema_name="public",
            selected_tables=["products"]
        )

        self.assertIsNotNone(res["plan_id"])
        self.assertEqual(res["schema_name"], "public")
        self.assertGreater(res["total_queries"], 0)

        # Verify queries are in the database
        with SessionLocal() as db:
            db_queries = db.query(DBAnalysisQuery).filter(DBAnalysisQuery.project_id == self.project_id).all()
            self.assertEqual(len(db_queries), res["total_queries"])
            self.assertEqual(db_queries[0].status, "PENDING")

        # Test query retrieval API
        q_res = get_source_analysis_queries(self.project_id)
        self.assertEqual(len(q_res), len(db_queries))

    # ----------------------------------------------------------------------
    # 6. Real Profiling Query Execution & SSA Generation
    # ----------------------------------------------------------------------
    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_execute_analysis_plan_success_flow(self, mock_get_adapter):
        """Verify full execution updates query status to SUCCESS and generates real SSA report."""
        mock_adapter = MagicMock()
        mock_adapter.get_tables.return_value = [
            {"table_name": "accounts", "table_type": "BASE TABLE"}
        ]
        mock_adapter.get_columns.return_value = [
            {"column_name": "account_id", "data_type": "integer", "is_nullable": False, "is_primary_key": True},
            {"column_name": "account_name", "data_type": "text", "is_nullable": True, "is_primary_key": False}
        ]
        mock_adapter.get_primary_keys.return_value = ["account_id"]
        mock_adapter.get_foreign_keys.return_value = []
        mock_adapter.get_unique_constraints.return_value = []
        mock_adapter.get_table_row_count.return_value = 150
        mock_adapter.get_row_count.return_value = 150
        mock_adapter.get_profiling_sql = PostgreSQLSourceAdapter.get_profiling_sql
        mock_adapter.execute_single_query.return_value = {
            "success": True,
            "duration_ms": 15,
            "error": None,
            "rows": [{"total_count": 150, "record_count": 150, "null_count": 0, "distinct_count": 150, "min_value": 1, "max_value": 150}]
        }
        mock_adapter.profile_table.return_value = {
            "schema": "public",
            "table_name": "accounts",
            "row_count": 150,
            "columns_count": 2,
            "primary_keys": ["account_id"],
            "foreign_keys": [],
            "unique_constraints": [],
            "columns": [
                {
                    "column_name": "account_id",
                    "data_type": "integer",
                    "is_primary_key": True,
                    "is_foreign_key": False,
                    "is_nullable": False,
                    "record_count": 150,
                    "null_count": 0,
                    "null_percentage": 0.0,
                    "distinct_count": 150,
                    "min_value": 1,
                    "max_value": 150,
                    "applicable_checks": ["Record Count", "Null Count & Percentage", "Distinct Values Count", "Minimum Value Range", "Maximum Value Range"],
                    "status": "PROFILED"
                }
            ]
        }
        mock_adapter.sample_table_data.return_value = [
            {"account_id": 1, "account_name": "Main Checking"},
            {"account_id": 2, "account_name": "Savings"}
        ]
        mock_get_adapter.return_value = mock_adapter

        res = execute_analysis_plan(
            project_id=self.project_id,
            config=self.valid_conn_config,
            schema_name="public",
            selected_tables=["accounts"]
        )

        self.assertEqual(res["tables_count"], 1)
        self.assertEqual(res["source_profiles"][0]["table_name"], "accounts")

        # Verify DBAnalysisQuery records are marked SUCCESS
        with SessionLocal() as db:
            executed_queries = db.query(DBAnalysisQuery).filter(
                DBAnalysisQuery.project_id == self.project_id,
                DBAnalysisQuery.status == "SUCCESS"
            ).all()
            self.assertGreater(len(executed_queries), 0)

            # Verify project documents.ssa.status is now COMPLETED
            proj = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(proj.documents["ssa"]["status"], "COMPLETED")

            # Verify DBFinalContext was persisted
            final_ctx = db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).first()
            self.assertIsNotNone(final_ctx)
            self.assertEqual(final_ctx.context_type, "VALIDATED_SOURCE_CONTEXT")

    # ----------------------------------------------------------------------
    # 7. Error Sanitization & Security Isolation
    # ----------------------------------------------------------------------
    def test_error_sanitizer_removes_sensitive_credentials(self):
        """Verify error sanitizer completely scrubs database passwords and connection strings."""
        raw_error = "FATAL: password authentication failed for user 'postgres.pozenbdtkflahgduhual' with password 'SuperSecret123!' at postgresql://postgres.pozenbdtkflahgduhual:SuperSecret123!@aws-0-ap-southeast-2.pooler.supabase.com:5432/postgres"
        
        sanitized = sanitize_error(raw_error)
        self.assertNotIn("SuperSecret123!", sanitized)
        self.assertIn("FATAL: password authentication failed", sanitized)


if __name__ == "__main__":
    unittest.main()
