"""
Unit tests for BlueprintIQ Dynamic Project Data Requirements Engine and Service.
Authoritative standard: BlueprintIQ_Knowledge_Base/data_modeling/data_requirements.md
"""

import unittest
from services.data_requirements.engine import DataRequirementsEngine

class TestDataRequirementsEngine(unittest.TestCase):

    def setUp(self):
        self.project_id = "test-proj-dr-01"
        self.requirements = [
            {
                "requirement_id": "BR-001",
                "requirement_name": "Improve Regional Revenue Visibility",
                "requirement_statement": "Improve regional revenue visibility across international markets with 5 years of revenue history.",
                "category": "BUSINESS",
                "associated_rules": ["BR-Rule-001"],
                "data_requirements": ["Revenue Amount", "Revenue Transaction Date", "Region", "Country"]
            },
            {
                "requirement_id": "FR-001",
                "requirement_name": "Support Revenue Analysis by Region",
                "requirement_statement": "The solution shall support revenue analysis by region and customer segment with quantity and discount amounts.",
                "category": "FUNCTIONAL",
                "associated_rules": ["BR-Rule-001"],
                "data_requirements": ["Customer Segment", "Quantity", "Discount Amount"]
            },
            {
                "requirement_id": "RR-001",
                "requirement_name": "Monthly Regional Revenue Report",
                "requirement_statement": "Provide monthly revenue and total transactions by region.",
                "category": "REPORTING",
                "associated_rules": [],
                "data_requirements": []
            }
        ]
        self.business_rules = [
            {
                "rule_id": "BR-Rule-001",
                "rule_name": "Multi-Currency Conversion",
                "rule_definition": "All sales amounts must be converted to USD using daily FX exchange rates."
            }
        ]
        self.source_context = {
            "tables": [
                {"table_name": "sales"},
                {"table_name": "customers"},
                {"table_name": "regions"}
            ],
            "columns": [
                {"table_name": "sales", "column_name": "amount", "data_type": "numeric"},
                {"table_name": "sales", "column_name": "order_date", "data_type": "timestamp"},
                {"table_name": "sales", "column_name": "quantity", "data_type": "integer"},
                {"table_name": "sales", "column_name": "discount_amount", "data_type": "numeric"},
                {"table_name": "regions", "column_name": "region_name", "data_type": "varchar"},
                {"table_name": "customers", "column_name": "customer_id", "data_type": "integer"}
            ]
        }
        self.source_profiles = [
            {"table_name": "sales", "column_name": "amount", "row_count": 5000, "null_percentage": 0.0, "distinct_count": 4800},
            {"table_name": "sales", "column_name": "discount_amount", "row_count": 5000, "null_percentage": 30.0, "distinct_count": 1200}, # high null percentage -> PARTIALLY_SUPPORTED
            {"table_name": "sales", "column_name": "quantity", "row_count": 5000, "null_percentage": 0.0, "distinct_count": 50},
            {"table_name": "regions", "column_name": "region_name", "row_count": 10, "null_percentage": 0.0, "distinct_count": 10}
        ]

    def test_dynamic_data_requirement_generation(self):
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles
        )
        context = engine.run_assessment()

        self.assertIn("data_requirements", context)
        drs = context["data_requirements"]
        self.assertTrue(len(drs) >= 4)

        # Check stable DR numbering
        dr_ids = [d["dr_id"] for d in drs]
        self.assertIn("DR-001", dr_ids)
        self.assertIn("DR-002", dr_ids)
        self.assertIn("DR-003", dr_ids)

        # Check requirement traceability
        rev_dr = next((d for d in drs if "revenue" in d["name"].lower()), None)
        self.assertIsNotNone(rev_dr)
        self.assertTrue(any("BR-001" in r for r in rev_dr["related_requirements"]))

        # Check measures identification
        measures = context["business_measures"]
        measure_names = [m["measure_name"].lower() for m in measures]
        self.assertTrue(any("revenue" in m or "amount" in m for m in measure_names))

        # Check business entities
        entities = context["business_entities"]
        self.assertTrue(len(entities) >= 1)

    def test_stable_dr_numbering_and_versioning(self):
        existing_drs = [
            {"dr_id": "DR-001", "name": "Revenue Amount", "version": 1, "assessment_status": "COMPLETED"},
            {"dr_id": "DR-002", "name": "Region", "version": 2, "assessment_status": "COMPLETED"}
        ]
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles,
            existing_drs=existing_drs
        )
        context = engine.run_assessment()
        drs = context["data_requirements"]

        # Ensure DR-001 and DR-002 retained IDs and versions
        dr1 = next((d for d in drs if d["dr_id"] == "DR-001"), None)
        dr2 = next((d for d in drs if d["dr_id"] == "DR-002"), None)
        self.assertIsNotNone(dr1)
        self.assertIsNotNone(dr2)
        self.assertEqual(dr2["version"], 2)

        # Ensure new DRs get next sequential ID without colliding
        all_ids = [d["dr_id"] for d in drs]
        self.assertEqual(len(all_ids), len(set(all_ids)), "DR IDs must be strictly unique")
        self.assertIn("DR-003", all_ids)

    def test_source_feasibility_evaluation(self):
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles
        )
        context = engine.run_assessment()
        drs = context["data_requirements"]

        # Revenue Amount -> matched with sales.amount -> SUPPORTED
        rev_dr = next((d for d in drs if "revenue" in d["name"].lower()), None)
        self.assertIsNotNone(rev_dr)
        self.assertEqual(rev_dr["source_feasibility"], "SUPPORTED")

        # Discount Amount -> high null percentage -> PARTIALLY_SUPPORTED
        disc_dr = next((d for d in drs if "discount" in d["name"].lower()), None)
        self.assertIsNotNone(disc_dr)
        self.assertEqual(disc_dr["source_feasibility"], "PARTIALLY_SUPPORTED")

        # Country -> not present in source columns -> NOT_SUPPORTED
        country_dr = next((d for d in drs if "country" in d["name"].lower()), None)
        self.assertIsNotNone(country_dr)
        self.assertEqual(country_dr["source_feasibility"], "NOT_SUPPORTED")

    def test_historical_requirement_extraction(self):
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles
        )
        context = engine.run_assessment()
        hist = context["historical_requirements"]
        self.assertTrue(len(hist) >= 1)
        # BR-001 specified 5 years of revenue history
        self.assertTrue(any("5 years" in h.get("historical_requirement", "").lower() for h in hist))

    def test_findings_generation_and_exact_referencing(self):
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles
        )
        context = engine.run_assessment()
        findings = context["findings"]
        self.assertTrue(len(findings) >= 1)

        for f in findings:
            self.assertTrue(f["finding_id"].startswith("DR-FIND-"))
            self.assertTrue(f["dr_id"].startswith("DR-"))
            self.assertIn("clarification_question", f)
            self.assertIn("recommended_interpretation", f)

    def test_user_provided_data_requirement(self):
        existing_drs = [
            {
                "dr_id": "DR-099",
                "name": "Custom Executive KPI",
                "business_entity": "Executive",
                "data_elements": ["KPI Target", "Actual Value"],
                "concept_type": "MEASURE",
                "is_measure": True,
                "provenance": "USER_PROVIDED",
                "assessment_status": "COMPLETED",
                "version": 1
            }
        ]
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles,
            existing_drs=existing_drs
        )
        context = engine.run_assessment()
        drs = context["data_requirements"]
        custom_dr = next((d for d in drs if d["dr_id"] == "DR-099"), None)
        self.assertIsNotNone(custom_dr)
        self.assertEqual(custom_dr["provenance"], "USER_PROVIDED")

    def test_phase_status_and_downstream_impacts(self):
        engine = DataRequirementsEngine(
            project_id=self.project_id,
            requirements=self.requirements,
            business_rules=self.business_rules,
            source_context=self.source_context,
            source_profiles=self.source_profiles
        )
        context = engine.run_assessment()
        self.assertIn(context["phase_status"], ["IN_PROGRESS", "DECISION_REQUIRED", "READY_FOR_APPROVAL"])
        self.assertIn("downstream_impact_matrix", context)
        matrix = context["downstream_impact_matrix"]
        self.assertIn("conceptual_data_model", matrix)
        self.assertIn("logical_data_model", matrix)
        self.assertIn("physical_data_model", matrix)


