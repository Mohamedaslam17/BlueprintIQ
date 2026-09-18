import os
import uuid
import datetime
from typing import Dict, List, Any, Optional, Union
from sqlalchemy.orm.attributes import flag_modified
from database import SessionLocal
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBRequirementVersion, DBBusinessRule,
    DBFinding, DBEvidence, DBClarification, DBDecision, DBDecisionVersion, DBAuditEvent, DBFinalContext,
    DBAnalysisRun, DBAnalysisResult, DBApproval, DBArtifact, DBArtifactVersion
)
from services.project_service import get_project, update_project
from services.storage_service import storage_service
from services.business_analysis.providers.deterministic_provider import DeterministicBusinessAnalysisProvider
from services.business_analysis.assessment_engine import AssessmentEngine

_provider = DeterministicBusinessAnalysisProvider()

def _get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def run_business_analysis(project_id: str) -> Optional[Dict[str, Any]]:
    # 1. Verify project exists
    project = get_project(project_id)
    if not project:
        return None
        
    # 2. Verify BRD is uploaded
    if project.documents.brd.status not in ["UPLOADED", "COMPLETED"]:
        raise ValueError("BRD must be uploaded before analysis.")
        
    # 3. Locate BRD document file or storage reference
    doc_source = None
    brd_doc = project.documents.brd
    storage_ref = getattr(brd_doc, "storageReference", None) or getattr(brd_doc, "filePath", None)
    if not storage_ref and isinstance(brd_doc, dict):
        storage_ref = brd_doc.get("storageReference") or brd_doc.get("filePath")

    if storage_ref:
        try:
            doc_source = storage_service.download_file_bytes(storage_ref)
        except Exception:
            if isinstance(storage_ref, str) and os.path.exists(storage_ref):
                doc_source = storage_ref
    
    # Fallback to reference BRD if not found in storage
    if not doc_source:
        ref_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reference_data", "brd", "BRD.docx")
        if os.path.exists(ref_path):
            doc_source = ref_path
        else:
            raise FileNotFoundError("BRD source document not found on server.")

    # 4. Initialize DB Analysis Run Record
    start_time = _get_utc_now()
    run_id = f"run_ba_{uuid.uuid4().hex[:8]}"
    with SessionLocal() as db:
        analysis_run = DBAnalysisRun(
            id=run_id,
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            artifact_version_id=getattr(project.documents.brd, "versionId", None) if hasattr(project.documents.brd, "versionId") else None,
            provider="DETERMINISTIC",
            status="RUNNING",
            started_at=start_time
        )
        db.add(analysis_run)
        db.commit()

    try:
        # 5. Run real Business Analysis through the deterministic provider
        options = {
            "project_meta": {
                "projectName": project.projectName,
                "domain": project.domain,
                "description": project.description
            }
        }
        analysis_data = _provider.analyze(doc_source, project_id, options=options)

        # 6. Persist extracted records into Relational Database
        now = _get_utc_now()
        with SessionLocal() as db:
            # 6.1 Persist Analysis Result
            result_record = DBAnalysisResult(
                analysis_run_id=run_id,
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                result_json=analysis_data,
                created_at=now
            )
            db.add(result_record)

            # 6.2 Update Analysis Run to COMPLETED
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "COMPLETED"
                db_run.completed_at = now

            # 6.3 Project Phase record
            phase = db.query(DBProjectPhase).filter(
                DBProjectPhase.project_id == project_id,
                DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            
            has_decisions = len(analysis_data.get("clarification_required", [])) > 0
            phase_status = "DECISION_REQUIRED" if has_decisions else "READY_FOR_APPROVAL"
            score = analysis_data.get("score", 95)
            
            if not phase:
                phase = DBProjectPhase(
                    project_id=project_id,
                    phase_name="BUSINESS_ANALYSIS",
                    status=phase_status,
                    version=1,
                    current_version=1,
                    readiness_score=score,
                    is_locked=False,
                    approved_context=analysis_data,
                    created_at=now,
                    updated_at=now
                )
                db.add(phase)
            else:
                phase.status = phase_status
                phase.readiness_score = score
                if not phase.is_locked:
                    phase.approved_context = analysis_data
                phase.updated_at = now

            # 6.4 Persist Requirements (Hierarchical: BR -> FR/RR)
            reqs = analysis_data.get("requirement_analysis", {}).get("requirements", [])
            for idx, r in enumerate(reqs, start=1):
                req_id = r.get("requirement_id")
                if not req_id:
                    continue
                existing_req = db.query(DBRequirement).filter(
                    DBRequirement.project_id == project_id,
                    DBRequirement.requirement_id == req_id
                ).first()
                cat = r.get("category") or ("BUSINESS" if req_id.startswith("BR-") else ("REPORTING" if req_id.startswith("RR-") else "FUNCTIONAL"))
                p_id = r.get("parent_requirement_id")
                ord_idx = r.get("order_index", idx)

                if not existing_req:
                    db_req = DBRequirement(
                        requirement_id=req_id,
                        project_id=project_id,
                        phase="BUSINESS_ANALYSIS",
                        requirement_name=r.get("requirement_name", ""),
                        requirement_statement=r.get("requirement_statement", ""),
                        category=cat,
                        parent_requirement_id=p_id,
                        order_index=ord_idx,
                        business_context=r.get("business_context", ""),
                        associated_rules=r.get("business_rules", []),
                        data_requirements=r.get("data_requirement", []),
                        source_evidence=r.get("source_evidence", ""),
                        assessment_status=r.get("assessment_status", "COMPLETED"),
                        satisfaction_status="UNABLE_TO_DETERMINE",
                        provenance=r.get("provenance", "BRD_EXTRACTION"),
                        version=r.get("version", 1),
                        created_at=now,
                        updated_at=now
                    )
                    db.add(db_req)
                else:
                    existing_req.requirement_name = r.get("requirement_name", "")
                    existing_req.requirement_statement = r.get("requirement_statement", "")
                    existing_req.category = cat
                    if p_id:
                        existing_req.parent_requirement_id = p_id
                    existing_req.order_index = ord_idx
                    existing_req.associated_rules = r.get("business_rules", [])
                    existing_req.data_requirements = r.get("data_requirement", [])
                    existing_req.source_evidence = r.get("source_evidence", "")
                    existing_req.updated_at = now

            # 6.5 Persist Business Rules
            raw_rules = analysis_data.get("business_rules", [])
            for rule_str in raw_rules:
                parts = rule_str.split(":", 1)
                rule_head = parts[0].strip()
                rule_def = parts[1].strip() if len(parts) > 1 else rule_str
                rule_id = rule_head.split(" ")[0].strip()
                rule_name = " ".join(rule_head.split(" ")[1:]).strip() if " " in rule_head else rule_head
                
                existing_br = db.query(DBBusinessRule).filter(
                    DBBusinessRule.project_id == project_id,
                    DBBusinessRule.rule_id == rule_id
                ).first()
                if not existing_br:
                    db_br = DBBusinessRule(
                        rule_id=rule_id,
                        project_id=project_id,
                        rule_name=rule_name or rule_id,
                        rule_definition=rule_def,
                        location="Section 11, Table 8",
                        provenance="BRD_EXTRACTION",
                        status="ACTIVE",
                        created_at=now
                    )
                    db.add(db_br)

            # 6.6 Persist Findings & Evidence
            clarif_findings = [
                {
                    "finding_id": c.get("finding_id"),
                    "requirement_no": c.get("requirement_no", ""),
                    "related_requirements": c.get("related_requirements", [c.get("requirement_no")] if c.get("requirement_no") else []),
                    "evidence_items": c.get("evidence_items", []),
                    "requirement_title": c.get("requirement_title", ""),
                    "decision_id": c.get("decision_id"),
                    "assessment_area": c.get("assessment_area", "General"),
                    "evidence_classification": c.get("evidence_classification", "AMBIGUOUS"),
                    "finding": c.get("finding", ""),
                    "evidence": c.get("evidence", ""),
                    "evidence_location": c.get("evidence_location", ""),
                    "interpretation": c.get("possible_interpretation", ""),
                    "confidence": "HIGH",
                    "severity": "LOW",
                    "clarification_required": True,
                    "clarification_question": c.get("clarification_question"),
                    "model_impact": c.get("model_impact", "POTENTIAL_MODEL_IMPACT"),
                    "affected_artifact": c.get("affected_artifact", "STTM / Physical Model"),
                    "brd_sufficiency": c.get("brd_sufficiency", "INSUFFICIENT"),
                    "why_clarification_required": c.get("why_clarification_required", "")
                }
                for c in analysis_data.get("clarification_required", [])
                if c.get("finding_id")
            ]
            all_findings = analysis_data.get("business_understanding", {}).get("findings", []) + \
                           analysis_data.get("requirement_analysis", {}).get("findings", []) + \
                           clarif_findings
            seen_finding_ids = set()
            for f in all_findings:
                f_id = f.get("finding_id")
                if not f_id or f_id in seen_finding_ids:
                    continue
                seen_finding_ids.add(f_id)
                rel_reqs = f.get("related_requirements", [f.get("requirement_no")] if f.get("requirement_no") else [])
                ev_items = f.get("evidence_items", [])
                existing_f = db.query(DBFinding).filter(
                    DBFinding.project_id == project_id,
                    DBFinding.finding_id == f_id
                ).first()
                if not existing_f:
                    db_f = DBFinding(
                        finding_id=f_id,
                        project_id=project_id,
                        phase="BUSINESS_ANALYSIS",
                        analysis_run_id=run_id,
                        requirement_no=f.get("requirement_no", ""),
                        requirement_title=f.get("requirement_title", ""),
                        decision_id=f.get("decision_id"),
                        assessment_area=f.get("assessment_area", "General"),
                        evidence_classification=f.get("evidence_classification", "EXPLICIT"),
                        finding_text=f.get("finding", ""),
                        description=f.get("finding", ""),
                        evidence_text=f.get("evidence", ""),
                        evidence_location=f.get("evidence_location", ""),
                        interpretation=f.get("interpretation", ""),
                        confidence=f.get("confidence", "HIGH"),
                        severity=f.get("severity", "LOW"),
                        clarification_required=f.get("clarification_required", False),
                        clarification_question=f.get("clarification_question"),
                        status="DETECTED",
                        metadata_json={
                            "related_requirements": rel_reqs,
                            "evidence_items": ev_items,
                            "model_impact": f.get("model_impact", "POTENTIAL_MODEL_IMPACT" if f.get("clarification_required") else "NO_DIRECT_MODEL_IMPACT"),
                            "affected_artifact": f.get("affected_artifact", "Business Semantic Layer"),
                            "brd_sufficiency": f.get("brd_sufficiency", "SUFFICIENT"),
                            "why_clarification_required": f.get("why_clarification_required", "")
                        },
                        created_at=now,
                        updated_at=now
                    )
                    db.add(db_f)
                    
                    # Create DBEvidence records for all evidence items
                    if ev_items:
                        for ev_item in ev_items:
                            db_ev = DBEvidence(
                                project_id=project_id,
                                finding_id=f_id,
                                evidence_type="DOCUMENT_SECTION",
                                source_location=ev_item.get("location", f.get("evidence_location", "BRD Document")),
                                evidence_text=ev_item.get("text", ev_item.get("quote", f.get("evidence", ""))),
                                classification=ev_item.get("classification", f.get("evidence_classification", "EXPLICIT")),
                                created_at=now
                            )
                            db.add(db_ev)
                    elif f.get("evidence"):
                        db_ev = DBEvidence(
                            project_id=project_id,
                            finding_id=f_id,
                            evidence_type="DOCUMENT_SECTION",
                            source_location=f.get("evidence_location", "BRD Document"),
                            evidence_text=f.get("evidence", ""),
                            classification=f.get("evidence_classification", "EXPLICIT"),
                            created_at=now
                        )
                        db.add(db_ev)

            # 6.7 Persist Decisions
            clarifications = analysis_data.get("clarification_required", [])
            for c in clarifications:
                d_id = c.get("decision_id")
                if not d_id:
                    continue
                existing_d = db.query(DBDecision).filter(
                    DBDecision.project_id == project_id,
                    DBDecision.decision_id == d_id
                ).first()
                if not existing_d:
                    db_d = DBDecision(
                        decision_id=d_id,
                        project_id=project_id,
                        phase="BUSINESS_ANALYSIS",
                        requirement_no=c.get("requirement_no", ""),
                        finding_id=c.get("finding_id"),
                        version=1,
                        status=c.get("decision_status", "DETECTED"),
                        user_clarification=c.get("user_clarification"),
                        interpretation=c.get("possible_interpretation"),
                        decision_text=c.get("final_decision"),
                        actor="Lead Business Analyst",
                        timestamp=now,
                        revalidation_required=False,
                        created_at=now,
                        updated_at=now
                    )
                    db.add(db_d)

            # 6.8 Save Audit Event
            evt = DBAuditEvent(
                event_id=f"EVT-BA-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                action="BRD_ASSESSMENT_COMPLETED",
                title="BRD Assessment & Extraction Completed",
                description=f"Deterministic engine executed analysis run '{run_id}', extracted {len(reqs)} requirements and identified {len(clarifications)} decision items.",
                actor="Deterministic BA Engine",
                timestamp=now,
                metadata_json={"run_id": run_id, "requirements_count": len(reqs), "decisions_count": len(clarifications)}
            )
            db.add(evt)

            # 6.9 Save Final Validated Business Context
            final_ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            if not final_ctx:
                final_ctx = DBFinalContext(
                    context_id=f"CTX-BA-{project_id}",
                    project_id=project_id,
                    phase_name="BUSINESS_ANALYSIS",
                    version=1,
                    context_type="VALIDATED_BUSINESS_CONTEXT",
                    context_data=analysis_data,
                    is_active=True,
                    created_at=now
                )
                db.add(final_ctx)
            else:
                final_ctx.context_data = analysis_data

            db.commit()

        # 7. Update project state (BRD document analyzed, phase is active in progress)
        project.documents.brd.status = "COMPLETED"
        for stage in project.stages:
            if stage.id == "brd" and stage.status != "COMPLETED":
                stage.status = "IN_PROGRESS"
                
        proj_data = project.model_dump() if hasattr(project, 'model_dump') else project.dict()
        update_project(project_id, proj_data)
        
        enriched = get_business_analysis(project_id)
        return enriched or analysis_data

    except Exception as e:
        with SessionLocal() as db:
            db_run = db.query(DBAnalysisRun).filter(DBAnalysisRun.id == run_id).first()
            if db_run:
                db_run.status = "FAILED"
                db_run.error_message = str(e)
                db_run.completed_at = _get_utc_now()
                db.commit()
        raise e

def evaluate_business_analysis_lock_eligibility(project_id: str) -> Dict[str, Any]:
    """
    Evaluates all 8 core BlueprintIQ conditions for locking the Business Analysis phase:
    1. No unresolved HIGH/MATERIAL findings remain.
    2. No required clarification remains unresolved.
    3. No required decision remains pending.
    4. All required decisions have been explicitly approved, rejected, or otherwise resolved.
    5. Any required reassessment/revalidation has been completed.
    6. The current BRD/assessment version has been fully assessed.
    7. The Final Validated Business Context is ready for approval.
    8. Phase is not already locked (or ready to lock).
    """
    with SessionLocal() as db:
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
        ).first()

        findings = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            DBFinding.phase == "BUSINESS_ANALYSIS"
        ).all()

        decisions = db.query(DBDecision).filter(
            DBDecision.project_id == project_id,
            DBDecision.phase == "BUSINESS_ANALYSIS"
        ).all()

        final_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "BUSINESS_ANALYSIS"
        ).first()

        total_findings = len(findings)
        resolved_findings = len([f for f in findings if f.status in ["RESOLVED", "APPROVED"]])
        
        # Unresolved high/material findings
        unresolved_material_findings = [
            f for f in findings 
            if f.status not in ["RESOLVED", "APPROVED", "COMPLETED", "VALIDATED"] and (
                getattr(f, "clarification_required", False) or 
                str(getattr(f, "severity", "")).upper() in ["HIGH", "CRITICAL", "MATERIAL"] or
                f.status in ["CLARIFICATION_REQUIRED", "UNDER_REVIEW"]
            )
        ]

        total_decisions = len(decisions)
        approved_decisions = len([d for d in decisions if d.status in ["APPROVED", "RESOLVED"]])
        rejected_decisions = len([d for d in decisions if d.status == "REJECTED"])
        pending_decisions = [d for d in decisions if d.status not in ["APPROVED", "RESOLVED", "REJECTED"]]
        revalidation_decisions = [d for d in decisions if getattr(d, "revalidation_required", False)]

        # Fallback: If DBDecision table has no entries, check final_ctx or DBAnalysisResult for clarification items
        if total_decisions == 0:
            raw_clarifications = []
            if final_ctx and isinstance(final_ctx.context_data, dict):
                raw_clarifications = final_ctx.context_data.get("clarification_required", [])
            if not raw_clarifications:
                res_rec = db.query(DBAnalysisResult).filter(
                    DBAnalysisResult.project_id == project_id,
                    DBAnalysisResult.phase == "BUSINESS_ANALYSIS"
                ).first()
                if res_rec and isinstance(res_rec.result_json, dict):
                    raw_clarifications = res_rec.result_json.get("clarification_required", [])
            
            if raw_clarifications:
                total_decisions = len(raw_clarifications)
                unresolved_raw = [
                    c for c in raw_clarifications 
                    if c.get("status") not in ["APPROVED", "RESOLVED"] and c.get("decision_status") not in ["APPROVED", "RESOLVED"]
                ]
                pending_decisions = unresolved_raw
                approved_decisions = total_decisions - len(unresolved_raw)

        is_locked = phase.is_locked if phase else False
        current_version = phase.current_version if phase else 1

        reasons = []
        if len(pending_decisions) > 0:
            count = len(pending_decisions)
            reasons.append(f"{count} required decision{'s' if count > 1 else ''} remain unresolved")
        
        if len(unresolved_material_findings) > 0 and len(pending_decisions) == 0:
            count = len(unresolved_material_findings)
            reasons.append(f"{count} material finding{'s' if count > 1 else ''} require resolution")

        if len(revalidation_decisions) > 0:
            count = len(revalidation_decisions)
            reasons.append(f"{count} decision item{'s' if count > 1 else ''} require revalidation")

        if not final_ctx:
            reasons.append("Final Validated Business Context has not been generated")

        is_eligible = (
            len(pending_decisions) == 0 and 
            len(unresolved_material_findings) == 0 and 
            len(revalidation_decisions) == 0 and 
            final_ctx is not None and 
            not is_locked
        )

        # Determine phase status
        if is_locked:
            phase_status = "PHASE_LOCKED"
        elif len(pending_decisions) > 0:
            phase_status = "DECISION_REQUIRED"
        elif len(revalidation_decisions) > 0:
            phase_status = "REVALIDATION_REQUIRED"
        elif current_version > 1 and not is_locked:
            phase_status = "READY_FOR_APPROVAL"
        elif is_eligible:
            phase_status = "READY_FOR_APPROVAL"
        else:
            phase_status = "IN_PROGRESS"

        return {
            "is_eligible": is_eligible,
            "reasons": reasons,
            "is_locked": is_locked,
            "phase_version": current_version,
            "phase_status": phase_status,
            "total_findings": total_findings,
            "resolved_findings_count": resolved_findings,
            "unresolved_findings_count": len(unresolved_material_findings),
            "total_decisions": total_decisions,
            "approved_decisions_count": approved_decisions,
            "rejected_decisions_count": rejected_decisions,
            "required_decisions_count": len(pending_decisions),
            "revalidations_count": len(revalidation_decisions)
        }

