"""
BlueprintIQ Data Requirements Service
Handles persistence, workflow orchestration, clarification interpretations, decisions, and phase locking.
"""

import re
import uuid
import datetime
import logging
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from database import SessionLocal
from models.db_models import (
    DBProject, DBProjectPhase, DBRequirement, DBRequirementVersion, DBBusinessRule,
    DBSourceMetadata, DBSourceProfile, DBFinalContext, DBDataRequirement,
    DBDataRequirementVersion, DBDataRequirementFinding, DBDataRequirementDecision,
    get_utc_now
)
from services.data_requirements.engine import DataRequirementsEngine

logger = logging.getLogger("blueprintiq.data_requirements")

class DataRequirementsService:
    """
    Orchestration service for Project Data Requirements.
    """

    @classmethod
    def generate_or_refresh(cls, project_id: str, db: Session) -> Dict[str, Any]:
        """
        Dynamically extracts and refreshes Data Requirements from current project context.
        """
        # 1. Fetch requirements (BR, FR, RR)
        db_reqs = db.query(DBRequirement).filter(
            DBRequirement.project_id == project_id
        ).all()
        requirements_list = [
            {
                "requirement_id": r.requirement_id,
                "requirement_name": r.requirement_name,
                "requirement_statement": r.requirement_statement,
                "category": r.category,
                "business_context": r.business_context,
                "associated_rules": r.associated_rules or [],
                "data_requirements": r.data_requirements or [],
                "provenance": r.provenance,
                "version": r.version
            }
            for r in db_reqs
        ]

        # 2. Fetch business rules
        db_rules = db.query(DBBusinessRule).filter(
            DBBusinessRule.project_id == project_id
        ).all()
        rules_list = [
            {
                "rule_id": b.rule_id,
                "rule_name": b.rule_name,
                "rule_definition": b.rule_definition,
                "location": b.location,
                "status": b.status
            }
            for b in db_rules
        ]

        # 3. Fetch source context from SSA / Final Context
        final_src_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_MODEL_REVIEW",
            DBFinalContext.context_type == "FINAL_SOURCE_CONTEXT",
            DBFinalContext.is_active == True
        ).first()

        source_context = {}
        if final_src_ctx and isinstance(final_src_ctx.context_data, dict):
            source_context = final_src_ctx.context_data
        else:
            # Fallback to DBSourceMetadata
            db_meta = db.query(DBSourceMetadata).filter(DBSourceMetadata.project_id == project_id).all()
            if db_meta:
                source_context = {
                    "tables": [{"table_name": t} for t in sorted(list(set(m.table_name for m in db_meta)))],
                    "columns": [
                        {
                            "table_name": m.table_name,
                            "column_name": m.column_name,
                            "data_type": m.data_type,
                            "is_nullable": m.is_nullable,
                            "is_primary_key": m.is_primary_key,
                            "is_foreign_key": m.is_foreign_key
                        }
                        for m in db_meta
                    ]
                }

        # 4. Fetch source profiles
        db_profiles = db.query(DBSourceProfile).filter(DBSourceProfile.project_id == project_id).all()
        profiles_list = [
            {
                "table_name": p.table_name,
                "column_name": p.column_name,
                "row_count": p.row_count,
                "null_count": p.null_count,
                "null_percentage": p.null_percentage,
                "distinct_count": p.distinct_count,
                "min_value": p.min_value,
                "max_value": p.max_value
            }
            for p in db_profiles
        ]

        # 5. Fetch existing Data Requirements & Decisions
        existing_drs = db.query(DBDataRequirement).filter(
            DBDataRequirement.project_id == project_id
        ).all()
        existing_drs_list = [
            {
                "dr_id": d.dr_id,
                "name": d.name,
                "description": d.description,
                "business_entity": d.business_entity,
                "data_elements": d.data_elements or [],
                "concept_type": d.concept_type,
                "is_measure": d.is_measure,
                "is_historical": d.is_historical,
                "historical_requirement": d.historical_requirement,
                "required_grain": d.required_grain,
                "source_grain": d.source_grain,
                "related_requirements": d.related_requirements or [],
                "related_rules": d.related_rules or [],
                "source_mapping": d.source_mapping,
                "source_feasibility": d.source_feasibility,
                "assessment_status": d.assessment_status,
                "evidence_classification": d.evidence_classification,
                "provenance": d.provenance,
                "confidence": d.confidence,
                "version": d.version
            }
            for d in existing_drs
        ]

        existing_decisions = db.query(DBDataRequirementDecision).filter(
            DBDataRequirementDecision.project_id == project_id
        ).all()
        existing_decisions_list = [
            {
                "decision_id": dec.decision_id,
                "finding_id": dec.finding_id,
                "dr_id": dec.dr_id,
                "user_clarification": dec.user_clarification,
                "interpreted_decision": dec.interpreted_decision,
                "decision_type": dec.decision_type,
                "status": dec.status,
                "actor": dec.actor,
                "downstream_impact": dec.downstream_impact,
                "version": dec.version
            }
            for dec in existing_decisions
        ]

        # 6. Run assessment engine
        engine = DataRequirementsEngine(
            project_id=project_id,
            requirements=requirements_list,
            business_rules=rules_list,
            source_context=source_context,
            source_profiles=profiles_list,
            existing_drs=existing_drs_list,
            existing_decisions=existing_decisions_list
        )
        assessment_result = engine.run_assessment()

        # 7. Persist Data Requirements into DB
        for dr_item in assessment_result.get("data_requirements", []):
            dr_id = dr_item.get("dr_id")
            existing_rec = db.query(DBDataRequirement).filter(
                DBDataRequirement.project_id == project_id,
                DBDataRequirement.dr_id == dr_id
            ).first()

            if existing_rec:
                existing_rec.name = dr_item.get("name")
                existing_rec.description = dr_item.get("description")
                existing_rec.business_entity = dr_item.get("business_entity")
                existing_rec.data_elements = dr_item.get("data_elements")
                existing_rec.concept_type = dr_item.get("concept_type")
                existing_rec.is_measure = dr_item.get("is_measure", False)
                existing_rec.is_historical = dr_item.get("is_historical", False)
                existing_rec.historical_requirement = dr_item.get("historical_requirement")
                existing_rec.required_grain = dr_item.get("required_grain")
                existing_rec.source_grain = dr_item.get("source_grain")
                existing_rec.related_requirements = dr_item.get("related_requirements")
                existing_rec.related_rules = dr_item.get("related_rules")
                existing_rec.source_mapping = dr_item.get("source_mapping")
                existing_rec.source_feasibility = dr_item.get("source_feasibility")
                existing_rec.assessment_status = dr_item.get("assessment_status")
                existing_rec.evidence_classification = dr_item.get("evidence_classification")
                existing_rec.updated_at = get_utc_now()
            else:
                new_dr = DBDataRequirement(
                    dr_id=dr_id,
                    project_id=project_id,
                    name=dr_item.get("name"),
                    description=dr_item.get("description"),
                    business_entity=dr_item.get("business_entity"),
                    data_elements=dr_item.get("data_elements"),
                    concept_type=dr_item.get("concept_type", "ATTRIBUTE"),
                    is_measure=dr_item.get("is_measure", False),
                    is_historical=dr_item.get("is_historical", False),
                    historical_requirement=dr_item.get("historical_requirement"),
                    required_grain=dr_item.get("required_grain"),
                    source_grain=dr_item.get("source_grain"),
                    related_requirements=dr_item.get("related_requirements"),
                    related_rules=dr_item.get("related_rules"),
                    source_mapping=dr_item.get("source_mapping"),
                    source_feasibility=dr_item.get("source_feasibility", "UNKNOWN"),
                    assessment_status=dr_item.get("assessment_status", "COMPLETED"),
                    evidence_classification=dr_item.get("evidence_classification", "EXPLICIT"),
                    provenance=dr_item.get("provenance", "BRD_DERIVED"),
                    confidence=dr_item.get("confidence", "HIGH"),
                    version=dr_item.get("version", 1)
                )
                db.add(new_dr)

                # Add initial version entry
                v_entry = DBDataRequirementVersion(
                    version_id=f"VER-{uuid.uuid4().hex[:8]}",
                    dr_id=dr_id,
                    project_id=project_id,
                    version_number=1,
                    name=dr_item.get("name"),
                    description=dr_item.get("description"),
                    business_entity=dr_item.get("business_entity"),
                    data_elements=dr_item.get("data_elements"),
                    concept_type=dr_item.get("concept_type", "ATTRIBUTE"),
                    is_measure=dr_item.get("is_measure", False),
                    is_historical=dr_item.get("is_historical", False),
                    historical_requirement=dr_item.get("historical_requirement"),
                    required_grain=dr_item.get("required_grain"),
                    related_requirements=dr_item.get("related_requirements"),
                    related_rules=dr_item.get("related_rules"),
                    source_mapping=dr_item.get("source_mapping"),
                    source_feasibility=dr_item.get("source_feasibility", "UNKNOWN"),
                    assessment_status=dr_item.get("assessment_status", "COMPLETED"),
                    evidence_classification=dr_item.get("evidence_classification", "EXPLICIT"),
                    provenance=dr_item.get("provenance", "BRD_DERIVED"),
                    change_reason="Initial dynamic generation from project context",
                    actor="System"
                )
                db.add(v_entry)

        # 8. Persist Findings
        db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id
        ).delete()

        for f_item in assessment_result.get("findings", []):
            new_f = DBDataRequirementFinding(
                finding_id=f_item.get("finding_id"),
                project_id=project_id,
                dr_id=f_item.get("dr_id"),
                related_requirements=f_item.get("related_requirements"),
                finding_type=f_item.get("finding_type"),
                severity=f_item.get("severity", "MEDIUM"),
                finding_statement=f_item.get("finding_statement"),
                evidence_classification=f_item.get("evidence_classification", "AMBIGUOUS"),
                source_feasibility=f_item.get("source_feasibility", "UNKNOWN"),
                clarification_question=f_item.get("clarification_question"),
                recommended_interpretation=f_item.get("recommended_interpretation"),
                status=f_item.get("status", "DETECTED")
            )
            db.add(new_f)

        # 9. Update Project Phase
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "DATA_REQUIREMENTS"
        ).first()

        if not phase:
            phase = DBProjectPhase(
                project_id=project_id,
                phase_name="DATA_REQUIREMENTS",
                status=assessment_result.get("phase_status", "IN_PROGRESS"),
                readiness_score=assessment_result.get("readiness_score", 0),
                is_locked=False
            )
            db.add(phase)
        else:
            if not phase.is_locked:
                phase.status = assessment_result.get("phase_status", "IN_PROGRESS")
                phase.readiness_score = assessment_result.get("readiness_score", 0)

        db.commit()
        return assessment_result

    @classmethod
    def get_workspace_data(cls, project_id: str, db: Session) -> Dict[str, Any]:
        """
        Returns complete workspace data for Project Data Requirements.
        If no DRs exist, triggers initial dynamic generation.
        """
        drs = db.query(DBDataRequirement).filter(
            DBDataRequirement.project_id == project_id
        ).order_by(DBDataRequirement.id.asc()).all()

        if not drs:
            return cls.generate_or_refresh(project_id, db)

        findings = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id
        ).all()

        decisions = db.query(DBDataRequirementDecision).filter(
            DBDataRequirementDecision.project_id == project_id
        ).all()

        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "DATA_REQUIREMENTS"
        ).first()

        final_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_REQUIREMENTS",
            DBFinalContext.context_type == "FINAL_DATA_REQUIREMENTS_CONTEXT",
            DBFinalContext.is_active == True
        ).first()

        # Build workspace JSON
        dr_list = [
            {
                "dr_id": d.dr_id,
                "name": d.name,
                "description": d.description,
                "business_entity": d.business_entity,
                "data_elements": d.data_elements or [],
                "concept_type": d.concept_type,
                "is_measure": d.is_measure,
                "is_historical": d.is_historical,
                "historical_requirement": d.historical_requirement,
                "required_grain": d.required_grain,
                "source_grain": d.source_grain,
                "related_requirements": d.related_requirements or [],
                "related_rules": d.related_rules or [],
                "source_mapping": d.source_mapping,
                "source_feasibility": d.source_feasibility,
                "assessment_status": d.assessment_status,
                "evidence_classification": d.evidence_classification,
                "provenance": d.provenance,
                "confidence": d.confidence,
                "version": d.version
            }
            for d in drs
        ]

        findings_list = [
            {
                "finding_id": f.finding_id,
                "dr_id": f.dr_id,
                "related_requirements": f.related_requirements or [],
                "finding_type": f.finding_type,
                "severity": f.severity,
                "finding_statement": f.finding_statement,
                "evidence_classification": f.evidence_classification,
                "source_feasibility": f.source_feasibility,
                "clarification_question": f.clarification_question,
                "recommended_interpretation": f.recommended_interpretation,
                "status": f.status
            }
            for f in findings
        ]

        decisions_list = [
            {
                "decision_id": dec.decision_id,
                "finding_id": dec.finding_id,
                "dr_id": dec.dr_id,
                "user_clarification": dec.user_clarification,
                "interpreted_decision": dec.interpreted_decision,
                "decision_type": dec.decision_type,
                "status": dec.status,
                "actor": dec.actor,
                "downstream_impact": dec.downstream_impact,
                "version": dec.version,
                "created_at": dec.created_at
            }
            for dec in decisions
        ]

        # Feasibility summary
        feasibility_summary = {"SUPPORTED": 0, "PARTIALLY_SUPPORTED": 0, "NOT_SUPPORTED": 0, "UNKNOWN": 0}
        for d in dr_list:
            feas = d.get("source_feasibility", "UNKNOWN")
            feasibility_summary[feas] = feasibility_summary.get(feas, 0) + 1

        unresolved_count = len([f for f in findings_list if f["status"] in ["DETECTED", "CLARIFICATION_REQUIRED", "UNDER_REVIEW"]])

        return {
            "project_id": project_id,
            "phase_status": phase.status if phase else "IN_PROGRESS",
            "readiness_score": phase.readiness_score if phase else 70,
            "is_locked": phase.is_locked if phase else False,
            "total_data_requirements": len(dr_list),
            "data_requirements": dr_list,
            "findings": findings_list,
            "decisions": decisions_list,
            "source_feasibility_summary": feasibility_summary,
            "unresolved_findings_count": unresolved_count,
            "final_context_locked": bool(final_ctx)
        }

    @classmethod
    def create_custom_requirement(cls, project_id: str, payload: Dict[str, Any], db: Session) -> Dict[str, Any]:
        """
        Manually adds a user-defined Data Requirement with USER_PROVIDED provenance.
        """
        # Determine next DR-xxx ID
        all_drs = db.query(DBDataRequirement).filter(DBDataRequirement.project_id == project_id).all()
        max_num = 0
        for d in all_drs:
            match = re.match(r'DR-(\d+)', d.dr_id) if d.dr_id else None
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num

        new_dr_id = f"DR-{max_num + 1:03d}"

        new_dr = DBDataRequirement(
            dr_id=new_dr_id,
            project_id=project_id,
            name=payload.get("name", "Custom Data Requirement"),
            description=payload.get("description", ""),
            business_entity=payload.get("business_entity", "User Specified Entity"),
            data_elements=payload.get("data_elements", [payload.get("name")]),
            concept_type=payload.get("concept_type", "ATTRIBUTE"),
            is_measure=payload.get("is_measure", False),
            is_historical=payload.get("is_historical", False),
            historical_requirement=payload.get("historical_requirement"),
            required_grain=payload.get("required_grain", "One row per entity record"),
            related_requirements=payload.get("related_requirements", []),
            related_rules=payload.get("related_rules", []),
            source_mapping=None,
            source_feasibility="UNKNOWN",
            assessment_status="COMPLETED",
            evidence_classification="EXPLICIT",
            provenance="USER_PROVIDED",
            confidence="HIGH",
            version=1
        )
        db.add(new_dr)

        v_entry = DBDataRequirementVersion(
            version_id=f"VER-{uuid.uuid4().hex[:8]}",
            dr_id=new_dr_id,
            project_id=project_id,
            version_number=1,
            name=new_dr.name,
            description=new_dr.description,
            business_entity=new_dr.business_entity,
            data_elements=new_dr.data_elements,
            concept_type=new_dr.concept_type,
            is_measure=new_dr.is_measure,
            is_historical=new_dr.is_historical,
            historical_requirement=new_dr.historical_requirement,
            required_grain=new_dr.required_grain,
            related_requirements=new_dr.related_requirements,
            related_rules=new_dr.related_rules,
            source_mapping=None,
            source_feasibility="UNKNOWN",
            assessment_status="COMPLETED",
            evidence_classification="EXPLICIT",
            provenance="USER_PROVIDED",
            change_reason="User manually created Data Requirement",
            actor="User / Business Lead"
        )
        db.add(v_entry)
        db.commit()

        return {
            "dr_id": new_dr.dr_id,
            "name": new_dr.name,
            "status": "CREATED",
            "provenance": "USER_PROVIDED"
        }

    @classmethod
    def interpret_clarification(
        cls,
        project_id: str,
        finding_id: str,
        user_clarification: str,
        decision_type: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Interprets natural language user clarification and checks downstream impacts.
        Distinguishes between CORRECTION and CHANGE.
        """
        finding = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id,
            DBDataRequirementFinding.finding_id == finding_id
        ).first()

        if not finding:
            raise ValueError(f"Finding {finding_id} not found.")

        # Structured interpretation logic
        clean_text = user_clarification.strip()
        is_change = decision_type.upper() == "CHANGE" or any(w in clean_text.lower() for w in ["scope change", "new rule", "now we need", "instead of", "changed requirement"])

        if is_change:
            decision_type_resolved = "CHANGE"
            interpretation = f"Business Requirement Change: '{clean_text}'. Reassessment and new versioning triggered for {finding.dr_id or 'requirement'}."
        else:
            decision_type_resolved = "CORRECTION"
            interpretation = f"Clarification / Correction: '{clean_text}'. Establishes authoritative data requirement definition for {finding.dr_id or 'requirement'}."

        downstream_impact = {
            "source_system_analysis": "REASSESSMENT_REQUIRED" if "source" in clean_text.lower() else "ALIGNED",
            "source_data_profiling": "REASSESSMENT_REQUIRED" if "source" in clean_text.lower() else "ALIGNED",
            "conceptual_data_model": "REVALIDATION_REQUIRED",
            "logical_data_model": "REVALIDATION_REQUIRED",
            "physical_data_model": "REVALIDATION_REQUIRED",
            "sttm_mapping": "DEPENDENT_ON_MODEL_ALIGNMENT",
            "requirement_satisfaction": "REVALIDATION_REQUIRED"
        }

        return {
            "finding_id": finding_id,
            "dr_id": finding.dr_id,
            "user_clarification": user_clarification,
            "interpreted_decision": interpretation,
            "decision_type": decision_type_resolved,
            "downstream_impact": downstream_impact,
            "status": "READY_FOR_APPROVAL"
        }

    @classmethod
    def approve_decision(
        cls,
        project_id: str,
        finding_id: str,
        decision_type: str,
        user_clarification: str,
        interpreted_decision: str,
        actor: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Approves and codifies a decision, increments DR version, and logs audit version.
        """
        finding = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id,
            DBDataRequirementFinding.finding_id == finding_id
        ).first()

        if not finding:
            raise ValueError(f"Finding {finding_id} not found.")

        # Update finding
        finding.status = "APPROVED"
        finding.updated_at = get_utc_now()

        # Create or update DBDataRequirementDecision
        decision_id = f"DR-DEC-{uuid.uuid4().hex[:8]}"
        new_dec = DBDataRequirementDecision(
            decision_id=decision_id,
            finding_id=finding_id,
            project_id=project_id,
            dr_id=finding.dr_id,
            user_clarification=user_clarification,
            interpreted_decision=interpreted_decision,
            decision_type=decision_type,
            status="APPROVED",
            actor=actor or "Lead Business Analyst",
            downstream_impact={
                "dmr": True,
                "sttm": True,
                "readiness": True
            },
            version=1
        )
        db.add(new_dec)

        # Update DR version if matched
        if finding.dr_id:
            dr = db.query(DBDataRequirement).filter(
                DBDataRequirement.project_id == project_id,
                DBDataRequirement.dr_id == finding.dr_id
            ).first()
            if dr:
                new_ver = (dr.version or 1) + 1
                dr.version = new_ver
                dr.assessment_status = "COMPLETED"
                dr.evidence_classification = "EXPLICIT"
                dr.provenance = "USER_CLARIFIED"
                dr.updated_at = get_utc_now()

                # Save new version history record
                v_entry = DBDataRequirementVersion(
                    version_id=f"VER-{uuid.uuid4().hex[:8]}",
                    dr_id=dr.dr_id,
                    project_id=project_id,
                    version_number=new_ver,
                    name=dr.name,
                    description=dr.description,
                    business_entity=dr.business_entity,
                    data_elements=dr.data_elements,
                    concept_type=dr.concept_type,
                    is_measure=dr.is_measure,
                    is_historical=dr.is_historical,
                    historical_requirement=dr.historical_requirement,
                    required_grain=dr.required_grain,
                    related_requirements=dr.related_requirements,
                    related_rules=dr.related_rules,
                    source_mapping=dr.source_mapping,
                    source_feasibility=dr.source_feasibility,
                    assessment_status="COMPLETED",
                    evidence_classification="EXPLICIT",
                    provenance="USER_CLARIFIED",
                    change_reason=f"{decision_type}: {user_clarification}",
                    clarification_id=finding_id,
                    actor=actor or "Lead Business Analyst",
                    downstream_impact={
                        "dmr": True,
                        "sttm": True
                    }
                )
                db.add(v_entry)

        # Recompute phase readiness
        cls._refresh_phase_readiness(project_id, db)
        db.commit()

        return {
            "decision_id": decision_id,
            "finding_id": finding_id,
            "status": "APPROVED",
            "dr_id": finding.dr_id
        }

    @classmethod
    def reject_decision(cls, project_id: str, finding_id: str, reason: str, db: Session) -> Dict[str, Any]:
        finding = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id,
            DBDataRequirementFinding.finding_id == finding_id
        ).first()

        if not finding:
            raise ValueError(f"Finding {finding_id} not found.")

        finding.status = "REJECTED"
        finding.updated_at = get_utc_now()
        cls._refresh_phase_readiness(project_id, db)
        db.commit()

        return {
            "finding_id": finding_id,
            "status": "REJECTED"
        }

    @classmethod
    def evaluate_readiness(cls, project_id: str, db: Session) -> Dict[str, Any]:
        """
        Evaluates whether Data Requirements are ready to be locked.
        Rules: Cannot lock if unresolved critical findings exist.
        """
        findings = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id
        ).all()

        unresolved_critical = [
            f for f in findings 
            if f.status in ["DETECTED", "CLARIFICATION_REQUIRED", "UNDER_REVIEW"] and f.severity in ["HIGH", "MEDIUM"]
        ]

        drs = db.query(DBDataRequirement).filter(DBDataRequirement.project_id == project_id).all()
        completed_drs = [d for d in drs if d.assessment_status == "COMPLETED"]

        total_drs = len(drs)
        total_findings = len(findings)
        approved_findings = len([f for f in findings if f.status == "APPROVED"])

        dr_ratio = (len(completed_drs) / total_drs) if total_drs > 0 else 1.0
        findings_ratio = (approved_findings / total_findings) if total_findings > 0 else 1.0
        score = int(round((dr_ratio * 0.6 + findings_ratio * 0.4) * 100))

        can_lock = len(unresolved_critical) == 0 and total_drs > 0

        return {
            "project_id": project_id,
            "readiness_score": score,
            "total_data_requirements": total_drs,
            "completed_data_requirements": len(completed_drs),
            "total_findings": total_findings,
            "unresolved_critical_findings": len(unresolved_critical),
            "unresolved_findings": [
                {
                    "finding_id": f.finding_id,
                    "dr_id": f.dr_id,
                    "statement": f.finding_statement,
                    "severity": f.severity
                }
                for f in unresolved_critical
            ],
            "can_lock": can_lock,
            "blocking_reasons": [
                f"Unresolved critical finding: {f.finding_statement} ({f.finding_id})"
                for f in unresolved_critical
            ] if not can_lock else []
        }

    @classmethod
    def approve_and_lock_context(
        cls,
        project_id: str,
        actor: str,
        comment: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Locks the Final Data Requirements Context after user approval.
        Blocks if unresolved critical findings exist.
        """
        readiness = cls.evaluate_readiness(project_id, db)
        if not readiness["can_lock"]:
            raise ValueError(f"Cannot lock Data Requirements phase: {'; '.join(readiness['blocking_reasons'])}")

        drs = db.query(DBDataRequirement).filter(DBDataRequirement.project_id == project_id).all()
        decisions = db.query(DBDataRequirementDecision).filter(DBDataRequirementDecision.project_id == project_id).all()

        final_payload = {
            "project_id": project_id,
            "version": 1,
            "approved_by": actor or "Lead Data Architect",
            "approved_at": get_utc_now(),
            "approval_comment": comment or "Final Data Requirements Context validated and locked.",
            "data_requirements": [
                {
                    "dr_id": d.dr_id,
                    "name": d.name,
                    "description": d.description,
                    "business_entity": d.business_entity,
                    "data_elements": d.data_elements or [],
                    "concept_type": d.concept_type,
                    "is_measure": d.is_measure,
                    "is_historical": d.is_historical,
                    "historical_requirement": d.historical_requirement,
                    "required_grain": d.required_grain,
                    "source_grain": d.source_grain,
                    "related_requirements": d.related_requirements or [],
                    "related_rules": d.related_rules or [],
                    "source_mapping": d.source_mapping,
                    "source_feasibility": d.source_feasibility,
                    "version": d.version,
                    "provenance": d.provenance
                }
                for d in drs
            ],
            "decisions": [
                {
                    "decision_id": dec.decision_id,
                    "finding_id": dec.finding_id,
                    "dr_id": dec.dr_id,
                    "user_clarification": dec.user_clarification,
                    "interpreted_decision": dec.interpreted_decision,
                    "decision_type": dec.decision_type
                }
                for dec in decisions
            ],
            "is_locked": True
        }

        # Store in DBFinalContext
        existing_ctx = db.query(DBFinalContext).filter(
            DBFinalContext.project_id == project_id,
            DBFinalContext.phase_name == "DATA_REQUIREMENTS",
            DBFinalContext.context_type == "FINAL_DATA_REQUIREMENTS_CONTEXT"
        ).first()

        if existing_ctx:
            existing_ctx.context_data = final_payload
            existing_ctx.is_active = True
        else:
            new_ctx = DBFinalContext(
                context_id=f"CTX-DR-{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase_name="DATA_REQUIREMENTS",
                version=1,
                context_type="FINAL_DATA_REQUIREMENTS_CONTEXT",
                context_data=final_payload,
                is_active=True
            )
            db.add(new_ctx)

        # Update Project Phase
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "DATA_REQUIREMENTS"
        ).first()

        if phase:
            phase.status = "COMPLETED"
            phase.is_locked = True
            phase.approved_context = final_payload
            phase.approved_at = get_utc_now()
            phase.approved_by = actor
            phase.locked_at = get_utc_now()

        db.commit()

        return {
            "project_id": project_id,
            "status": "COMPLETED",
            "is_locked": True,
            "approved_by": actor,
            "final_data_requirements_context": final_payload
        }

    @classmethod
    def _refresh_phase_readiness(cls, project_id: str, db: Session):
        findings = db.query(DBDataRequirementFinding).filter(
            DBDataRequirementFinding.project_id == project_id
        ).all()
        unresolved = [f for f in findings if f.status != "APPROVED"]
        phase = db.query(DBProjectPhase).filter(
            DBProjectPhase.project_id == project_id,
            DBProjectPhase.phase_name == "DATA_REQUIREMENTS"
        ).first()
        if phase and not phase.is_locked:
            phase.status = "DECISION_REQUIRED" if unresolved else "READY_FOR_APPROVAL"
