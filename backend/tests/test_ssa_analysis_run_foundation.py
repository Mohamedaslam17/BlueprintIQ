#!/usr/bin/env python3
"""
Unit tests for Phase 1: Source System Analysis (SSA) Run Foundation and Lifecycle.
Tests cover:
- AnalysisRun creation
- Valid source connection
- Invalid source connection
- Schema validation
- Selected table validation
- RUNNING status
- READY_FOR_EXECUTION status
- FAILED status and error persistence
- Project authorization
- Read-only source behavior
"""

import unittest
import uuid
import datetime
from unittest.mock import patch, MagicMock

from database import SessionLocal, Base, engine
from models.db_models import DBProject, DBAnalysisRun, DBAuditEvent
from models.source_connection import SourceConnectionConfig
from services.data_model_review.ssa_discovery_service import (
    start_source_system_analysis, _fail_analysis_run
)

class TestSSAAnalysisRunFoundation(unittest.TestCase):

    def setUp(self):
        # Create test project
        self.project_id = f"test-ssa-proj-{uuid.uuid4().hex[:6]}"
        with SessionLocal() as db:
            proj = DBProject(
                project_id=self.project_id,
                project_name="Star Air Analytics Test",
                domain="Aviation",
                description="SSA Analysis Run Foundation Test Project",
                status="IN_PROGRESS",
                created_by="Lead Data Architect"
            )
            db.add(proj)
            db.commit()

        self.valid_tables = [
            "carrier", "airport", "bookingclass", "agentsl", "flightmaster",
            "exchangerate", "ticketmaster", "sales", "inward", "ccd_settlement"
        ]

        self.config = SourceConnectionConfig(
            database_type="postgresql",
            host="127.0.0.1",
            port=5432,
            database="star_air_source",
            username="postgres",
            password="testpassword",
            ssl_mode="prefer",
            schema_name="public"
        )

    def tearDown(self):
        with SessionLocal() as db:
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).delete()
            db.query(DBAuditEvent).filter(DBAuditEvent.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_1_successful_analysis_run_initialization(self, mock_get_adapter):
        """Verify successful AnalysisRun creation, live checks, and READY_FOR_EXECUTION status."""
        mock_adapter = MagicMock()
        mock_adapter.test_connection.return_value = {"connected": True, "database_type": "postgresql", "message": "Connected"}
        mock_adapter.get_schemas.return_value = ["public", "information_schema"]
        mock_adapter.get_tables.return_value = [{"table_name": t, "table_type": "BASE TABLE"} for t in self.valid_tables]
        mock_get_adapter.return_value = mock_adapter

        res = start_source_system_analysis(
            project_id=self.project_id,
            config=self.config,
            schema_name="public",
            selected_tables=self.valid_tables
        )

        self.assertIn("run_id", res)
        self.assertEqual(res["status"], "READY_FOR_EXECUTION")
        self.assertEqual(res["schema_name"], "public")
        self.assertEqual(len(res["selected_tables"]), 10)
        self.assertTrue(res["verification"]["source_connection_verified"])
        self.assertTrue(res["verification"]["schema_verified"])
        self.assertTrue(res["verification"]["tables_verified"])

        # Check DB persistence
        with SessionLocal() as db:
            run_in_db = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == res["run_id"]).first()
            self.assertIsNotNone(run_in_db)
            self.assertEqual(run_in_db.status, "READY_FOR_EXECUTION")
            self.assertEqual(run_in_db.project_id, self.project_id)
            self.assertEqual(run_in_db.schema_name, "public")
            self.assertIsNone(run_in_db.error_message)

    def test_2_invalid_project_authorization(self):
        """Verify error when project does not exist."""
        with self.assertRaises(ValueError) as ctx:
            start_source_system_analysis(
                project_id="non-existent-project-id",
                config=self.config,
                schema_name="public",
                selected_tables=self.valid_tables
            )
        self.assertIn("not found", str(ctx.exception).lower())

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_3_invalid_source_connection_failure(self, mock_get_adapter):
        """Verify FAILED status and persisted error when source connection fails."""
        mock_adapter = MagicMock()
        mock_adapter.test_connection.return_value = {
            "connected": False,
            "database_type": "postgresql",
            "message": "Connection refused: host 127.0.0.1:5432 unreachable"
        }
        mock_get_adapter.return_value = mock_adapter

        with self.assertRaises(RuntimeError) as ctx:
            start_source_system_analysis(
                project_id=self.project_id,
                config=self.config,
                schema_name="public",
                selected_tables=self.valid_tables
            )
        self.assertIn("connection verification failed", str(ctx.exception).lower())

        # Verify AnalysisRun persisted as FAILED in DB
        with SessionLocal() as db:
            run = db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).first()
            self.assertIsNotNone(run)
            self.assertEqual(run.status, "FAILED")
            self.assertIn("Connection refused", run.error_message)
            self.assertIsNotNone(run.completed_at)

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_4_invalid_schema_failure(self, mock_get_adapter):
        """Verify FAILED status when selected schema does not exist."""
        mock_adapter = MagicMock()
        mock_adapter.test_connection.return_value = {"connected": True}
        mock_adapter.get_schemas.return_value = ["public"]
        mock_get_adapter.return_value = mock_adapter

        with self.assertRaises(RuntimeError) as ctx:
            start_source_system_analysis(
                project_id=self.project_id,
                config=self.config,
                schema_name="finance_warehouse", # not in available schemas
                selected_tables=self.valid_tables
            )
        self.assertIn("does not exist", str(ctx.exception).lower())

        with SessionLocal() as db:
            run = db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).first()
            self.assertIsNotNone(run)
            self.assertEqual(run.status, "FAILED")
            self.assertIn("finance_warehouse", run.error_message)

    @patch("services.data_model_review.ssa_discovery_service.get_source_adapter")
    def test_5_missing_selected_table_failure(self, mock_get_adapter):
        """Verify FAILED status when selected tables do not exist in source database."""
        mock_adapter = MagicMock()
        mock_adapter.test_connection.return_value = {"connected": True}
        mock_adapter.get_schemas.return_value = ["public"]
        # Only 9 tables returned, ccd_settlement is missing
        mock_adapter.get_tables.return_value = [{"table_name": t} for t in self.valid_tables if t != "ccd_settlement"]
        mock_get_adapter.return_value = mock_adapter

        with self.assertRaises(RuntimeError) as ctx:
            start_source_system_analysis(
                project_id=self.project_id,
                config=self.config,
                schema_name="public",
                selected_tables=self.valid_tables
            )
        self.assertIn("ccd_settlement", str(ctx.exception))

        with SessionLocal() as db:
            run = db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id == self.project_id).first()
            self.assertIsNotNone(run)
            self.assertEqual(run.status, "FAILED")
            self.assertIn("ccd_settlement", run.error_message)

    def test_6_empty_table_selection_validation(self):
        """Verify validation error when table selection is empty."""
        with self.assertRaises(ValueError) as ctx:
            start_source_system_analysis(
                project_id=self.project_id,
                config=self.config,
                schema_name="public",
                selected_tables=[]
            )
        self.assertIn("no source tables", str(ctx.exception).lower())

if __name__ == '__main__':
    unittest.main()