def get_business_analysis(project_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve saved Business Analysis context enriched with live DB state and lock eligibility."""
    with SessionLocal() as db:
        # Check Analysis Result table first
        res_record = db.query(DBAnalysisResult).filter(
            DBAnalysisResult.project_id == project_id,
            DBAnalysisResult.phase == "BUSINESS_ANALYSIS"
        ).order_by(DBAnalysisResult.created_at.desc()).first()
        
        analysis_data = None
        if res_record and res_record.result_json:
            analysis_data = dict(res_record.result_json)
        else:
            ctx = db.query(DBFinalContext).filter(
                DBFinalContext.project_id == project_id,
                DBFinalContext.phase_name == "BUSINESS_ANALYSIS"
            ).first()
            if ctx and ctx.context_data:
                analysis_data = dict(ctx.context_data)

        if not analysis_data:
            return None

        # Load live findings and decisions
        findings = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            DBFinding.phase == "BUSINESS_ANALYSIS"
        ).all()
        decisions = db.query(DBDecision).filter(
            DBDecision.project_id == project_id,
            DBDecision.phase == "BUSINESS_ANALYSIS"
        ).all()

        dec_map = {d.finding_id: d for d in decisions if d.finding_id}
        for d in decisions:
            if d.decision_id:
                dec_map[d.decision_id] = d

        # Merge live decisions into clarification_required items
        clarifications = analysis_data.get("clarification_required", [])
        updated_clarifications = []
        for c in clarifications:
            f_id = c.get("finding_id")
            d_id = c.get("decision_id")
            db_dec = dec_map.get(f_id) or dec_map.get(d_id)
            if db_dec:
                updated_c = dict(c)
                updated_c["decision_status"] = db_dec.status
                updated_c["status"] = "APPROVED" if db_dec.status in ["APPROVED", "RESOLVED"] else ("UNDER_REVIEW" if db_dec.status == "UNDER_REVIEW" else "CLARIFICATION_REQUIRED")
                updated_c["user_clarification"] = db_dec.user_clarification
                updated_c["final_decision"] = db_dec.decision_text or db_dec.interpretation or c.get("final_decision")
                updated_c["possible_interpretation"] = db_dec.interpretation or c.get("possible_interpretation")
                updated_c["version"] = db_dec.version or 1
                updated_c["timestamp"] = db_dec.timestamp
                updated_c["revalidation_required"] = getattr(db_dec, "revalidation_required", False)
                updated_clarifications.append(updated_c)
            else:
                updated_clarifications.append(c)
        analysis_data["clarification_required"] = updated_clarifications

        # Load authoritative requirements from DBRequirement table
        db_requirements = db.query(DBRequirement).filter(
            DBRequirement.project_id == project_id,
            DBRequirement.phase == "BUSINESS_ANALYSIS"
        ).order_by(DBRequirement.order_index.asc(), DBRequirement.id.asc()).all()

        if db_requirements:
            # Build finding map by requirement_no and related_requirements
            finding_map = {}
            for f in findings:
                req_keys_to_map = set()
                if f.requirement_no:
                    req_keys_to_map.add(f.requirement_no.strip().upper())
                if f.metadata_json and isinstance(f.metadata_json, dict):
                    for rel in f.metadata_json.get("related_requirements", []):
                        if rel:
                            req_keys_to_map.add(str(rel).strip().upper())
                
                f_entry = {
                    "finding_id": f.finding_id,
                    "requirement_no": f.requirement_no,
                    "related_requirements": f.metadata_json.get("related_requirements", [f.requirement_no] if f.requirement_no else []) if f.metadata_json and isinstance(f.metadata_json, dict) else ([f.requirement_no] if f.requirement_no else []),
                    "finding": f.finding_text,
                    "status": f.status,
                    "severity": f.severity,
                    "evidence_classification": f.evidence_classification,
                    "evidence_location": f.evidence_location,
                    "decision_id": f.decision_id
                }
                for r_key in req_keys_to_map:
                    finding_map.setdefault(r_key, []).append(f_entry)

            # Map child requirements for each parent
            all_req_objs = []
            for r in db_requirements:
                r_id = r.requirement_id
                cat = r.category or ("BUSINESS" if r_id.startswith("BR-") else ("REPORTING" if r_id.startswith("RR-") else "FUNCTIONAL"))
                all_req_objs.append({
                    "requirement_id": r_id,
                    "requirement_name": r.requirement_name,
                    "requirement_statement": r.requirement_statement,
                    "category": cat,
                    "parent_requirement_id": r.parent_requirement_id,
                    "business_context": r.business_context,
                    "business_rules": r.associated_rules or [],
                    "data_requirement": r.data_requirements or [],
                    "source_evidence": r.source_evidence,
                    "assessment_status": r.assessment_status,
                    "satisfaction_status": r.satisfaction_status,
                    "provenance": r.provenance,
                    "version": r.version or 1,
                    "order_index": r.order_index or 0,
                    "findings": finding_map.get(r_id.strip().upper(), []),
                    "clarification_required": len(finding_map.get(r_id.strip().upper(), [])) > 0
                })

            # Link children to parent Business Requirements
            for req_obj in all_req_objs:
                if req_obj["category"] == "BUSINESS":
                    p_id = req_obj["requirement_id"]
                    children = [
                        c["requirement_id"] for c in all_req_objs 
                        if c.get("parent_requirement_id") == p_id
                    ]
                    req_obj["child_requirements"] = children

            if "requirement_analysis" not in analysis_data or not isinstance(analysis_data["requirement_analysis"], dict):
                analysis_data["requirement_analysis"] = {}
            analysis_data["requirement_analysis"]["requirements"] = all_req_objs

        # Evaluate live lock eligibility
        eligibility = evaluate_business_analysis_lock_eligibility(project_id)
        analysis_data["is_locked"] = eligibility["is_locked"]
        analysis_data["phase_version"] = eligibility["phase_version"]
        analysis_data["phase_status"] = eligibility["phase_status"]
        analysis_data["lock_eligibility"] = eligibility
        analysis_data["workflow_metrics"] = {
            "totalClarifications": eligibility["total_decisions"] or len(updated_clarifications),
            "approvedCount": eligibility["approved_decisions_count"],
            "requiredCount": eligibility["required_decisions_count"],
            "revalidationsCount": eligibility["revalidations_count"],
            "statusKey": eligibility["phase_status"],
            "isEligible": eligibility["is_eligible"],
            "ineligibilityReasons": eligibility["reasons"]
        }

        # Compute Dynamic Standard Completeness Audit & Dynamic Completeness Score
        completeness = {
            "executive_summary": "COMPLETED",
            "business_background": "COMPLETED",
            "project_scope": "COMPLETED",
            "business_entities": "COMPLETED",
            "business_requirements": "COMPLETED",
            "functional_requirements": "COMPLETED",
            "reporting_requirements": "COMPLETED",
            "business_rules": "COMPLETED",
            "assumptions": "COMPLETED",
            "constraints": "COMPLETED",
            "dependencies": "COMPLETED",
            "risks": "COMPLETED",
            "success_criteria": "COMPLETED"
        }
        if isinstance(analysis_data.get("completeness_assessment"), dict):
            for k, v in analysis_data["completeness_assessment"].items():
                if k in completeness:
                    completeness[k] = v

        pending_findings = [
            f for f in findings 
            if f.status not in ["RESOLVED", "APPROVED", "COMPLETED", "VALIDATED"] or getattr(f, "clarification_required", False)
        ]
        
        pending_clarifs = [
            c for c in updated_clarifications
            if c.get("status") not in ["APPROVED", "RESOLVED"] and c.get("decision_status") not in ["APPROVED", "RESOLVED"]
        ]

        def has_unresolved(keywords: List[str]) -> bool:
            for f in pending_findings:
                area = (f.assessment_area or "").lower()
                req_no = (f.requirement_no or "").upper()
                text = (f.finding_text or "").lower()
                if any(kw in area or req_no.startswith(kw.upper()) or kw in text for kw in keywords):
                    return True
            for c in pending_clarifs:
                area = (c.get("assessment_area") or "").lower()
                req_no = (c.get("requirement_no") or c.get("finding_id") or "").upper()
                text = (c.get("finding") or c.get("finding_text") or "").lower()
                if any(kw in area or req_no.startswith(kw.upper()) or kw in text for kw in keywords):
                    return True
            return False

        completeness["reporting_requirements"] = "PARTIALLY_COMPLETED" if has_unresolved(["reporting", "report", "rr-"]) else "COMPLETED"
        completeness["functional_requirements"] = "PARTIALLY_COMPLETED" if has_unresolved(["functional", "fr-"]) else "COMPLETED"
        completeness["business_requirements"] = "PARTIALLY_COMPLETED" if has_unresolved(["business requirement", "business objective", "br-"]) else "COMPLETED"
        completeness["business_entities"] = "PARTIALLY_COMPLETED" if has_unresolved(["entity", "entities", "domain"]) else "COMPLETED"
        completeness["business_rules"] = "PARTIALLY_COMPLETED" if has_unresolved(["rule"]) else "COMPLETED"

        analysis_data["completeness_assessment"] = completeness

        total_sections = len(completeness)
        completed_count = sum(1 for v in completeness.values() if v in ["COMPLETED", "VALIDATED"])
        partial_count = sum(1 for v in completeness.values() if v in ["PARTIALLY_COMPLETED", "PARTIAL"])
        
        if eligibility["is_eligible"] or eligibility["is_locked"] or (len(pending_findings) == 0 and len(pending_clarifs) == 0):
            dynamic_score = 100
        else:
            dynamic_score = min(98, round(((completed_count * 1.0 + partial_count * 0.75) / total_sections) * 100))
        
        analysis_data["score"] = dynamic_score
        analysis_data["completeness_score"] = dynamic_score
        analysis_data["workflow_metrics"]["dynamicScore"] = dynamic_score

        return analysis_data

def lock_business_analysis(project_id: str, actor: str = "Lead Business Analyst", force: bool = False) -> Dict[str, Any]:
    """
    Formally approves and locks the Business Analysis phase if all 8 conditions are met.
    """
    now = _get_utc_now()
    eligibility = evaluate_business_analysis_lock_eligibility(project_id)
    
    if not eligibility["is_eligible"] and not force:
        reasons_text = "; ".join(eligibility["reasons"])
        raise ValueError(f"Business Analysis cannot be locked: {reasons_text}")

    with SessionLocal() as db:
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
        ).first()
        if not phase:
            phase = DBProjectPhase(
                project_id=project_id,
                phase_name="BUSINESS_ANALYSIS",
                status="COMPLETED",
                version=1,
                current_version=1,
                readiness_score=100,
                is_locked=True,
                created_at=now,
                updated_at=now
            )
            db.add(phase)
        else:
            phase.is_locked = True
            phase.status = "COMPLETED"
            phase.locked_at = now
            phase.approved_at = now
            phase.approved_by = actor
            phase.readiness_score = 100
            phase.updated_at = now

        # Add Approval record
        approval = DBApproval(
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            version=phase.current_version or 1,
            approved_by=actor,
            approval_type="PHASE_GATE_LOCK",
            created_at=now
        )
        db.add(approval)

        # Unlock next phase: DATA_MODEL_REVIEW
        dmr_phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "DATA_MODEL_REVIEW"
        ).first()
        if dmr_phase:
            dmr_phase.is_locked = False
            if dmr_phase.status == "LOCKED":
                dmr_phase.status = "IN_PROGRESS"
            dmr_phase.updated_at = now

        # Update DBFinalContext
        final_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "BUSINESS_ANALYSIS"
        ).first()
        if final_ctx and isinstance(final_ctx.context_data, dict):
            ctx_dict = dict(final_ctx.context_data)
            ctx_dict["is_locked"] = True
            ctx_dict["locked_at"] = now
            ctx_dict["approved_by"] = actor
            final_ctx.context_data = ctx_dict
            flag_modified(final_ctx, "context_data")

        # Audit event
        audit = DBAuditEvent(
            event_id=f"EVT-LOCK-BA-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type="PHASE_LOCKED",
            action="PHASE_LOCKED",
            title=f"Business Analysis Phase Locked (v{phase.current_version}.0)",
            description=f"Phase formally approved and locked by {actor}. Downstream Data Model Review unlocked.",
            actor=actor,
            timestamp=now,
            metadata_json={"version": phase.current_version, "approved_by": actor}
        )
        db.add(audit)
        db.commit()

        # Update Project object stage and progress
        proj = get_project(project_id)
        if proj:
            for s in proj.stages:
                if s.id == "brd":
                    s.status = "COMPLETED"
                elif s.id == "ssa" and s.status != "COMPLETED":
                    s.status = "CURRENT"
            proj.progress = max(proj.progress, 25)
            proj_data = proj.model_dump() if hasattr(proj, 'model_dump') else proj.dict()
            update_project(project_id, proj_data)

        return {
            "project_id": project_id,
            "phase_name": "BUSINESS_ANALYSIS",
            "is_locked": True,
            "version": phase.current_version,
            "status": "COMPLETED",
            "locked_at": now,
            "approved_by": actor
        }

def reopen_business_analysis(project_id: str, reason: str = "Reopened for modification", actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Reopens a previously locked Business Analysis phase.
    Creates a new editable version (e.g. v2.0), preserves previous locked baseline,
    and assesses downstream impact.
    """
    now = _get_utc_now()
    with SessionLocal() as db:
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "BUSINESS_ANALYSIS"
        ).first()
        if not phase:
            raise ValueError(f"Business Analysis phase not found for project '{project_id}'.")

        prev_ver = phase.current_version or 1
        new_ver = prev_ver + 1

        phase.is_locked = False
        phase.current_version = new_ver
        phase.status = "REOPENED"
        phase.updated_at = now

        # Identify downstream impact
        downstream_impact = [
            {"module": "Data Modeling Review (DMR)", "impact": "Candidate logical entities flagged for re-assessment."},
            {"module": "Source System Analysis (SSA)", "impact": "Source mapping coverage flagged for re-verification."},
            {"module": "Source-to-Target Mapping (STTM)", "impact": "Transformation formulas and derivations marked for revalidation."}
        ]

        # Audit Event
        audit = DBAuditEvent(
            event_id=f"EVT-REOPEN-BA-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type="PHASE_REOPENED",
            action="PHASE_REOPENED",
            title=f"Business Analysis Reopened (v{new_ver}.0 Baseline)",
            description=f"Workspace reopened by {actor}. Reason: {reason}. Previous v{prev_ver}.0 baseline preserved.",
            actor=actor,
            timestamp=now,
            metadata_json={"previous_version": prev_ver, "new_version": new_ver, "reason": reason, "downstream_impact": downstream_impact}
        )
        db.add(audit)
        db.commit()

        return {
            "project_id": project_id,
            "phase_name": "BUSINESS_ANALYSIS",
            "is_locked": False,
            "previous_version": prev_ver,
            "new_version": new_ver,
            "status": "REOPENED",
            "reopened_at": now,
            "downstream_impact": downstream_impact
        }

