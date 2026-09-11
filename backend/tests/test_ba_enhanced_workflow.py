import unittest
import os
import sys
import io
import docx
import datetime
import uuid

# Ensure backend directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database import SessionLocal, Base, engine
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBRequirementVersion, DBFinding, DBDecision,
    DBDecisionVersion, DBClarification, DBArtifact, DBArtifactVersion, DBAnalysisRun, DBAnalysisResult,
    DBFinalContext
)
from models.project import ProjectCreate
from services.business_analysis.document_extractor import DocumentExtractor
from services.business_analysis.assessment_engine import AssessmentEngine
from services.business_analysis_service import (
    run_business_analysis, reupload_brd, compare_brd_versions,
    submit_finding_clarification, get_finding_history, get_requirement_versions,
    lock_phase
)
import services.project_service as project_service
from services.data_model_review.context_ingestion_service import DMRContextIngestionService

def _create_sample_brd_bytes(title: str = "Airline Revenue Management System", extra_paragraphs: list = None) -> bytes:
    doc = docx.Document()
    doc.add_heading(title, level=0)
    doc.add_heading("Operational Scope & Rules", level=1)
    doc.add_paragraph("Customers can cancel a booking up to 24 hours before departure.")
    doc.add_paragraph("The system shall record all passenger tickets and calculate net revenue.")
    if extra_paragraphs:
        for p in extra_paragraphs:
            doc.add_paragraph(p)
    doc_bytes = io.BytesIO()
    doc.save(doc_bytes)
    return doc_bytes.getvalue()

class TestBAEnhancedWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.project_name = f"Test Project BA {uuid.uuid4().hex[:6]}"
        project_data = {
            "projectName": self.project_name,
            "domain": "Aviation",
            "description": "Enterprise Analytical Data Platform for Airline Operations",
            "stages": [{"id": "brd", "name": "Business Analysis", "status": "IN_PROGRESS"}]
        }
        p = project_service.create_project(ProjectCreate(**project_data))
        self.project_id = p.projectId

    # TEST 1: Upload BRD v1 -> v1 created, analyzed via explicit flow
    def test_01_upload_brd_v1_explicit_flow(self):
        brd_bytes_v1 = _create_sample_brd_bytes("Airline Analytics v1")
        upload_res = reupload_brd(self.project_id, brd_bytes_v1, "BRD_v1.docx")
        self.assertEqual(upload_res["version_id"], "v1.0")
        self.assertEqual(upload_res["status"], "UPLOADED")
        self.assertFalse(upload_res["is_analyzed"])

        # No analysis run yet
        with SessionLocal() as db:
            runs = db.query(DBAnalysisRun).filter(
                DBAnalysisRun.project_id == self.project_id,
                DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
            ).all()
            self.assertEqual(len(runs), 0)

        # Explicitly run analysis
        analysis_res = run_business_analysis(self.project_id)
        self.assertIsNotNone(analysis_res)
        self.assertIn("requirement_analysis", analysis_res)

        with SessionLocal() as db:
            runs_after = db.query(DBAnalysisRun).filter(
                DBAnalysisRun.project_id == self.project_id,
                DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
            ).all()
            self.assertEqual(len(runs_after), 1)
            self.assertEqual(runs_after[0].status, "COMPLETED")

    # TEST 2: Re-upload BRD v2 -> v2 created, NO automated analysis run created on upload
    def test_02_reupload_brd_v2_no_auto_analysis(self):
        brd_bytes_v1 = _create_sample_brd_bytes("Airline Analytics v1")
        reupload_brd(self.project_id, brd_bytes_v1, "BRD_v1.docx")
        run_business_analysis(self.project_id)

        # Re-upload BRD v2
        brd_bytes_v2 = _create_sample_brd_bytes("Airline Analytics v2", ["New reporting requirement for flight delay penalties."])
        upload_v2 = reupload_brd(self.project_id, brd_bytes_v2, "BRD_v2.docx")

        self.assertEqual(upload_v2["version_id"], "v2.0")
        self.assertEqual(upload_v2["version_number"], 2)
        self.assertEqual(upload_v2["status"], "UPLOADED")
        self.assertFalse(upload_v2["is_analyzed"])

        # Verification: Still only 1 analysis run in DB (for v1.0)
        with SessionLocal() as db:
            runs = db.query(DBAnalysisRun).filter(
                DBAnalysisRun.project_id == self.project_id,
                DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
            ).all()
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0].artifact_version_id, "v1.0")

    # TEST 3: Cancel flow -> v2 remains stored as NOT ANALYZED, v1 results intact
    def test_03_cancel_flow_keeps_v2_unanalyzed(self):
        brd_bytes_v1 = _create_sample_brd_bytes("Airline Analytics v1")
        reupload_brd(self.project_id, brd_bytes_v1, "BRD_v1.docx")
        run_business_analysis(self.project_id)

        # Upload v2 and user cancels analysis prompt
        brd_bytes_v2 = _create_sample_brd_bytes("Airline Analytics v2")
        upload_v2 = reupload_brd(self.project_id, brd_bytes_v2, "BRD_v2.docx")

        # In cancel flow: no run_business_analysis is executed
        # Verify artifact version exists as ACTIVE in storage
        with SessionLocal() as db:
            v2_art = db.query(DBArtifactVersion).filter(
                DBArtifactVersion.project_id == self.project_id,
                DBArtifactVersion.version_id == "v2.0"
            ).first()
            self.assertIsNotNone(v2_art)
            self.assertEqual(v2_art.version_number, 2)

            # Check that only v1 analysis run is in DB
            runs = db.query(DBAnalysisRun).filter(
                DBAnalysisRun.project_id == self.project_id,
                DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
            ).all()
            self.assertEqual(len(runs), 1)

    # TEST 4: Explicit Analyze BRD Again -> new analysis run created referencing v2, full v2 analyzed
    def test_04_explicit_analyze_brd_again(self):
        brd_bytes_v1 = _create_sample_brd_bytes("Airline Analytics v1")
        reupload_brd(self.project_id, brd_bytes_v1, "BRD_v1.docx")
        run_business_analysis(self.project_id)

        brd_bytes_v2 = _create_sample_brd_bytes("Airline Analytics v2")
        reupload_brd(self.project_id, brd_bytes_v2, "BRD_v2.docx")

        # Explicit trigger of analysis for v2
        v2_analysis = run_business_analysis(self.project_id)
        self.assertIsNotNone(v2_analysis)

        with SessionLocal() as db:
            runs = db.query(DBAnalysisRun).filter(
                DBAnalysisRun.project_id == self.project_id,
                DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
            ).order_by(DBAnalysisRun.started_at.asc()).all()
            self.assertEqual(len(runs), 2)
            self.assertEqual(runs[0].artifact_version_id, "v1.0")
            self.assertEqual(runs[1].artifact_version_id, "v2.0")

    # TEST 5: v2 modified requirement detected in comparison, v1 immutable
    def test_05_v2_modified_requirement_detected(self):
        t1 = "2026-09-10T01:00:00Z"
        t2 = "2026-09-10T02:00:00Z"
        run_id_1 = f"run_ba_v1_{self.project_id}"
        run_id_2 = f"run_ba_v2_{self.project_id}"
        with SessionLocal() as db:
            run1 = DBAnalysisRun(
                id=run_id_1,
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                artifact_version_id="v1.0",
                status="COMPLETED",
                started_at=t1
            )
            res1 = DBAnalysisResult(
                analysis_run_id=run_id_1,
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                result_json={
                    "requirement_analysis": {
                        "requirements": [
                            {"requirement_id": "FR-001", "requirement_statement": "Customers can cancel up to 24 hours prior.", "business_rules": ["BR-001"]}
                        ]
                    }
                },
                created_at=t1
            )
            run2 = DBAnalysisRun(
                id=run_id_2,
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                artifact_version_id="v2.0",
                status="COMPLETED",
                started_at=t2
            )
            res2 = DBAnalysisResult(
                analysis_run_id=run_id_2,
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                result_json={
                    "requirement_analysis": {
                        "requirements": [
                            {"requirement_id": "FR-001", "requirement_statement": "Customers can cancel up to 48 hours prior with full refund.", "business_rules": ["BR-001", "BR-002"]}
                        ]
                    }
                },
                created_at=t2
            )
            db.add_all([run1, res1, run2, res2])
            db.commit()

        diff = compare_brd_versions(self.project_id)
        self.assertTrue(diff["has_diff"])
        self.assertEqual(diff["modified_count"], 1)
        self.assertEqual(diff["modified_requirements"][0]["requirement_id"], "FR-001")

    # TEST 6: v2 added requirement detected
    def test_06_v2_added_requirement_detected(self):
        t1 = "2026-09-10T01:00:00Z"
        t2 = "2026-09-10T02:00:00Z"
        run_id_1 = f"run_ba_v1_{self.project_id}_add"
        run_id_2 = f"run_ba_v2_{self.project_id}_add"
        with SessionLocal() as db:
            run1 = DBAnalysisRun(
                id=run_id_1, project_id=self.project_id, phase="BUSINESS_ANALYSIS",
                artifact_version_id="v1.0", status="COMPLETED", started_at=t1
            )
            res1 = DBAnalysisResult(
                analysis_run_id=run_id_1, project_id=self.project_id, phase="BUSINESS_ANALYSIS",
                result_json={"requirement_analysis": {"requirements": [{"requirement_id": "FR-001", "requirement_statement": "Basic ticketing"}]}},
                created_at=t1
            )
            run2 = DBAnalysisRun(
                id=run_id_2, project_id=self.project_id, phase="BUSINESS_ANALYSIS",
                artifact_version_id="v2.0", status="COMPLETED", started_at=t2
            )
            res2 = DBAnalysisResult(
                analysis_run_id=run_id_2, project_id=self.project_id, phase="BUSINESS_ANALYSIS",
                result_json={"requirement_analysis": {"requirements": [
                    {"requirement_id": "FR-001", "requirement_statement": "Basic ticketing"},
                    {"requirement_id": "FR-009", "requirement_statement": "Ancillary baggage fee calculation"}
                ]}},
                created_at=t2
            )
            db.add_all([run1, res1, run2, res2])
            db.commit()

        diff = compare_brd_versions(self.project_id)
        self.assertTrue(diff["has_diff"])
        self.assertEqual(diff["added_count"], 1)
        self.assertEqual(diff["added_requirements"][0]["requirement_id"], "FR-009")

    # TEST 7: Alternative headings handled semantically without fixed template
    def test_07_alternative_headings_handled_semantically(self):
        doc = docx.Document()
        doc.add_heading("Operational Notes & Background Policies", level=1)
        doc.add_paragraph("Customers can cancel a booking up to 24 hours before departure. Cancellations after that period incur a fee.")
        doc.add_paragraph("Users need daily booking reports showing booking count and revenue by region.")
        doc.add_paragraph("The primary objective is to improve visibility into regional sales performance.")

        doc_bytes = io.BytesIO()
        doc.save(doc_bytes)
        doc_bytes.seek(0)

        extractor = DocumentExtractor(doc_bytes.getvalue(), filename="custom_brd.docx")
        extracted = extractor.extract()
        indexed = extracted["indexed_artifacts"]

        self.assertTrue(len(indexed["business_rules"]) >= 1)
        self.assertTrue(any("24 hours" in r["data"].get("Rule Definition", "") for r in indexed["business_rules"]))
        self.assertTrue(len(indexed["functional_requirements"]) >= 1)
        self.assertTrue(len(indexed["objectives"]) >= 1)

    # TEST 8: Locked v1 context preserved when v2 is uploaded/analyzed as candidate
    def test_08_locked_v1_context_preserved(self):
        brd_bytes_v1 = _create_sample_brd_bytes("Airline Analytics v1")
        reupload_brd(self.project_id, brd_bytes_v1, "BRD_v1.docx")
        v1_data = run_business_analysis(self.project_id)

        # Lock phase v1
        lock_phase(self.project_id, "BUSINESS_ANALYSIS", actor="Governance Lead")

        with SessionLocal() as db:
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            self.assertTrue(phase.is_locked)
            self.assertEqual(phase.approved_by, "Governance Lead")

        # Upload and analyze v2
        brd_bytes_v2 = _create_sample_brd_bytes("Airline Analytics v2", ["Updated cancellation window to 48 hours."])
        reupload_brd(self.project_id, brd_bytes_v2, "BRD_v2.docx")
        run_business_analysis(self.project_id)

        # Verify that phase is still locked and approved_context is preserved
        with SessionLocal() as db:
            phase_after = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            self.assertTrue(phase_after.is_locked)
            self.assertIsNotNone(phase_after.approved_context)

    # TEST 9: Clarification workflow and version history audit
    def test_09_clarification_and_version_history(self):
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with SessionLocal() as db:
            f = DBFinding(
                finding_id="FIND-001",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no="BR-014",
                assessment_area="Business Rules",
                status="DETECTED",
                finding_text="Source attribute contains a documented typo in column name.",
                evidence_text="Interline billing column has typo in source table.",
                clarification_required=True,
                clarification_question="Should downstream model standardize attribute name while preserving source lineage?",
                created_at=now
            )
            req = DBRequirement(
                requirement_id="BR-014",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_name="Interline Billing Rule",
                requirement_statement="Interline billing column lookup.",
                category="FUNCTIONAL",
                version=1,
                provenance="BRD_EXTRACTION",
                created_at=now
            )
            db.add_all([f, req])
            db.commit()

        clarification_text = "Standardize target analytical model to interline_amount while preserving source column lineage via STTM mapping."
        result = submit_finding_clarification(
            self.project_id,
            "FIND-001",
            clarification_text,
            actor="Senior Analyst"
        )
        self.assertTrue(result["is_resolved"])
        self.assertEqual(result["status"], "RESOLVED")

        history = get_finding_history(self.project_id, "FIND-001")
        self.assertEqual(history["finding"]["finding_id"], "FIND-001")
        self.assertTrue(len(history["clarifications"]) >= 1)

        versions = get_requirement_versions(self.project_id, "BR-014")
        self.assertEqual(len(versions), 1)
        self.assertEqual(versions[0]["version_number"], 2)

    # TEST 10: Existing DMR/SSA test pass / compatibility
    def test_10_dmr_context_ingestion_compatibility(self):
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Seed approved BA context
        with SessionLocal() as db:
            ba_phase = DBProjectPhase(
                project_id=self.project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="COMPLETED",
                is_locked=True,
                approved_at=now,
                approved_by="Auditor",
                created_at=now,
                updated_at=now
            )
            final_ba_ctx = DBFinalContext(
                context_id=f"CTX-BA-{uuid.uuid4().hex[:8]}",
                project_id=self.project_id,
                phase_name="BUSINESS_ANALYSIS",
                context_type="VALIDATED_BUSINESS_CONTEXT",
                context_data={"metrics": {"total_requirements": 18}},
                is_active=True,
                created_at=now
            )
            db.add_all([ba_phase, final_ba_ctx])
            db.commit()

        # Ingestion service can read validated context without errors
        ba_context = DMRContextIngestionService.ingest_context(self.project_id, require_approved=False)
        self.assertIsNotNone(ba_context)
        self.assertIn("business_context", ba_context)

if __name__ == "__main__":
    unittest.main()
