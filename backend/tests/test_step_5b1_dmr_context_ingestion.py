"""
BlueprintIQ Step 5B-1 Automated Test Suite: DMR Context Ingestion & Context Type Separation

Covers required test cases:
- TEST A: Approved Business Context + approved Source Context + source profiles -> DMR context ingestion succeeds.
- TEST B: No approved Source Context -> DMR context ingestion fails clearly.
- TEST C: Source Context exists but is not approved/locked -> ingestion fails.
- TEST D: Approved Source Context exists -> DMR does NOT read SSA.xlsx.
- TEST E: Approved Source Context exists -> DMR does NOT invoke synthetic ProfilingEngine.
- TEST F: Approved Source Context exists -> DMR does NOT connect to Project B.
- TEST G: Context type separation: VALIDATED_SOURCE_CONTEXT must remain separate from VALIDATED_DATA_MODEL.
- TEST H: Project isolation: Project A project X cannot consume project Y contexts.
- TEST I: Version information is preserved in the DMR input snapshot.
- TEST J: Existing SSA discovery & table analysis functions still operate without regression.
"""

import os
import sys
import unittest
import uuid
import datetime
from unittest.mock import patch, MagicMock

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import SessionLocal, Base, engine
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBBusinessRule,
    DBFinding, DBEvidence, DBDecision, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBSourceMetadata, DBSourceProfile,
    DBDataModelEntity
)
from models.project import ProjectCreate
from services.project_service import create_project, get_project
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review_service import run_data_model_review, get_data_model_review
from services.data_model_review.ssa_discovery_service import (
    get_source_discovery, record_table_decision, approve_source_analysis
)