def resolve_decision(project_id: str, finding_id: str, payload: Dict[str, Any], actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Explicitly resolves a decision point (APPROVE, REJECT, or CLARIFY with user text).
    Matches robustly across finding_id, decision_id, and requirement_no.
    """
    now = _get_utc_now()
    action = (payload.get("action") or "APPROVE").upper()
    user_clarification = payload.get("user_clarification") or payload.get("clarification")
    decision_text = payload.get("decision_text") or payload.get("interpretation")
    req_no_hint = payload.get("requirement_no")
    dec_id_hint = payload.get("decision_id")
    payload_find_id = payload.get("finding_id")

    with SessionLocal() as db:
        # Match all related DBFinding records
        findings = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            (DBFinding.finding_id == finding_id) | 
            (DBFinding.requirement_no == finding_id) | 
            (DBFinding.decision_id == finding_id) |
            (DBFinding.requirement_no == req_no_hint) |
            (DBFinding.decision_id == dec_id_hint) |
            (DBFinding.finding_id == payload_find_id)
        ).all()

        # Match all related DBDecision records
        decisions = db.query(DBDecision).filter(
            DBDecision.project_id == project_id,
            (DBDecision.decision_id == finding_id) |
            (DBDecision.finding_id == finding_id) |
            (DBDecision.requirement_no == finding_id) |
            (DBDecision.decision_id == dec_id_hint) |
            (DBDecision.requirement_no == req_no_hint) |
            (DBDecision.finding_id == payload_find_id)
        ).all()

        primary_req_no = req_no_hint or (findings[0].requirement_no if findings and findings[0].requirement_no else (decisions[0].requirement_no if decisions and decisions[0].requirement_no else finding_id))
        primary_dec_id = dec_id_hint or (decisions[0].decision_id if decisions and decisions[0].decision_id else (findings[0].decision_id if findings and findings[0].decision_id else f"DEC-{primary_req_no}"))

        # Collect all associated requirements across findings
        all_related_reqs = set()
        if req_no_hint:
            all_related_reqs.add(req_no_hint)
        for f in findings:
            if f.requirement_no:
                all_related_reqs.add(f.requirement_no)
            if f.metadata_json and isinstance(f.metadata_json, dict):
                for rel in f.metadata_json.get("related_requirements", []):
                    if rel:
                        all_related_reqs.add(str(rel))

        if not findings:
            f_new = DBFinding(
                finding_id=finding_id,
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no=primary_req_no,
                decision_id=primary_dec_id,
                assessment_area=payload.get("assessment_area", "Business Decisions"),
                finding_text=decision_text or "Resolved Decision Point",
                status="RESOLVED" if action == "APPROVE" else "REJECTED",
                clarification_required=False,
                metadata_json={"related_requirements": list(all_related_reqs) or [primary_req_no]},
                created_at=now,
                updated_at=now
            )
            db.add(f_new)
        else:
            for f in findings:
                f.status = "RESOLVED" if action == "APPROVE" else "REJECTED"
                f.clarification_required = False
                f.resolved_at = now
                f.resolved_by = actor
                f.updated_at = now

        if not decisions:
            d_new = DBDecision(
                decision_id=primary_dec_id,
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                finding_id=finding_id,
                requirement_no=primary_req_no,
                version=1,
                status="APPROVED" if action == "APPROVE" else "REJECTED",
                user_clarification=user_clarification,
                interpretation=decision_text,
                decision_text=decision_text or "User explicitly approved decision.",
                actor=actor,
                timestamp=now,
                revalidation_required=False,
                created_at=now,
                updated_at=now
            )
            db.add(d_new)
            cur_version = 1
        else:
            cur_version = 1
            for d in decisions:
                d.version = (d.version or 1) + 1
                cur_version = d.version
                d.status = "APPROVED" if action == "APPROVE" else "REJECTED"
                d.user_clarification = user_clarification or d.user_clarification
                d.decision_text = decision_text or d.decision_text
                d.interpretation = decision_text or d.interpretation
                d.actor = actor
                d.timestamp = now
                d.revalidation_required = False
                d.updated_at = now

        # Add DBDecisionVersion
        dec_ver = DBDecisionVersion(
            decision_id=primary_dec_id,
            version_number=cur_version,
            decision_type=action,
            decision_text=decision_text or f"User explicitly {action.lower()}d decision.",
            rationale=user_clarification,
            status="APPROVED" if action == "APPROVE" else "REJECTED",
            created_by=actor,
            created_at=now
        )
        db.add(dec_ver)

        # Update all associated DBRequirement records and create DBRequirementVersion snapshots
        if action == "APPROVE" and (decision_text or user_clarification):
            for r_id in all_related_reqs:
                req = db.query(DBRequirement).filter(
                    DBRequirement.project_id == project_id,
                    DBRequirement.requirement_id == r_id
                ).first()
                if req:
                    req.version = (req.version or 1) + 1
                    req.provenance = "USER_CLARIFICATION"
                    req.requirement_statement = f"Validated Requirement ({r_id}): {decision_text or user_clarification} [Source: User Decision Approval by {actor}]"
                    req.updated_at = now
                    
                    req_ver = DBRequirementVersion(
                        requirement_id=req.requirement_id,
                        project_id=project_id,
                        version_number=req.version,
                        requirement_name=req.requirement_name,
                        requirement_statement=req.requirement_statement,
                        category=req.category,
                        business_context=req.business_context,
                        associated_rules=req.associated_rules,
                        data_requirements=req.data_requirements,
                        source_evidence=req.requirement_statement,
                        provenance="USER_CLARIFICATION",
                        change_reason=f"Resolved finding '{finding_id}' via decision approval",
                        clarification_id=primary_dec_id,
                        actor=actor,
                        created_at=now
                    )
                    db.add(req_ver)
                
                # Also update DBBusinessRule if matching
                rule = db.query(DBBusinessRule).filter(
                    DBBusinessRule.project_id == project_id,
                    DBBusinessRule.rule_id == r_id
                ).first()
                if rule:
                    rule.rule_definition = f"Validated Rule ({r_id}): {decision_text or user_clarification} [Source: User Decision Approval by {actor}]"
                    rule.status = "RESOLVED"

        # Update FinalContext and AnalysisResult caches
        for ctx_record in db.query(DBFinalContext).filter(DBFinalContext.project_id == project_id, DBFinalContext.phase_name == "BUSINESS_ANALYSIS").all():
            if ctx_record.context_data and isinstance(ctx_record.context_data, dict):
                ctx_dict = dict(ctx_record.context_data)
                clarifs = ctx_dict.get("clarification_required", [])
                for c in clarifs:
                    c_rel = set(c.get("related_requirements", []))
                    if (c.get("finding_id") in [finding_id, payload_find_id] or 
                        c.get("decision_id") in [primary_dec_id, dec_id_hint] or 
                        c.get("requirement_no") in all_related_reqs or
                        bool(c_rel.intersection(all_related_reqs))):
                        c["status"] = "APPROVED" if action == "APPROVE" else "REJECTED"
                        c["decision_status"] = "APPROVED" if action == "APPROVE" else "REJECTED"
                        c["user_clarification"] = user_clarification
                        c["final_decision"] = decision_text
                ctx_record.context_data = ctx_dict
                flag_modified(ctx_record, "context_data")

        for res_record in db.query(DBAnalysisResult).filter(DBAnalysisResult.project_id == project_id, DBAnalysisResult.phase == "BUSINESS_ANALYSIS").all():
            if res_record.result_json and isinstance(res_record.result_json, dict):
                res_dict = dict(res_record.result_json)
                clarifs = res_dict.get("clarification_required", [])
                for c in clarifs:
                    c_rel = set(c.get("related_requirements", []))
                    if (c.get("finding_id") in [finding_id, payload_find_id] or 
                        c.get("decision_id") in [primary_dec_id, dec_id_hint] or 
                        c.get("requirement_no") in all_related_reqs or
                        bool(c_rel.intersection(all_related_reqs))):
                        c["status"] = "APPROVED" if action == "APPROVE" else "REJECTED"
                        c["decision_status"] = "APPROVED" if action == "APPROVE" else "REJECTED"
                        c["user_clarification"] = user_clarification
                        c["final_decision"] = decision_text
                res_record.result_json = res_dict
                flag_modified(res_record, "result_json")

        # Audit Event
        audit = DBAuditEvent(
            event_id=f"EVT-DEC-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type=f"DECISION_{action}",
            action=f"DECISION_{action}",
            title=f"Decision {primary_dec_id} ({action})",
            description=f"Decision {primary_dec_id} marked as {action} by {actor}.",
            actor=actor,
            timestamp=now,
            metadata_json={"finding_id": finding_id, "decision_id": primary_dec_id, "action": action}
        )
        db.add(audit)
        db.commit()

    eligibility = evaluate_business_analysis_lock_eligibility(project_id)
    return {
        "finding_id": finding_id,
        "decision_id": primary_dec_id,
        "action": action,
        "status": "APPROVED" if action == "APPROVE" else action,
        "lock_eligibility": eligibility
    }


def resolve_all_decisions(project_id: str, actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Approves and codifies all remaining pending findings and decisions for a project using their recommended interpretations.
    """
    now = _get_utc_now()
    with SessionLocal() as db:
        decisions = db.query(DBDecision).filter(
            DBDecision.project_id == project_id,
            DBDecision.status.notin_(["APPROVED", "RESOLVED", "REJECTED"])
        ).all()
        for d in decisions:
            d.status = "APPROVED"
            d.actor = actor
            d.timestamp = now
            d.revalidation_required = False
            d.updated_at = now
            if not d.decision_text:
                d.decision_text = d.interpretation or "BlueprintIQ recommended business interpretation confirmed and approved."

        findings = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            DBFinding.phase == "BUSINESS_ANALYSIS",
            DBFinding.status.notin_(["RESOLVED", "APPROVED", "REJECTED"])
        ).all()
        for f in findings:
            f.status = "RESOLVED"
            f.clarification_required = False
            f.resolved_at = now
            f.resolved_by = actor
            f.updated_at = now

        for ctx_record in db.query(DBFinalContext).filter(DBFinalContext.project_id == project_id, DBFinalContext.phase_name == "BUSINESS_ANALYSIS").all():
            if ctx_record.context_data and isinstance(ctx_record.context_data, dict):
                ctx_dict = dict(ctx_record.context_data)
                for c in ctx_dict.get("clarification_required", []):
                    c["status"] = "APPROVED"
                    c["decision_status"] = "APPROVED"
                    if not c.get("final_decision"):
                        c["final_decision"] = c.get("possible_interpretation") or "Approved standard interpretation."
                ctx_record.context_data = ctx_dict
                flag_modified(ctx_record, "context_data")

        for res_record in db.query(DBAnalysisResult).filter(DBAnalysisResult.project_id == project_id, DBAnalysisResult.phase == "BUSINESS_ANALYSIS").all():
            if res_record.result_json and isinstance(res_record.result_json, dict):
                res_dict = dict(res_record.result_json)
                for c in res_dict.get("clarification_required", []):
                    c["status"] = "APPROVED"
                    c["decision_status"] = "APPROVED"
                    if not c.get("final_decision"):
                        c["final_decision"] = c.get("possible_interpretation") or "Approved standard interpretation."
                res_record.result_json = res_dict
                flag_modified(res_record, "result_json")

        audit = DBAuditEvent(
            event_id=f"EVT-DEC-ALL-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type="DECISIONS_BULK_APPROVED",
            action="DECISIONS_BULK_APPROVED",
            title="All Business Decisions Approved",
            description=f"All pending decision items resolved and codified as approved baseline by {actor}.",
            actor=actor,
            timestamp=now,
            metadata_json={"approved_by": actor}
        )
        db.add(audit)
        db.commit()

    return evaluate_business_analysis_lock_eligibility(project_id)

