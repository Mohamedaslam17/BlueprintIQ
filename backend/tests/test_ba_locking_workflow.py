import os
import sys
import unittest
import uuid
import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from models.db_models import (
    DBProject, DBProjectPhase, DBFinding, DBDecision, DBDecisionVersion,
    DBClarification, DBAuditEvent, DBFinalContext, DBApproval
)
from services.business_analysis_service import (
    evaluate_business_analysis_lock_eligibility,
    lock_business_analysis,
    reopen_business_analysis,
    resolve_decision,
    get_business_analysis
)

class TestBALockingWorkflow(unittest.TestCase):
    def setUp(self):
        self.project_id = f"proj_lock_test_{uuid.uuid4().hex[:8]}"
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with SessionLocal() as db:
            p = DBProject(
                project_id=self.project_id,
                project_name="Lock Workflow Test Project",
                domain="Airline Analytics",
                description="Testing rigorous locking state machine",
                status="IN_PROGRESS",
                progress=25,
                current_stage="BRD",
                stages=[
                    {"id": "brd", "name": "Business Analysis", "status": "IN_PROGRESS"},
                    {"id": "ssa", "name": "Source System Analysis", "status": "NOT_STARTED"}
                ],
                documents={"brd": {"status": "COMPLETED", "fileName": "BRD.docx"}}
            )
            db.add(p)

            phase = DBProjectPhase(
                project_id=self.project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="DECISION_REQUIRED",
                version=1,
                current_version=1,
                readiness_score=91,
                is_locked=False,
                created_at=now,
                updated_at=now
            )
            db.add(phase)

            # Setup 2 required findings & decisions
            f1 = DBFinding(
                finding_id="FIND-001",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no="BR-014",
                decision_id="DEC-BR-014",
                finding_text="Source column typo in interline billing definition",
                status="DETECTED",
                severity="HIGH",
                clarification_required=True,
                created_at=now,
                updated_at=now
            )
            db.add(f1)

            f2 = DBFinding(
                finding_id="FIND-RR-003-01",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no="RR-003",
                decision_id="DEC-RR-003",
                finding_text="Secondary tie-breaking sort rule missing",
                status="DETECTED",
                severity="HIGH",
                clarification_required=True,
                created_at=now,
                updated_at=now
            )
            db.add(f2)

            d1 = DBDecision(
                decision_id="DEC-BR-014",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                finding_id="FIND-001",
                requirement_no="BR-014",
                version=1,
                status="DETECTED",
                actor="System",
                timestamp=now,
                created_at=now,
                updated_at=now
            )
            db.add(d1)

            d2 = DBDecision(
                decision_id="DEC-RR-003",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                finding_id="FIND-RR-003-01",
                requirement_no="RR-003",
                version=1,
                status="DETECTED",
                actor="System",
                timestamp=now,
                created_at=now,
                updated_at=now
            )
            db.add(d2)

            final_ctx = DBFinalContext(
                context_id=f"CTX-BA-{self.project_id}",
                project_id=self.project_id,
                phase_name="BUSINESS_ANALYSIS",
                version=1,
                context_type="VALIDATED_BUSINESS_CONTEXT",
                context_data={
                    "metrics": {"total_requirements": 18},
                    "clarification_required": [
                        {"finding_id": "FIND-001", "decision_id": "DEC-BR-014", "requirement_no": "BR-014", "status": "DETECTED"},
                        {"finding_id": "FIND-RR-003-01", "decision_id": "DEC-RR-003", "requirement_no": "RR-003", "status": "DETECTED"}
                    ]
                },
                is_active=True,
                created_at=now
            )
            db.add(final_ctx)
            db.commit()

    def tearDown(self):
        with SessionLocal() as db:
            db.query(DBApproval).filter(DBApproval.project_id == self.project_id).delete()
            db.query(DBFinalContext).filter(DBFinalContext.project_id == self.project_id).delete()
            db.query(DBAuditEvent).filter(DBAuditEvent.project_id == self.project_id).delete()
            db.query(DBClarification).filter(DBClarification.project_id == self.project_id).delete()
            db.query(DBDecisionVersion).filter(DBDecisionVersion.decision_id.in_(["DEC-BR-014", "DEC-RR-003"])).delete()
            db.query(DBDecision).filter(DBDecision.project_id == self.project_id).delete()
            db.query(DBFinding).filter(DBFinding.project_id == self.project_id).delete()
            db.query(DBProjectPhase).filter(DBProjectPhase.project_id == self.project_id).delete()
            db.query(DBProject).filter(DBProject.project_id == self.project_id).delete()
            db.commit()

    # TEST 1: Create assessment with 2 required decisions
    def test_01_initial_state_not_locked(self):
        eligibility = evaluate_business_analysis_lock_eligibility(self.project_id)
        self.assertFalse(eligibility["is_eligible"])
        self.assertFalse(eligibility["is_locked"])
        self.assertEqual(eligibility["required_decisions_count"], 2)
        self.assertEqual(eligibility["approved_decisions_count"], 0)
        self.assertEqual(eligibility["phase_status"], "DECISION_REQUIRED")
        self.assertTrue(any("2 required decisions" in r for r in eligibility["reasons"]))

        # Attempting to lock must raise ValueError
        with self.assertRaises(ValueError) as ctx:
            lock_business_analysis(self.project_id)
        self.assertIn("cannot be locked", str(ctx.exception))

    # TEST 2: Resolve only 1 decision -> Phase remains unlocked and lock is unavailable
    def test_02_partial_resolution_still_not_locked(self):
        res = resolve_decision(self.project_id, "FIND-001", {
            "action": "APPROVE",
            "user_clarification": "Column name is interline_partner_code, typo in BRD resolved.",
            "decision_text": "Codified interline_partner_code column mapping."
        })
        self.assertEqual(res["status"], "APPROVED")

        eligibility = evaluate_business_analysis_lock_eligibility(self.project_id)
        self.assertFalse(eligibility["is_eligible"])
        self.assertFalse(eligibility["is_locked"])
        self.assertEqual(eligibility["required_decisions_count"], 1)
        self.assertEqual(eligibility["approved_decisions_count"], 1)
        self.assertEqual(eligibility["phase_status"], "DECISION_REQUIRED")

        # Attempting to lock must still fail
        with self.assertRaises(ValueError):
            lock_business_analysis(self.project_id)

    # TEST 3: Resolve all decisions but leave a material finding unresolved
    def test_03_material_finding_unresolved_prevents_lock(self):
        # Resolve decision 1
        resolve_decision(self.project_id, "FIND-001", {"action": "APPROVE"})
        # Resolve decision 2
        resolve_decision(self.project_id, "FIND-RR-003-01", {"action": "APPROVE"})

        # Add another unresolved material finding
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with SessionLocal() as db:
            f3 = DBFinding(
                finding_id="FIND-MATERIAL-03",
                project_id=self.project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no="FR-007",
                finding_text="Critical tax calculation formula ambiguity",
                status="DETECTED",
                severity="HIGH",
                clarification_required=True,
                created_at=now,
                updated_at=now
            )
            db.add(f3)
            db.commit()

        eligibility = evaluate_business_analysis_lock_eligibility(self.project_id)
        self.assertFalse(eligibility["is_eligible"])
        self.assertEqual(eligibility["unresolved_findings_count"], 1)

        # Attempting to lock must fail
        with self.assertRaises(ValueError):
            lock_business_analysis(self.project_id)

    # TEST 4: Resolve all findings and decisions -> Phase becomes READY FOR APPROVAL and lock eligible
    def test_04_all_resolved_becomes_ready_for_approval(self):
        resolve_decision(self.project_id, "FIND-001", {
            "action": "APPROVE",
            "user_clarification": "Use interline_partner_code."
        })
        resolve_decision(self.project_id, "FIND-RR-003-01", {
            "action": "APPROVE",
            "user_clarification": "Sort by route_code alphabetically."
        })

        eligibility = evaluate_business_analysis_lock_eligibility(self.project_id)
        self.assertTrue(eligibility["is_eligible"])
        self.assertFalse(eligibility["is_locked"])
        self.assertEqual(eligibility["required_decisions_count"], 0)
        self.assertEqual(eligibility["approved_decisions_count"], 2)
        self.assertEqual(eligibility["phase_status"], "READY_FOR_APPROVAL")
        self.assertEqual(len(eligibility["reasons"]), 0)

    # TEST 5: User explicitly approves -> Phase becomes LOCKED & VALIDATED
    def test_05_explicit_user_approval_locks_phase(self):
        resolve_decision(self.project_id, "FIND-001", {"action": "APPROVE"})
        resolve_decision(self.project_id, "FIND-RR-003-01", {"action": "APPROVE"})

        lock_res = lock_business_analysis(self.project_id, actor="Lead Business Analyst")
        self.assertTrue(lock_res["is_locked"])
        self.assertEqual(lock_res["status"], "COMPLETED")
        self.assertEqual(lock_res["approved_by"], "Lead Business Analyst")

        # Verify DB records
        with SessionLocal() as db:
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            self.assertTrue(phase.is_locked)
            self.assertEqual(phase.status, "COMPLETED")

            approval = db.query(DBApproval).filter(
                DBApproval.project_id == self.project_id,
                DBApproval.phase == "BUSINESS_ANALYSIS"
            ).first()
            self.assertIsNotNone(approval)
            self.assertEqual(approval.approved_by, "Lead Business Analyst")

        # Verify get_business_analysis reflects locked status
        ba_data = get_business_analysis(self.project_id)
        self.assertTrue(ba_data["is_locked"])
        self.assertEqual(ba_data["phase_status"], "PHASE_LOCKED")

    # TEST 6: User reopens the locked phase -> New version created and editable
    def test_06_reopen_locked_phase_creates_new_version(self):
        # Resolve and lock v1
        resolve_decision(self.project_id, "FIND-001", {"action": "APPROVE"})
        resolve_decision(self.project_id, "FIND-RR-003-01", {"action": "APPROVE"})
        lock_business_analysis(self.project_id, actor="Lead Business Analyst")

        # Reopen phase
        reopen_res = reopen_business_analysis(self.project_id, reason="New requirements added", actor="Lead Business Analyst")
        self.assertFalse(reopen_res["is_locked"])
        self.assertEqual(reopen_res["previous_version"], 1)
        self.assertEqual(reopen_res["new_version"], 2)
        self.assertEqual(reopen_res["status"], "REOPENED")
        self.assertTrue(len(reopen_res["downstream_impact"]) >= 1)

        # Verify phase in DB is unlocked at v2
        with SessionLocal() as db:
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == self.project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            self.assertFalse(phase.is_locked)
            self.assertEqual(phase.current_version, 2)

            # Audit log records both lock and reopen
            audits = db.query(DBAuditEvent).filter(
                DBAuditEvent.project_id == self.project_id,
                DBAuditEvent.phase == "BUSINESS_ANALYSIS"
            ).all()
            actions = [a.event_type for a in audits]
            self.assertIn("PHASE_LOCKED", actions)
            self.assertIn("PHASE_REOPENED", actions)

if __name__ == '__main__':
    unittest.main()
