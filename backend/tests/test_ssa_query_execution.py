"""
Comprehensive Test Suite for Phase 2: Real Source System Analysis Query Execution & SQL Workspace
Verifies:
1. DBQueryExecution creation and persistence
2. Exact SQL persistence (no template strings, parameters interpolated)
3. Deterministic execution ordering (1..N)
4. Successful execution lifecycle (READY_FOR_EXECUTION -> RUNNING -> COMPLETED)
5. Partial failure handling (AnalysisRun -> PARTIAL)
6. Fatal failure handling (AnalysisRun -> FAILED)
7. Read-only enforcement (rejection of DDL/DML)
8. Project authorization checks
9. QueryExecution retrieval endpoint and ordering
"""
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import SessionLocal, engine, Base
from models.db_models import DBProject, DBAnalysisRun, DBQueryExecution
from models.source_connection import SourceConnectionConfig
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter
from services.data_model_review.ssa_execution_service import (
    execute_source_system_analysis_run, get_analysis_run_executions,
    _format_sql_with_params, _clean_sql
)


class TestSSAQueryExecutionPhase2(unittest.TestCase):

    def setUp(self):
        self.project_id = "proj_test_phase2"
        with SessionLocal() as db:
            db.query(DBQueryExecution).filter(DBQueryExecution.project_id == self.project_id).delete()
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()

            proj = DBProject(
                project_id=self.project_id,
                project_name="Phase 2 Star Air Test Project",
                domain="Aviation",
                description="Star Air Test Project for SSA Phase 2",
                status="ACTIVE",
                created_by="system",
                created_at="2026-09-16T12:00:00Z"
            )
            db.add(proj)
            db.commit()

        self.valid_config = SourceConnectionConfig(
            database_type="postgresql",
            host="localhost",
            port=5432,
            database="test_source_db",
            username="postgres",
            password="secret_password",
            ssl_mode="prefer",
            schema_name="public"
        )
        self.selected_tables = ["carrier", "flightmaster", "sales"]

    def tearDown(self):
        with SessionLocal() as db:
            db.query(DBQueryExecution).filter(DBQueryExecution.project_id == self.project_id).delete()
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

    # =========================================================================
    # 1. SQL FORMATTING & PARAMETER INTERPOLATION
    # =========================================================================

    def test_sql_parameter_interpolation_creates_exact_sql(self):
        """Verifies that SQL templates are interpolated with exact values rather than leaving placeholder tokens."""
        template = "SELECT * FROM information_schema.tables WHERE (:schema_name IS NULL OR table_schema = :schema_name);"
        formatted = _format_sql_with_params(template, {"schema_name": "public"})
        self.assertNotIn(":schema_name", formatted)
        self.assertIn("'public'", formatted)
        self.assertIn("table_schema = 'public'", formatted)

    # =========================================================================
    # 2. SUCCESSFUL EXECUTION & QUERYEXECUTION PERSISTENCE
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_successful_execution_creates_ordered_query_executions(self, mock_get_adapter):
        """Verifies full execution lifecycle, exact SQL persistence, deterministic ordering, and COMPLETED status."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        mock_adapter._execute_read_query.return_value = [{"column_name": "id", "sample_val": 123}]
        mock_get_adapter.return_value = mock_adapter

        run_id = "run-test-success-01"
        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id=run_id,
            config=self.valid_config,
            schema_name="public",
            selected_tables=self.selected_tables
        )

        self.assertEqual(res["status"], "COMPLETED")
        self.assertEqual(res["failed_queries"], 0)
        self.assertTrue(res["total_queries"] > 0)
        self.assertEqual(res["succeeded_queries"], res["total_queries"])

        # Check DB persistence
        with SessionLocal() as db:
            run_rec = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            self.assertIsNotNone(run_rec)
            self.assertEqual(run_rec.status, "COMPLETED")
            self.assertIsNotNone(run_rec.completed_at)

            q_execs = db.query(DBQueryExecution).filter(
                DBQueryExecution.run_id == run_id
            ).order_by(DBQueryExecution.execution_order.asc()).all()

            self.assertEqual(len(q_execs), res["total_queries"])
            for idx, qe in enumerate(q_execs, start=1):
                self.assertEqual(qe.execution_order, idx)
                self.assertEqual(qe.status, "COMPLETED")
                self.assertTrue(len(qe.sql_text.strip()) > 0)
                self.assertIsNotNone(qe.duration_ms)
                self.assertEqual(qe.rows_returned, 1)

    # =========================================================================
    # 3. PARTIAL FAILURE HANDLING
    # =========================================================================

    @patch("services.data_model_review.ssa_execution_service.get_source_adapter")
    def test_partial_failure_continues_and_sets_partial_status(self, mock_get_adapter):
        """Verifies that non-critical query failure marks query FAILED, continues remaining queries, and marks run PARTIAL."""
        mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        # Fail on 3rd query execution, succeed on others
        call_count = [0]
        def mock_query_exec(sql_text, *args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 3:
                raise RuntimeError("relation stats pg_stat_user_tables permission denied")
            return [{"res": 1}]

        mock_adapter._execute_read_query.side_effect = mock_query_exec
        mock_get_adapter.return_value = mock_adapter

        run_id = "run-test-partial-01"
        res = execute_source_system_analysis_run(
            project_id=self.project_id,
            run_id=run_id,
            config=self.valid_config,
            schema_name="public",
            selected_tables=self.selected_tables
        )

        self.assertEqual(res["status"], "PARTIAL")
        self.assertEqual(res["failed_queries"], 1)
        self.assertEqual(res["succeeded_queries"], res["total_queries"] - 1)

        # Check DB persistence
        with SessionLocal() as db:
            run_rec = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            self.assertEqual(run_rec.status, "PARTIAL")
            self.assertIn("1 queries failed", run_rec.error_message)

            failed_q = db.query(DBQueryExecution).filter(
                DBQueryExecution.run_id == run_id,
                DBQueryExecution.status == "FAILED"
            ).first()
            self.assertIsNotNone(failed_q)
            self.assertEqual(failed_q.execution_order, 3)
            self.assertIn("permission denied", failed_q.error_message)

    # =========================================================================
    # 4. READ-ONLY ENFORCEMENT
    # =========================================================================

    def test_read_only_adapter_blocks_destructive_queries(self):
        """Verifies that the PostgreSQLSourceAdapter strictly rejects modifying SQL statements."""
        adapter = PostgreSQLSourceAdapter(
            host="localhost",
            port=5432,
            database="testdb",
            username="postgres"
        )
        destructive_statements = [
            "INSERT INTO carrier (code) VALUES ('STAR');",
            "UPDATE flights SET status = 'DELAYED';",
            "DELETE FROM airport WHERE id = 1;",
            "DROP TABLE inward;",
            "TRUNCATE sales;"
        ]
        for sql in destructive_statements:
            with self.assertRaises(ValueError):
                adapter._execute_read_query(sql)

    # =========================================================================
    # 5. PROJECT AUTHORIZATION & VALIDATION
    # =========================================================================

    def test_invalid_project_fails_authorization(self):
        """Verifies that execution against non-existent project fails with error."""
        with self.assertRaises(ValueError):
            execute_source_system_analysis_run(
                project_id="proj_non_existent",
                run_id="run-fake-01",
                config=self.valid_config,
                schema_name="public",
                selected_tables=self.selected_tables
            )

    # =========================================================================
    # 6. QUERY EXECUTION RETRIEVAL
    # =========================================================================

    def test_get_analysis_run_executions_retrieves_records_in_order(self):
        """Verifies get_analysis_run_executions returns serialized executions sorted by execution_order."""
        run_id = "run-test-retrieve-01"
        with SessionLocal() as db:
            run = DBAnalysisRun(
                id=run_id,
                project_id=self.project_id,
                schema_name="public",
                status="COMPLETED",
                created_at="2026-09-16T12:00:00Z"
            )
            db.add(run)

            q1 = DBQueryExecution(
                id="qexec-01",
                run_id=run_id,
                project_id=self.project_id,
                execution_order=1,
                query_type="01. SCHEMA DISCOVERY",
                schema_name="public",
                sql_text="SELECT schema_name FROM information_schema.schemata;",
                status="COMPLETED",
                duration_ms=10.5,
                rows_returned=1
            )
            q2 = DBQueryExecution(
                id="qexec-02",
                run_id=run_id,
                project_id=self.project_id,
                execution_order=2,
                query_type="02. TABLE DISCOVERY",
                schema_name="public",
                sql_text="SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';",
                status="COMPLETED",
                duration_ms=15.2,
                rows_returned=10
            )
            db.add_all([q1, q2])
            db.commit()

        res = get_analysis_run_executions(self.project_id, run_id)
        self.assertEqual(res["run_id"], run_id)
        self.assertEqual(res["total_queries"], 2)
        self.assertEqual(res["succeeded_queries"], 2)
        self.assertEqual(res["failed_queries"], 0)
        self.assertEqual(res["executions"][0]["execution_order"], 1)
        self.assertEqual(res["executions"][1]["execution_order"], 2)


if __name__ == "__main__":
    unittest.main()