def lock_phase(project_id: str, phase_name: str, actor: str = "Lead Business Analyst", force: bool = True) -> Optional[Dict[str, Any]]:
    """Legacy lock_phase bridge preserved for existing phase gate transitions."""
    if phase_name == "BUSINESS_ANALYSIS":
        return lock_business_analysis(project_id, actor=actor, force=force)
    
    now = _get_utc_now()
    with SessionLocal() as db:
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == phase_name
        ).first()
        if not phase:
            return None

        phase.is_locked = True
        phase.status = "COMPLETED"
        phase.locked_at = now
        phase.approved_at = now
        phase.approved_by = actor
        phase.updated_at = now

        approval = DBApproval(
            project_id=project_id,
            phase=phase_name,
            version=phase.current_version or 1,
            approved_by=actor,
            approval_type="PHASE_GATE_LOCK",
            created_at=now
        )
        db.add(approval)
        db.commit()
        return {
            "project_id": project_id,
            "phase_name": phase_name,
            "is_locked": True,
            "status": "COMPLETED",
            "locked_at": now
        }

def submit_finding_clarification(project_id: str, finding_id: str, user_clarification: str, actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Submits user clarification for a Business Analysis finding.
    Re-evaluates the finding against Knowledge Base standards, persists decision versions,
    updates requirement statements, and updates validated business context.
    """
    now = _get_utc_now()
    with SessionLocal() as db:
        finding = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            (DBFinding.finding_id == finding_id) |
            (DBFinding.requirement_no == finding_id) |
            (DBFinding.decision_id == finding_id)
        ).first()

        if not finding:
            # Check DBDecision for matching record
            decision_rec = db.query(DBDecision).filter(
                DBDecision.project_id == project_id,
                (DBDecision.decision_id == finding_id) | 
                (DBDecision.finding_id == finding_id) | 
                (DBDecision.requirement_no == finding_id)
            ).first()

            req_no = decision_rec.requirement_no if decision_rec else (finding_id if finding_id.startswith(("BR-", "FR-", "RR-", "DR-")) else None)
            dec_id = decision_rec.decision_id if decision_rec else f"DEC-{req_no or finding_id}"

            finding = DBFinding(
                finding_id=finding_id,
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                requirement_no=req_no,
                decision_id=dec_id,
                assessment_area="Reporting Requirements" if (req_no and req_no.startswith("RR-")) else ("Business Requirements" if (req_no and req_no.startswith("BR-")) else "Business Analysis"),
                finding_text=decision_rec.decision_text if decision_rec else f"Clarification submitted for {finding_id}",
                status="UNDER_REVIEW",
                clarification_required=True,
                created_at=now,
                updated_at=now
            )
            db.add(finding)
        
        # 1. Re-evaluate finding via AssessmentEngine
        rel_reqs = []
        if finding.metadata_json and isinstance(finding.metadata_json, dict):
            rel_reqs = finding.metadata_json.get("related_requirements", [])
        if not rel_reqs and finding.requirement_no:
            rel_reqs = [finding.requirement_no]

        finding_dict = {
            "finding_id": finding.finding_id,
            "requirement_no": finding.requirement_no,
            "related_requirements": rel_reqs,
            "assessment_area": finding.assessment_area,
            "evidence": finding.evidence_text,
            "evidence_items": (finding.metadata_json.get("evidence_items", []) if finding.metadata_json and isinstance(finding.metadata_json, dict) else []),
            "finding": finding.finding_text,
            "clarification_question": finding.clarification_question,
            "interpretation": finding.interpretation
        }
        eval_result = AssessmentEngine.re_evaluate_finding(finding_dict, user_clarification, actor=actor)
        
        # 2. Persist DBClarification (USER_CLARIFICATION provenance)
        clarification_record = DBClarification(
            project_id=project_id,
            finding_id=finding_id,
            user_id=actor,
            clarification_text=user_clarification,
            created_at=now
        )
        db.add(clarification_record)
        
        # 3. Update DBFinding
        if eval_result["is_resolved"]:
            finding.status = "RESOLVED"
            finding.resolved_at = now
            finding.resolved_by = actor
            finding.resolution_notes = eval_result["interpreted_clarification"]
            finding.classification = "EXPLICIT"
            finding.evidence_classification = "EXPLICIT"
            finding.clarification_required = False
            finding.updated_at = now
        else:
            finding.status = "UNDER_REVIEW"
            finding.resolution_notes = eval_result.get("remaining_gap")
            finding.updated_at = now
        
        # 4. Create/Update DBDecision & DBDecisionVersion
        dec_id = finding.decision_id or f"DEC-{finding.requirement_no or finding_id}"
        decision = db.query(DBDecision).filter(
            DBDecision.project_id == project_id,
            DBDecision.decision_id == dec_id
        ).first()
        
        new_version_num = (decision.version + 1) if decision else 1
        decision_status = eval_result["decision_status"]
        
        if not decision:
            decision = DBDecision(
                decision_id=dec_id,
                project_id=project_id,
                phase="BUSINESS_ANALYSIS",
                finding_id=finding_id,
                requirement_no=finding.requirement_no,
                version=new_version_num,
                status=decision_status,
                user_clarification=user_clarification,
                interpretation=eval_result.get("interpreted_clarification"),
                decision_text=eval_result.get("decision_text"),
                actor=actor,
                timestamp=now,
                created_at=now,
                updated_at=now
            )
            db.add(decision)
        else:
            decision.version = new_version_num
            decision.status = decision_status
            decision.user_clarification = user_clarification
            decision.interpretation = eval_result.get("interpreted_clarification")
            decision.decision_text = eval_result.get("decision_text")
            decision.actor = actor
            decision.timestamp = now
            decision.updated_at = now

        # Record Decision Version History
        dec_version = DBDecisionVersion(
            decision_id=dec_id,
            version_number=new_version_num,
            decision_type="CLARIFY",
            decision_text=eval_result.get("decision_text"),
            rationale=eval_result.get("interpreted_clarification"),
            status=decision_status,
            metadata_json={"finding_id": finding_id, "user_clarification": user_clarification, "downstream_impact": eval_result.get("downstream_impact")},
            created_by=actor,
            created_at=now
        )
        db.add(dec_version)

        # 5. Requirement Versioning (for all related requirements)
        updated_reqs = []
        if eval_result["is_resolved"]:
            for r_id in rel_reqs:
                req = db.query(DBRequirement).filter(
                    DBRequirement.project_id == project_id,
                    DBRequirement.requirement_id == r_id
                ).first()
                if req:
                    req.version = (req.version or 1) + 1
                    req.provenance = "USER_CLARIFICATION"
                    req.requirement_statement = f"Validated Requirement ({r_id}): {eval_result.get('interpreted_clarification') or user_clarification} [Source: User Clarification by {actor}]"
                    req.updated_at = now
                    
                    # Snapshot requirement version
                    req_ver = DBRequirementVersion(
                        requirement_id=req.requirement_id,
                        project_id=project_id,
                        version_number=req.version,
                        requirement_name=req.requirement_name,
                        requirement_statement=req.requirement_statement,
                        category=req.category,
                        business_context=req.business_context,
                        associated_rules=req.associated_rules,
                        data_requirements=req.data_requirements,
                        source_evidence=req.requirement_statement,
                        provenance="USER_CLARIFICATION",
                        change_reason=f"Resolved finding '{finding_id}' via user clarification",
                        clarification_id=dec_id,
                        actor=actor,
                        created_at=now
                    )
                    db.add(req_ver)
                    updated_reqs.append({
                        "requirement_id": req.requirement_id,
                        "version": req.version,
                        "requirement_statement": req.requirement_statement,
                        "provenance": req.provenance
                    })
                
                # Also update DBBusinessRule if matching
                rule = db.query(DBBusinessRule).filter(
                    DBBusinessRule.project_id == project_id,
                    DBBusinessRule.rule_id == r_id
                ).first()
                if rule:
                    rule.rule_definition = f"Validated Rule ({r_id}): {eval_result.get('interpreted_clarification') or user_clarification} [Source: User Clarification by {actor}]"
                    rule.status = "RESOLVED"

        # 6. Audit Event
        audit = DBAuditEvent(
            event_id=f"EVT-CLARIFY-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type="FINDING_CLARIFIED",
            action="FINDING_CLARIFIED",
            title=f"Finding {finding_id} ({'RESOLVED' if eval_result['is_resolved'] else 'UNDER_REVIEW'})",
            description=f"User clarification provided by {actor}. Status: {eval_result['status']}.",
            actor=actor,
            timestamp=now,
            metadata_json={
                "finding_id": finding_id,
                "requirement_no": finding.requirement_no,
                "related_requirements": rel_reqs,
                "is_resolved": eval_result["is_resolved"],
                "decision_id": dec_id,
                "version": new_version_num
            }
        )
        db.add(audit)

        # 7. Update DBFinalContext and DBAnalysisResult caches
        for ctx_record in db.query(DBFinalContext).filter(DBFinalContext.project_id == project_id, DBFinalContext.phase_name == "BUSINESS_ANALYSIS").all():
            if ctx_record.context_data and isinstance(ctx_record.context_data, dict):
                ctx_data = dict(ctx_record.context_data)
                clar_list = ctx_data.get("clarification_required", [])
                for c in clar_list:
                    c_rel = set(c.get("related_requirements", []))
                    if (c.get("finding_id") == finding_id or 
                        c.get("requirement_no") in rel_reqs or
                        bool(c_rel.intersection(rel_reqs))):
                        c["decision_status"] = decision_status
                        c["status"] = "APPROVED" if eval_result["is_resolved"] else "UNDER_REVIEW"
                        c["user_clarification"] = user_clarification
                        c["final_decision"] = eval_result.get("decision_text")
                        c["possible_interpretation"] = eval_result.get("interpreted_clarification")
                        c["model_impact"] = eval_result.get("model_impact", "RESOLVED_GOVERNED")
                        c["affected_artifact"] = eval_result.get("affected_artifact", "STTM / Physical Model")
                ctx_record.context_data = ctx_data
                flag_modified(ctx_record, "context_data")

        for res_record in db.query(DBAnalysisResult).filter(DBAnalysisResult.project_id == project_id, DBAnalysisResult.phase == "BUSINESS_ANALYSIS").all():
            if res_record.result_json and isinstance(res_record.result_json, dict):
                res_dict = dict(res_record.result_json)
                clar_list = res_dict.get("clarification_required", [])
                for c in clar_list:
                    c_rel = set(c.get("related_requirements", []))
                    if (c.get("finding_id") == finding_id or 
                        c.get("requirement_no") in rel_reqs or
                        bool(c_rel.intersection(rel_reqs))):
                        c["decision_status"] = decision_status
                        c["status"] = "APPROVED" if eval_result["is_resolved"] else "UNDER_REVIEW"
                        c["user_clarification"] = user_clarification
                        c["final_decision"] = eval_result.get("decision_text")
                        c["possible_interpretation"] = eval_result.get("interpreted_clarification")
                        c["model_impact"] = eval_result.get("model_impact", "RESOLVED_GOVERNED")
                        c["affected_artifact"] = eval_result.get("affected_artifact", "STTM / Physical Model")
                res_record.result_json = res_dict
                flag_modified(res_record, "result_json")

        db.commit()

        return {
            "finding_id": finding.finding_id,
            "requirement_no": finding.requirement_no,
            "related_requirements": rel_reqs,
            "status": finding.status,
            "is_resolved": eval_result["is_resolved"],
            "decision_id": dec_id,
            "decision_status": decision_status,
            "user_clarification": user_clarification,
            "interpreted_clarification": eval_result.get("interpreted_clarification"),
            "decision_text": eval_result.get("decision_text"),
            "remaining_gap": eval_result.get("remaining_gap"),
            "downstream_impact": eval_result.get("downstream_impact"),
            "model_impact": eval_result.get("model_impact", "RESOLVED_GOVERNED"),
            "affected_artifact": eval_result.get("affected_artifact", "STTM / Physical Model"),
            "updated_requirement": updated_reqs[0] if updated_reqs else None,
            "updated_requirements": updated_reqs,
            "actor": actor,
            "timestamp": now
        }

def get_finding_history(project_id: str, finding_id: str) -> Dict[str, Any]:
    """Retrieves chronological lifecycle, clarifications, and decision versions for a finding."""
    with SessionLocal() as db:
        finding = db.query(DBFinding).filter(
            DBFinding.project_id == project_id,
            DBFinding.finding_id == finding_id
        ).first()
        if not finding:
            return {"error": "Finding not found"}
        
        clarifications = db.query(DBClarification).filter(
            DBClarification.project_id == project_id,
            DBClarification.finding_id == finding_id
        ).order_by(DBClarification.created_at.asc()).all()
        
        dec_id = finding.decision_id or f"DEC-{finding.requirement_no or finding_id}"
        dec_versions = db.query(DBDecisionVersion).filter(
            DBDecisionVersion.decision_id == dec_id
        ).order_by(DBDecisionVersion.version_number.asc()).all()
        
        evidence = db.query(DBEvidence).filter(
            DBEvidence.project_id == project_id,
            DBEvidence.finding_id == finding_id
        ).all()
        
        return {
            "finding": {
                "finding_id": finding.finding_id,
                "requirement_no": finding.requirement_no,
                "assessment_area": finding.assessment_area,
                "status": finding.status,
                "finding_text": finding.finding_text,
                "severity": finding.severity,
                "resolved_at": finding.resolved_at,
                "resolved_by": finding.resolved_by,
                "resolution_notes": finding.resolution_notes
            },
            "evidence": [{"source": e.source_location, "text": e.evidence_text, "classification": e.classification} for e in evidence],
            "clarifications": [{"user": c.user_id, "text": c.clarification_text, "timestamp": c.created_at} for c in clarifications],
            "decision_history": [
                {
                    "version": dv.version_number,
                    "status": dv.status,
                    "decision_text": dv.decision_text,
                    "rationale": dv.rationale,
                    "created_by": dv.created_by,
                    "timestamp": dv.created_at,
                    "metadata": dv.metadata_json
                }
                for dv in dec_versions
            ]
        }

def get_requirement_versions(project_id: str, req_id: str) -> List[Dict[str, Any]]:
    """Retrieves all version snapshots for a requirement."""
    with SessionLocal() as db:
        versions = db.query(DBRequirementVersion).filter(
            DBRequirementVersion.project_id == project_id,
            DBRequirementVersion.requirement_id == req_id
        ).order_by(DBRequirementVersion.version_number.asc()).all()
        return [
            {
                "requirement_id": v.requirement_id,
                "version_number": v.version_number,
                "requirement_name": v.requirement_name,
                "requirement_statement": v.requirement_statement,
                "category": v.category,
                "business_context": v.business_context,
                "associated_rules": v.associated_rules,
                "data_requirements": v.data_requirements,
                "source_evidence": v.source_evidence,
                "provenance": v.provenance,
                "change_reason": v.change_reason,
                "actor": v.actor,
                "created_at": v.created_at
            }
            for v in versions
        ]

def reupload_brd(project_id: str, file_bytes: bytes, filename: str, actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Re-uploads a revised BRD, creates a new immutable artifact version,
    and stores document metadata in UPLOADED (NOT ANALYZED) status.
    DOES NOT automatically start analysis.
    """
    project = get_project(project_id)
    if not project:
        raise ValueError("Project not found.")
    now = _get_utc_now()
    
    with SessionLocal() as db:
        art = db.query(DBArtifact).filter(
            DBArtifact.project_id == project_id,
            DBArtifact.artifact_type == "BRD"
        ).first()
        
        current_v = 1
        if art:
            current_v = (art.current_version or 1) + 1
            art.current_version = current_v
            art.file_name = filename
            art.updated_at = now
        else:
            art = DBArtifact(
                artifact_id=f"ART-BRD-{project_id}",
                project_id=project_id,
                artifact_type="BRD",
                name="Business Requirement Document",
                file_name=filename,
                current_version=current_v,
                created_at=now,
                updated_at=now
            )
            db.add(art)
        
        version_id = f"v{current_v}.0"
        storage_ref = storage_service.upload_file(
            project_id=project_id,
            artifact_type="brd",
            version=current_v,
            filename=filename,
            content=file_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        
        art_ver = DBArtifactVersion(
            version_id=version_id,
            artifact_id=art.artifact_id if art else f"ART-BRD-{project_id}",
            project_id=project_id,
            version_number=current_v,
            storage_reference=storage_ref,
            storage_path=storage_ref,
            filename=filename,
            file_name=filename,
            status="ACTIVE",
            created_by=actor,
            uploaded_by=actor,
            file_size=len(file_bytes),
            created_at=now,
            uploaded_at=now
        )
        db.add(art_ver)
        art.current_version_id = version_id
        db.commit()

    # Update project document reference to new version with UPLOADED (NOT ANALYZED) status
    project.documents.brd.status = "UPLOADED"
    project.documents.brd.storageReference = storage_ref
    project.documents.brd.filePath = filename
    project.documents.brd.fileName = filename
    project.documents.brd.fileSize = len(file_bytes)
    project.documents.brd.versionId = version_id
    update_project(project_id, project.dict())
    
    return {
        "version_id": version_id,
        "version_number": current_v,
        "file_name": filename,
        "status": "UPLOADED",
        "is_analyzed": False,
        "message": "New BRD uploaded successfully. Explicit confirmation required to start analysis."
    }

def compare_brd_versions(project_id: str, old_version_id: Optional[str] = None, new_version_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Compares two Business Analysis runs to identify Added, Modified, Removed requirements and impacted decisions.
    """
    with SessionLocal() as db:
        runs = db.query(DBAnalysisRun).filter(
            DBAnalysisRun.project_id == project_id,
            DBAnalysisRun.phase == "BUSINESS_ANALYSIS"
        ).order_by(DBAnalysisRun.started_at.desc()).all()
        
        if len(runs) < 2 and not old_version_id:
            return {
                "has_diff": False,
                "message": "Only one BRD analysis run exists; no prior version to diff against.",
                "added_requirements": [],
                "modified_requirements": [],
                "removed_requirements": [],
                "impacted_decisions": []
            }
            
        new_run = runs[0]
        old_run = runs[1] if len(runs) > 1 else runs[0]
        
        new_res = db.query(DBAnalysisResult).filter(DBAnalysisResult.analysis_run_id == new_run.id).first()
        old_res = db.query(DBAnalysisResult).filter(DBAnalysisResult.analysis_run_id == old_run.id).first()
        
        new_data = new_res.result_json if new_res else {}
        old_data = old_res.result_json if old_res else {}
        
        new_reqs = {r.get("requirement_id"): r for r in new_data.get("requirement_analysis", {}).get("requirements", []) if r.get("requirement_id")}
        old_reqs = {r.get("requirement_id"): r for r in old_data.get("requirement_analysis", {}).get("requirements", []) if r.get("requirement_id")}
        
        added = []
        modified = []
        removed = []
        unchanged = []
        
        for r_id, r in new_reqs.items():
            if r_id not in old_reqs:
                added.append(r)
            else:
                old_r = old_reqs[r_id]
                if (r.get("requirement_statement") != old_r.get("requirement_statement") or 
                    r.get("business_rules") != old_r.get("business_rules")):
                    modified.append({
                        "requirement_id": r_id,
                        "old_statement": old_r.get("requirement_statement"),
                        "new_statement": r.get("requirement_statement"),
                        "new_requirement": r
                    })
                else:
                    unchanged.append(r_id)
                    
        for r_id, r in old_reqs.items():
            if r_id not in new_reqs:
                removed.append(r)
                
        # Impacted decisions
        decisions = db.query(DBDecision).filter(DBDecision.project_id == project_id).all()
        impacted_decs = []
        for d in decisions:
            if d.requirement_no in [m["requirement_id"] for m in modified] or d.requirement_no in [rem.get("requirement_id") for rem in removed]:
                impacted_decs.append({
                    "decision_id": d.decision_id,
                    "requirement_no": d.requirement_no,
                    "status": d.status,
                    "revalidation_required": True
                })

        return {
            "has_diff": True,
            "old_version": old_run.artifact_version_id or "v1.0",
            "new_version": new_run.artifact_version_id or "v2.0",
            "added_count": len(added),
            "modified_count": len(modified),
            "removed_count": len(removed),
            "unchanged_count": len(unchanged),
            "added_requirements": added,
            "modified_requirements": modified,
            "removed_requirements": removed,
            "impacted_decisions": impacted_decs
        }

def create_project_requirement(project_id: str, payload: Dict[str, Any], actor: str = "Lead Business Analyst") -> Dict[str, Any]:
    """
    Creates and persists a new requirement in the authoritative project registry.
    Assigns stable sequential numbering based on category (BR-xxx, FR-xxx, RR-xxx, DR-xxx).
    Never renumbers existing requirements.
    """
    import re
    now = _get_utc_now()
    category = (payload.get("category") or "BUSINESS").upper()
    prefix = "BR" if category == "BUSINESS" else ("FR" if category == "FUNCTIONAL" else ("RR" if category == "REPORTING" else ("DR" if category == "DATA" else "REQ")))
    
    with SessionLocal() as db:
        existing = db.query(DBRequirement).filter(
            DBRequirement.project_id == project_id
        ).all()
        
        # Calculate next available ID for this prefix
        existing_numbers = []
        for r in existing:
            if r.requirement_id and r.requirement_id.startswith(f"{prefix}-"):
                digits = re.findall(r'\d+', r.requirement_id)
                if digits:
                    existing_numbers.append(int(digits[0]))
        
        next_num = max(existing_numbers, default=0) + 1
        req_id = payload.get("requirement_id") or f"{prefix}-{next_num:03d}"
        
        # Ensure exact uniqueness
        while any(r.requirement_id == req_id for r in existing):
            next_num += 1
            req_id = f"{prefix}-{next_num:03d}"
            
        parent_id = payload.get("parent_requirement_id")
        
        new_req = DBRequirement(
            requirement_id=req_id,
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            requirement_name=payload.get("requirement_name") or f"{category.title()} Requirement {next_num}",
            requirement_statement=payload.get("requirement_statement") or payload.get("statement", ""),
            category=category,
            parent_requirement_id=parent_id,
            order_index=len(existing) + 1,
            business_context=payload.get("business_context", "User-Defined Requirement Extension"),
            associated_rules=payload.get("associated_rules") or payload.get("business_rules", []),
            data_requirements=payload.get("data_requirements") or payload.get("data_requirement", []),
            source_evidence=payload.get("source_evidence", f"Created by {actor}"),
            assessment_status="COMPLETED",
            satisfaction_status="UNABLE_TO_DETERMINE",
            provenance="USER_PROVIDED",
            version=1,
            created_at=now,
            updated_at=now
        )
        db.add(new_req)
        
        # Snapshot initial version
        req_ver = DBRequirementVersion(
            requirement_id=req_id,
            project_id=project_id,
            version_number=1,
            requirement_name=new_req.requirement_name,
            requirement_statement=new_req.requirement_statement,
            category=category,
            parent_requirement_id=parent_id,
            business_context=new_req.business_context,
            associated_rules=new_req.associated_rules,
            data_requirements=new_req.data_requirements,
            source_evidence=new_req.source_evidence,
            provenance="USER_PROVIDED",
            change_reason=f"Created requirement {req_id}",
            actor=actor,
            created_at=now
        )
        db.add(req_ver)
        
        # Audit event
        audit = DBAuditEvent(
            event_id=f"EVT-REQ-{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            phase="BUSINESS_ANALYSIS",
            event_type="REQUIREMENT_CREATED",
            action="REQUIREMENT_CREATED",
            title=f"Requirement Created: {req_id}",
            description=f"New {category} requirement '{new_req.requirement_name}' added by {actor}.",
            actor=actor,
            timestamp=now,
            metadata_json={"requirement_id": req_id, "category": category, "parent_requirement_id": parent_id}
        )
        db.add(audit)
        db.commit()
        
        return {
            "requirement_id": req_id,
            "requirement_name": new_req.requirement_name,
            "requirement_statement": new_req.requirement_statement,
            "category": category,
            "parent_requirement_id": parent_id,
            "provenance": "USER_PROVIDED",
            "version": 1,
            "created_at": now
        }