from database import SessionLocal, Base, engine as db_engine
from models.db_models import DBProject, DBRequirement, DBDataRequirement, DBDataRequirementFinding, DBDataRequirementDecision, DBFinalContext
from services.data_requirements.service import DataRequirementsService

class TestDataRequirementsServiceIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=db_engine)

    def setUp(self):
        self.project_id = "test-service-proj-dr"
        self.db = SessionLocal()
        # Clean up
        self.db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).delete()
        self.db.query(DBDataRequirementDecision).filter(DBDataRequirementDecision.project_id == self.project_id).delete()
        self.db.query(DBDataRequirementFinding).filter(DBDataRequirementFinding.project_id == self.project_id).delete()
        self.db.query(DBDataRequirement).filter(DBDataRequirement.project_id == self.project_id).delete()
        self.db.query(DBRequirement).filter(DBRequirement.project_id == self.project_id).delete()
        self.db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
        self.db.commit()

        # Seed project and requirements
        proj = DBProject(
            project_id=self.project_id,
            project_name="Service Airline Domain",
            domain="Aviation"
        )
        self.db.add(proj)
        req = DBRequirement(
            requirement_id="BR-001",
            project_id=self.project_id,
            requirement_name="Passenger Ticket Booking",
            requirement_statement="Track passenger bookings, fare amount, and flight dates.",
            category="BUSINESS",
            data_requirements=["Passenger ID", "Booking Date", "Fare Amount"]
        )
        self.db.add(req)
        self.db.commit()

    def tearDown(self):
        self.db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).delete()
        self.db.query(DBDataRequirementDecision).filter(DBDataRequirementDecision.project_id == self.project_id).delete()
        self.db.query(DBDataRequirementFinding).filter(DBDataRequirementFinding.project_id == self.project_id).delete()
        self.db.query(DBDataRequirement).filter(DBDataRequirement.project_id == self.project_id).delete()
        self.db.query(DBRequirement).filter(DBRequirement.project_id == self.project_id).delete()
        self.db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
        self.db.commit()
        self.db.close()

    def test_full_service_workflow(self):
        # 1. Generate Data Requirements
        res = DataRequirementsService.generate_or_refresh(self.project_id, self.db)
        self.assertTrue(res["total_data_requirements"] >= 3)
        self.assertIn("data_requirements", res)

        # 2. Add custom user requirement
        custom_payload = {
            "name": "Frequent Flyer Points",
            "description": "Loyalty program points earned per flight",
            "business_entity": "Loyalty",
            "concept_type": "MEASURE",
            "is_measure": True
        }
        custom_res = DataRequirementsService.create_custom_requirement(self.project_id, custom_payload, self.db)
        self.assertEqual(custom_res["provenance"], "USER_PROVIDED")
        self.assertTrue(custom_res["dr_id"].startswith("DR-"))

        # 3. Submit natural-language clarification
        findings = self.db.query(DBDataRequirementFinding).filter(DBDataRequirementFinding.project_id == self.project_id).all()
        if findings:
            target_finding = findings[0]
            interp = DataRequirementsService.interpret_clarification(
                project_id=self.project_id,
                finding_id=target_finding.finding_id,
                user_clarification="We only need fare amount in USD; international currencies are converted upfront.",
                decision_type="CORRECTION",
                db=self.db
            )
            self.assertEqual(interp["decision_type"], "CORRECTION")
            self.assertIn("interpreted_decision", interp)

            # 4. Approve decision
            appr = DataRequirementsService.approve_decision(
                project_id=self.project_id,
                finding_id=target_finding.finding_id,
                decision_type="CORRECTION",
                user_clarification="We only need fare amount in USD; international currencies are converted upfront.",
                interpreted_decision=interp["interpreted_decision"],
                actor="Senior Data Architect",
                db=self.db
            )
            self.assertEqual(appr["status"], "APPROVED")

            # Check that version was incremented
            dr_rec = self.db.query(DBDataRequirement).filter(
                DBDataRequirement.project_id == self.project_id,
                DBDataRequirement.dr_id == target_finding.dr_id
            ).first()
            if dr_rec:
                self.assertTrue(dr_rec.version >= 2)

        # 5. Check readiness
        readiness = DataRequirementsService.evaluate_readiness(self.project_id, self.db)
        self.assertIn("can_lock", readiness)

        # 6. Approve and lock if allowed or resolve blocking
        # Resolve all remaining findings to test lock
        rem_findings = self.db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == self.project_id,
            DBDataRequirementFinding.status != "APPROVED"
        ).all()
        for f in rem_findings:
            DataRequirementsService.approve_decision(
                project_id=self.project_id,
                finding_id=f.finding_id,
                decision_type="CORRECTION",
                user_clarification="Standard accepted rule",
                interpreted_decision="Accepted standard",
                actor="Tester",
                db=self.db
            )

        locked_res = DataRequirementsService.approve_and_lock_context(
            project_id=self.project_id,
            actor="Lead Architect",
            comment="Approved for downstream dimensional modeling",
            db=self.db
        )
        self.assertEqual(locked_res["status"], "COMPLETED")
        self.assertTrue(locked_res["is_locked"])


if __name__ == "__main__":
    unittest.main()

