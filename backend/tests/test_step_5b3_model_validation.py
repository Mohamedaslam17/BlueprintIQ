"""
BlueprintIQ Step 5B-3 Automated Test Suite: Independent Data Model Validation Engine

Covers required test cases:
- TEST A: Valid model/context -> all 16 checks execute and pass.
- TEST B: Missing business evidence -> appropriate check reports UNABLE_TO_VALIDATE.
- TEST C: Conflicting evidence -> appropriate check reports CONFLICTING.
- TEST D: Requirement/model mismatch -> Business Requirement Alignment finding.
- TEST E: Data requirement/model mismatch -> Data Requirement Alignment finding.
- TEST F: Invalid grain -> Grain Validation finding.
- TEST G: Invalid measure -> Measure Validation finding.
- TEST H: Invalid relationship -> Relationship Validation finding.
- TEST I: Unsupported model element -> Unsupported/Orphan finding.
- TEST J: Source feasibility mismatch -> Source Feasibility finding.
- TEST K: Historical requirement mismatch -> Historical Data finding.
- TEST L: Version reproducibility -> validation records exact model version and upstream context versions.
- TEST M: Project isolation -> Project X cannot validate Project Y model/context.
- TEST N: Project B isolation -> validation performs zero Project B database operations.
- TEST O: No approval side effects -> validation does not create VALIDATED_DATA_MODEL or lock anything.
- TEST P: No score -> no arbitrary percentage score is produced.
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
    DBDataModel, DBDataModelEntity
)
from models.data_model_input import (
    DataModelInput, EntityInput, AttributeInput, RelationshipInput
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review.validation_engine import ModelValidationEngine
from services.data_model_review_service import validate_project_data_model, get_data_model_validation_results


def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class TestStep5B3ModelValidationEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_x_id = f"proj_val_x_{uuid.uuid4().hex[:8]}"
        self.project_y_id = f"proj_val_y_{uuid.uuid4().hex[:8]}"
        self.now = _get_utc_now()

        with SessionLocal() as db:
            # Create Project X
            db_proj_x = DBProject(
                project_id=self.project_x_id,
                project_name="Skyline Airline Data Warehouse",
                domain="Aviation",
                description="Enterprise data platform modernization for Skyline Airline.",
                status="IN_PROGRESS",
                current_stage="DMR",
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

            # Create Project Y (for isolation test)
            db_proj_y = DBProject(
                project_id=self.project_y_id,
                project_name="Retail Analytics Platform Y",
                domain="Retail",
                description="Project Y for isolation testing.",
                status="DRAFT",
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

    def _setup_approved_upstream_context(self, project_id: str):
        """Seeds approved Business Analysis and Source Context in Project A."""
        with SessionLocal() as db:
            # 1. BA Phase & Final Context
            ba_phase = DBProjectPhase(
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="APPROVED",
                version=1,
                current_version=1,
                is_locked=True
            )
            db.add(ba_phase)

            ba_ctx = DBFinalContext(
                context_id=f"CTX-BA-{project_id}",
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                version=1,
                context_type="VALIDATED_BUSINESS_CONTEXT",
                context_data={
                    "executive_summary": "Flight booking analytics warehouse requirements.",
                    "subject_areas": ["Flight Bookings", "Passenger Master", "Flight Operations"]
                },
                is_active=True
            )
            db.add(ba_ctx)

            # 2. Requirements & Data Requirements
            req1 = DBRequirement(
                requirement_id="REQ-001",
                project_id=project_id,
                requirement_name="Flight Booking Volume Analytics",
                requirement_statement="Track atomic flight ticket booking transactions and calculate total fare revenue.",
                category="FUNCTIONAL",
                business_context="Flight reservation system",
                data_requirements=["booking_id", "fare_amount", "tax_amount", "passenger_id", "flight_id"],
                assessment_status="APPROVED",
                satisfaction_status="SATISFIED",
                version=1
            )
            req2 = DBRequirement(
                requirement_id="REQ-002",
                project_id=project_id,
                requirement_name="Passenger Demographics & History",
                requirement_statement="Analyze passenger profiles with historical SCD Type 2 tracking.",
                category="FUNCTIONAL",
                business_context="Customer management",
                data_requirements=["passenger_id", "full_name", "passport_number", "effective_start_date", "effective_end_date"],
                assessment_status="APPROVED",
                satisfaction_status="SATISFIED",
                version=1
            )
            db.add(req1)
            db.add(req2)

            # 3. SSA Phase & Final Context
            ssa_phase = DBProjectPhase(
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                status="APPROVED",
                version=1,
                current_version=1,
                is_locked=True
            )
            db.add(ssa_phase)

            ssa_ctx = DBFinalContext(
                context_id=f"CTX-SSA-{project_id}",
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                version=1,
                context_type="VALIDATED_SOURCE_CONTEXT",
                context_data={
                    "database_type": "postgresql",
                    "database_name": "airline_db",
                    "feasibility_status": "SUPPORTED",
                    "tables_count": 2,
                    "tables": [
                        {
                            "table_name": "passenger_master",
                            "table_description": "Master passenger records",
                            "associated_attributes": [
                                {"column_name": "passenger_id", "data_type": "integer"},
                                {"column_name": "full_name", "data_type": "varchar"},
                                {"column_name": "passport_number", "data_type": "varchar"},
                                {"column_name": "effective_start_date", "data_type": "date"},
                                {"column_name": "effective_end_date", "data_type": "date"}
                            ],
                            "historical_records": {"status": "SUPPORTED"}
                        },
                        {
                            "table_name": "flight_bookings",
                            "table_description": "Flight booking transaction records",
                            "associated_attributes": [
                                {"column_name": "booking_id", "data_type": "integer"},
                                {"column_name": "passenger_id", "data_type": "integer"},
                                {"column_name": "flight_id", "data_type": "integer"},
                                {"column_name": "fare_amount", "data_type": "numeric"},
                                {"column_name": "tax_amount", "data_type": "numeric"}
                            ],
                            "historical_records": {"status": "CURRENT_ONLY"}
                        }
                    ]
                },
                is_active=True
            )
            db.add(ssa_ctx)

            # 4. Source Profiles
            src_prof1 = DBSourceProfile(
                profile_id=f"prof_{project_id}_1",
                project_id=project_id,
                table_name="passenger_master",
                column_name="passenger_id",
                row_count=50000,
                null_count=0
            )
            src_prof2 = DBSourceProfile(
                profile_id=f"prof_{project_id}_2",
                project_id=project_id,
                table_name="flight_bookings",
                column_name="booking_id",
                row_count=1000000,
                null_count=0
            )
            db.add(src_prof1)
            db.add(src_prof2)
            db.commit()

    def _build_valid_canonical_model(self, project_id: str) -> DataModelInput:
        """Constructs a fully valid, standards-compliant canonical Kimball Star Schema model."""
        return DataModelInput(
            model_id=f"model_valid_{project_id}",
            project_id=project_id,
            model_name="Skyline Star Schema Warehouse Model",
            model_version=1,
            model_type="PROPOSED",
            description="Kimball star schema for flight booking analytics and passenger management.",
            source_format="JSON",
            status="PROPOSED",
            entities=[
                EntityInput(
                    entity_id="dim_passenger",
                    entity_name="dim_passenger",
                    entity_type="DIMENSION",
                    description="Passenger reference dimension",
                    grain="One row per passenger version",
                    business_purpose="Passenger Demographics & History analysis",
                    primary_key=["passenger_id"],
                    business_keys=["passport_number"],
                    surrogate_key="passenger_id",
                    scd_type="TYPE_2",
                    attributes=[
                        AttributeInput(
                            attribute_id="passenger_id",
                            attribute_name="passenger_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY",
                            source_reference="passenger_master.passenger_id"
                        ),
                        AttributeInput(
                            attribute_id="passport_number",
                            attribute_name="passport_number",
                            data_type="VARCHAR(50)",
                            nullable=False,
                            role="BUSINESS_KEY",
                            source_reference="passenger_master.passport_number"
                        ),
                        AttributeInput(
                            attribute_id="full_name",
                            attribute_name="full_name",
                            data_type="VARCHAR(100)",
                            nullable=True,
                            role="ATTRIBUTE",
                            source_reference="passenger_master.full_name"
                        ),
                        AttributeInput(
                            attribute_id="effective_start_date",
                            attribute_name="effective_start_date",
                            data_type="DATE",
                            nullable=False,
                            role="ATTRIBUTE",
                            source_reference="passenger_master.effective_start_date"
                        ),
                        AttributeInput(
                            attribute_id="effective_end_date",
                            attribute_name="effective_end_date",
                            data_type="DATE",
                            nullable=True,
                            role="ATTRIBUTE",
                            source_reference="passenger_master.effective_end_date"
                        )
                    ]
                ),
                EntityInput(
                    entity_id="dim_flight",
                    entity_name="dim_flight",
                    entity_type="DIMENSION",
                    description="Flight schedule dimension",
                    grain="One row per scheduled flight",
                    business_purpose="Flight Operations",
                    primary_key=["flight_id"],
                    surrogate_key="flight_id",
                    attributes=[
                        AttributeInput(
                            attribute_id="flight_id",
                            attribute_name="flight_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY",
                            source_reference="flight_bookings.flight_id"
                        ),
                        AttributeInput(
                            attribute_id="flight_number",
                            attribute_name="flight_number",
                            data_type="VARCHAR(20)",
                            nullable=True,
                            role="ATTRIBUTE",
                            source_reference="flight_bookings.flight_id"
                        )
                    ]
                ),
                EntityInput(
                    entity_id="fact_flight_booking",
                    entity_name="fact_flight_booking",
                    entity_type="FACT",
                    description="Atomic flight booking transactions",
                    grain="One row per atomic ticket booking transaction",
                    business_purpose="Flight Booking Volume Analytics",
                    primary_key=["booking_id"],
                    measures=["fare_amount", "tax_amount"],
                    attributes=[
                        AttributeInput(
                            attribute_id="booking_id",
                            attribute_name="booking_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY",
                            source_reference="flight_bookings.booking_id"
                        ),
                        AttributeInput(
                            attribute_id="passenger_id",
                            attribute_name="passenger_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="FOREIGN_KEY",
                            source_reference="flight_bookings.passenger_id"
                        ),
                        AttributeInput(
                            attribute_id="flight_id",
                            attribute_name="flight_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="FOREIGN_KEY",
                            source_reference="flight_bookings.flight_id"
                        ),
                        AttributeInput(
                            attribute_id="fare_amount",
                            attribute_name="fare_amount",
                            data_type="NUMERIC(12,2)",
                            nullable=False,
                            role="MEASURE",
                            source_reference="flight_bookings.fare_amount"
                        ),
                        AttributeInput(
                            attribute_id="tax_amount",
                            attribute_name="tax_amount",
                            data_type="NUMERIC(12,2)",
                            nullable=False,
                            role="MEASURE",
                            source_reference="flight_bookings.tax_amount"
                        )
                    ]
                )
            ],
            relationships=[
                RelationshipInput(
                    relationship_id="rel_fact_passenger",
                    from_entity="fact_flight_booking",
                    from_attributes=["passenger_id"],
                    to_entity="dim_passenger",
                    to_attributes=["passenger_id"],
                    relationship_type="ONE_TO_MANY"
                ),
                RelationshipInput(
                    relationship_id="rel_fact_flight",
                    from_entity="fact_flight_booking",
                    from_attributes=["flight_id"],
                    to_entity="dim_flight",
                    to_attributes=["flight_id"],
                    relationship_type="ONE_TO_MANY"
                )
            ],
            created_by="Lead Data Architect"
        )

    # -------------------------------------------------------------------------
    # TEST A: Valid model/context -> all 16 checks execute and pass
    # -------------------------------------------------------------------------
    def test_a_valid_model_all_16_checks_execute(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        res = validate_project_data_model(self.project_x_id)

        self.assertIsNotNone(res)
        self.assertEqual(len(res["checks"]), 16)
        self.assertEqual(res["overall_status"], "VALIDATED")
        self.assertEqual(res["findings_summary"]["high_severity"], 0)

        check_ids = [c["check_id"] for c in res["checks"]]
        self.assertIn("CHK_01_BUSINESS_REQ_ALIGNMENT", check_ids)
        self.assertIn("CHK_02_DATA_REQ_ALIGNMENT", check_ids)
        self.assertIn("CHK_03_BUSINESS_PROCESS_VALIDATION", check_ids)
        self.assertIn("CHK_04_FACT_VALIDATION", check_ids)
        self.assertIn("CHK_05_GRAIN_VALIDATION", check_ids)
        self.assertIn("CHK_06_MEASURE_VALIDATION", check_ids)
        self.assertIn("CHK_07_DIMENSION_VALIDATION", check_ids)
        self.assertIn("CHK_08_ATTRIBUTE_VALIDATION", check_ids)
        self.assertIn("CHK_09_KEY_VALIDATION", check_ids)
        self.assertIn("CHK_10_RELATIONSHIP_VALIDATION", check_ids)
        self.assertIn("CHK_11_HISTORICAL_DATA_VALIDATION", check_ids)
        self.assertIn("CHK_12_DIMENSIONAL_PATTERN_VALIDATION", check_ids)
        self.assertIn("CHK_13_SOURCE_FEASIBILITY_VALIDATION", check_ids)
        self.assertIn("CHK_14_MODEL_COMPLETENESS_VALIDATION", check_ids)
        self.assertIn("CHK_15_MODEL_CONSISTENCY_VALIDATION", check_ids)
        self.assertIn("CHK_16_UNSUPPORTED_ORPHAN_ELEMENTS", check_ids)

    # -------------------------------------------------------------------------
    # TEST B: Missing business evidence -> appropriate check reports UNABLE_TO_VALIDATE
    # -------------------------------------------------------------------------
    def test_b_missing_business_evidence_reports_unable_to_validate(self):
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        # Empty context with no requirements
        empty_ctx = {
            "project_id": self.project_x_id,
            "requirement_context": {"requirements": []},
            "data_requirements_context": {"data_requirements": []}
        }
        engine = ModelValidationEngine(dmr_context=empty_ctx, model=valid_model)
        res = engine.validate()

        chk_1 = next(c for c in res["checks"] if c["check_id"] == "CHK_01_BUSINESS_REQ_ALIGNMENT")
        chk_2 = next(c for c in res["checks"] if c["check_id"] == "CHK_02_DATA_REQ_ALIGNMENT")

        self.assertEqual(chk_1["status"], "UNABLE_TO_VALIDATE")
        self.assertEqual(chk_2["status"], "UNABLE_TO_VALIDATE")

    # -------------------------------------------------------------------------
    # TEST C: Conflicting evidence -> appropriate check reports CONFLICTING
    # -------------------------------------------------------------------------
    def test_c_conflicting_evidence_reports_conflicting(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        
        # Introduce incompatible data types in relationship (INTEGER vs VARCHAR)
        model.entities[0].attributes[0].data_type = "VARCHAR(50)" # dim_passenger.passenger_id = VARCHAR
        model.entities[2].attributes[1].data_type = "INTEGER"      # fact_flight_booking.passenger_id = INTEGER

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_15 = next(c for c in res["checks"] if c["check_id"] == "CHK_15_MODEL_CONSISTENCY_VALIDATION")
        self.assertEqual(chk_15["status"], "CONFLICTING")
        self.assertEqual(chk_15["severity"], "HIGH")

    # -------------------------------------------------------------------------
    # TEST D: Requirement/model mismatch -> Business Requirement Alignment finding
    # -------------------------------------------------------------------------
    def test_d_requirement_model_mismatch_findings(self):
        self._setup_approved_upstream_context(self.project_x_id)
        
        # Add extra unmodeled requirement to Project X
        with SessionLocal() as db:
            unmodeled_req = DBRequirement(
                requirement_id="REQ-099",
                project_id=self.project_x_id,
                requirement_name="Crew Scheduling Rostering Optimization",
                requirement_statement="Analyze cockpit crew fatigue and roster schedules.",
                category="FUNCTIONAL",
                version=1
            )
            db.add(unmodeled_req)
            db.commit()

        valid_model = self._build_valid_canonical_model(self.project_x_id)
        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=valid_model)
        res = engine.validate()

        chk_1 = next(c for c in res["checks"] if c["check_id"] == "CHK_01_BUSINESS_REQ_ALIGNMENT")
        self.assertIn(chk_1["status"], ["PARTIALLY_VALIDATED", "NOT_VALIDATED"])
        self.assertEqual(chk_1["severity"], "HIGH")
        self.assertTrue(any("REQ-099" in f["title"] or "REQ-099" in str(f.get("affected_requirements")) for f in chk_1["findings"]))

    # -------------------------------------------------------------------------
    # TEST E: Data requirement/model mismatch -> Data Requirement Alignment finding
    # -------------------------------------------------------------------------
    def test_e_data_requirement_mismatch_findings(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)

        # Remove 'tax_amount' from the model
        model.entities[2].attributes = [a for a in model.entities[2].attributes if a.attribute_name != "tax_amount"]
        model.entities[2].measures = ["fare_amount"]

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_2 = next(c for c in res["checks"] if c["check_id"] == "CHK_02_DATA_REQ_ALIGNMENT")
        self.assertEqual(chk_2["status"], "PARTIALLY_VALIDATED")
        self.assertEqual(chk_2["severity"], "HIGH")
        self.assertTrue(any("tax_amount" in f["title"] for f in chk_2["findings"]))

    # -------------------------------------------------------------------------
    # TEST F: Invalid grain -> Grain Validation finding
    # -------------------------------------------------------------------------
    def test_f_invalid_grain_finding(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        # Clear grain on fact table
        model.entities[2].grain = None

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_5 = next(c for c in res["checks"] if c["check_id"] == "CHK_05_GRAIN_VALIDATION")
        self.assertEqual(chk_5["status"], "NOT_VALIDATED")
        self.assertEqual(chk_5["severity"], "HIGH")
        self.assertTrue(any("Missing Explicit Grain" in f["title"] for f in chk_5["findings"]))

    # -------------------------------------------------------------------------
    # TEST G: Invalid measure -> Measure Validation finding
    # -------------------------------------------------------------------------
    def test_g_invalid_measure_non_numeric_type(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        # Set fare_amount data type to VARCHAR
        for a in model.entities[2].attributes:
            if a.attribute_name == "fare_amount":
                a.data_type = "VARCHAR(50)"

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_6 = next(c for c in res["checks"] if c["check_id"] == "CHK_06_MEASURE_VALIDATION")
        self.assertEqual(chk_6["status"], "NOT_VALIDATED")
        self.assertEqual(chk_6["severity"], "HIGH")
        self.assertTrue(any("Invalid Data Type for Measure" in f["title"] for f in chk_6["findings"]))

    # -------------------------------------------------------------------------
    # TEST H: Invalid relationship -> Relationship Validation finding
    # -------------------------------------------------------------------------
    def test_h_invalid_relationship_missing_endpoint(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        # Clear all relationships
        model.relationships = []

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_10 = next(c for c in res["checks"] if c["check_id"] == "CHK_10_RELATIONSHIP_VALIDATION")
        self.assertEqual(chk_10["status"], "NOT_VALIDATED")
        self.assertEqual(chk_10["severity"], "HIGH")

    # -------------------------------------------------------------------------
    # TEST I: Unsupported model element -> Unsupported/Orphan finding
    # -------------------------------------------------------------------------
    def test_i_unsupported_orphan_element_finding(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        
        # Add an orphan entity completely unrelated to aviation or requirements
        orphan = EntityInput(
            entity_id="dim_cryptocurrency_ledger",
            entity_name="dim_cryptocurrency_ledger",
            entity_type="DIMENSION",
            description="", # empty description
            business_purpose="", # empty purpose
            attributes=[
                AttributeInput(attribute_id="crypto_id", attribute_name="crypto_id", data_type="INTEGER")
            ]
        )
        model.entities.append(orphan)

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_16 = next(c for c in res["checks"] if c["check_id"] == "CHK_16_UNSUPPORTED_ORPHAN_ELEMENTS")
        self.assertEqual(chk_16["status"], "NOT_VALIDATED")
        self.assertEqual(chk_16["severity"], "MEDIUM")
        self.assertTrue(any("dim_cryptocurrency_ledger" in f["title"] for f in chk_16["findings"]))

    # -------------------------------------------------------------------------
    # TEST J: Source feasibility mismatch -> Source Feasibility finding
    # -------------------------------------------------------------------------
    def test_j_source_feasibility_mismatch_unsupported_column(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        
        # Point passenger_id source_reference to non-existent source column
        model.entities[0].attributes[0].source_reference = "passenger_master.nonexistent_biometric_iris_code"

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_13 = next(c for c in res["checks"] if c["check_id"] == "CHK_13_SOURCE_FEASIBILITY_VALIDATION")
        self.assertEqual(chk_13["status"], "NOT_VALIDATED")
        self.assertEqual(chk_13["severity"], "HIGH")
        self.assertTrue(any("nonexistent_biometric_iris_code" in f["title"] for f in chk_13["findings"]))

    # -------------------------------------------------------------------------
    # TEST K: Historical requirement mismatch -> Historical Data finding
    # -------------------------------------------------------------------------
    def test_k_historical_requirement_mismatch(self):
        self._setup_approved_upstream_context(self.project_x_id)
        model = self._build_valid_canonical_model(self.project_x_id)
        
        # Dimension is TYPE_2 but remove effective date attributes
        model.entities[0].scd_type = "TYPE_2"
        model.entities[0].attributes = [
            a for a in model.entities[0].attributes
            if a.attribute_name not in ["effective_start_date", "effective_end_date"]
        ]

        dmr_ctx = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)
        engine = ModelValidationEngine(dmr_context=dmr_ctx, model=model)
        res = engine.validate()

        chk_11 = next(c for c in res["checks"] if c["check_id"] == "CHK_11_HISTORICAL_DATA_VALIDATION")
        self.assertEqual(chk_11["status"], "NOT_VALIDATED")
        self.assertEqual(chk_11["severity"], "HIGH")
        self.assertTrue(any("SCD TYPE_2 Without History Attributes" in f["title"] for f in chk_11["findings"]))

    # -------------------------------------------------------------------------
    # TEST L: Version reproducibility -> binds exact model & context versions
    # -------------------------------------------------------------------------
    def test_l_version_reproducibility(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model_v1 = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model_v1)

        res_v1 = validate_project_data_model(self.project_x_id, model_version=1)
        self.assertEqual(res_v1["model_version"], 1)
        self.assertEqual(res_v1["upstream_snapshot"]["business_context_version"], 1)
        self.assertEqual(res_v1["upstream_snapshot"]["source_context_version"], 1)

    # -------------------------------------------------------------------------
    # TEST M: Project isolation -> Project X cannot validate Project Y
    # -------------------------------------------------------------------------
    def test_m_project_isolation(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model_x = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model_x)

        # Attempt to validate for Project Y (which has no model or context)
        with self.assertRaises(ValueError) as ctx:
            validate_project_data_model(self.project_y_id)

        self.assertIn("No active data model found", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST N: Project B isolation -> zero Project B DB operations
    # -------------------------------------------------------------------------
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter.test_connection")
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter._execute_read_query")
    def test_n_project_b_isolation(self, mock_query, mock_test_conn):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        validate_project_data_model(self.project_x_id)

        # Ensure adapter was never touched
        mock_test_conn.assert_not_called()
        mock_query.assert_not_called()

    # -------------------------------------------------------------------------
    # TEST O: No approval side effects -> does NOT create VALIDATED_DATA_MODEL
    # -------------------------------------------------------------------------
    def test_o_no_approval_side_effects(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        validate_project_data_model(self.project_x_id)

        with SessionLocal() as db:
            # Verify VALIDATED_DATA_MODEL was NOT created
            dmr_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_x_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            self.assertIsNone(dmr_ctx, "Validation Engine must NOT create VALIDATED_DATA_MODEL.")

    # -------------------------------------------------------------------------
    # TEST P: No percentage score -> NO arbitrary percentage score generated
    # -------------------------------------------------------------------------
    def test_p_no_arbitrary_percentage_score(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        res = validate_project_data_model(self.project_x_id)

        self.assertNotIn("score", res)
        self.assertNotIn("percentage", res)
        self.assertNotIn("modelingScore", res)
        self.assertIn("overall_status", res)
        self.assertIn("findings_summary", res)

    # -------------------------------------------------------------------------
    # TEST Q: No silent model changes -> validation is strictly read-only
    # -------------------------------------------------------------------------
    def test_q_no_silent_model_changes(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        with SessionLocal() as db:
            m_before = db.query(DBDataModel).filter(
                DBDataModel.project_id == self.project_x_id,
                DBDataModel.is_active == True
            ).first()
            self.assertIsNotNone(m_before)
            version_before = m_before.model_version
            status_before = m_before.status
            entities_count_before = db.query(DBDataModelEntity).filter(
                DBDataModelEntity.project_id == self.project_x_id
            ).count()

        # Run validation
        validate_project_data_model(self.project_x_id)

        with SessionLocal() as db:
            m_after = db.query(DBDataModel).filter(
                DBDataModel.project_id == self.project_x_id,
                DBDataModel.is_active == True
            ).first()
            self.assertEqual(m_after.model_version, version_before)
            self.assertEqual(m_after.status, status_before)
            entities_count_after = db.query(DBDataModelEntity).filter(
                DBDataModelEntity.project_id == self.project_x_id
            ).count()
            self.assertEqual(entities_count_after, entities_count_before)

    # -------------------------------------------------------------------------
    # TEST R: Evidence & finding standard schema compliance
    # -------------------------------------------------------------------------
    def test_r_evidence_and_finding_standard_schema(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        # Introduce a flaw (missing grain) to generate a finding
        valid_model.entities[2].grain = ""
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        res = validate_project_data_model(self.project_x_id)
        self.assertGreater(len(res["all_findings"]), 0)

        for finding in res["all_findings"]:
            self.assertIn("validation_id", finding)
            self.assertIn("model_version", finding)
            self.assertIn("validation_area", finding)
            self.assertIn("validation_status", finding)
            self.assertIn("severity", finding)
            self.assertIn(finding["severity"], ["HIGH", "MEDIUM", "LOW"])
            self.assertIn("confidence", finding)
            self.assertIn("traceability_status", finding)
            self.assertEqual(finding["traceability_status"], "LIMITATION_GRAPH_DEFERRED")

    # -------------------------------------------------------------------------
    # TEST S: Source limitation distinguished from modeling defect
    # -------------------------------------------------------------------------
    def test_s_source_limitation_distinguished_from_model_defect(self):
        self._setup_approved_upstream_context(self.project_x_id)
        valid_model = self._build_valid_canonical_model(self.project_x_id)
        DataModelService.submit_data_model(self.project_x_id, valid_model)

        res = validate_project_data_model(self.project_x_id)
        chk_13 = next(c for c in res["checks"] if c["check_id"] == "CHK_13_SOURCE_FEASIBILITY_VALIDATION")
        self.assertEqual(chk_13["status"], "VALIDATED")


if __name__ == "__main__":
    unittest.main()

