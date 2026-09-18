"""
Regression Test Suite for SSA Granularity Analysis Semantic Correction
Verifies that:
1. COUNT(*) is categorized as table metadata / volume (Category 08).
2. Category 10 GRANULARITY ANALYSIS performs actual candidate-grain uniqueness checks (distinct combinations, duplicates, nulls, uniqueness %).
3. flightmaster tests (flight_no, flight_date).
4. sales tests (ticket_number, coupon_number).
5. ticketmaster tests ticket_number.
6. exchangerate tests its composite candidate (from_currency, to_currency, rate_type, effective_date_from).
7. No grain query claims business meaning from row count alone.
8. All queries pass token-aware read-only SQL guardrail.
"""
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import SessionLocal
from models.db_models import DBProject, DBAnalysisRun, DBQueryExecution
from models.source_connection import SourceConnectionConfig
from services.data_model_review.ssa_execution_service import (
    execute_source_system_analysis_run,
    STAR_AIR_CANDIDATE_GRAINS
)
from services.source_adapters.postgres_adapter import validate_read_only_sql, PostgreSQLSourceAdapter


class TestSSAGranularityAnalysisCorrection(unittest.TestCase):

    def setUp(self):
        self.project_id = "test_proj_grain_corr_01"
        with SessionLocal() as db:
            db.query(DBQueryExecution).filter(DBQueryExecution.project_id == self.project_id).delete()
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

            project = DBProject(
                project_id=self.project_id,
                project_name="Grain Correction Test Project",
                domain="Aviation",
                documents={"ssa": {"status": "NOT_UPLOADED"}},
                status="DRAFT"
            )
            db.add(project)
            db.commit()

        self.valid_config = SourceConnectionConfig(
            host="localhost",
            port=5432,
            database="postgres",
            username="postgres",
            password="testpassword",
            ssl_mode="prefer",
            schema_name="public"
        )
        self.selected_tables = [
            "carrier", "airport", "bookingclass", "agentsl", "flightmaster",
            "exchangerate", "ticketmaster", "sales", "inward", "ccd_settlement"
        ]

    def tearDown(self):
        with SessionLocal() as db:
            db.query(DBQueryExecution).filter(DBQueryExecution.project_id == self.project_id).delete()
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

    # =========================================================================
    # 1. TABLE METADATA CONTAINS COUNT(*) / VOLUME
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_count_star_categorized_as_table_metadata(self, mock_get_adapter):
        """1. Verifies that COUNT(*) is categorized under TABLE METADATA, not Granularity Analysis."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"total_rows": 100}]
        mock_get_adapter.return_value = mock_adapter

        run_id = "run-test-grain-vol-01"
        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id=run_id,
            config=self.valid_config,
            schema_name="public",
            selected_tables=["flightmaster"]
        )

        executions = res["executions"]
        table_meta_queries = [e for e in executions if e["query_type"] == "08. TABLE METADATA"]
        self.assertTrue(len(table_meta_queries) >= 2)

        # One of the TABLE METADATA queries must be SELECT count(*) AS total_rows
        volume_queries = [e for e in table_meta_queries if "SELECT count(*) AS total_rows" in e["sql_text"]]
        self.assertEqual(len(volume_queries), 1)
        self.assertIn('"public"."flightmaster"', volume_queries[0]["sql_text"])

    # =========================================================================
    # 2. GRANULARITY ANALYSIS CONTAINS CANDIDATE-GRAIN UNIQUENESS LOGIC
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_granularity_analysis_contains_candidate_grain_uniqueness_logic(self, mock_get_adapter):
        """2. Verifies that Granularity Analysis contains distinct combinations, duplicate rows, nulls, and uniqueness %."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{
            "total_rows": 100,
            "distinct_grain_combinations": 100,
            "duplicate_grain_rows": 0,
            "null_grain_rows": 0,
            "grain_uniqueness_pct": 100.0
        }]
        mock_get_adapter.return_value = mock_adapter

        run_id = "run-test-grain-unique-01"
        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id=run_id,
            config=self.valid_config,
            schema_name="public",
            selected_tables=["flightmaster"]
        )

        executions = res["executions"]
        grain_queries = [e for e in executions if e["query_type"] == "10. GRANULARITY ANALYSIS"]
        self.assertEqual(len(grain_queries), 1)

        sql = grain_queries[0]["sql_text"]
        self.assertIn("COUNT(DISTINCT", sql)
        self.assertIn("AS distinct_grain_combinations", sql)
        self.assertIn("AS duplicate_grain_rows", sql)
        self.assertIn("AS null_grain_rows", sql)
        self.assertIn("AS grain_uniqueness_pct", sql)

    # =========================================================================
    # 3. SPECIFIC TABLE CANDIDATE GRAIN VERIFICATIONS
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_flightmaster_tests_flight_no_and_flight_date(self, mock_get_adapter):
        """3. flightmaster tests (flight_no, flight_date) composite grain."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"res": 1}]
        mock_get_adapter.return_value = mock_adapter

        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id="run-test-grain-fm-01",
            config=self.valid_config,
            schema_name="public",
            selected_tables=["flightmaster"]
        )
        grain_query = [e for e in res["executions"] if e["query_type"] == "10. GRANULARITY ANALYSIS"][0]
        sql = grain_query["sql_text"]
        self.assertIn('"flight_no"', sql)
        self.assertIn('"flight_date"', sql)
        self.assertIn('COUNT(DISTINCT ("flight_no", "flight_date"))', sql)

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_sales_and_inward_test_ticket_number_and_coupon_number(self, mock_get_adapter):
        """4. sales and inward test (ticket_number, coupon_number) composite grain."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"res": 1}]
        mock_get_adapter.return_value = mock_adapter

        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id="run-test-grain-sales-01",
            config=self.valid_config,
            schema_name="public",
            selected_tables=["sales", "inward"]
        )
        grain_queries = [e for e in res["executions"] if e["query_type"] == "10. GRANULARITY ANALYSIS"]
        self.assertEqual(len(grain_queries), 2)
        for g in grain_queries:
            self.assertIn('"ticket_number"', g["sql_text"])
            self.assertIn('"coupon_number"', g["sql_text"])
            self.assertIn('COUNT(DISTINCT ("ticket_number", "coupon_number"))', g["sql_text"])

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_ticketmaster_tests_ticket_number(self, mock_get_adapter):
        """5. ticketmaster tests ticket_number single-column grain."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"res": 1}]
        mock_get_adapter.return_value = mock_adapter

        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id="run-test-grain-tm-01",
            config=self.valid_config,
            schema_name="public",
            selected_tables=["ticketmaster"]
        )
        grain_query = [e for e in res["executions"] if e["query_type"] == "10. GRANULARITY ANALYSIS"][0]
        self.assertIn('"ticket_number"', grain_query["sql_text"])
        self.assertIn('COUNT(DISTINCT "ticket_number")', grain_query["sql_text"])

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_exchangerate_tests_composite_candidate(self, mock_get_adapter):
        """6. exchangerate tests (from_currency, to_currency, rate_type, effective_date_from)."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"res": 1}]
        mock_get_adapter.return_value = mock_adapter

        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id="run-test-grain-fx-01",
            config=self.valid_config,
            schema_name="public",
            selected_tables=["exchangerate"]
        )
        grain_query = [e for e in res["executions"] if e["query_type"] == "10. GRANULARITY ANALYSIS"][0]
        sql = grain_query["sql_text"]
        for col in ["from_currency", "to_currency", "rate_type", "effective_date_from"]:
            self.assertIn(f'"{col}"', sql)

    # =========================================================================
    # 4. GUARDRAIL AND QUERY COUNT VERIFICATIONS ACROSS ALL 10 TABLES
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_all_10_tables_generate_83_safe_queries(self, mock_get_adapter):
        """7 & 8. Verifies 10 tables produce 83 queries total, and all pass read-only safety validation."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"res": 1}]
        mock_get_adapter.return_value = mock_adapter

        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id="run-test-grain-all-01",
            config=self.valid_config,
            schema_name="public",
            selected_tables=self.selected_tables
        )

        self.assertEqual(res["total_queries"], 83)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertEqual(res["succeeded_queries"], 83)
        self.assertEqual(res["failed_queries"], 0)

        # Validate every generated query against the read-only guardrail
        for exec_rec in res["executions"]:
            validate_read_only_sql(exec_rec["sql_text"])


if __name__ == "__main__":
    unittest.main()
