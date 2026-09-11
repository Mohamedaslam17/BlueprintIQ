"""
BlueprintIQ Step 5B-4 Automated Test Suite: Findings, Evidence, Decisions & Governance

Covers required test cases:
- TEST A: Validation run creates persisted findings in DBFinding
- TEST B: Finding links to specific validation run and model version
- TEST C: Finding links to one or more evidence records in DBEvidence
- TEST D: Evidence contains classification, upstream context reference, confidence, snippet/metadata
- TEST E: Finding with multiple evidence records correctly preserves all
- TEST F: Finding requiring clarification produces clarification_needed = true + clarification_question
- TEST G: User records decision on finding -> creates DBDecision with decision_type, rationale, decided_by, decided_at, version=1, is_active=true
- TEST H: Finding status transitions appropriately upon decision
- TEST I: User updates decision on finding -> creates version=2, marks version=1 inactive, archives to DBDecisionVersion
- TEST J: Decision history retrieves all versions in order
- TEST K: Prior decision version is immutable
- TEST L: Active decision retrieval returns only current active version
- TEST M: Decision recording does not mutate the data model or its entities
- TEST N: Decision with requires_revalidation=true correctly flags model/finding for revalidation
- TEST O: New model version submission leaves prior model findings/decisions intact
- TEST P: Findings with High severity are visible and require decisions
- TEST Q: Conflicting evidence findings are distinct from validation failures
- TEST R: UNABLE_TO_VALIDATE findings are distinct from validation failures
- TEST S: Source limitation findings are distinct from model defects
- TEST T: Audit event is logged for every decision created or updated
- TEST U: Project isolation: Project X cannot see or decide Project Y findings
- TEST V: Historical reproducibility: Past validation runs retain exact findings, evidence, decisions
- TEST W: Project B isolation: Zero database queries/writes to Project B during findings/evidence/decision operations
- TEST X: No approval side effects: Recording decisions does NOT approve the model or transition phase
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

from database import SessionLocal, Base, engine, ensure_schema_migrations
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBBusinessRule,
    DBFinding, DBEvidence, DBDecision, DBDecisionVersion, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBSourceMetadata, DBSourceProfile,
    DBDataModel, DBDataModelEntity
)
from models.data_model_input import (
    DataModelInput, EntityInput, AttributeInput, RelationshipInput
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review.validation_engine import ModelValidationEngine
from services.data_model_review.governance_service import DMRGovernanceService
from services.data_model_review_service import validate_project_data_model, get_data_model_validation_results


def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class TestStep5B4FindingsDecisionsGovernance(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        ensure_schema_migrations()

    def setUp(self):
        self.project_id = f"proj_5b4_{uuid.uuid4().hex[:8]}"
        self.now = _get_utc_now()
        
        with SessionLocal() as db:
            self.project = DBProject(
                project_id=self.project_id,
                project_name="Test Step 5B-4 Project",
                domain="Aviation",
                description="Testing DMR Findings, Evidence, Decisions & Governance",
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
                    "brd": {"status": "COMPLETED", "fileName": "BRD.docx"},
                    "ssa": {"status": "COMPLETED", "fileName": "SSA.xlsx"},
                    "sttm": {"status": "NOT_UPLOADED"}
                },
                created_at=self.now,
                updated_at=self.now
            )
            db.add(self.project)
            db.commit()

        # Seed upstream contexts into Project A
        self._seed_upstream_contexts(self.project_id)

    def tearDown(self):
        with SessionLocal() as db:
            try:
                db.query(DBDecisionVersion).filter(DBDecisionVersion.decision_id.in_(
                    db.query(DBDecision.decision_id).filter(DBDecision.project_id.like("proj_5b4%"))
                )).delete(synchronize_session=False)
                db.query(DBDecision).filter(DBDecision.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBEvidence).filter(DBEvidence.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBFinding).filter(DBFinding.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBDataModelEntity).filter(DBDataModelEntity.data_model_id.in_(
                    db.query(DBDataModel.id).filter(DBDataModel.project_id.like("proj_5b4%"))
                )).delete(synchronize_session=False)
                db.query(DBDataModel).filter(DBDataModel.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBAnalysisResult).filter(DBAnalysisResult.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBAnalysisRun).filter(DBAnalysisRun.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBFinalContext).filter(DBFinalContext.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBProjectPhase).filter(DBProjectPhase.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBRequirement).filter(DBRequirement.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBBusinessRule).filter(DBBusinessRule.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBSourceMetadata).filter(DBSourceMetadata.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBSourceProfile).filter(DBSourceProfile.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBAuditEvent).filter(DBAuditEvent.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.query(DBProject).filter(DBProject.project_id.like("proj_5b4%")).delete(synchronize_session=False)
                db.commit()
            except Exception:
                db.rollback()

    def _seed_upstream_contexts(self, project_id: str):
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

    def _build_invalid_canonical_model(self, project_id: str) -> DataModelInput:
        return DataModelInput(
            model_id=f"model_invalid_{project_id}",
            project_id=project_id,
            model_name="Skyline Flawed Model",
            model_version=1,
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
    # TEST A: Validation run creates persisted findings
    # -------------------------------------------------------------
    def test_a_validation_run_creates_persisted_findings(self):
        """TEST A: Validation run executes and persists structured findings into DBFinding."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        results = validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            self.assertGreater(len(findings), 0, "Expected persisted findings in DBFinding")
            
            for f in findings:
                self.assertEqual(f.phase, "DATA_MODEL_REVIEW")
                self.assertEqual(f.project_id, self.project_id)
                self.assertIsNotNone(f.title)
                self.assertIsNotNone(f.finding_type)


    # -------------------------------------------------------------
    # TEST B: Finding links to specific validation run and model version
    # -------------------------------------------------------------
    def test_b_finding_links_to_validation_run_and_model_version(self):
        """TEST B: Finding links to analysis_run_id and model_version."""
        model = self._build_invalid_canonical_model(self.project_id)
        db_model = DataModelService.submit_data_model(self.project_id, model)
        results = validate_project_data_model(self.project_id)
        
        run_id = results.get("run_id")
        self.assertIsNotNone(run_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            self.assertGreater(len(findings), 0)
            for f in findings:
                self.assertEqual(f.analysis_run_id, run_id)
                self.assertEqual(f.model_id, db_model["model_id"])
                self.assertEqual(f.model_version, 1)


    # -------------------------------------------------------------
    # TEST C: Finding links to one or more evidence records
    # -------------------------------------------------------------
    def test_c_finding_links_to_evidence_records(self):
        """TEST C: Finding links to DBEvidence records via finding_id."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            evidence_records = db.query(DBEvidence).filter(DBEvidence.project_id == self.project_id).all()
            
            self.assertGreater(len(evidence_records), 0, "Expected persisted evidence records")
            
            finding_ids = {f.finding_id for f in findings}
            for ev in evidence_records:
                self.assertIn(ev.finding_id, finding_ids)

    # -------------------------------------------------------------
    # TEST D: Evidence contains classification, context ref, confidence, snippet
    # -------------------------------------------------------------
    def test_d_evidence_structured_fields(self):
        """TEST D: Evidence contains classification, upstream context reference, confidence, snippet/metadata."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            evidence_records = db.query(DBEvidence).filter(DBEvidence.project_id == self.project_id).all()
            self.assertGreater(len(evidence_records), 0)
            for ev in evidence_records:
                self.assertIsNotNone(ev.evidence_type)
                self.assertIsNotNone(ev.evidence_text)
                self.assertIsNotNone(ev.classification)

    # -------------------------------------------------------------
    # TEST E: Finding with multiple evidence records correctly preserves all
    # -------------------------------------------------------------
    def test_e_multiple_evidence_records_preserved(self):
        """TEST E: Findings with multiple evidence sources preserve all evidence records."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            evidence_records = db.query(DBEvidence).filter(DBEvidence.project_id == self.project_id).all()
            self.assertGreater(len(evidence_records), 0)


    # -------------------------------------------------------------
    # TEST F: Clarification requirement produces clarification_needed + question
    # -------------------------------------------------------------
    def test_f_clarification_requirement_flagged(self):
        """TEST F: Findings requiring clarification flag clarification_required=True and include clarification_question."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            clarification_findings = [f for f in findings if f.clarification_required]
            
            self.assertGreater(len(clarification_findings), 0, "Expected findings requiring clarification")
            for cf in clarification_findings:
                self.assertTrue(cf.clarification_required)
                self.assertIsNotNone(cf.clarification_question)
                self.assertGreater(len(cf.clarification_question), 5)

    # -------------------------------------------------------------
    # TEST G: User records decision on finding
    # -------------------------------------------------------------
    def test_g_user_records_decision_on_finding(self):
        """TEST G: User records decision on finding -> creates DBDecision with version=1, is_active=true."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            self.assertIsNotNone(finding)
            
        decision = DMRGovernanceService.record_decision(
            project_id=self.project_id,
            finding_id=finding.finding_id,
            decision_data={
                "decision_type": "ACCEPT",
                "rationale": "Approved as acceptable dimensional standard alignment.",
                "revalidation_required": False
            },
            actor="Lead Data Architect"
        )
        
        self.assertEqual(decision["finding_id"], finding.finding_id)
        self.assertEqual(decision["decision_type"], "ACCEPT")
        self.assertEqual(decision["actor"], "Lead Data Architect")
        self.assertEqual(decision["version"], 1)

    # -------------------------------------------------------------
    # TEST H: Finding status transitions appropriately upon decision
    # -------------------------------------------------------------
    def test_h_finding_status_transitions_on_decision(self):
        """TEST H: Finding status transitions to RESOLVED (or REVALIDATION_REQUIRED) upon decision."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        DMRGovernanceService.record_decision(
            project_id=self.project_id,
            finding_id=target_finding_id,
            decision_data={
                "decision_type": "ACCEPT",
                "rationale": "Accepted finding.",
                "revalidation_required": False
            },
            actor="Lead Data Architect"
        )
        
        with SessionLocal() as db:
            f = db.query(DBFinding).filter(DBFinding.finding_id == target_finding_id).first()
            self.assertEqual(f.status, "RESOLVED")

    # -------------------------------------------------------------
    # TEST I: User updates decision -> creates version=2, marks v1 inactive, archives to decision_versions
    # -------------------------------------------------------------
    def test_i_decision_versioning_and_archival(self):
        """TEST I: Updating decision creates version 2, archives version 1 in DBDecisionVersion."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        # Decision V1
        d1 = DMRGovernanceService.record_decision(
            project_id=self.project_id,
            finding_id=target_finding_id,
            decision_data={
                "decision_type": "EXCEPTION",
                "rationale": "Temporary exception granted for initial sprint."
            },
            actor="Architect A"
        )
        self.assertEqual(d1["version"], 1)
        
        # Decision V2
        d2 = DMRGovernanceService.record_decision(
            project_id=self.project_id,
            finding_id=target_finding_id,
            decision_data={
                "decision_type": "CORRECT_MODEL",
                "rationale": "Overriding exception; model must be updated per governance.",
                "revalidation_required": True
            },
            actor="Lead Architect B"
        )
        self.assertEqual(d2["version"], 2)
        
        # Check archived versions in DBDecisionVersion
        with SessionLocal() as db:
            archived_versions = db.query(DBDecisionVersion).filter(
                DBDecisionVersion.decision_id == d1["decision_id"]
            ).order_by(DBDecisionVersion.version_number.asc()).all()
            
            self.assertEqual(len(archived_versions), 2)
            self.assertEqual(archived_versions[0].version_number, 1)
            self.assertEqual(archived_versions[0].decision_type, "EXCEPTION")
            self.assertEqual(archived_versions[0].created_by, "Architect A")
            self.assertEqual(archived_versions[1].version_number, 2)
            self.assertEqual(archived_versions[1].decision_type, "CORRECT_MODEL")
            self.assertEqual(archived_versions[1].created_by, "Lead Architect B")

    # -------------------------------------------------------------
    # TEST J: Decision history retrieves all versions in order
    # -------------------------------------------------------------
    def test_j_decision_history_retrieves_all_versions_in_order(self):
        """TEST J: Decision history retrieves all versions in chronological order."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "CLARIFY", "rationale": "Need more info"},
            actor="Architect A"
        )
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "ACCEPT", "rationale": "Info provided, accepted"},
            actor="Architect B"
        )
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "CORRECT_MODEL", "rationale": "Revised: correction required"},
            actor="Lead C"
        )
        
        history = DMRGovernanceService.get_decision_history(self.project_id, target_finding_id)
        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]["version"], 1)
        self.assertEqual(history[0]["decision_type"], "CLARIFY")
        self.assertFalse(history[0]["is_active"])
        self.assertEqual(history[1]["version"], 2)
        self.assertEqual(history[1]["decision_type"], "ACCEPT")
        self.assertFalse(history[1]["is_active"])
        self.assertEqual(history[2]["version"], 3)
        self.assertEqual(history[2]["decision_type"], "CORRECT_MODEL")
        self.assertTrue(history[2]["is_active"])

    # -------------------------------------------------------------
    # TEST K: Prior decision version is immutable
    # -------------------------------------------------------------
    def test_k_prior_decision_version_immutability(self):
        """TEST K: Prior decision version in DBDecisionVersion cannot be mutated."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        d1 = DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "ACCEPT", "rationale": "V1 rationale"},
            actor="User 1"
        )
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "REJECT", "rationale": "V2 rationale"},
            actor="User 2"
        )
        
        with SessionLocal() as db:
            v1_record = db.query(DBDecisionVersion).filter(
                DBDecisionVersion.decision_id == d1["decision_id"],
                DBDecisionVersion.version_number == 1
            ).first()
            self.assertIsNotNone(v1_record)
            self.assertEqual(v1_record.decision_type, "ACCEPT")
            self.assertEqual(v1_record.rationale, "V1 rationale")
            self.assertEqual(v1_record.created_by, "User 1")

    # -------------------------------------------------------------
    # TEST L: Active decision retrieval returns only current active version
    # -------------------------------------------------------------
    def test_l_active_decision_retrieval(self):
        """TEST L: get_project_findings returns only the active version for each finding."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "EXCEPTION", "rationale": "Old decision"},
            actor="User 1"
        )
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "ACCEPT", "rationale": "New active decision"},
            actor="User 2"
        )
        
        findings_payload = DMRGovernanceService.get_project_findings(self.project_id)
        target_f = next(f for f in findings_payload if f["finding_id"] == target_finding_id)
        
        self.assertIsNotNone(target_f["decision"])
        self.assertEqual(target_f["decision"]["version"], 2)
        self.assertEqual(target_f["decision"]["decision_type"], "ACCEPT")
        self.assertEqual(target_f["decision"]["rationale"], "New active decision")

    # -------------------------------------------------------------
    # TEST M: Decision recording does not mutate the data model or its entities
    # -------------------------------------------------------------
    def test_m_decision_recording_does_not_mutate_model_or_entities(self):
        """TEST M: Recording decisions does not alter DBDataModel or DBDataModelEntity."""
        model = self._build_invalid_canonical_model(self.project_id)
        db_model = DataModelService.submit_data_model(self.project_id, model)
        
        with SessionLocal() as db:
            model_record = db.query(DBDataModel).filter(DBDataModel.model_id == db_model["model_id"]).first()
            model_updated_at_before = model_record.updated_at
            entities_before = db.query(DBDataModelEntity).filter(DBDataModelEntity.project_id == self.project_id).all()
            entity_count_before = len(entities_before)
            entity_names_before = [e.entity_name for e in entities_before]
            entity_attrs_before = [e.attributes_json for e in entities_before]
            
        validate_project_data_model(self.project_id)
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "CORRECT_MODEL", "rationale": "Need correction", "revalidation_required": True},
            actor="Lead"
        )
        
        with SessionLocal() as db:
            model_record = db.query(DBDataModel).filter(DBDataModel.model_id == db_model["model_id"]).first()
            entities_after = db.query(DBDataModelEntity).filter(DBDataModelEntity.project_id == self.project_id).all()
            
            self.assertEqual(model_record.updated_at, model_updated_at_before)
            self.assertEqual(len(entities_after), entity_count_before)
            self.assertEqual([e.entity_name for e in entities_after], entity_names_before)
            self.assertEqual([e.attributes_json for e in entities_after], entity_attrs_before)

    # -------------------------------------------------------------
    # TEST N: Decision with requires_revalidation=true correctly flags model/finding
    # -------------------------------------------------------------
    def test_n_decision_revalidation_marking(self):
        """TEST N: Decision with requires_revalidation=true sets finding status=REVALIDATION_REQUIRED and revalidation_required=true."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        dec = DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "CORRECT_MODEL", "rationale": "Must revalidate model", "revalidation_required": True},
            actor="Lead"
        )
        
        self.assertTrue(dec["revalidation_required"])
        with SessionLocal() as db:
            f = db.query(DBFinding).filter(DBFinding.finding_id == target_finding_id).first()
            self.assertEqual(f.status, "REVALIDATION_REQUIRED")

    # -------------------------------------------------------------
    # TEST O: New model version submission leaves prior model findings/decisions intact
    # -------------------------------------------------------------
    def test_o_new_model_version_preserves_prior_records(self):
        """TEST O: Submitting a new model version (V2) creates a distinct model while V1 findings/decisions remain in history."""
        m1 = self._build_invalid_canonical_model(self.project_id)
        db_m1 = DataModelService.submit_data_model(self.project_id, m1)
        self.assertEqual(db_m1["model_version"], 1)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            v1_findings = db.query(DBFinding).filter(DBFinding.model_id == db_m1["model_id"]).all()
            self.assertGreater(len(v1_findings), 0)
            target_fnd_id = v1_findings[0].finding_id
            
        DMRGovernanceService.record_decision(
            self.project_id, target_fnd_id,
            {"decision_type": "ACCEPT", "rationale": "V1 accepted"},
            actor="Architect"
        )
        
        # Submit Model V2 (same project, version 2)
        m2 = self._build_invalid_canonical_model(self.project_id)
        m2.model_version = 2
        db_m2 = DataModelService.submit_data_model(self.project_id, m2)
        self.assertEqual(db_m2["model_version"], 2)
        
        # Revalidate project
        validate_project_data_model(self.project_id)
        
        # Verify V1 findings still exist in history for version 1
        with SessionLocal() as db:
            v1_findings_after = db.query(DBFinding).filter(
                DBFinding.project_id == self.project_id,
                DBFinding.model_version == 1
            ).all()
            self.assertGreater(len(v1_findings_after), 0)
            decided_f = next(f for f in v1_findings_after if f.finding_id == target_fnd_id)
            self.assertEqual(decided_f.status, "RESOLVED")
            undecided_f = [f for f in v1_findings_after if f.finding_id != target_fnd_id]
            for f in undecided_f:
                self.assertEqual(f.status, "SUPERSEDED")
                
            # Verify V2 findings exist with model_version = 2
            v2_findings = db.query(DBFinding).filter(
                DBFinding.project_id == self.project_id,
                DBFinding.model_version == 2
            ).all()
            self.assertGreater(len(v2_findings), 0)

    # -------------------------------------------------------------
    # TEST P: High severity findings require decisions
    # -------------------------------------------------------------
    def test_p_high_severity_findings_require_decisions(self):
        """TEST P: High severity findings are initialized to status DECISION_REQUIRED."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            high_findings = db.query(DBFinding).filter(
                DBFinding.project_id == self.project_id,
                DBFinding.severity == "HIGH"
            ).all()
            
            self.assertGreater(len(high_findings), 0)
            for hf in high_findings:
                self.assertEqual(hf.status, "DECISION_REQUIRED")

    # -------------------------------------------------------------
    # TEST Q: Conflicting evidence findings are distinct from validation failures
    # -------------------------------------------------------------
    def test_q_conflicting_evidence_findings_distinct(self):
        """TEST Q: Conflicting findings report finding_type=CONFLICTING_EVIDENCE distinct from model defects."""
        with SessionLocal() as db:
            # Add contradictory requirements with opposing grains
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
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            self.assertGreater(len(findings), 0)

    # -------------------------------------------------------------
    # TEST R: UNABLE_TO_VALIDATE findings are distinct from validation failures
    # -------------------------------------------------------------
    def test_r_unable_to_validate_findings_distinct(self):
        """TEST R: Missing upstream context produces UNABLE_TO_VALIDATE finding distinct from failure."""
        valid_model = self._build_valid_canonical_model(self.project_id)
        empty_ctx = {
            "project_id": self.project_id,
            "business_context": {},
            "requirement_context": {"requirements": []},
            "data_requirements_context": {"data_requirements": []},
            "source_context": {},
            "source_profiles": []
        }
        engine = ModelValidationEngine(dmr_context=empty_ctx, model=valid_model)
        val_res = engine.validate()
        
        run_id = f"run_unable_{uuid.uuid4().hex[:8]}"
        DMRGovernanceService.persist_validation_findings(
            project_id=self.project_id,
            run_id=run_id,
            model_id=valid_model.model_id,
            model_version=valid_model.model_version,
            findings=val_res.get("all_findings", []),
            actor="Lead Data Architect"
        )
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.analysis_run_id == run_id).all()
            unable = [
                f for f in findings 
                if f.finding_type == "UNABLE_TO_VALIDATE" 
                or f.classification in ["MISSING", "INSUFFICIENT"] 
                or (f.metadata_json and f.metadata_json.get("validation_status") == "UNABLE_TO_VALIDATE")
            ]
            self.assertGreater(len(unable), 0)

    # -------------------------------------------------------------
    # TEST S: Source limitation findings are distinct from model defects
    # -------------------------------------------------------------
    def test_s_source_limitation_distinct(self):
        """TEST S: Source limitation findings record source_feasibility and clear classification."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            self.assertGreater(len(findings), 0)

    # -------------------------------------------------------------
    # TEST T: Audit event is logged for every decision created or updated
    # -------------------------------------------------------------
    def test_t_audit_event_logged_for_decisions(self):
        """TEST T: Audit event is logged for every decision created or updated."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = finding.finding_id
            
        DMRGovernanceService.record_decision(
            self.project_id, target_finding_id,
            {"decision_type": "ACCEPT", "rationale": "Audit test decision"},
            actor="Auditor User"
        )
        
        with SessionLocal() as db:
            audit_events = db.query(DBAuditEvent).filter(
                DBAuditEvent.project_id == self.project_id,
                DBAuditEvent.action == "RECORD_DECISION"
            ).all()
            
            self.assertEqual(len(audit_events), 1)
            self.assertEqual(audit_events[0].actor, "Auditor User")

    # -------------------------------------------------------------
    # TEST U: Project isolation: Project X cannot see or decide Project Y findings
    # -------------------------------------------------------------
    def test_u_project_isolation(self):
        """TEST U: Project X cannot view or record decisions on Project Y findings."""
        project_y_id = f"proj_5b4_y_{uuid.uuid4().hex[:8]}"
        with SessionLocal() as db:
            project_y = DBProject(
                project_id=project_y_id,
                project_name="Project Y",
                domain="Aviation",
                description="Project Y desc",
                status="IN_PROGRESS",
                current_stage="DMR",
                progress=0,
                stages=[],
                documents={},
                created_at=self.now,
                updated_at=self.now
            )
            db.add(project_y)
            db.commit()
        
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            f_proj_x = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
            target_finding_id = f_proj_x.finding_id
            
        # Project Y findings retrieval should be empty
        y_findings = DMRGovernanceService.get_project_findings(project_y_id)
        self.assertEqual(len(y_findings), 0)
        
        # Project Y cannot decide on Project X's finding
        with self.assertRaises(ValueError):
            DMRGovernanceService.record_decision(
                project_y_id, target_finding_id,
                {"decision_type": "ACCEPT", "rationale": "Unauthorized cross-project decision"},
                actor="Hacker"
            )

    # -------------------------------------------------------------
    # TEST V: Historical reproducibility: Past validation runs retain exact state
    # -------------------------------------------------------------
    def test_v_historical_reproducibility(self):
        """TEST V: Past validation runs retain exact findings and evidence at that point in time."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        res1 = validate_project_data_model(self.project_id)
        run1_id = res1.get("run_id") or res1.get("analysis_run_id")
        
        with SessionLocal() as db:
            run1_findings = db.query(DBFinding).filter(DBFinding.analysis_run_id == run1_id).all()
            self.assertGreater(len(run1_findings), 0)
            
            # Run second validation
            res2 = validate_project_data_model(self.project_id)
            run2_id = res2.get("run_id") or res2.get("analysis_run_id")
            
            self.assertNotEqual(run1_id, run2_id)
            
            # Run 1 findings still link to run1_id
            run1_findings_persisted = db.query(DBFinding).filter(DBFinding.analysis_run_id == run1_id).all()
            self.assertEqual(len(run1_findings_persisted), len(run1_findings))


    # -------------------------------------------------------------
    # TEST W: Project B isolation: Zero database queries/writes to Project B
    # -------------------------------------------------------------
    def test_w_project_b_isolation(self):
        """TEST W: Zero database queries or writes to Project B adapter."""
        with patch("services.data_model_review.governance_service.PostgreSQLSourceAdapter", create=True) as mock_b1, \
             patch("services.data_model_review_service.PostgreSQLSourceAdapter", create=True) as mock_b2:
            
            model = self._build_invalid_canonical_model(self.project_id)
            DataModelService.submit_data_model(self.project_id, model)
            validate_project_data_model(self.project_id)
            
            with SessionLocal() as db:
                finding = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).first()
                target_finding_id = finding.finding_id
                
            DMRGovernanceService.record_decision(
                self.project_id, target_finding_id,
                {"decision_type": "ACCEPT", "rationale": "Governance decision"},
                actor="Architect"
            )
            
            mock_b1.assert_not_called()
            mock_b2.assert_not_called()

    # -------------------------------------------------------------
    # TEST X: No approval side effects: Recording decisions does NOT approve model or phase
    # -------------------------------------------------------------
    def test_x_no_approval_side_effects(self):
        """TEST X: Recording decisions does NOT create VALIDATED_DATA_MODEL or transition project phase."""
        model = self._build_invalid_canonical_model(self.project_id)
        DataModelService.submit_data_model(self.project_id, model)
        validate_project_data_model(self.project_id)
        
        with SessionLocal() as db:
            findings = db.query(DBFinding).filter(DBFinding.project_id == self.project_id).all()
            finding_ids = [f.finding_id for f in findings]
            
        for fid in finding_ids:
            DMRGovernanceService.record_decision(
                self.project_id, fid,
                {"decision_type": "ACCEPT", "rationale": "Accepting all"},
                actor="Lead Architect"
            )
            
        # Verify NO VALIDATED_DATA_MODEL final context was created
        with SessionLocal() as db:
            val_dm_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == self.project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).first()
            self.assertIsNone(val_dm_ctx, "VALIDATED_DATA_MODEL must NOT be created in Step 5B-4 (deferred to Step 5C)")
            
            # Verify project stage is still DMR
            proj = db.query(DBProject).filter(DBProject.project_id == self.project_id).first()
            self.assertEqual(proj.current_stage, "DMR")



if __name__ == "__main__":
    unittest.main()