def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class TestStep5B1DMRContextIngestion(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_x_id = f"proj_test_x_{uuid.uuid4().hex[:8]}"
        self.project_y_id = f"proj_test_y_{uuid.uuid4().hex[:8]}"
        self.now = _get_utc_now()

        # Create Project X
        with SessionLocal() as db:
            db_proj_x = DBProject(
                project_id=self.project_x_id,
                project_name="Airline Revenue Platform X",
                domain="Aviation",
                description="Project X for Step 5B-1 testing",
                status="IN_PROGRESS",
                current_stage="SSA",
                progress=50,
                stages=[
                    {"id": "brd", "label": "BRD", "subtitle": "Business Analysis", "status": "COMPLETED"},
                    {"id": "ssa", "label": "SSA", "subtitle": "Source System Analysis", "status": "COMPLETED"},
                    {"id": "sttm", "label": "STTM", "subtitle": "Source-to-Target Mapping", "status": "LOCKED"},
                    {"id": "readiness", "label": "READINESS", "subtitle": "Project Readiness", "status": "LOCKED"}
                ],
                documents={
                    "brd": {"status": "COMPLETED", "fileName": "BRD_X.docx"},
                    "ssa": {"status": "COMPLETED", "fileName": "SSA_X.xlsx"},
                    "sttm": {"status": "NOT_UPLOADED"}
                },
                created_at=self.now,
                updated_at=self.now
            )
            db.add(db_proj_x)

            # Create Project Y (for tenant isolation testing)
            db_proj_y = DBProject(
                project_id=self.project_y_id,
                project_name="Healthcare Analytics Y",
                domain="Healthcare",
                description="Project Y for Step 5B-1 isolation testing",
                status="IN_PROGRESS",
                current_stage="BRD",
                progress=0,
                stages=[
                    {"id": "brd", "label": "BRD", "subtitle": "Business Analysis", "status": "CURRENT"},
                    {"id": "ssa", "label": "SSA", "subtitle": "Source System Analysis", "status": "LOCKED"},
                    {"id": "sttm", "label": "STTM", "subtitle": "Source-to-Target Mapping", "status": "LOCKED"},
                    {"id": "readiness", "label": "READINESS", "subtitle": "Project Readiness", "status": "LOCKED"}
                ],
                documents={
                    "brd": {"status": "NOT_UPLOADED"},
                    "ssa": {"status": "NOT_UPLOADED"},
                    "sttm": {"status": "NOT_UPLOADED"}
                },
                created_at=self.now,
                updated_at=self.now
            )
            db.add(db_proj_y)
            db.commit()

    def _setup_approved_business_analysis(self, project_id):
        """Helper to seed approved Business Analysis context."""
        with SessionLocal() as db:
            phase = DBProjectPhase(
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="COMPLETED",
                is_locked=True,
                version=2,
                current_version=2,
                readiness_score=96,
                approved_at=self.now,
                approved_by="Lead Business Analyst",
                locked_at=self.now
            )
            db.add(phase)

            ba_data = {
                "summary": "Business understanding established.",
                "business_entities": [
                    {"entity_name": "Passenger", "description": "Air traveler", "business_purpose": "Tracks customer demographics"},
                    {"entity_name": "Flight Booking", "description": "Reservation event", "business_purpose": "Fundamental booking revenue event"}
                ],
                "requirement_analysis": {
                    "requirements": [
                        {
                            "requirement_id": "FR-001",
                            "requirement_name": "Track Flight Bookings",
                            "requirement_statement": "System shall track passenger flight bookings.",
                            "data_requirement": ["Passenger ID", "Booking Date", "Total Fare Amount"],
                            "business_rules": ["BR-01: Valid currency code required"]
                        }
                    ]
                }
            }

            final_ctx = DBFinalContext(
                context_id=f"CTX-BA-{project_id}",
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                version=2,
                context_type="VALIDATED_BUSINESS_CONTEXT",
                context_data=ba_data,
                is_active=True
            )
            db.add(final_ctx)

            # Seed DBRequirement
            req = DBRequirement(
                requirement_id="FR-001",
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_name="Track Flight Bookings",
                requirement_statement="System shall track passenger flight bookings.",
                category="FUNCTIONAL",
                business_context="Aviation Revenue Management",
                associated_rules=["BR-01"],
                data_requirements=["Passenger ID", "Booking Date", "Total Fare Amount"],
                source_evidence="BRD Section 4.1",
                assessment_status="COMPLETED",
                provenance="DOCUMENTED",
                version=2
            )
            db.add(req)

            # Seed DBBusinessRule
            br = DBBusinessRule(
                rule_id="BR-01",
                project_id=project_id,
                rule_name="Currency Validity Rule",
                rule_definition="Transactions must carry ISO 4217 standard currency code.",
                location="Section 11, Table 8",
                provenance="DOCUMENTED"
            )
            db.add(br)

            db.commit()

    def _setup_approved_source_analysis(self, project_id):
        """Helper to seed approved SSA context and source profiles."""
        with SessionLocal() as db:
            phase = DBProjectPhase(
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                status="COMPLETED",
                is_locked=True,
                version=1,
                current_version=1,
                readiness_score=94,
                approved_at=self.now,
                approved_by="Lead Data Architect",
                locked_at=self.now
            )
            db.add(phase)

            ssa_data = {
                "database_type": "postgresql",
                "database_name": "airline_core_db",
                "feasibility_status": "SUPPORTED",
                "feasibility_score": 95,
                "table_ssa": [
                    {
                        "table_name": "passenger_master",
                        "table_description": "Master reference records for travelers.",
                        "row_count": 150000,
                        "classification": {"recommended_classification": "MASTER", "status": "APPROVED", "confidence": "HIGH"},
                        "primary_key": {"columns": ["passenger_id"], "status": "OBSERVED"},
                        "foreign_keys": [],
                        "unique_keys": [{"column_name": "passport_no", "key_type": "AUTHORITATIVE"}],
                        "key_dimensions": [{"column_name": "nationality"}],
                        "key_metrics": [],
                        "historical_records": {"status": "SUPPORTED", "columns": ["effective_start_date", "effective_end_date"]},
                        "granularity": {"statement": "One row per passenger"},
                        "provenance": "PROFILED"
                    },
                    {
                        "table_name": "flight_bookings",
                        "table_description": "Atomic flight booking transaction records.",
                        "row_count": 2500000,
                        "classification": {"recommended_classification": "TRANSACTION", "status": "APPROVED", "confidence": "HIGH"},
                        "primary_key": {"columns": ["booking_id"], "status": "OBSERVED"},
                        "foreign_keys": [{"column_name": "passenger_id", "foreign_table": "passenger_master"}],
                        "unique_keys": [],
                        "key_dimensions": [{"column_name": "booking_channel"}],
                        "key_metrics": [{"column_name": "total_fare_amount"}, {"column_name": "tax_amount"}],
                        "historical_records": {"status": "CURRENT_ONLY"},
                        "granularity": {"statement": "One row per atomic booking event"},
                        "provenance": "PROFILED"
                    }
                ]
            }

            final_ctx = DBFinalContext(
                context_id=f"CTX-SSA-{project_id}",
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                version=1,
                context_type="VALIDATED_SOURCE_CONTEXT",
                context_data=ssa_data,
                is_active=True
            )
            db.add(final_ctx)

            # Metadata
            meta1 = DBSourceMetadata(
                project_id=project_id,
                schema_name="public",
                table_name="passenger_master",
                column_name="passenger_id",
                data_type="INTEGER",
                is_primary_key=True
            )
            meta2 = DBSourceMetadata(
                project_id=project_id,
                schema_name="public",
                table_name="flight_bookings",
                column_name="booking_id",
                data_type="BIGINT",
                is_primary_key=True
            )
            db.add_all([meta1, meta2])

            # Profiles
            prof1 = DBSourceProfile(
                profile_id=f"prof_{project_id}_pass_id",
                project_id=project_id,
                table_name="passenger_master",
                column_name="passenger_id",
                row_count=150000,
                null_count=0,
                null_percentage=0.0,
                distinct_count=150000,
                cardinality_ratio=1.0
            )
            prof2 = DBSourceProfile(
                profile_id=f"prof_{project_id}_book_fare",
                project_id=project_id,
                table_name="flight_bookings",
                column_name="total_fare_amount",
                row_count=2500000,
                null_count=12,
                null_percentage=0.00048,
                distinct_count=42000,
                cardinality_ratio=0.0168
            )
            db.add_all([prof1, prof2])

            db.commit()

    # -------------------------------------------------------------------------
    # TEST A: Approved Business Context + Approved Source Context -> Ingestion Succeeds
    # -------------------------------------------------------------------------
    def test_a_ingest_approved_contexts_succeeds(self):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        dmr_context = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)

        self.assertIsNotNone(dmr_context)
        self.assertEqual(dmr_context["project_id"], self.project_x_id)
        self.assertEqual(dmr_context["snapshot"]["business_context_version"], 2)
        self.assertEqual(dmr_context["snapshot"]["source_context_version"], 1)
        self.assertEqual(len(dmr_context["requirement_context"]["requirements"]), 1)
        self.assertEqual(len(dmr_context["source_context"]["tables"]), 2)
        self.assertEqual(dmr_context["source_data_profiles"]["total_profiles_count"], 2)

    # -------------------------------------------------------------------------
    # TEST B: No approved Source Context -> Ingestion Fails Clearly
    # -------------------------------------------------------------------------
    def test_b_no_approved_source_context_fails(self):
        self._setup_approved_business_analysis(self.project_x_id)
        # SSA is missing

        with self.assertRaises(ValueError) as ctx:
            DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)

        self.assertIn("Source System Analysis", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST C: Source Context exists but is NOT approved/locked -> Ingestion Fails
    # -------------------------------------------------------------------------
    def test_c_unapproved_source_context_fails(self):
        self._setup_approved_business_analysis(self.project_x_id)
        
        # Seed SSA but in DECISION_REQUIRED status and unlocked
        with SessionLocal() as db:
            phase = DBProjectPhase(
                project_id=self.project_x_id,
                phase_name="DATA_MODEL_REVIEW",
                status="DECISION_REQUIRED",
                is_locked=False,
                version=1
            )
            db.add(phase)
            db.commit()

        with self.assertRaises(ValueError) as ctx:
            DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)

        self.assertIn("pending table-level ambiguity decisions", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST D: Approved Source Context exists -> DMR does NOT read SSA.xlsx
    # -------------------------------------------------------------------------
    @patch("services.data_model_review.ssa_extractor.SSAExtractor.extract")
    def test_d_dmr_does_not_read_ssa_xlsx(self, mock_extract):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        # Run DMR
        res = run_data_model_review(self.project_x_id)
        self.assertIsNotNone(res)
        self.assertEqual(res.get("provenance"), "PROJECT_A_APPROVED_CONTEXT")
        
        # Verify SSAExtractor.extract was NEVER called
        mock_extract.assert_not_called()

    # -------------------------------------------------------------------------
    # TEST E: Approved Source Context exists -> DMR does NOT invoke synthetic ProfilingEngine
    # -------------------------------------------------------------------------
    @patch("services.data_model_review.profiling_engine.ProfilingEngine.profile")
    def test_e_dmr_does_not_invoke_synthetic_profiling(self, mock_profile):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        res = run_data_model_review(self.project_x_id)
        self.assertIsNotNone(res)

        # Verify ProfilingEngine.profile was NEVER called
        mock_profile.assert_not_called()

    # -------------------------------------------------------------------------
    # TEST F: Approved Source Context exists -> DMR does NOT connect to Project B
    # -------------------------------------------------------------------------
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter.test_connection")
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter._execute_read_query")
    def test_f_dmr_never_connects_to_project_b(self, mock_query, mock_test_conn):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        res = run_data_model_review(self.project_x_id)
        self.assertIsNotNone(res)

        # Verify adapter was never touched
        mock_test_conn.assert_not_called()
        mock_query.assert_not_called()

    # -------------------------------------------------------------------------
    # TEST G: Context Type Separation: VALIDATED_SOURCE_CONTEXT vs VALIDATED_DATA_MODEL
    # -------------------------------------------------------------------------
    def test_g_context_type_separation(self):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        # Execute DMR
        run_data_model_review(self.project_x_id)

        with SessionLocal() as db:
            # Query Source Context
            ssa_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_x_id,
                DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
                DBFinalContext.context_type == "VALIDATED_SOURCE_CONTEXT"
            ).first()

            # Query Data Model Context
            dmr_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_x_id,
                DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()

            self.assertIsNotNone(ssa_ctx, "VALIDATED_SOURCE_CONTEXT must exist")
            self.assertIsNotNone(dmr_ctx, "VALIDATED_DATA_MODEL must exist")
            self.assertNotEqual(ssa_ctx.context_id, dmr_ctx.context_id)
            self.assertNotEqual(ssa_ctx.context_type, dmr_ctx.context_type)
            self.assertEqual(ssa_ctx.context_type, "VALIDATED_SOURCE_CONTEXT")
            self.assertEqual(dmr_ctx.context_type, "VALIDATED_DATA_MODEL")

    # -------------------------------------------------------------------------
    # TEST H: Project Isolation: Project X cannot consume Project Y contexts
    # -------------------------------------------------------------------------
    def test_h_project_isolation(self):
        # Set up project X only
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        # Ingest for project Y (which has no context seeded)
        with self.assertRaises(ValueError) as ctx:
            DMRContextIngestionService.ingest_context(self.project_y_id, require_approved=True)

        self.assertIn("Business Analysis phase record not found", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST I: Version Information Preserved in DMR Input Snapshot
    # -------------------------------------------------------------------------
    def test_i_version_information_preserved(self):
        self._setup_approved_business_analysis(self.project_x_id)
        self._setup_approved_source_analysis(self.project_x_id)

        dmr_context = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        snapshot = dmr_context.get("snapshot", {})

        self.assertEqual(snapshot.get("business_context_version"), 2)
        self.assertEqual(snapshot.get("source_context_version"), 1)
        self.assertEqual(snapshot.get("requirement_context_version"), 2)
        self.assertIn("BUSINESS_ANALYSIS", snapshot.get("upstream_phases", {}))
        self.assertIn("SOURCE_SYSTEM_ANALYSIS", snapshot.get("upstream_phases", {}))

    # -------------------------------------------------------------------------
    # TEST J: Existing SSA Regression Tests Still Pass
    # -------------------------------------------------------------------------
    def test_j_ssa_regression(self):
        self._setup_approved_source_analysis(self.project_x_id)

        discovery = get_source_discovery(self.project_x_id)
        self.assertIsNotNone(discovery)
        self.assertEqual(discovery.get("database_type"), "postgresql")
        self.assertEqual(len(discovery.get("table_ssa", [])), 2)


if __name__ == "__main__":
    unittest.main()
