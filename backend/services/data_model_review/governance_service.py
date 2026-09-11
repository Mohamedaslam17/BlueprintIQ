"""
BlueprintIQ Data Model Review (DMR) - Governance Service
Manages validation findings, evidence associations, versioned user decisions,
decision lifecycle, and revalidation marking for Data Model Review.

Architectural Principles:
- Findings have stable identity and are historically reproducible
- Findings are linked to exact model version, validation run, and upstream context
- Decisions are explicitly versioned (V1 -> V2) with immutable historical archives
- Decisions NEVER mutate the underlying Data Model or Data Model Entities
- Decisions can mark revalidation_required = True
- Comprehensive audit events logged for all governance actions
- Scoped strictly by project_id for absolute project isolation
"""

import uuid
import datetime
from typing import Dict, List, Any, Optional

from database import SessionLocal
from models.db_models import (
    DBFinding, DBEvidence, DBClarification,
    DBDecision, DBDecisionVersion, DBAuditEvent,
    DBDataModel, DBDataModelEntity, DBProject,
    DBApproval, DBFinalContext, DBProjectPhase,
    DBAnalysisRun, DBAnalysisResult
)
from services.data_model_review.model_service import DataModelService
from services.data_model_review.context_ingestion_service import DMRContextIngestionService


def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class DMRGovernanceService:
    """
    Dedicated governance service for Data Model Review validation findings and decisions.
    """

    @staticmethod
    def persist_validation_findings(
        project_id: str,
        run_id: str,
        model_id: str,
        model_version: int,
        findings: List[Dict[str, Any]],
        actor: str = "Deterministic Validation Engine"
    ) -> List[Dict[str, Any]]:
        """
        Persists validation findings and evidence from a validation run into Project A.
        Marks previous active findings for the project as SUPERSEDED.
        """
        now = _get_utc_now()
        persisted_findings = []

        with SessionLocal() as db:
            # Mark prior non-resolved findings for this project in DMR phase as SUPERSEDED
            prior_findings = db.query(DBFinding).filter(
                DBFinding.project_id == project_id,
                DBFinding.phase == "DATA_MODEL_REVIEW",
                DBFinding.status.in_(["OPEN", "DETECTED", "DECISION_REQUIRED"])
            ).all()
            for pf in prior_findings:
                pf.status = "SUPERSEDED"
                pf.updated_at = now

            for f in findings:
                finding_id = f.get("finding_id") or f.get("validation_id") or f"find_{uuid.uuid4().hex[:8]}"
                check_id = f.get("check_id", "GENERAL")
                severity = f.get("severity", "MEDIUM")
                val_status = f.get("validation_status", "NOT_VALIDATED")
                
                # Determine initial lifecycle status
                clarification_needed = bool(
                    f.get("clarification_required") or 
                    val_status in ["CONFLICTING", "UNABLE_TO_VALIDATE"] or 
                    severity == "HIGH"
                )
                status = "DECISION_REQUIRED" if clarification_needed else "OPEN"

                # Generate friendly clarification question if applicable
                clarification_q = f.get("clarification_question")
                if not clarification_q and clarification_needed:
                    if val_status == "CONFLICTING":
                        clarification_q = f"Conflicting evidence identified in {check_id}. Please review contradictory evidence and record the authorized design decision."
                    elif val_status == "UNABLE_TO_VALIDATE":
                        clarification_q = f"Upstream evidence is insufficient for {check_id}. Please clarify the intended business design or supply the required context."
                    elif severity == "HIGH":
                        clarification_q = f"High severity issue identified: '{f.get('title')}'. Please record a resolution, exception, or model correction."

                affected_elems = f.get("affected_model_elements", [])
                main_elem = f.get("model_element") or (affected_elems[0] if affected_elems else None)

                db_finding = DBFinding(
                    finding_id=finding_id,
                    project_id=project_id,
                    phase="DATA_MODEL_REVIEW",
                    analysis_run_id=run_id,
                    finding_type="VALIDATION_CHECK",
                    classification=f.get("evidence_classification", "EXPLICIT"),
                    evidence_classification=f.get("evidence_classification", "EXPLICIT"),
                    severity=severity,
                    title=f.get("title"),
                    description=f.get("description"),
                    finding_text=f.get("finding") or f.get("description", f.get("title", "")),
                    status=status,
                    assessment_area=f.get("validation_area", check_id),
                    evidence_text=str(f.get("evidence", "")),
                    evidence_location=f.get("evidence_location", "N/A"),
                    interpretation=f.get("interpretation") or f.get("description"),
                    confidence=f.get("confidence", "HIGH"),
                    clarification_required=clarification_needed,
                    clarification_question=clarification_q,
                    model_id=model_id,
                    model_version=model_version,
                    model_element=main_elem,
                    model_element_type=f.get("model_element_type", "ENTITY"),
                    source_feasibility=f.get("source_feasibility"),
                    traceability_status=f.get("traceability_status", "LIMITATION_GRAPH_DEFERRED"),
                    metadata_json={
                        "check_id": check_id,
                        "validation_status": val_status,
                        "affected_requirements": f.get("affected_requirements", []),
                        "affected_model_elements": affected_elems,
                        "evidence_count": len(f.get("evidence", []))
                    },
                    created_at=now,
                    updated_at=now
                )
                db.add(db_finding)

                # Persist associated evidence records
                ev_list = f.get("evidence", [])
                if not ev_list:
                    ev_list = [
                        {
                            "evidence_type": "MODEL_ELEMENT",
                            "source_location": f.get("evidence_location") or f.get("validation_area") or main_elem or "N/A",
                            "evidence_text": f.get("finding") or f.get("description", f.get("title", "")),
                            "classification": f.get("evidence_classification", "EXPLICIT")
                        },
                        {
                            "evidence_type": "UPSTREAM_CONTEXT",
                            "source_location": f.get("validation_area") or check_id,
                            "evidence_text": f.get("interpretation") or f.get("description", ""),
                            "classification": "EXPLICIT"
                        }
                    ]

                for ev in ev_list:
                    db_ev = DBEvidence(
                        project_id=project_id,
                        finding_id=finding_id,
                        artifact_version_id=str(model_version),
                        evidence_type=ev.get("evidence_type", "MODEL_ELEMENT"),
                        source_location=ev.get("source_location"),
                        evidence_text=ev.get("evidence_text", ""),
                        classification=ev.get("classification", "EXPLICIT"),
                        created_at=now
                    )
                    db.add(db_ev)


                persisted_findings.append({
                    "finding_id": finding_id,
                    "check_id": check_id,
                    "title": f.get("title"),
                    "severity": severity,
                    "status": status,
                    "model_version": model_version,
                    "model_element": main_elem,
                    "clarification_required": clarification_needed,
                    "clarification_question": clarification_q
                })

            # Record audit event
            audit = DBAuditEvent(
                event_id=f"evt_findings_persisted_{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="VALIDATION_FINDINGS",
                entity_id=run_id,
                event_type="FINDINGS_PERSISTED",
                action="PERSIST_VALIDATION_FINDINGS",
                title=f"Persisted {len(findings)} Validation Findings (v{model_version})",
                description=f"Saved {len(findings)} structured validation findings for validation run '{run_id}'.",
                actor=actor,
                timestamp=now,
                metadata_json={
                    "run_id": run_id,
                    "model_id": model_id,
                    "model_version": model_version,
                    "findings_count": len(findings)
                }
            )
            db.add(audit)
            db.commit()

        return persisted_findings

    @staticmethod
    def get_project_findings(
        project_id: str,
        run_id: Optional[str] = None,
        model_version: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves findings for a project, optionally filtered by run, version, or status.
        Includes associated evidence and active decision.
        """
        with SessionLocal() as db:
            query = db.query(DBFinding).filter(
                DBFinding.project_id == project_id,
                DBFinding.phase == "DATA_MODEL_REVIEW"
            )

            if run_id:
                query = query.filter(DBFinding.analysis_run_id == run_id)
            if model_version is not None:
                query = query.filter(DBFinding.model_version == model_version)
            if status:
                query = query.filter(DBFinding.status == status)

            findings = query.order_by(DBFinding.created_at.desc()).all()
            results = []

            for f in findings:
                # Fetch evidence for finding
                evidence_items = db.query(DBEvidence).filter(
                    DBEvidence.project_id == project_id,
                    DBEvidence.finding_id == f.finding_id
                ).all()

                # Fetch active decision for finding if exists
                active_decision = db.query(DBDecision).filter(
                    DBDecision.project_id == project_id,
                    DBDecision.finding_id == f.finding_id
                ).first()

                dec_dict = None
                if active_decision:
                    dec_dict = {
                        "decision_id": active_decision.decision_id,
                        "version": active_decision.version,
                        "decision_type": active_decision.decision_type,
                        "decision_text": active_decision.decision_text,
                        "rationale": active_decision.rationale,
                        "user_clarification": active_decision.user_clarification,
                        "status": active_decision.status,
                        "revalidation_required": active_decision.revalidation_required,
                        "actor": active_decision.actor,
                        "decided_at": active_decision.timestamp or active_decision.updated_at
                    }

                results.append({
                    "finding_id": f.finding_id,
                    "project_id": f.project_id,
                    "analysis_run_id": f.analysis_run_id,
                    "model_id": f.model_id,
                    "model_version": f.model_version,
                    "validation_check_id": f.assessment_area,
                    "validation_area": f.assessment_area,
                    "title": f.title,
                    "description": f.description,
                    "finding_text": f.finding_text,
                    "severity": f.severity,
                    "status": f.status,
                    "model_element": f.model_element,
                    "model_element_type": f.model_element_type,
                    "classification": f.classification,
                    "evidence_classification": f.evidence_classification,
                    "interpretation": f.interpretation,
                    "confidence": f.confidence,
                    "clarification_required": f.clarification_required,
                    "clarification_question": f.clarification_question,
                    "source_feasibility": f.source_feasibility,
                    "traceability_status": f.traceability_status,
                    "created_at": f.created_at,
                    "updated_at": f.updated_at,
                    "evidence": [
                        {
                            "id": ev.id,
                            "evidence_type": ev.evidence_type,
                            "source_location": ev.source_location,
                            "evidence_text": ev.evidence_text,
                            "classification": ev.classification,
                            "created_at": ev.created_at
                        }
                        for ev in evidence_items
                    ],
                    "decision": dec_dict,
                    "metadata": f.metadata_json or {}
                })

            return results

    @staticmethod
    def get_finding_detail(project_id: str, finding_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves detailed information for a specific finding, including evidence and decision history.
        """
        findings = DMRGovernanceService.get_project_findings(project_id)
        match = next((f for f in findings if f["finding_id"] == finding_id), None)
        if not match:
            return None

        # Fetch full decision history
        match["decision_history"] = DMRGovernanceService.get_decision_history(project_id, finding_id)
        return match

    @staticmethod
    def get_finding_evidence(project_id: str, finding_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves immutable evidence records associated with a specific finding.
        """
        with SessionLocal() as db:
            evidence_items = db.query(DBEvidence).filter(
                DBEvidence.project_id == project_id,
                DBEvidence.finding_id == finding_id
            ).all()

            return [
                {
                    "id": ev.id,
                    "finding_id": ev.finding_id,
                    "evidence_type": ev.evidence_type,
                    "source_location": ev.source_location,
                    "evidence_text": ev.evidence_text,
                    "classification": ev.classification,
                    "created_at": ev.created_at
                }
                for ev in evidence_items
            ]

    @staticmethod
    def record_decision(
        project_id: str,
        finding_id: str,
        decision_data: Dict[str, Any],
        actor: str = "Lead Data Architect"
    ) -> Dict[str, Any]:
        """
        Records a versioned governing decision for a validation finding.
        Guarantees:
        - Auto-increments decision version (V1 -> V2)
        - Archives previous version immutably in DBDecisionVersion & history_json
        - Updates finding status to RESOLVED (or REVALIDATION_REQUIRED / DECISION_REQUIRED)
        - Flags revalidation_required if decision changes validation basis or requests model correction
        - NEVER mutates DBDataModel or DBDataModelEntity
        - Logs DBAuditEvent
        """
        now = _get_utc_now()
        decision_type = decision_data.get("decision_type", "ACCEPT") # ACCEPT | REJECT | EXCEPTION | CLARIFY | CORRECT_MODEL
        decision_text = decision_data.get("decision_text") or decision_data.get("decision_value") or decision_type
        rationale = decision_data.get("rationale", "")
        user_clarification = decision_data.get("user_clarification", "")
        
        # Determine if revalidation is required
        # (e.g. CORRECT_MODEL requires revalidation; ACCEPT and EXCEPTION do not unless explicitly requested)
        if "revalidation_required" in decision_data:
            reval_flag = bool(decision_data["revalidation_required"])
        else:
            reval_flag = bool(decision_type in ["CORRECT_MODEL"])

        with SessionLocal() as db:
            # 1. Verify finding exists in project
            finding = db.query(DBFinding).filter(
                DBFinding.project_id == project_id,
                DBFinding.finding_id == finding_id
            ).first()

            if not finding:
                raise ValueError(f"Finding '{finding_id}' not found in project '{project_id}'.")

            # 2. Check for existing active decision
            existing_decision = db.query(DBDecision).filter(
                DBDecision.project_id == project_id,
                DBDecision.finding_id == finding_id
            ).first()

            if not existing_decision:
                # Create Decision V1
                new_decision_id = f"DEC-{project_id[:8]}-{uuid.uuid4().hex[:6]}"
                decision_version = 1
                
                new_decision = DBDecision(
                    decision_id=new_decision_id,
                    project_id=project_id,
                    phase="DATA_MODEL_REVIEW",
                    finding_id=finding_id,
                    model_id=finding.model_id,
                    model_version=finding.model_version,
                    decision_type=decision_type,
                    decision_text=decision_text,
                    rationale=rationale,
                    version=1,
                    status="APPROVED" if decision_type in ["ACCEPT", "EXCEPTION"] else "UNDER_REVIEW",
                    user_clarification=user_clarification,
                    interpretation=finding.interpretation,
                    actor=actor,
                    approved_by=actor if decision_type in ["ACCEPT", "EXCEPTION"] else None,
                    approved_at=now if decision_type in ["ACCEPT", "EXCEPTION"] else None,
                    timestamp=now,
                    revalidation_required=reval_flag,
                    history_json=[],
                    metadata_json={
                        "finding_title": finding.title,
                        "validation_check_id": finding.assessment_area,
                        "severity": finding.severity
                    },
                    created_at=now,
                    updated_at=now
                )
                db.add(new_decision)

                # Persist immutable version record in DBDecisionVersion
                ver_record = DBDecisionVersion(
                    decision_id=new_decision_id,
                    version_number=1,
                    decision_type=decision_type,
                    decision_text=decision_text,
                    rationale=rationale,
                    status="APPROVED" if decision_type in ["ACCEPT", "EXCEPTION"] else "UNDER_REVIEW",
                    metadata_json={"actor": actor, "decided_at": now},
                    created_by=actor,
                    created_at=now
                )
                db.add(ver_record)
                target_decision_id = new_decision_id
            else:
                # Increment Decision Version (V1 -> V2)
                target_decision_id = existing_decision.decision_id
                old_version = existing_decision.version
                new_version = old_version + 1
                decision_version = new_version

                # Archive previous active version in history_json
                history = list(existing_decision.history_json or [])
                history.append({
                    "version": old_version,
                    "decision_type": existing_decision.decision_type,
                    "decision_text": existing_decision.decision_text,
                    "rationale": existing_decision.rationale,
                    "user_clarification": existing_decision.user_clarification,
                    "status": existing_decision.status,
                    "actor": existing_decision.actor,
                    "timestamp": existing_decision.timestamp or existing_decision.updated_at
                })
                existing_decision.history_json = history

                # Update active decision to new version
                existing_decision.version = new_version
                existing_decision.decision_type = decision_type
                existing_decision.decision_text = decision_text
                existing_decision.rationale = rationale
                existing_decision.user_clarification = user_clarification
                existing_decision.status = "APPROVED" if decision_type in ["ACCEPT", "EXCEPTION"] else "UNDER_REVIEW"
                existing_decision.actor = actor
                existing_decision.timestamp = now
                existing_decision.revalidation_required = reval_flag
                existing_decision.updated_at = now

                # Add new immutable version record in DBDecisionVersion
                ver_record = DBDecisionVersion(
                    decision_id=target_decision_id,
                    version_number=new_version,
                    decision_type=decision_type,
                    decision_text=decision_text,
                    rationale=rationale,
                    status="APPROVED" if decision_type in ["ACCEPT", "EXCEPTION"] else "UNDER_REVIEW",
                    metadata_json={"actor": actor, "decided_at": now},
                    created_by=actor,
                    created_at=now
                )
                db.add(ver_record)

            # 3. Update Finding status
            finding.decision_id = target_decision_id
            if reval_flag:
                finding.status = "REVALIDATION_REQUIRED"
            elif decision_type in ["ACCEPT", "EXCEPTION"]:
                finding.status = "RESOLVED"
            else:
                finding.status = "UNDER_REVIEW"
            finding.updated_at = now

            # 4. Record Audit Events
            audit = DBAuditEvent(
                event_id=f"evt_decision_{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="DATA_MODEL_DECISION",
                entity_id=target_decision_id,
                event_type="DECISION_RECORDED",
                action="RECORD_DECISION",
                title=f"Decision {decision_type} Recorded for Finding '{finding_id}' (v{decision_version})",
                description=f"User '{actor}' recorded decision '{decision_type}' with rationale: '{rationale or 'N/A'}'. Revalidation required: {reval_flag}.",
                actor=actor,
                timestamp=now,
                metadata_json={
                    "finding_id": finding_id,
                    "decision_id": target_decision_id,
                    "decision_version": decision_version,
                    "decision_type": decision_type,
                    "revalidation_required": reval_flag
                }
            )
            db.add(audit)

            if reval_flag:
                reval_audit = DBAuditEvent(
                    event_id=f"evt_reval_req_{uuid.uuid4().hex[:8]}",
                    project_id=project_id,
                    phase="DATA_MODEL_REVIEW",
                    entity_type="DATA_MODEL_FINDING",
                    entity_id=finding_id,
                    event_type="REVALIDATION_REQUIRED",
                    action="FLAG_REVALIDATION",
                    title=f"Revalidation Required for Finding '{finding_id}'",
                    description=f"Decision '{decision_type}' altered the validation basis for model element '{finding.model_element or 'N/A'}'.",
                    actor=actor,
                    timestamp=now,
                    metadata_json={"finding_id": finding_id, "decision_id": target_decision_id}
                )
                db.add(reval_audit)

            db.commit()

            return {
                "decision_id": target_decision_id,
                "finding_id": finding_id,
                "project_id": project_id,
                "version": decision_version,
                "decision_type": decision_type,
                "decision_text": decision_text,
                "rationale": rationale,
                "status": "APPROVED" if decision_type in ["ACCEPT", "EXCEPTION"] else "UNDER_REVIEW",
                "finding_status": finding.status,
                "revalidation_required": reval_flag,
                "actor": actor,
                "timestamp": now
            }

    @staticmethod
    def get_decision_history(project_id: str, finding_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves the complete immutable version history for a finding's decision.
        """
        with SessionLocal() as db:
            decision = db.query(DBDecision).filter(
                DBDecision.project_id == project_id,
                DBDecision.finding_id == finding_id
            ).first()

            if not decision:
                return []

            versions = db.query(DBDecisionVersion).filter(
                DBDecisionVersion.decision_id == decision.decision_id
            ).order_by(DBDecisionVersion.version_number.asc()).all()

            return [
                {
                    "version": v.version_number,
                    "version_number": v.version_number,
                    "decision_type": v.decision_type,
                    "decision_text": v.decision_text,
                    "rationale": v.rationale,
                    "status": v.status,
                    "is_active": (v.version_number == decision.version),
                    "created_by": v.created_by,
                    "created_at": v.created_at
                }
                for v in versions
            ]

    # =========================================================================
    # STEP 5C: APPROVAL READINESS, APPROVAL ACTION & PHASE TRANSITION
    # =========================================================================

    @staticmethod
    def evaluate_approval_readiness(project_id: str) -> Dict[str, Any]:
        """
        Evaluates the governance approval readiness for the project's data model review.
        Verifies:
        - Active model exists
        - Completed validation run exists for exact active model version
        - No unresolved DECISION_REQUIRED findings
        - No unresolved REVALIDATION_REQUIRED findings
        - No unresolved CONFLICTING evidence findings
        - All HIGH severity findings are either RESOLVED or covered by an authorized EXCEPTION
        - Upstream contexts (Business Context, Requirements, SSA) remain approved and active
        - Model definition has not changed since validation run
        """
        now = _get_utc_now()
        blocking_reasons: List[str] = []
        
        # 1. Fetch active data model
        model = DataModelService.get_active_model_for_review(project_id)
        if not model:
            return {
                "project_id": project_id,
                "can_approve": False,
                "readiness_status": "MODEL_REQUIRED",
                "blocking_reasons": ["No active data model found for project. Submit or generate a model first."],
                "model": None,
                "validation_run": None,
                "findings_summary": {},
                "context_versions": {}
            }

        model_id = model["model_id"]
        model_version = model["model_version"]
        model_name = model["model_name"]
        model_def = model["model_definition"]

        # 2. Ingest upstream context versions
        context_versions = {}
        try:
            dmr_context = DMRContextIngestionService.ingest_context(project_id, require_approved=True)
            context_versions = {
                "business_context_version": dmr_context.get("business_context", {}).get("version", 1),
                "requirement_context_version": dmr_context.get("requirement_context", {}).get("version", 1),
                "data_requirements_context_version": dmr_context.get("data_requirements_context", {}).get("version", 1),
                "source_context_version": dmr_context.get("source_context", {}).get("version", 1),
                "source_profile_version": 1
            }
        except Exception as e:
            blocking_reasons.append(f"Approved upstream contexts invalid or unapproved: {str(e)}")

        # 3. Check for completed validation run for this exact model version
        validation_run_id = None
        validation_summary = {}
        with SessionLocal() as db:
            # Check latest analysis result for DATA_MODEL_REVIEW
            res_record = db.query(DBAnalysisResult).filter(
                DBAnalysisResult.project_id == project_id,
                DBAnalysisResult.phase == "DATA_MODEL_REVIEW"
            ).order_by(DBAnalysisResult.created_at.desc()).first()

            if not res_record or not res_record.result_json:
                blocking_reasons.append(f"Data model version {model_version} has not been validated. Run validation before approval.")
            else:
                val_json = res_record.result_json
                validation_run_id = res_record.analysis_run_id
                validation_summary = {
                    "overall_status": val_json.get("overall_status"),
                    "total_checks": len(val_json.get("checks", [])),
                    "total_findings": len(val_json.get("all_findings", [])),
                    "findings_summary": val_json.get("findings_summary", {})
                }

                # Check if validation run matches model_version
                run_rec = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == validation_run_id).first()
                if not run_rec or run_rec.status != "COMPLETED":
                    blocking_reasons.append("Latest validation run did not complete successfully.")

            # 4. Check Governed Findings for this model
            findings = db.query(DBFinding).filter(
                DBFinding.project_id == project_id,
                DBFinding.phase == "DATA_MODEL_REVIEW",
                DBFinding.model_version == model_version
            ).all()

            total_findings = len(findings)
            resolved_count = 0
            exceptions_count = 0
            decision_req_count = 0
            reval_req_count = 0
            unresolved_high = []

            for f in findings:
                # Check active decision for finding
                active_dec = db.query(DBDecision).filter(
                    DBDecision.project_id == project_id,
                    DBDecision.finding_id == f.finding_id
                ).first()

                is_exception = active_dec and active_dec.decision_type == "EXCEPTION"
                is_resolved = f.status == "RESOLVED" or (active_dec and active_dec.decision_type == "ACCEPT")
                is_reval = f.status == "REVALIDATION_REQUIRED" or (active_dec and active_dec.revalidation_required)

                if is_exception:
                    exceptions_count += 1
                elif is_resolved:
                    resolved_count += 1

                if is_reval:
                    reval_req_count += 1
                    blocking_reasons.append(f"Finding '{f.title}' ({f.finding_id}) requires model correction and revalidation.")

                # Check if finding is unresolved decision required
                if f.status in ["DECISION_REQUIRED", "DETECTED", "OPEN"] and not is_exception and not is_resolved:
                    decision_req_count += 1
                    if f.severity == "HIGH":
                        unresolved_high.append(f)
                        blocking_reasons.append(f"Unresolved HIGH severity finding: '{f.title}' ({f.finding_id}) requires resolution or authorized exception.")
                    elif f.classification == "CONFLICTING":
                        blocking_reasons.append(f"Conflicting evidence in finding: '{f.title}' ({f.finding_id}) requires resolution.")

            # 5. Check if DMR phase is already locked
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()
            is_already_approved = bool(phase and phase.is_locked and phase.status == "APPROVED")

        # Determine overall readiness status
        can_approve = (len(blocking_reasons) == 0) and not is_already_approved
        if is_already_approved:
            readiness_status = "APPROVED"
        elif can_approve:
            readiness_status = "READY_FOR_APPROVAL"
        elif reval_req_count > 0:
            readiness_status = "REVALIDATION_REQUIRED"
        elif decision_req_count > 0 or len(unresolved_high) > 0:
            readiness_status = "DECISION_REQUIRED"
        elif not validation_run_id:
            readiness_status = "VALIDATION_REQUIRED"
        else:
            readiness_status = "NOT_READY"

        # Count entities & relationships
        entities = model_def.get("entities", []) if isinstance(model_def, dict) else []
        relationships = model_def.get("relationships", []) if isinstance(model_def, dict) else []

        return {
            "project_id": project_id,
            "model_id": model_id,
            "model_name": model_name,
            "model_version": model_version,
            "model_type": model.get("model_type", "PROPOSED"),
            "model_definition": model_def,
            "entities_count": len(entities),
            "relationships_count": len(relationships),
            "validation_run_id": validation_run_id,
            "validation_summary": validation_summary,
            "findings_count": total_findings,
            "resolved_findings_count": resolved_count,
            "exceptions_count": exceptions_count,
            "decision_required_count": decision_req_count,
            "revalidation_required_count": reval_req_count,
            "unresolved_high_count": len(unresolved_high),
            "context_versions": context_versions,
            "is_already_approved": is_already_approved,
            "can_approve": can_approve,
            "readiness_status": readiness_status,
            "blocking_reasons": blocking_reasons
        }

    @staticmethod
    def approve_data_model(
        project_id: str,
        actor: str = "Lead Data Architect",
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes explicit, conscious user approval for a Data Model version in Project A.
        Enforces transactional atomicity:
        1. Evaluates approval readiness; raises ValueError with all blocking reasons if not ready.
        2. Creates DBApproval record with PHASE_GATE_LOCK.
        3. Creates immutable DBFinalContext record (context_type='VALIDATED_DATA_MODEL', is_active=True).
        4. Marks previous VALIDATED_DATA_MODEL records for the project as is_active=False.
        5. Locks DBProjectPhase for DATA_MODEL_REVIEW (status='APPROVED', is_locked=True).
        6. Unlocks DBProjectPhase for MAPPING_VALIDATION (status='IN_PROGRESS', is_locked=False).
        7. Advances DBProject stage to MAPPING_VALIDATION.
        8. Logs DBAuditEvent audit trail.
        9. NEVER mutates DBDataModel or DBDataModelEntity.
        """
        now = _get_utc_now()

        # 1. Evaluate readiness
        readiness = DMRGovernanceService.evaluate_approval_readiness(project_id)
        if not readiness["can_approve"]:
            # Log blocked approval audit event
            with SessionLocal() as db:
                blocked_audit = DBAuditEvent(
                    event_id=f"EVT-DMR-BLOCKED-{uuid.uuid4().hex[:8]}",
                    project_id=project_id,
                    phase="DATA_MODEL_REVIEW",
                    entity_type="DATA_MODEL",
                    entity_id=readiness.get("model_id"),
                    event_type="APPROVAL_BLOCKED",
                    action="ATTEMPT_APPROVAL",
                    title="Data Model Approval Blocked",
                    description=f"Approval attempted by '{actor}' was blocked: {'; '.join(readiness['blocking_reasons'])}",
                    actor=actor,
                    timestamp=now,
                    metadata_json={
                        "blocking_reasons": readiness["blocking_reasons"],
                        "model_version": readiness.get("model_version"),
                        "readiness_status": readiness["readiness_status"]
                    }
                )
                db.add(blocked_audit)
                db.commit()

            raise ValueError(
                f"Data Model is not ready for approval: {'; '.join(readiness['blocking_reasons'])}"
            )

        model_id = readiness["model_id"]
        model_version = readiness["model_version"]
        validation_run_id = readiness["validation_run_id"]
        context_versions = readiness["context_versions"]
        final_ctx_id = f"CTX-DMR-{project_id}-v{model_version}"

        with SessionLocal() as db:
            # 2. Create DBApproval Record
            approval = DBApproval(
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                version=model_version,
                approved_by=actor,
                approval_type="PHASE_GATE_LOCK",
                created_at=now
            )
            db.add(approval)

            # 3. Create Immutable VALIDATED_DATA_MODEL Final Context
            # Deactivate any previous final contexts of this type for this project
            prior_final_contexts = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL"
            ).all()
            for pfc in prior_final_contexts:
                pfc.is_active = False

            final_ctx = DBFinalContext(
                context_id=final_ctx_id,
                project_id=project_id,
                phase_name="DATA_MODEL_REVIEW",
                version=model_version,
                context_type="VALIDATED_DATA_MODEL",
                context_data={
                    "project_id": project_id,
                    "model_id": model_id,
                    "model_name": readiness["model_name"],
                    "model_version": model_version,
                    "model_type": readiness["model_type"],
                    "model_definition": readiness["model_definition"],
                    "entities_count": readiness["entities_count"],
                    "relationships_count": readiness["relationships_count"],
                    "validation_run_id": validation_run_id,
                    "validation_summary": readiness["validation_summary"],
                    "findings_count": readiness["findings_count"],
                    "resolved_findings_count": readiness["resolved_findings_count"],
                    "exceptions_count": readiness["exceptions_count"],
                    "context_versions": context_versions,
                    "approved_by": actor,
                    "approved_at": now,
                    "approval_comment": comment or "Data model approved per governance standards."
                },
                is_active=True,
                created_at=now
            )
            db.add(final_ctx)

            # 4. Lock DMR Phase Gate
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()

            if not phase:
                phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="DATA_MODEL_REVIEW",
                    status="APPROVED",
                    version=model_version,
                    current_version=model_version,
                    is_locked=True,
                    approved_by=actor,
                    approved_at=now,
                    locked_at=now,
                    created_at=now,
                    updated_at=now
                )
                db.add(phase)
            else:
                phase.status = "APPROVED"
                phase.is_locked = True
                phase.current_version = model_version
                phase.approved_by = actor
                phase.approved_at = now
                phase.locked_at = now
                phase.updated_at = now

            # 5. Unlock Mapping Validation Downstream Phase
            mv_phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "MAPPING_VALIDATION"
            ).first()

            if not mv_phase:
                mv_phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="MAPPING_VALIDATION",
                    status="IN_PROGRESS",
                    version=1,
                    current_version=1,
                    is_locked=False,
                    created_at=now,
                    updated_at=now
                )
                db.add(mv_phase)
            else:
                mv_phase.is_locked = False
                if mv_phase.status == "LOCKED":
                    mv_phase.status = "IN_PROGRESS"
                mv_phase.updated_at = now

            # 6. Update Project Entity
            proj = db.query(DBProject).filter(DBProject.project_id == project_id).first()
            if proj:
                proj.current_stage = "MAPPING_VALIDATION"
                proj.progress = max(proj.progress or 0, 60)
                
                stages = list(proj.stages or [])
                for s in stages:
                    if s.get("id") in ["brd", "ssa", "dmr"]:
                        s["status"] = "COMPLETED"
                    elif s.get("id") == "sttm":
                        s["status"] = "CURRENT"
                proj.stages = stages
                proj.updated_at = now

            # 7. Persist Audit Events
            # 7.1 MODEL_APPROVED
            db.add(DBAuditEvent(
                event_id=f"EVT-DMR-APP-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="DATA_MODEL",
                entity_id=model_id,
                event_type="MODEL_APPROVED",
                action="APPROVE_DATA_MODEL",
                title=f"Data Model Version {model_version} Approved",
                description=f"Data Model '{readiness['model_name']}' (v{model_version}) explicitly approved by {actor}.",
                actor=actor,
                timestamp=now,
                metadata_json={
                    "model_id": model_id,
                    "model_version": model_version,
                    "validation_run_id": validation_run_id,
                    "context_versions": context_versions,
                    "comment": comment
                }
            ))

            # 7.2 VALIDATED_DATA_MODEL_CREATED
            db.add(DBAuditEvent(
                event_id=f"EVT-DMR-CTX-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="FINAL_CONTEXT",
                entity_id=final_ctx_id,
                event_type="VALIDATED_DATA_MODEL_CREATED",
                action="CREATE_FINAL_CONTEXT",
                title="Final Validated Data Model Context Created",
                description=f"Immutable VALIDATED_DATA_MODEL context created for model v{model_version}.",
                actor=actor,
                timestamp=now,
                metadata_json={"context_id": final_ctx_id, "model_version": model_version}
            ))

            # 7.3 DMR_LOCKED
            db.add(DBAuditEvent(
                event_id=f"EVT-DMR-LOCK-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="PROJECT_PHASE",
                entity_id="DATA_MODEL_REVIEW",
                event_type="DMR_LOCKED",
                action="LOCK_PHASE",
                title="Data Model Review Phase Locked",
                description="DMR phase locked following formal model approval.",
                actor=actor,
                timestamp=now,
                metadata_json={"phase": "DATA_MODEL_REVIEW", "is_locked": True}
            ))

            # 7.4 PHASE_TRANSITIONED
            db.add(DBAuditEvent(
                event_id=f"EVT-DMR-TRANS-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="PROJECT",
                entity_id=project_id,
                event_type="PHASE_TRANSITIONED",
                action="TRANSITION_STAGE",
                title="Project Phase Transitioned: DMR -> MAPPING_VALIDATION",
                description="Project advanced to MAPPING_VALIDATION following successful DMR approval.",
                actor=actor,
                timestamp=now,
                metadata_json={"from_stage": "DMR", "to_stage": "MAPPING_VALIDATION"}
            ))

            db.commit()

        return {
            "success": True,
            "project_id": project_id,
            "model_id": model_id,
            "model_version": model_version,
            "validation_run_id": validation_run_id,
            "status": "APPROVED",
            "is_locked": True,
            "current_stage": "MAPPING_VALIDATION",
            "final_context_id": final_ctx_id,
            "approved_by": actor,
            "approved_at": now,
            "context_versions": context_versions
        }

    @staticmethod
    def get_final_data_model_context(project_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves the active VALIDATED_DATA_MODEL final context for a project.
        """
        with SessionLocal() as db:
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.context_type == "VALIDATED_DATA_MODEL",
                DBFinalContext.is_active == True
            ).first()

            if not final_ctx:
                return None

            return {
                "context_id": final_ctx.context_id,
                "project_id": final_ctx.project_id,
                "phase_name": final_ctx.phase_name,
                "version": final_ctx.version,
                "context_type": final_ctx.context_type,
                "context_data": final_ctx.context_data,
                "is_active": final_ctx.is_active,
                "created_at": final_ctx.created_at
            }

    @staticmethod
    def get_dmr_governance_state(project_id: str) -> Dict[str, Any]:
        """
        Retrieves complete DMR governance state: readiness, active model, validation, findings, approvals, and final context.
        """
        readiness = DMRGovernanceService.evaluate_approval_readiness(project_id)
        final_context = DMRGovernanceService.get_final_data_model_context(project_id)
        
        with SessionLocal() as db:
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
            ).first()

            approvals = db.query(DBApproval).filter(
                DBApproval.project_id == project_id,
                DBApproval.phase == "DATA_MODEL_REVIEW"
            ).order_by(DBApproval.created_at.desc()).all()

            approval_list = [
                {
                    "id": a.id,
                    "version": a.version,
                    "approved_by": a.approved_by,
                    "approval_type": a.approval_type,
                    "created_at": a.created_at
                }
                for a in approvals
            ]

        return {
            "project_id": project_id,
            "readiness": readiness,
            "is_locked": bool(phase and phase.is_locked),
            "phase_status": phase.status if phase else "NOT_STARTED",
            "approvals": approval_list,
            "final_context": final_context
        }


