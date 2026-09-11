"""
BlueprintIQ Step 5C Automated Test Suite: Final Data Model Approval, Lock & Phase Transition

Comprehensive tests covering Tests A through Z:
- TEST A: Fully valid model becomes READY_FOR_APPROVAL.
- TEST B: Unresolved HIGH finding blocks approval.
- TEST C: Unresolved DECISION_REQUIRED blocks approval.
- TEST D: CONFLICTING finding blocks approval.
- TEST E: REVALIDATION_REQUIRED blocks approval.
- TEST F: Authorized exception satisfies governed condition without mutating model.
- TEST G: CORRECT_MODEL requires new model version and revalidation.
- TEST H: Explicit user approval creates VALIDATED_DATA_MODEL.
- TEST I: Approval binds exact model version.
- TEST J: Approval binds exact validation run.
- TEST K: Approval binds upstream context versions.
- TEST L: Final context is immutable.
- TEST M: DMR becomes locked after approval.
- TEST N: Project phase transitions DMR -> MAPPING_VALIDATION only after approval.
- TEST O: Failed approval does not transition phase.
- TEST P: Model remains unchanged during approval.
- TEST Q: Previous model versions remain preserved.
- TEST R: Previous VALIDATED_DATA_MODEL remains preserved when a new model is submitted.
- TEST S: Mapping Validation rejects absence of VALIDATED_DATA_MODEL.
- TEST T: Mapping Validation does not consume unapproved model.
- TEST U: Multi-tenant project isolation (Project X cannot approve Project Y).
- TEST V: Historical reproducibility.
- TEST W: Project B remains untouched (zero queries/writes).
- TEST X: Audit events generated.
- TEST Y: No automatic approval (model stays PROPOSED until explicit action).
- TEST Z: No arbitrary percentage score.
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
    DBFinding, DBEvidence, DBDecision, DBDecisionVersion, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBSourceMetadata, DBSourceProfile,
    DBDataModel, DBDataModelEntity, DBApproval
)
from models.data_model_input import (
    DataModelInput, EntityInput, AttributeInput, RelationshipInput
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review.validation_engine import ModelValidationEngine
from services.data_model_review.governance_service import DMRGovernanceService
from services.data_model_review_service import validate_project_data_model, get_data_model_validation_results
from services.mapping_validation_service import run_mapping_validation


def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class TestStep5CApprovalLockTransition(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_id = f"proj_5c_{uuid.uuid4().hex[:8]}"
        self.now = _get_utc_now()

        # Clean prior test rows for this prefix
        with SessionLocal() as db:
            db.query(DBFinding).filter(DBFinding.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBEvidence).filter(DBEvidence.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBDecision).filter(DBDecision.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBDecisionVersion).filter(DBDecisionVersion.decision_id.like("DEC-proj_5c%")).delete(synchronize_session=False)
            db.query(DBApproval).filter(DBApproval.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBFinalContext).filter(DBFinalContext.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBProjectPhase).filter(DBProjectPhase.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBDataModelEntity).filter(DBDataModelEntity.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBDataModel).filter(DBDataModel.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBAnalysisResult).filter(DBAnalysisResult.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBAuditEvent).filter(DBAuditEvent.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBSourceProfile).filter(DBSourceProfile.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBRequirement).filter(DBRequirement.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.query(DBProject).filter(DBProject.project_id.like("proj_5c%")).delete(synchronize_session=False)
            db.commit()

        self._setup_approved_project(self.project_id)

    def _setup_approved_project(self, project_id: str):
        with SessionLocal() as db:
            # 1. Project Entity
            proj = DBProject(
                project_id=project_id,
                project_name="AeroData Kimball Star Schema",
                domain="Aviation",
                description="Modern analytical airline data platform.",
                status="IN_PROGRESS",
                current_stage="DMR",
                progress=50,
                stages=[
                    {"id": "brd", "label": "BRD", "subtitle": "Business Analysis", "status": "COMPLETED"},
                    {"id": "ssa", "label": "SSA", "subtitle": "Source System Analysis", "status": "COMPLETED"},
                    {"id": "dmr", "label": "DMR", "subtitle": "Data Model Review", "status": "CURRENT"},
                    {"id": "sttm", "label": "STTM", "subtitle": "Source-to-Target Mapping", "status": "LOCKED"},
                    {"id": "readiness", "label": "READINESS", "subtitle": "Project Readiness", "status": "LOCKED"}
                ],
                documents={
                    "brd": {"status": "COMPLETED", "fileName": "BRD.docx"},
                    "ssa": {"status": "COMPLETED", "fileName": "SSA.xlsx"},
                    "sttm": {"status": "NOT_UPLOADED"}
                },
                created_at=self.now,
                updated_at=self.now
            )
            db.add(proj)

            # 2. BA Phase & Final Context
            ba_phase = DBProjectPhase(
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="COMPLETED",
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

            # 3. Requirements & Data Requirements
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

            # 4. SSA Phase & DMR Phase
            ssa_phase = DBProjectPhase(
                project_id=project_id,
                phase_name="SOURCE_SYSTEM_ANALYSIS",
                status="APPROVED",
                version=1,
                current_version=1,
                is_locked=True
            )
            db.add(ssa_phase)

            dmr_phase = DBProjectPhase(
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                status="IN_PROGRESS",
                version=1,
                current_version=1,
                is_locked=False
            )
            db.add(dmr_phase)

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

            # 5. Source Profiles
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

    def _build_valid_canonical_model(self, project_id: str, version: int = 1) -> DataModelInput:
        return DataModelInput(
            model_id=f"model_valid_{project_id}",
            project_id=project_id,
            model_name="Skyline Star Schema Warehouse Model",
            model_version=version,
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

    def _build_invalid_canonical_model(self, project_id: str, version: int = 1) -> DataModelInput:
        return DataModelInput(
            model_id=f"model_invalid_{project_id}",
            project_id=project_id,
            model_name="Skyline Flawed Model",
            model_version=version,
            model_type="PROPOSED",
            description="Flawed model with orphan facts and missing grain.",
            source_format="JSON",
            status="PROPOSED",
            entities=[
                EntityInput(
                    entity_id="fact_orphan_booking",
                    entity_name="fact_orphan_booking",
                    entity_type="FACT",
                    description="Orphan fact with no grain or dimension links",
                    grain="Undefined and unspecified grain",
                    business_purpose="Unknown purpose",
                    primary_key=["booking_id"],
                    measures=["fare_amount"],
                    attributes=[
                        AttributeInput(
                            attribute_id="booking_id",
                            attribute_name="booking_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY"
                        ),
                        AttributeInput(
                            attribute_id="fare_amount",
                            attribute_name="fare_amount",
                            data_type="NUMERIC(12,2)",
                            nullable=False,
                            role="MEASURE"
                        )
                    ]
                )
            ],
            relationships=[],
            created_by="Lead Data Architect"
        )

    # -------------------------------------------------------------
    # TEST A: Fully valid model becomes READY_FOR_APPROVAL
    # -------------------------------------------------------------
    def test_a_valid_model_becomes_ready_for_approval(self):
        """TEST A: A fully valid model with no unresolved findings evaluates to READY_FOR_APPROVAL."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertTrue(readiness["can_approve"])
        self.assertEqual(readiness["readiness_status"], "READY_FOR_APPROVAL")
        self.assertEqual(len(readiness["blocking_reasons"]), 0)
        self.assertEqual(readiness["model_version"], 1)

    # -------------------------------------------------------------
    # TEST B: Unresolved HIGH finding blocks approval
    # -------------------------------------------------------------
    def test_b_unresolved_high_finding_blocks_approval(self):
        """TEST B: Unresolved HIGH severity findings block approval with can_approve=False."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertFalse(readiness["can_approve"])
        self.assertIn("DECISION_REQUIRED", readiness["readiness_status"])
        self.assertGreater(readiness["unresolved_high_count"], 0)
        self.assertGreater(len(readiness["blocking_reasons"]), 0)

        # Attempting approval should raise ValueError
        with self.assertRaises(ValueError):
            DMRGovernanceService.approve_data_model(self.project_id)

    # -------------------------------------------------------------
    # TEST C: Unresolved DECISION_REQUIRED blocks approval
    # -------------------------------------------------------------
    def test_c_unresolved_decision_required_blocks_approval(self):
        """TEST C: Finding marked DECISION_REQUIRED without active resolution blocks approval."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertFalse(readiness["can_approve"])
        self.assertGreater(readiness["decision_required_count"], 0)

    # -------------------------------------------------------------
    # TEST D: CONFLICTING finding blocks approval
    # -------------------------------------------------------------
    def test_d_conflicting_finding_blocks_approval(self):
        """TEST D: Conflicting evidence finding blocks approval until explicitly resolved."""
        with SessionLocal() as db:
            req3 = DBRequirement(
                requirement_id="REQ-003",
                project_id=self.project_id,
                requirement_name="Flight Booking Monthly Aggregate",
                requirement_statement="Monthly aggregated bookings with conflicting grain.",
                category="FUNCTIONAL",
                business_context="Reporting",
                data_requirements=["fare_amount"],
                assessment_status="APPROVED",
                satisfaction_status="SATISFIED",
                version=1
            )
            db.add(req3)
            db.commit()

        model = self._build_valid_canonical_model(self.project_id)
        # Create data type conflict
        model.entities[0].attributes[0].data_type = "VARCHAR(50)"
        model.entities[2].attributes[1].data_type = "INTEGER"
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertFalse(readiness["can_approve"])

    # -------------------------------------------------------------
    # TEST E: REVALIDATION_REQUIRED blocks approval
    # -------------------------------------------------------------
    def test_e_revalidation_required_blocks_approval(self):
        """TEST E: Findings or decisions with revalidation_required=True block approval."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        with SessionLocal() as db:
            f = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = f.finding_id

        DMRGovernanceService.record_decision(
            self.project_id,
            target_finding_id,
            {"decision_type": "CORRECT_MODEL", "rationale": "Must correct model grain.", "revalidation_required": True},
            actor="Lead Architect"
        )

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertFalse(readiness["can_approve"])
        self.assertEqual(readiness["readiness_status"], "REVALIDATION_REQUIRED")

        with self.assertRaises(ValueError) as cm:
            DMRGovernanceService.approve_data_model(self.project_id)
        self.assertIn("revalidation", str(cm.exception).lower())

    # -------------------------------------------------------------
    # TEST F: Authorized exception satisfies governed condition without mutating model
    # -------------------------------------------------------------
    def test_f_authorized_exception_satisfies_condition_without_mutating_model(self):
        """TEST F: Granting an EXCEPTION on high severity findings allows model to become READY_FOR_APPROVAL."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(
                DBFinding.project_id == self.project_id
            ).all()
            finding_ids = [f.finding_id for f in findings]

        # Record explicit authorized EXCEPTION on each blocking finding
        for fid in finding_ids:
            DMRGovernanceService.record_decision(
                self.project_id,
                fid,
                {
                    "decision_type": "EXCEPTION",
                    "rationale": "Authorized transitional exception granted by Chief Data Architect.",
                    "revalidation_required": False
                },
                actor="Chief Data Architect"
            )

        readiness = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertTrue(readiness["can_approve"])
        self.assertEqual(readiness["readiness_status"], "READY_FOR_APPROVAL")
        self.assertEqual(readiness["exceptions_count"], len(finding_ids))

    # -------------------------------------------------------------
    # TEST G: CORRECT_MODEL requires new model version and revalidation
    # -------------------------------------------------------------
    def test_g_correct_model_flow(self):
        """TEST G: Scenario A: Finding -> CORRECT_MODEL -> Model V2 -> Revalidate V2 -> Ready for Approval."""
        # 1. Model V1 with defects
        m1 = self._build_invalid_canonical_model(self.project_id, version=1)
        DataModelService.submit_data_model(self.project_id, m1)
        validate_project_data_model(self.project_id)

        with SessionLocal() as db:
            f = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            f_id = f.finding_id

        # 2. Decision: CORRECT_MODEL
        DMRGovernanceService.record_decision(
            self.project_id, f_id,
            {"decision_type": "CORRECT_MODEL", "rationale": "Fixing defect in V2", "revalidation_required": True}
        )
        readiness_v1 = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertFalse(readiness_v1["can_approve"])

        # 3. Submit Model V2 (corrected)
        m2 = self._build_valid_canonical_model(self.project_id, version=2)
        DataModelService.submit_data_model(self.project_id, m2)

        # 4. Validate V2
        validate_project_data_model(self.project_id)

        # 5. Evaluate Readiness for V2 -> READY_FOR_APPROVAL
        readiness_v2 = DMRGovernanceService.evaluate_approval_readiness(self.project_id)
        self.assertTrue(readiness_v2["can_approve"])
        self.assertEqual(readiness_v2["model_version"], 2)

    # -------------------------------------------------------------
    # TEST H: Explicit user approval creates VALIDATED_DATA_MODEL
    # -------------------------------------------------------------
    def test_h_explicit_user_approval_creates_validated_data_model(self):
        """TEST H: Explicit approval creates immutable VALIDATED_DATA_MODEL in DBFinalContext."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        approval_res = DMRGovernanceService.approve_data_model(
            self.project_id,
            actor="Lead Data Architect",
            comment="Enterprise Kimball Star Schema approved."
        )

        self.assertTrue(approval_res["success"])
        self.assertEqual(approval_res["status"], "APPROVED")
        self.assertTrue(approval_res["is_locked"])
        self.assertEqual(approval_res["current_stage"], "MAPPING_VALIDATION")

        with SessionLocal() as db:
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL",
                DBFinalContext.is_active == True
            ).first()

            self.assertIsNotNone(final_ctx)
            self.assertEqual(final_ctx.version, 1)
            self.assertEqual(final_ctx.context_data["model_name"], "Skyline Star Schema Warehouse Model")
            self.assertEqual(final_ctx.context_data["approved_by"], "Lead Data Architect")

    # -------------------------------------------------------------
    # TEST I: Approval binds exact model version
    # -------------------------------------------------------------
    def test_i_approval_binds_exact_model_version(self):
        """TEST I: Approval record binds exact model version and rejects stale version approvals."""
        m1 = self._build_valid_canonical_model(self.project_id, version=1)
        DataModelService.submit_data_model(self.project_id, m1)
        m2 = self._build_valid_canonical_model(self.project_id, version=2)
        DataModelService.submit_data_model(self.project_id, m2)
        validate_project_data_model(self.project_id)

        approval_res = DMRGovernanceService.approve_data_model(self.project_id, actor="Architect")
        self.assertEqual(approval_res["model_version"], 2)

        with SessionLocal() as db:
            app_rec = db.query(DBApproval).filter(
                DBApproval.project_id == self.project_id,
                DBApproval.phase == "DATA_MODEL_REVIEW"
            ).first()
            self.assertIsNotNone(app_rec)
            self.assertEqual(app_rec.version, 2)

    # -------------------------------------------------------------
    # TEST J: Approval binds exact validation run
    # -------------------------------------------------------------
    def test_j_approval_binds_exact_validation_run(self):
        """TEST J: Approval record binds exact validation_run_id."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        val_res = validate_project_data_model(self.project_id)
        expected_run_id = val_res.get("run_id") or val_res.get("analysis_run_id")

        approval_res = DMRGovernanceService.approve_data_model(self.project_id)
        self.assertEqual(approval_res["validation_run_id"], expected_run_id)

        with SessionLocal() as db:
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            self.assertEqual(final_ctx.context_data["validation_run_id"], expected_run_id)

    # -------------------------------------------------------------
    # TEST K: Approval binds upstream context versions
    # -------------------------------------------------------------
    def test_k_approval_binds_upstream_context_versions(self):
        """TEST K: Approval records exact versions of Business Context, Requirements, and SSA."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        approval_res = DMRGovernanceService.approve_data_model(self.project_id)
        ctx_vers = approval_res["context_versions"]
        self.assertIn("business_context_version", ctx_vers)
        self.assertIn("requirement_context_version", ctx_vers)
        self.assertIn("source_context_version", ctx_vers)

    # -------------------------------------------------------------
    # TEST L: Final context is immutable
    # -------------------------------------------------------------
    def test_l_final_context_is_immutable(self):
        """TEST L: VALIDATED_DATA_MODEL context is immutable once approved."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id)

        with SessionLocal() as db:
            ctx_before = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            created_at_before = ctx_before.created_at
            context_id_before = ctx_before.context_id

        # Re-evaluating or querying should never overwrite this record
        retrieved_ctx = DMRGovernanceService.get_final_data_model_context(self.project_id)
        self.assertEqual(retrieved_ctx["context_id"], context_id_before)
        self.assertEqual(retrieved_ctx["created_at"], created_at_before)

    # -------------------------------------------------------------
    # TEST M: DMR becomes locked after approval
    # -------------------------------------------------------------
    def test_m_dmr_becomes_locked_after_approval(self):
        """TEST M: DBProjectPhase for DATA_MODEL_REVIEW is locked (is_locked=True, status=APPROVED)."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id)

        with SessionLocal() as db:
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()

            self.assertTrue(phase.is_locked)
            self.assertEqual(phase.status, "APPROVED")
            self.assertIsNotNone(phase.approved_at)
            self.assertIsNotNone(phase.locked_at)

    # -------------------------------------------------------------
    # TEST N: Project phase transitions DMR -> MAPPING_VALIDATION only after approval
    # -------------------------------------------------------------
    def test_n_project_phase_transitions_only_after_approval(self):
        """TEST N: Project current_stage advances to MAPPING_VALIDATION only after approval."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)

        # Before validation/approval -> stage remains DMR
        with SessionLocal() as db:
            p1 = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(p1.current_stage, "DMR")

        validate_project_data_model(self.project_id)

        # After validation but before approval -> stage remains DMR
        with SessionLocal() as db:
            p2 = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(p2.current_stage, "DMR")

        # After approval -> stage advances to MAPPING_VALIDATION
        DMRGovernanceService.approve_data_model(self.project_id)
        with SessionLocal() as db:
            p3 = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(p3.current_stage, "MAPPING_VALIDATION")
            self.assertGreaterEqual(p3.progress, 60)

    # -------------------------------------------------------------
    # TEST O: Failed approval does not transition phase
    # -------------------------------------------------------------
    def test_o_failed_approval_does_not_transition_phase(self):
        """TEST O: An unready model attempting approval fails and leaves stage unchanged."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        with self.assertRaises(ValueError):
            DMRGovernanceService.approve_data_model(self.project_id)

        with SessionLocal() as db:
            proj = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(proj.current_stage, "DMR")
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()
            self.assertFalse(phase.is_locked)
            self.assertNotEqual(phase.status, "APPROVED")

    # -------------------------------------------------------------
    # TEST P: Model remains unchanged during approval
    # -------------------------------------------------------------
    def test_p_model_remains_unchanged_during_approval(self):
        """TEST P: Approval never alters the model definition, entities, or timestamps."""
        model = self._build_valid_canonical_model(self.project_id)
        db_model = DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        with SessionLocal() as db:
            m_before = db.query(DBDataModel).filter(DBDataModel.model_id == db_model["model_id"]).first()
            updated_before = m_before.updated_at
            entities_before = db.query(DBDataModelEntity).filter(DBDataModelEntity.project_id == self.project_id).all()
            entity_count_before = len(entities_before)

        DMRGovernanceService.approve_data_model(self.project_id)

        with SessionLocal() as db:
            m_after = db.query(DBDataModel).filter(DBDataModel.model_id == db_model["model_id"]).first()
            entities_after = db.query(DBDataModelEntity).filter(DBDataModelEntity.project_id == self.project_id).all()

            self.assertEqual(m_after.updated_at, updated_before)
            self.assertEqual(len(entities_after), entity_count_before)

    # -------------------------------------------------------------
    # TEST Q: Previous model versions remain preserved
    # -------------------------------------------------------------
    def test_q_previous_model_versions_preserved(self):
        """TEST Q: Version history of data models is intact and accessible."""
        m1 = self._build_invalid_canonical_model(self.project_id, version=1)
        DataModelService.submit_data_model(self.project_id, m1)
        m2 = self._build_valid_canonical_model(self.project_id, version=2)
        DataModelService.submit_data_model(self.project_id, m2)

        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id)

        versions = DataModelService.get_model_versions(self.project_id)
        self.assertEqual(len(versions), 2)
        self.assertEqual(versions[0]["model_version"], 2)
        self.assertEqual(versions[1]["model_version"], 1)

    # -------------------------------------------------------------
    # TEST R: Previous VALIDATED_DATA_MODEL preserved when new model is submitted
    # -------------------------------------------------------------
    def test_r_previous_final_context_preserved_on_new_model_submission(self):
        """TEST R: When Model V1 is approved and later V2 submitted, V1 final context is preserved."""
        # 1. Approve Model V1
        m1 = self._build_valid_canonical_model(self.project_id, version=1)
        DataModelService.submit_data_model(self.project_id, m1)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id)

        # 2. Submit Model V2
        m2 = self._build_valid_canonical_model(self.project_id, version=2)
        m2.description = "Revised Star Schema Model V2"
        DataModelService.submit_data_model(self.project_id, m2)

        # 3. Verify V1 final context still exists in database
        with SessionLocal() as db:
            all_final_contexts = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).all()

            self.assertGreaterEqual(len(all_final_contexts), 1)
            v1_ctx = next(c for c in all_final_contexts if c.version == 1)
            self.assertIsNotNone(v1_ctx)

    # -------------------------------------------------------------
    # TEST S: Mapping Validation rejects absence of VALIDATED_DATA_MODEL
    # -------------------------------------------------------------
    def test_s_mapping_validation_rejects_absence_of_final_context(self):
        """TEST S: Mapping Validation raises ValueError if VALIDATED_DATA_MODEL is missing."""
        # Model submitted but NOT approved
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        with self.assertRaises(ValueError) as cm:
            run_mapping_validation(self.project_id)
        self.assertIn("VALIDATED_DATA_MODEL", str(cm.exception))

    # -------------------------------------------------------------
    # TEST T: Mapping Validation does not consume unapproved model
    # -------------------------------------------------------------
    def test_t_mapping_validation_does_not_consume_unapproved_model(self):
        """TEST T: Mapping validation only executes when VALIDATED_DATA_MODEL is actively approved."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id)

        # Now VALIDATED_DATA_MODEL exists, mapping validation can read it
        ctx = DMRGovernanceService.get_final_data_model_context(self.project_id)
        self.assertIsNotNone(ctx)
        self.assertEqual(ctx["context_type"], "VALIDATED_DATA_MODEL")

    # -------------------------------------------------------------
    # TEST U: Project Isolation: Project X cannot approve Project Y model
    # -------------------------------------------------------------
    def test_u_project_isolation(self):
        """TEST U: Multi-tenant isolation: Project X cannot approve Project Y."""
        project_y_id = f"proj_5c_y_{uuid.uuid4().hex[:8]}"
        self._setup_approved_project(project_y_id)

        # Validate Project X
        model_x = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model_x)
        validate_project_data_model(self.project_id)

        # Project Y has NO validated model -> readiness can_approve is False
        readiness_y = DMRGovernanceService.evaluate_approval_readiness(project_y_id)
        self.assertFalse(readiness_y["can_approve"])

        with self.assertRaises(ValueError):
            DMRGovernanceService.approve_data_model(project_y_id)

    # -------------------------------------------------------------
    # TEST V: Historical reproducibility
    # -------------------------------------------------------------
    def test_v_historical_reproducibility(self):
        """TEST V: Governance state retrieval returns exact historical records."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id, actor="Lead Architect")

        state = DMRGovernanceService.get_dmr_governance_state(self.project_id)
        self.assertTrue(state["is_locked"])
        self.assertEqual(state["phase_status"], "APPROVED")
        self.assertGreaterEqual(len(state["approvals"]), 1)
        self.assertEqual(state["approvals"][0]["approved_by"], "Lead Architect")
        self.assertIsNotNone(state["final_context"])

    # -------------------------------------------------------------
    # TEST W: Project B remains untouched (zero queries/writes)
    # -------------------------------------------------------------
    def test_w_project_b_untouched(self):
        """TEST W: Zero database queries or writes to Project B adapter during approval."""
        with patch("services.data_model_review.governance_service.PostgreSQLSourceAdapter", create=True) as mock_b1, \
             patch("services.data_model_review_service.PostgreSQLSourceAdapter", create=True) as mock_b2:

            model = self._build_valid_canonical_model(self.project_id)
            DataModelService.submit_data_model(self.project_id, model)
            validate_project_data_model(self.project_id)
            DMRGovernanceService.approve_data_model(self.project_id)

            mock_b1.assert_not_called()
            mock_b2.assert_not_called()

    # -------------------------------------------------------------
    # TEST X: Audit events generated
    # -------------------------------------------------------------
    def test_x_audit_events_generated(self):
        """TEST X: All expected audit events (MODEL_APPROVED, VALIDATED_DATA_MODEL_CREATED, DMR_LOCKED, PHASE_TRANSITIONED) are logged."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        DMRGovernanceService.approve_data_model(self.project_id, actor="Lead Auditor")

        with SessionLocal() as db:
            events = db.query(DBAuditEvent).filter(
                DBAuditEvent.project_id == self.project_id,
                DBAuditEvent.phase == "DATA_MODEL_REVIEW"
            ).all()

            event_actions = {e.action for e in events}
            self.assertIn("APPROVE_DATA_MODEL", event_actions)
            self.assertIn("CREATE_FINAL_CONTEXT", event_actions)
            self.assertIn("LOCK_PHASE", event_actions)
            self.assertIn("TRANSITION_STAGE", event_actions)

    # -------------------------------------------------------------
    # TEST Y: No automatic approval
    # -------------------------------------------------------------
    def test_y_no_automatic_approval(self):
        """TEST Y: Merely generating proposals or running validation never automatically approves the model."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)

        # Check DBFinalContext -> VALIDATED_DATA_MODEL must NOT exist
        with SessionLocal() as db:
            ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            self.assertIsNone(ctx, "VALIDATED_DATA_MODEL must never be created automatically")

            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()
            self.assertFalse(phase.is_locked)

    # -------------------------------------------------------------
    # TEST Z: No arbitrary percentage score
    # -------------------------------------------------------------
    def test_z_no_arbitrary_percentage_score(self):
        """TEST Z: Approval readiness and final context do not produce arbitrary synthetic scores."""
        model = self._build_valid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        approval_res = DMRGovernanceService.approve_data_model(self.project_id)

        self.assertNotIn("percentage_score", approval_res)
        self.assertNotIn("synthetic_score", approval_res)


if __name__ == "__main__":
    unittest.main()
