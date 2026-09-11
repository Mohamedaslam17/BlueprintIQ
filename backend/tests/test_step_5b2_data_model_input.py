"""
BlueprintIQ Step 5B-2 Automated Test Suite: Proposed / Existing Data Model Input Foundation

Covers required test cases:
- TEST A: Valid canonical DataModelInput submission succeeds and persists in Project A.
- TEST B: Structural validation rejects duplicate entity IDs.
- TEST C: Structural validation rejects duplicate attribute IDs within an entity.
- TEST D: Structural validation rejects relationship referencing non-existent entity.
- TEST E: Structural validation rejects relationship referencing non-existent attribute.
- TEST F: Auto-increment versioning works (V1 -> V2 marks V1 superseded and V2 active).
- TEST G: Model retrieval gets the active model version.
- TEST H: Historical version retrieval returns specific version.
- TEST I: Version history endpoint lists all versions for the project.
- TEST J: Project isolation: Project X cannot retrieve Project Y's data model.
- TEST K: Generated proposal conversion produces valid canonical model with GENERATED_PROPOSAL type and PROPOSED status.
- TEST L: DMR Ingestion includes active data model in snapshot and context.
- TEST M: Project B remains untouched (no external DB connections during DMR model operations).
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
    DataModelInput, EntityInput, AttributeInput, RelationshipInput, validate_model_structure
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.context_ingestion_service import DMRContextIngestionService
from services.data_model_review_service import generate_model_proposal_for_project
from services.project_service import create_project
from models.project import ProjectCreate


def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class TestStep5B2DataModelInput(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_x_id = f"proj_test_x_{uuid.uuid4().hex[:8]}"
        self.project_y_id = f"proj_test_y_{uuid.uuid4().hex[:8]}"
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

            # Create Project Y
            db_proj_y = DBProject(
                project_id=self.project_y_id,
                project_name="Retail Core Platform",
                domain="Retail",
                description="Omnichannel analytics warehouse.",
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

    def _build_sample_canonical_model(self, project_id: str, model_id: str = "model_skyline_v1") -> DataModelInput:
        """Helper to build a structurally valid canonical DataModelInput."""
        return DataModelInput(
            model_id=model_id,
            project_id=project_id,
            model_name="Skyline Star Schema Data Model",
            model_version=1,
            model_type="PROPOSED",
            description="Proposed Kimball dimensional warehouse model for flight operations.",
            source_format="JSON",
            status="PROPOSED",
            entities=[
                EntityInput(
                    entity_id="dim_passenger",
                    entity_name="dim_passenger",
                    entity_type="DIMENSION",
                    description="Passenger reference dimension",
                    grain="One row per registered passenger",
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
                            description="Surrogate passenger key"
                        ),
                        AttributeInput(
                            attribute_id="passport_number",
                            attribute_name="passport_number",
                            data_type="VARCHAR(50)",
                            nullable=False,
                            role="BUSINESS_KEY",
                            description="Official passport number"
                        ),
                        AttributeInput(
                            attribute_id="full_name",
                            attribute_name="full_name",
                            data_type="VARCHAR(100)",
                            nullable=True,
                            role="ATTRIBUTE",
                            description="Passenger full name"
                        )
                    ]
                ),
                EntityInput(
                    entity_id="dim_flight",
                    entity_name="dim_flight",
                    entity_type="DIMENSION",
                    description="Flight schedule and route dimension",
                    grain="One row per scheduled flight",
                    primary_key=["flight_id"],
                    surrogate_key="flight_id",
                    scd_type="TYPE_1",
                    attributes=[
                        AttributeInput(
                            attribute_id="flight_id",
                            attribute_name="flight_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY",
                            description="Surrogate flight identifier"
                        ),
                        AttributeInput(
                            attribute_id="flight_number",
                            attribute_name="flight_number",
                            data_type="VARCHAR(20)",
                            nullable=False,
                            role="BUSINESS_KEY",
                            description="IATA flight number"
                        )
                    ]
                ),
                EntityInput(
                    entity_id="fact_flight_booking",
                    entity_name="fact_flight_booking",
                    entity_type="FACT",
                    description="Atomic flight booking transactions",
                    grain="One row per booked ticket transaction",
                    primary_key=["booking_id"],
                    measures=["fare_amount", "tax_amount"],
                    attributes=[
                        AttributeInput(
                            attribute_id="booking_id",
                            attribute_name="booking_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="PRIMARY_KEY",
                            description="Atomic booking ID"
                        ),
                        AttributeInput(
                            attribute_id="passenger_id",
                            attribute_name="passenger_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="FOREIGN_KEY",
                            description="FK to dim_passenger"
                        ),
                        AttributeInput(
                            attribute_id="flight_id",
                            attribute_name="flight_id",
                            data_type="INTEGER",
                            nullable=False,
                            role="FOREIGN_KEY",
                            description="FK to dim_flight"
                        ),
                        AttributeInput(
                            attribute_id="fare_amount",
                            attribute_name="fare_amount",
                            data_type="NUMERIC(12,2)",
                            nullable=False,
                            role="MEASURE",
                            description="Net fare amount"
                        ),
                        AttributeInput(
                            attribute_id="tax_amount",
                            attribute_name="tax_amount",
                            data_type="NUMERIC(12,2)",
                            nullable=False,
                            role="MEASURE",
                            description="Applicable airport/gov taxes"
                        )
                    ]
                )
            ],
            relationships=[
                RelationshipInput(
                    relationship_id="rel_booking_passenger",
                    from_entity="fact_flight_booking",
                    from_attributes=["passenger_id"],
                    to_entity="dim_passenger",
                    to_attributes=["passenger_id"],
                    relationship_type="ONE_TO_MANY",
                    description="FK link between fact_flight_booking and dim_passenger"
                ),
                RelationshipInput(
                    relationship_id="rel_booking_flight",
                    from_entity="fact_flight_booking",
                    from_attributes=["flight_id"],
                    to_entity="dim_flight",
                    to_attributes=["flight_id"],
                    relationship_type="ONE_TO_MANY",
                    description="FK link between fact_flight_booking and dim_flight"
                )
            ],
            created_by="Lead Data Architect"
        )

    # -------------------------------------------------------------------------
    # TEST A: Valid canonical DataModelInput submission succeeds and persists in Project A
    # -------------------------------------------------------------------------
    def test_a_valid_model_submission_persists_in_project_a(self):
        canonical_model = self._build_sample_canonical_model(self.project_x_id)
        
        result = DataModelService.submit_data_model(
            project_id=self.project_x_id,
            model_data=canonical_model,
            created_by="Lead Data Architect"
        )

        self.assertIsNotNone(result)
        self.assertEqual(result["project_id"], self.project_x_id)
        self.assertEqual(result["model_version"], 1)
        self.assertEqual(result["model_type"], "PROPOSED")
        self.assertEqual(result["status"], "PROPOSED")
        self.assertTrue(result["is_active"])
        self.assertEqual(result["entities_count"], 3)
        self.assertEqual(result["relationships_count"], 2)

        with SessionLocal() as db:
            db_model = db.query(DBDataModel).filter(
                DBDataModel.project_id == self.project_x_id,
                DBDataModel.is_active == True
            ).first()
            self.assertIsNotNone(db_model)
            self.assertEqual(db_model.model_version, 1)

            db_entities = db.query(DBDataModelEntity).filter(
                DBDataModelEntity.project_id == self.project_x_id
            ).all()
            self.assertEqual(len(db_entities), 3)

            audit_evt = db.query(DBAuditEvent).filter(
                DBAuditEvent.project_id == self.project_x_id,
                DBAuditEvent.event_type == "MODEL_SUBMITTED"
            ).first()
            self.assertIsNotNone(audit_evt)

    # -------------------------------------------------------------------------
    # TEST B: Structural validation rejects duplicate entity IDs
    # -------------------------------------------------------------------------
    def test_b_structural_validation_rejects_duplicate_entity_ids(self):
        model = self._build_sample_canonical_model(self.project_x_id)
        # Duplicate entity ID
        dup_entity = EntityInput(
            entity_id="dim_passenger", # Duplicate ID
            entity_name="dim_passenger_secondary",
            entity_type="DIMENSION",
            attributes=[
                AttributeInput(attribute_id="id", attribute_name="id", data_type="INTEGER")
            ]
        )
        model.entities.append(dup_entity)

        with self.assertRaises(ValueError) as ctx:
            validate_model_structure(model)

        self.assertIn("Duplicate entity_id found: 'dim_passenger'", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST C: Structural validation rejects duplicate attribute IDs within an entity
    # -------------------------------------------------------------------------
    def test_c_structural_validation_rejects_duplicate_attribute_ids(self):
        model = self._build_sample_canonical_model(self.project_x_id)
        # Duplicate attribute ID inside first entity
        model.entities[0].attributes.append(
            AttributeInput(
                attribute_id="passenger_id", # Duplicate attribute ID
                attribute_name="passenger_id_secondary",
                data_type="INTEGER"
            )
        )

        with self.assertRaises(ValueError) as ctx:
            validate_model_structure(model)

        self.assertIn("Duplicate attribute_id 'passenger_id'", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST D: Structural validation rejects relationship referencing non-existent entity
    # -------------------------------------------------------------------------
    def test_d_structural_validation_rejects_non_existent_entity_in_relationship(self):
        model = self._build_sample_canonical_model(self.project_x_id)
        # Relationship referencing non-existent entity 'dim_nonexistent'
        model.relationships.append(
            RelationshipInput(
                relationship_id="rel_invalid_entity",
                from_entity="fact_flight_booking",
                from_attributes=["flight_id"],
                to_entity="dim_nonexistent",
                to_attributes=["flight_id"]
            )
        )

        with self.assertRaises(ValueError) as ctx:
            validate_model_structure(model)

        self.assertIn("references non-existent to_entity 'dim_nonexistent'", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST E: Structural validation rejects relationship referencing non-existent attribute
    # -------------------------------------------------------------------------
    def test_e_structural_validation_rejects_non_existent_attribute_in_relationship(self):
        model = self._build_sample_canonical_model(self.project_x_id)
        # Relationship referencing non-existent attribute 'missing_col'
        model.relationships.append(
            RelationshipInput(
                relationship_id="rel_invalid_attribute",
                from_entity="fact_flight_booking",
                from_attributes=["missing_col"],
                to_entity="dim_passenger",
                to_attributes=["passenger_id"]
            )
        )

        with self.assertRaises(ValueError) as ctx:
            validate_model_structure(model)

        self.assertIn("references attribute 'missing_col' which does not exist in from_entity", str(ctx.exception))

    # -------------------------------------------------------------------------
    # TEST F: Auto-increment versioning works (V1 -> V2 marks V1 superseded and V2 active)
    # -------------------------------------------------------------------------
    def test_f_auto_increment_versioning(self):
        canonical_model_v1 = self._build_sample_canonical_model(self.project_x_id, "model_v1")
        res_v1 = DataModelService.submit_data_model(
            project_id=self.project_x_id,
            model_data=canonical_model_v1,
            created_by="Architect 1"
        )
        self.assertEqual(res_v1["model_version"], 1)

        # Submit updated model as V2
        canonical_model_v2 = self._build_sample_canonical_model(self.project_x_id, "model_v2")
        canonical_model_v2.description = "Updated architecture with SCD Type 2 handling"
        res_v2 = DataModelService.submit_data_model(
            project_id=self.project_x_id,
            model_data=canonical_model_v2,
            created_by="Architect 2"
        )
        self.assertEqual(res_v2["model_version"], 2)

        with SessionLocal() as db:
            v1_rec = db.query(DBDataModel).filter(
                DBDataModel.project_id == self.project_x_id,
                DBDataModel.model_version == 1
            ).first()
            v2_rec = db.query(DBDataModel).filter(
                DBDataModel.project_id == self.project_x_id,
                DBDataModel.model_version == 2
            ).first()

            self.assertFalse(v1_rec.is_active)
            self.assertEqual(v1_rec.status, "SUPERSEDED")

            self.assertTrue(v2_rec.is_active)
            self.assertEqual(v2_rec.status, "PROPOSED")

    # -------------------------------------------------------------------------
    # TEST G: Model retrieval gets the active model version
    # -------------------------------------------------------------------------
    def test_g_active_model_retrieval(self):
        model_v1 = self._build_sample_canonical_model(self.project_x_id, "model_v1")
        DataModelService.submit_data_model(self.project_x_id, model_v1)

        model_v2 = self._build_sample_canonical_model(self.project_x_id, "model_v2")
        DataModelService.submit_data_model(self.project_x_id, model_v2)

        active = DataModelService.get_active_model_for_review(self.project_x_id)
        self.assertIsNotNone(active)
        self.assertEqual(active["model_version"], 2)
        self.assertTrue(active["is_active"])

    # -------------------------------------------------------------------------
    # TEST H: Historical version retrieval returns specific version
    # -------------------------------------------------------------------------
    def test_h_historical_version_retrieval(self):
        model_v1 = self._build_sample_canonical_model(self.project_x_id, "model_v1")
        DataModelService.submit_data_model(self.project_x_id, model_v1)

        model_v2 = self._build_sample_canonical_model(self.project_x_id, "model_v2")
        DataModelService.submit_data_model(self.project_x_id, model_v2)

        v1 = DataModelService.get_model_by_version(self.project_x_id, version=1)
        self.assertIsNotNone(v1)
        self.assertEqual(v1["model_version"], 1)
        self.assertEqual(v1["status"], "SUPERSEDED")

        v2 = DataModelService.get_model_by_version(self.project_x_id, version=2)
        self.assertIsNotNone(v2)
        self.assertEqual(v2["model_version"], 2)
        self.assertEqual(v2["status"], "PROPOSED")

    # -------------------------------------------------------------------------
    # TEST I: Version history endpoint lists all versions for the project
    # -------------------------------------------------------------------------
    def test_i_version_history_listing(self):
        model_v1 = self._build_sample_canonical_model(self.project_x_id, "model_v1")
        DataModelService.submit_data_model(self.project_x_id, model_v1)

        model_v2 = self._build_sample_canonical_model(self.project_x_id, "model_v2")
        DataModelService.submit_data_model(self.project_x_id, model_v2)

        versions = DataModelService.get_model_versions(self.project_x_id)
        self.assertEqual(len(versions), 2)
        self.assertEqual(versions[0]["model_version"], 2)
        self.assertEqual(versions[1]["model_version"], 1)

    # -------------------------------------------------------------------------
    # TEST J: Project isolation: Project X cannot retrieve Project Y's data model
    # -------------------------------------------------------------------------
    def test_j_project_isolation(self):
        # Submit model only to Project X
        model_x = self._build_sample_canonical_model(self.project_x_id, "model_x")
        DataModelService.submit_data_model(self.project_x_id, model_x)

        # Retrieve for Project Y
        model_y_active = DataModelService.get_active_model_for_review(self.project_y_id)
        self.assertIsNone(model_y_active)

        versions_y = DataModelService.get_model_versions(self.project_y_id)
        self.assertEqual(len(versions_y), 0)

    # -------------------------------------------------------------------------
    # TEST K: Generated proposal conversion produces valid canonical model
    # -------------------------------------------------------------------------
    def test_k_generated_proposal_conversion(self):
        sample_pdm = {
            "tables": [
                {
                    "table_name": "dim_customer",
                    "type": "DIMENSION",
                    "description": "Customer dimensional reference",
                    "grain": "One row per customer",
                    "primary_key": ["customer_id"],
                    "columns": [
                        {"name": "customer_id", "type": "INTEGER", "nullable": False, "is_primary_key": True},
                        {"name": "customer_name", "type": "VARCHAR(100)", "nullable": True},
                        {"name": "country", "type": "VARCHAR(50)", "nullable": True}
                    ]
                },
                {
                    "table_name": "fact_orders",
                    "type": "FACT",
                    "description": "Atomic customer order events",
                    "grain": "One row per order",
                    "primary_key": ["order_id"],
                    "foreign_keys": [
                        {"column": "customer_id", "references_table": "dim_customer", "references_column": "customer_id"}
                    ],
                    "columns": [
                        {"name": "order_id", "type": "INTEGER", "nullable": False, "is_primary_key": True},
                        {"name": "customer_id", "type": "INTEGER", "nullable": False, "is_foreign_key": True},
                        {"name": "order_amount", "type": "NUMERIC(14,2)", "nullable": False}
                    ]
                }
            ]
        }

        canonical_proposal = DataModelService.convert_generated_proposal_to_canonical(
            generated_pdm=sample_pdm,
            project_id=self.project_x_id,
            project_name="Skyline Airline"
        )

        self.assertIsInstance(canonical_proposal, DataModelInput)
        self.assertEqual(canonical_proposal.model_type, "GENERATED_PROPOSAL")
        self.assertEqual(canonical_proposal.status, "PROPOSED") # NEVER automatically VALIDATED
        self.assertEqual(len(canonical_proposal.entities), 2)
        self.assertEqual(len(canonical_proposal.relationships), 1)

        # Ensure it passes structural validation
        val_res = validate_model_structure(canonical_proposal)
        self.assertTrue(val_res["is_valid"])

    # -------------------------------------------------------------------------
    # TEST L: DMR Ingestion includes active data model in snapshot and context
    # -------------------------------------------------------------------------
    def test_l_dmr_ingestion_includes_active_data_model(self):
        # 1. Setup approved upstream BA and SSA context
        with SessionLocal() as db:
            ba_phase = DBProjectPhase(
                project_id=self.project_x_id,
                phase_name="BUSINESS_ANALYSIS",
                status="APPROVED",
                version=1,
                current_version=1,
                is_locked=True
            )
            db.add(ba_phase)

            ba_ctx = DBFinalContext(
                context_id=f"CTX-BA-{self.project_x_id}",
                project_id=self.project_x_id,
                phase_name="BUSINESS_ANALYSIS",
                version=1,
                context_type="VALIDATED_BUSINESS_CONTEXT",
                context_data={"executive_summary": "BA validated"},
                is_active=True
            )
            db.add(ba_ctx)

            ssa_phase = DBProjectPhase(
                project_id=self.project_x_id,
                phase_name="DATA_MODEL_REVIEW",
                status="APPROVED",
                version=1,
                current_version=1,
                is_locked=True
            )
            db.add(ssa_phase)

            ssa_ctx = DBFinalContext(
                context_id=f"CTX-SSA-{self.project_x_id}",
                project_id=self.project_x_id,
                phase_name="DATA_MODEL_REVIEW",
                version=1,
                context_type="VALIDATED_SOURCE_CONTEXT",
                context_data={"database_type": "postgresql", "tables_count": 2, "tables": []},
                is_active=True
            )
            db.add(ssa_ctx)

            src_meta = DBSourceMetadata(
                project_id=self.project_x_id,
                schema_name="public",
                table_name="passenger_master",
                column_name="passenger_id",
                data_type="integer",
                is_nullable=False,
                is_primary_key=True
            )
            db.add(src_meta)

            src_prof = DBSourceProfile(
                profile_id=f"prof_{self.project_x_id}_1",
                project_id=self.project_x_id,
                table_name="passenger_master",
                column_name="passenger_id",
                row_count=1000
            )
            db.add(src_prof)
            db.commit()

        # 2. Submit canonical model
        model = self._build_sample_canonical_model(self.project_x_id, "model_x")
        DataModelService.submit_data_model(self.project_x_id, model)

        # 3. Ingest context
        dmr_context = DMRContextIngestionService.ingest_context(self.project_x_id, require_approved=True)

        self.assertIn("data_model", dmr_context)
        self.assertIsNotNone(dmr_context["data_model"])
        self.assertEqual(dmr_context["data_model"]["model_version"], 1)
        self.assertEqual(dmr_context["data_model"]["model_type"], "PROPOSED")
        self.assertEqual(dmr_context["snapshot"]["data_model_version"], 1)
        self.assertEqual(dmr_context["snapshot"]["data_model_type"], "PROPOSED")

    # -------------------------------------------------------------------------
    # TEST M: Project B remains untouched (no external DB connections)
    # -------------------------------------------------------------------------
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter.test_connection")
    @patch("services.source_adapters.postgres_adapter.PostgreSQLSourceAdapter._execute_read_query")
    def test_m_project_b_remains_untouched_during_model_operations(self, mock_query, mock_test_conn):
        # 1. Submit model
        model = self._build_sample_canonical_model(self.project_x_id, "model_x")
        DataModelService.submit_data_model(self.project_x_id, model)

        # 2. Retrieve model
        DataModelService.get_active_model_for_review(self.project_x_id)
        DataModelService.get_model_versions(self.project_x_id)

        # Verify adapter was never touched
        mock_test_conn.assert_not_called()
        mock_query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
