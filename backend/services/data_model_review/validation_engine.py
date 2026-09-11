"""
BlueprintIQ Data Model Review (DMR) - Independent Model Validation Engine
Implements the 16 independent, deterministic validation checks defined in
the BlueprintIQ Knowledge Base (model_validation.md & dimensional_modeling.md).

Guarantees:
- Deterministic, evidence-based assessment against approved context and canonical model
- Strictly produces standard validation statuses: VALIDATED, PARTIALLY_VALIDATED, NOT_VALIDATED, UNABLE_TO_VALIDATE, CONFLICTING
- Produces finding severities: HIGH, MEDIUM, LOW
- Never produces an arbitrary percentage score (e.g., no 94% score)
- Never redesigns or modifies the model
- Traceable evidence binding to requirements, source tables/columns, profiles, and model elements
"""

import uuid
import datetime
from typing import Dict, List, Any, Optional, Union

from models.data_model_input import DataModelInput, EntityInput, AttributeInput, RelationshipInput


def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class ValidationCheckResult:
    """Represents the structured result of one validation check."""
    def __init__(
        self,
        check_id: str,
        check_name: str,
        status: str, # VALIDATED | PARTIALLY_VALIDATED | NOT_VALIDATED | UNABLE_TO_VALIDATE | CONFLICTING
        summary: str,
        severity: Optional[str] = None, # HIGH | MEDIUM | LOW | None
        findings: Optional[List[Dict[str, Any]]] = None,
        evidence: Optional[List[Dict[str, Any]]] = None,
        affected_model_elements: Optional[List[str]] = None,
        affected_requirements: Optional[List[str]] = None,
        confidence: str = "HIGH",
        limitations: Optional[str] = None
    ):
        self.check_id = check_id
        self.check_name = check_name
        self.status = status
        self.severity = severity
        self.summary = summary
        self.findings = findings or []
        self.evidence = evidence or []
        self.affected_model_elements = affected_model_elements or []
        self.affected_requirements = affected_requirements or []
        self.confidence = confidence
        self.limitations = limitations

    def to_dict(self) -> Dict[str, Any]:
        return {
            "check_id": self.check_id,
            "check_name": self.check_name,
            "status": self.status,
            "severity": self.severity,
            "summary": self.summary,
            "findings": self.findings,
            "evidence": self.evidence,
            "affected_model_elements": self.affected_model_elements,
            "affected_requirements": self.affected_requirements,
            "confidence": self.confidence,
            "limitations": self.limitations
        }


class ModelValidationEngine:
    """
    Independent Data Model Validation Engine.
    Executes the 16 checks comparing DMR Context against Canonical Data Model.
    """

    def __init__(self, dmr_context: Dict[str, Any], model: Union[DataModelInput, Dict[str, Any]]):
        self.context = dmr_context or {}
        
        # Parse canonical model
        if isinstance(model, dict):
            self.model = DataModelInput(**model)
        elif isinstance(model, DataModelInput):
            self.model = model
        else:
            raise ValueError("model must be a DataModelInput or dictionary")

        self.project_id = self.context.get("project_id", self.model.project_id)
        self.business_context = self.context.get("business_context", {})
        self.requirement_context = self.context.get("requirement_context", {})
        self.data_requirements_context = self.context.get("data_requirements_context", {})
        self.source_context = self.context.get("source_context", {})
        self.source_profiles = self.context.get("source_data_profiles", {})
        self.approved_decisions = self.context.get("approved_decisions", [])
        self.snapshot = self.context.get("snapshot", {})

    def _build_finding(
        self,
        check_id: str,
        title: str,
        description: str,
        severity: str, # HIGH | MEDIUM | LOW
        validation_area: str,
        validation_status: str, # NOT_VALIDATED | PARTIALLY_VALIDATED | UNABLE_TO_VALIDATE | CONFLICTING
        affected_model_elements: Optional[List[str]] = None,
        model_element_type: str = "ENTITY",
        affected_requirements: Optional[List[str]] = None,
        evidence: Optional[List[Dict[str, Any]]] = None,
        evidence_location: Optional[str] = None,
        evidence_classification: str = "EXPLICIT", # EXPLICIT | INFERRED | AMBIGUOUS | CONFLICTING | MISSING | NOT_SUPPORTED
        interpretation: Optional[str] = None,
        confidence: str = "HIGH",
        source_feasibility: Optional[str] = None, # SUPPORTED | PARTIALLY_SUPPORTED | NOT_SUPPORTED | UNKNOWN
        clarification_requirement: Optional[str] = None
    ) -> Dict[str, Any]:
        """Builds a standardized, governance-compliant validation finding."""
        finding_id = f"find_{uuid.uuid4().hex[:8]}"
        ev_list = evidence or []
        if not ev_list and evidence_location:
            ev_list = [{
                "evidence_type": "MODEL_OR_CONTEXT",
                "source_location": evidence_location,
                "evidence_text": description,
                "classification": evidence_classification
            }]
        return {
            "finding_id": finding_id,
            "validation_id": finding_id,
            "check_id": check_id,
            "model_version": self.model.model_version,
            "title": title,
            "finding": description,
            "description": description,
            "severity": severity,
            "validation_area": validation_area,
            "validation_status": validation_status,
            "model_element": (affected_model_elements[0] if affected_model_elements else None),
            "affected_model_elements": affected_model_elements or [],
            "model_element_type": model_element_type,
            "affected_requirements": affected_requirements or [],
            "evidence": ev_list,
            "evidence_location": evidence_location or (ev_list[0].get("source_location") if ev_list else "N/A"),
            "evidence_classification": evidence_classification,
            "interpretation": interpretation or description,
            "confidence": confidence,
            "source_feasibility": source_feasibility,
            "clarification_requirement": clarification_requirement,
            "traceability_status": "LIMITATION_GRAPH_DEFERRED"
        }

    def validate(self) -> Dict[str, Any]:
        """
        Executes all 16 validation checks and consolidates the validation report.
        """
        validation_run_id = f"val_run_{uuid.uuid4().hex[:8]}"
        now_iso = _get_utc_now()

        check_results: List[ValidationCheckResult] = [
            self._check_01_business_requirement_alignment(),
            self._check_02_data_requirement_alignment(),
            self._check_03_business_process_validation(),
            self._check_04_fact_validation(),
            self._check_05_grain_validation(),
            self._check_06_measure_validation(),
            self._check_07_dimension_validation(),
            self._check_08_attribute_validation(),
            self._check_09_key_validation(),
            self._check_10_relationship_validation(),
            self._check_11_historical_data_validation(),
            self._check_12_dimensional_pattern_validation(),
            self._check_13_source_feasibility_validation(),
            self._check_14_model_completeness_validation(),
            self._check_15_model_consistency_validation(),
            self._check_16_unsupported_orphan_elements(),
        ]

        # Consolidate and normalize findings with full governance fields
        all_findings = []
        for cr in check_results:
            if not cr.findings and cr.status in ["UNABLE_TO_VALIDATE", "CONFLICTING"]:
                cr.findings = [{
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": cr.check_id,
                    "title": f"{cr.check_name}: {cr.status.replace('_', ' ').title()}",
                    "description": cr.summary or cr.limitations or f"Check {cr.check_name} reported status {cr.status}.",
                    "severity": "HIGH" if cr.status == "CONFLICTING" else "MEDIUM",
                    "validation_area": cr.check_name.upper().replace(" ", "_"),
                    "validation_status": cr.status,
                    "evidence_classification": "MISSING" if cr.status == "UNABLE_TO_VALIDATE" else "CONFLICTING",
                    "evidence_location": "UPSTREAM_CONTEXT",
                    "clarification_requirement": f"Provide upstream context for {cr.check_name} to resolve {cr.status} state."
                }]

            normalized_check_findings = []
            for f in cr.findings:
                finding_id = f.get("finding_id") or f.get("validation_id") or f"find_{uuid.uuid4().hex[:8]}"
                affected_elems = f.get("affected_model_elements", [])
                ev_list = f.get("evidence", [])
                ev_loc = f.get("evidence_location") or (ev_list[0].get("source_location") if ev_list else "N/A")
                ev_class = f.get("evidence_classification") or f.get("classification") or (ev_list[0].get("classification") if ev_list else "EXPLICIT")
                
                norm_f = {
                    "finding_id": finding_id,
                    "validation_id": finding_id,
                    "check_id": f.get("check_id", cr.check_id),
                    "model_version": self.model.model_version,
                    "title": f.get("title", ""),
                    "finding": f.get("finding") or f.get("description", ""),
                    "description": f.get("description", ""),
                    "severity": f.get("severity", "MEDIUM"),
                    "validation_area": f.get("validation_area") or cr.check_name.upper().replace(" ", "_"),
                    "validation_status": f.get("validation_status") or cr.status,
                    "model_element": f.get("model_element") or (affected_elems[0] if affected_elems else None),
                    "affected_model_elements": affected_elems,
                    "model_element_type": f.get("model_element_type", "ENTITY"),
                    "affected_requirements": f.get("affected_requirements", []),
                    "evidence": ev_list,
                    "evidence_location": ev_loc,
                    "evidence_classification": ev_class,
                    "interpretation": f.get("interpretation") or f.get("description", ""),
                    "confidence": f.get("confidence", "HIGH"),
                    "source_feasibility": f.get("source_feasibility"),
                    "clarification_requirement": f.get("clarification_requirement"),
                    "traceability_status": "LIMITATION_GRAPH_DEFERRED"
                }
                normalized_check_findings.append(norm_f)
            cr.findings = normalized_check_findings
            all_findings.extend(normalized_check_findings)

        high_findings = sum(1 for f in all_findings if f.get("severity") == "HIGH")
        med_findings = sum(1 for f in all_findings if f.get("severity") == "MEDIUM")
        low_findings = sum(1 for f in all_findings if f.get("severity") == "LOW")

        # Determine overall validation status
        statuses = [cr.status for cr in check_results]
        if "CONFLICTING" in statuses:
            overall_status = "CONFLICTING"
        elif "NOT_VALIDATED" in statuses:
            overall_status = "NOT_VALIDATED"
        elif "PARTIALLY_VALIDATED" in statuses:
            overall_status = "PARTIALLY_VALIDATED"
        elif all(s == "UNABLE_TO_VALIDATE" for s in statuses):
            overall_status = "UNABLE_TO_VALIDATE"
        elif all(s in ["VALIDATED", "UNABLE_TO_VALIDATE"] for s in statuses) and "VALIDATED" in statuses:
            overall_status = "VALIDATED"
        else:
            overall_status = "PARTIALLY_VALIDATED"

        status_counts = {}
        for s in ["VALIDATED", "PARTIALLY_VALIDATED", "NOT_VALIDATED", "UNABLE_TO_VALIDATE", "CONFLICTING"]:
            status_counts[s] = statuses.count(s)

        return {
            "validation_run_id": validation_run_id,
            "project_id": self.project_id,
            "model_id": self.model.model_id,
            "model_name": self.model.model_name,
            "model_version": self.model.model_version,
            "model_type": self.model.model_type,
            "validated_at": now_iso,
            "upstream_snapshot": self.snapshot,
            "overall_status": overall_status,
            "checks": [cr.to_dict() for cr in check_results],
            "findings_summary": {
                "total_findings": len(all_findings),
                "high_severity": high_findings,
                "medium_severity": med_findings,
                "low_severity": low_findings
            },
            "checks_summary": status_counts,
            "all_findings": all_findings
        }

    # =========================================================================
    # CHECK 1: Business Requirement Alignment
    # =========================================================================
    def _check_01_business_requirement_alignment(self) -> ValidationCheckResult:
        check_id = "CHK_01_BUSINESS_REQ_ALIGNMENT"
        check_name = "Business Requirement Alignment"
        reqs = self.requirement_context.get("requirements", [])
        
        if not reqs:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No validated business requirements available in DMR context.",
                limitations="Business requirements context is empty or unpopulated."
            )

        findings = []
        supported_reqs = []
        unsupported_reqs = []

        all_model_text = " ".join([
            f"{e.entity_name} {e.description or ''} {e.business_purpose or ''} " +
            " ".join([a.attribute_name for a in e.attributes])
            for e in self.model.entities
        ]).lower()

        for r in reqs:
            r_id = r.get("requirement_id", "REQ_UNKNOWN")
            r_stmt = r.get("requirement_statement", r.get("requirement_name", ""))
            
            # Simple keyword matching to verify semantic support
            keywords = [w.lower() for w in r_stmt.split() if len(w) > 3 and w.isalpha()]
            matched = any(kw in all_model_text for kw in keywords) if keywords else False

            if matched:
                supported_reqs.append(r_id)
            else:
                unsupported_reqs.append(r_id)
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Business Requirement {r_id} Not Represented in Model",
                    "description": f"The approved requirement '{r_stmt}' has no clear corresponding entity, measure, or attribute in the data model.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [],
                    "affected_requirements": [r_id],
                    "evidence": [{
                        "evidence_type": "REQUIREMENT",
                        "source_location": f"Requirement Context {r_id}",
                        "evidence_text": r_stmt,
                        "classification": "EXPLICIT"
                    }],
                    "confidence": "HIGH"
                })

        if not unsupported_reqs:
            status = "VALIDATED"
            severity = None
            summary = f"All {len(reqs)} validated business requirements are represented in the data model."
        elif supported_reqs:
            status = "PARTIALLY_VALIDATED"
            severity = "HIGH"
            summary = f"{len(supported_reqs)} of {len(reqs)} business requirements are represented; {len(unsupported_reqs)} unsupported."
        else:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"None of the {len(reqs)} validated business requirements could be traced to the data model."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings,
            affected_requirements=unsupported_reqs
        )

    # =========================================================================
    # CHECK 2: Data Requirement Alignment
    # =========================================================================
    def _check_02_data_requirement_alignment(self) -> ValidationCheckResult:
        check_id = "CHK_02_DATA_REQ_ALIGNMENT"
        check_name = "Data Requirement Alignment"
        drs = self.data_requirements_context.get("data_requirements", [])

        if not drs:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No normalized data requirements available in DMR context.",
                limitations="Data requirements context is empty."
            )

        all_attr_names = {a.attribute_name.lower() for e in self.model.entities for a in e.attributes}
        findings = []
        missing_drs = []

        for dr in drs:
            req_id = dr.get("requirement_id", "REQ_UNKNOWN")
            dr_item = str(dr.get("data_requirement") or dr.get("field_name") or dr.get("statement") or "").strip()
            dr_field = dr_item.lower()

            if dr_field and not any(dr_field in attr for attr in all_attr_names):
                missing_drs.append(req_id)
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Required Data Element Missing in Model ({dr_item})",
                    "description": f"The approved data requirement for '{dr_item}' is not mapped to any attribute in the data model.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [],
                    "affected_requirements": [req_id],
                    "evidence": [{
                        "evidence_type": "DATA_REQUIREMENT",
                        "source_location": f"Data Requirement under {req_id}",
                        "evidence_text": dr_item,
                        "classification": "EXPLICIT"
                    }],
                    "confidence": "HIGH"
                })

        if not missing_drs:
            status = "VALIDATED"
            severity = None
            summary = f"All {len(drs)} normalized data requirements are supported by model attributes."
        else:
            status = "NOT_VALIDATED" if len(missing_drs) == len(drs) else "PARTIALLY_VALIDATED"
            severity = "HIGH"
            summary = f"{len(drs) - len(missing_drs)} of {len(drs)} data requirements represented; {len(missing_drs)} missing."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings,
            affected_requirements=list(set(missing_drs))
        )

    # =========================================================================
    # CHECK 3: Business Process Validation
    # =========================================================================
    def _check_03_business_process_validation(self) -> ValidationCheckResult:
        check_id = "CHK_03_BUSINESS_PROCESS_VALIDATION"
        check_name = "Business Process Validation"
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]

        if not facts:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="NOT_VALIDATED",
                severity="HIGH",
                summary="The model contains no FACT entities representing analytical business processes.",
                findings=[{
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": "No Fact Entities Defined in Model",
                    "description": "A valid dimensional warehouse model must represent business processes via one or more FACT entities.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [],
                    "evidence": []
                }]
            )

        findings = []
        for f in facts:
            if not f.grain and not f.description and not f.business_purpose:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Fact Entity '{f.entity_name}' Has No Business Process Description",
                    "description": f"Fact '{f.entity_name}' does not document its associated business process, event type, or analytical purpose.",
                    "severity": "MEDIUM",
                    "classification": "INFERRED",
                    "affected_model_elements": [f.entity_name],
                    "evidence": []
                })

        status = "PARTIALLY_VALIDATED" if findings else "VALIDATED"
        severity = "MEDIUM" if findings else None
        summary = f"Validated {len(facts)} fact entities against business processes."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings,
            affected_model_elements=[f.entity_name for f in facts]
        )

    # =========================================================================
    # CHECK 4: Fact Validation
    # =========================================================================
    def _check_04_fact_validation(self) -> ValidationCheckResult:
        check_id = "CHK_04_FACT_VALIDATION"
        check_name = "Fact Validation"
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]

        if not facts:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="NOT_VALIDATED",
                severity="HIGH",
                summary="No FACT entities defined in data model."
            )

        findings = []
        for f in facts:
            # Check foreign keys to dimensions
            fk_attrs = [a for a in f.attributes if a.role == "FOREIGN_KEY" or a.attribute_name.endswith("_id") or a.attribute_name.endswith("_key")]
            if not fk_attrs:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Fact Table '{f.entity_name}' Missing Dimensional Foreign Keys",
                    "description": f"Fact entity '{f.entity_name}' does not contain foreign key attributes connecting it to surrounding dimensions.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [f.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Entity {f.entity_name}",
                        "evidence_text": f"Entity '{f.entity_name}' has 0 foreign keys defined.",
                        "classification": "EXPLICIT"
                    }]
                })

        status = "NOT_VALIDATED" if any(f["severity"] == "HIGH" for f in findings) else ("PARTIALLY_VALIDATED" if findings else "VALIDATED")
        severity = "HIGH" if status == "NOT_VALIDATED" else None

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=f"Validated {len(facts)} fact entities for structural compliance.",
            findings=findings
        )

    # =========================================================================
    # CHECK 5: Grain Validation
    # =========================================================================
    def _check_05_grain_validation(self) -> ValidationCheckResult:
        check_id = "CHK_05_GRAIN_VALIDATION"
        check_name = "Grain Validation"
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]

        if not facts:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No fact entities found to validate grain."
            )

        findings = []
        for f in facts:
            if not f.grain or not f.grain.strip():
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Fact Table '{f.entity_name}' Missing Explicit Grain Definition",
                    "description": f"Fact '{f.entity_name}' does not define an explicit granularity statement (e.g. 'One row per transaction').",
                    "severity": "HIGH",
                    "classification": "MISSING",
                    "affected_model_elements": [f.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Entity {f.entity_name}",
                        "evidence_text": "grain is null or empty",
                        "classification": "MISSING"
                    }]
                })

        if findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(findings)} fact entities have undefined or contradictory grain."
        else:
            status = "VALIDATED"
            severity = None
            summary = f"All {len(facts)} fact entities have explicitly defined and valid granularity."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 6: Measure Validation
    # =========================================================================
    def _check_06_measure_validation(self) -> ValidationCheckResult:
        check_id = "CHK_06_MEASURE_VALIDATION"
        check_name = "Measure Validation"
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]

        if not facts:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No fact entities found to validate measures."
            )

        findings = []
        total_measures = 0

        for f in facts:
            measures = [a for a in f.attributes if a.role == "MEASURE" or a.attribute_name in (f.measures or [])]
            total_measures += len(measures)

            if not measures:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Fact Entity '{f.entity_name}' Contains No Measures",
                    "description": f"Fact '{f.entity_name}' has no numeric measures or metrics defined.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [f.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Entity {f.entity_name}",
                        "evidence_text": "No attributes with role=MEASURE or declared in measures list",
                        "classification": "EXPLICIT"
                    }]
                })
            
            for m in measures:
                # Check data type of measure
                d_type = m.data_type.upper()
                if not any(t in d_type for t in ["INT", "NUMERIC", "DECIMAL", "FLOAT", "DOUBLE", "REAL", "BIGINT"]):
                    findings.append({
                        "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                        "check_id": check_id,
                        "title": f"Invalid Data Type for Measure '{m.attribute_name}' in Fact '{f.entity_name}'",
                        "description": f"Measure '{m.attribute_name}' has non-numeric data type '{m.data_type}'. Measures must be numeric for analytical aggregation.",
                        "severity": "HIGH",
                        "classification": "EXPLICIT",
                        "affected_model_elements": [f"{f.entity_name}.{m.attribute_name}"],
                        "evidence": [{
                            "evidence_type": "ATTRIBUTE",
                            "source_location": f"Entity {f.entity_name}, Attribute {m.attribute_name}",
                            "evidence_text": f"data_type: {m.data_type}",
                            "classification": "EXPLICIT"
                        }]
                    })

        if findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"Measure validation found {len(findings)} structural issues across fact entities."
        else:
            status = "VALIDATED"
            severity = None
            summary = f"All {total_measures} numeric measures across {len(facts)} facts validated."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 7: Dimension Validation
    # =========================================================================
    def _check_07_dimension_validation(self) -> ValidationCheckResult:
        check_id = "CHK_07_DIMENSION_VALIDATION"
        check_name = "Dimension Validation"
        dims = [e for e in self.model.entities if e.entity_type in ["DIMENSION", "BRIDGE", "OUTRIGGER"]]

        if not dims:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="NOT_VALIDATED",
                severity="HIGH",
                summary="No dimension entities defined in data model."
            )

        findings = []
        for d in dims:
            if len(d.attributes) < 2:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Dimension '{d.entity_name}' Has Insufficient Descriptive Context",
                    "description": f"Dimension '{d.entity_name}' has fewer than 2 attributes, lacking descriptive analytical context.",
                    "severity": "MEDIUM",
                    "classification": "INFERRED",
                    "affected_model_elements": [d.entity_name],
                    "evidence": []
                })

        status = "PARTIALLY_VALIDATED" if findings else "VALIDATED"
        severity = "MEDIUM" if findings else None
        summary = f"Validated {len(dims)} dimensional entities."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 8: Attribute Validation
    # =========================================================================
    def _check_08_attribute_validation(self) -> ValidationCheckResult:
        check_id = "CHK_08_ATTRIBUTE_VALIDATION"
        check_name = "Attribute Validation"
        total_attributes = sum(len(e.attributes) for e in self.model.entities)

        if total_attributes == 0:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="NOT_VALIDATED",
                severity="HIGH",
                summary="The data model has 0 attributes."
            )

        findings = []
        for e in self.model.entities:
            for a in e.attributes:
                if not a.data_type or not a.data_type.strip():
                    findings.append({
                        "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                        "check_id": check_id,
                        "title": f"Attribute '{a.attribute_name}' in Entity '{e.entity_name}' Has Empty Data Type",
                        "description": f"Attribute '{a.attribute_name}' must declare a physical data type.",
                        "severity": "HIGH",
                        "classification": "EXPLICIT",
                        "affected_model_elements": [f"{e.entity_name}.{a.attribute_name}"],
                        "evidence": []
                    })

        status = "NOT_VALIDATED" if findings else "VALIDATED"
        severity = "HIGH" if findings else None
        summary = f"Validated {total_attributes} attributes across {len(self.model.entities)} entities."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 9: Key & Identifier Validation
    # =========================================================================
    def _check_09_key_validation(self) -> ValidationCheckResult:
        check_id = "CHK_09_KEY_VALIDATION"
        check_name = "Key & Identifier Validation"
        findings = []

        for e in self.model.entities:
            # Check Primary Key presence
            if not e.primary_key and not any(a.role == "PRIMARY_KEY" for a in e.attributes):
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Entity '{e.entity_name}' Has No Primary Key Defined",
                    "description": f"Entity '{e.entity_name}' does not specify a primary key or surrogate key.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [e.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Entity {e.entity_name}",
                        "evidence_text": "primary_key is empty",
                        "classification": "EXPLICIT"
                    }]
                })

            # For dimensions: recommend business key if not defined
            if e.entity_type == "DIMENSION" and not e.business_keys and not any(a.role == "BUSINESS_KEY" for a in e.attributes):
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Dimension '{e.entity_name}' Lacks Explicit Business/Natural Key",
                    "description": f"Dimension '{e.entity_name}' does not specify a natural business key for pipeline matching.",
                    "severity": "LOW",
                    "classification": "INFERRED",
                    "affected_model_elements": [e.entity_name],
                    "evidence": []
                })

        high_issues = [f for f in findings if f["severity"] == "HIGH"]
        if high_issues:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(high_issues)} entities missing primary keys."
        else:
            status = "VALIDATED"
            severity = "LOW" if findings else None
            summary = f"All {len(self.model.entities)} entities have primary keys." + (f" ({len(findings)} advisory recommendations)" if findings else "")

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 10: Relationship Validation
    # =========================================================================
    def _check_10_relationship_validation(self) -> ValidationCheckResult:
        check_id = "CHK_10_RELATIONSHIP_VALIDATION"
        check_name = "Relationship Validation"
        rels = self.model.relationships
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]

        if facts and not rels:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="NOT_VALIDATED",
                severity="HIGH",
                summary="Model contains facts but 0 relationship foreign key links.",
                findings=[{
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": "Zero Relationships Defined in Dimensional Model",
                    "description": "The dimensional star schema has no foreign key relationships linking facts to dimensions.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [],
                    "evidence": []
                }]
            )

        findings = []
        entity_map = {e.entity_id: e for e in self.model.entities}
        entity_map.update({e.entity_name: e for e in self.model.entities})

        for r in rels:
            if r.from_entity not in entity_map:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Relationship '{r.relationship_id}' References Missing from_entity '{r.from_entity}'",
                    "description": f"from_entity '{r.from_entity}' is not defined in model.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [r.relationship_id],
                    "evidence": []
                })
            if r.to_entity not in entity_map:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Relationship '{r.relationship_id}' References Missing to_entity '{r.to_entity}'",
                    "description": f"to_entity '{r.to_entity}' is not defined in model.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [r.relationship_id],
                    "evidence": []
                })

        if findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(findings)} relationship referential errors detected."
        else:
            status = "VALIDATED"
            severity = None
            summary = f"All {len(rels)} relationships are structurally valid."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 11: Historical Data Validation
    # =========================================================================
    def _check_11_historical_data_validation(self) -> ValidationCheckResult:
        check_id = "CHK_11_HISTORICAL_DATA_VALIDATION"
        check_name = "Historical Data Validation"
        dims = [e for e in self.model.entities if e.entity_type == "DIMENSION"]

        # Check if source context has historical records
        src_tables = self.source_context.get("tables", [])
        src_has_history = any(
            t.get("historical_records", {}).get("status") in ["SUPPORTED", "PARTIALLY_SUPPORTED"]
            for t in src_tables
        )

        findings = []
        for d in dims:
            scd = d.scd_type
            has_date_attrs = any(
                any(kw in a.attribute_name.lower() for kw in ["effective", "start_date", "end_date", "is_current", "version"])
                for a in d.attributes
            )

            if scd == "TYPE_2" and not has_date_attrs:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Dimension '{d.entity_name}' Declared as SCD TYPE_2 Without History Attributes",
                    "description": f"Dimension '{d.entity_name}' specifies SCD TYPE_2 but lacks effective dating attributes (effective_start_date, effective_end_date, is_current).",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [d.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Dimension {d.entity_name}",
                        "evidence_text": "scd_type is TYPE_2 but no effective date columns exist",
                        "classification": "EXPLICIT"
                    }]
                })

        if findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(findings)} dimensions have inconsistent historical tracking structures."
        else:
            status = "VALIDATED"
            severity = None
            summary = "Historical behavior strategy validated across dimensions."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 12: Dimensional Pattern Validation
    # =========================================================================
    def _check_12_dimensional_pattern_validation(self) -> ValidationCheckResult:
        check_id = "CHK_12_DIMENSIONAL_PATTERN_VALIDATION"
        check_name = "Dimensional Pattern Validation"
        
        # Check standard Kimball star schema patterns
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]
        dims = [e for e in self.model.entities if e.entity_type in ["DIMENSION", "BRIDGE", "OUTRIGGER"]]
        
        if not facts and not dims:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No entities available to assess dimensional patterns."
            )

        findings = []
        # Check if bridge tables have at least 2 foreign keys
        bridges = [e for e in self.model.entities if e.entity_type == "BRIDGE"]
        for b in bridges:
            fk_count = len([a for a in b.attributes if a.role == "FOREIGN_KEY" or a.attribute_name.endswith("_id")])
            if fk_count < 2:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Bridge Table '{b.entity_name}' Has Fewer Than 2 Foreign Keys",
                    "description": f"Bridge table '{b.entity_name}' requires at least 2 foreign key attributes to resolve many-to-many relationship.",
                    "severity": "HIGH",
                    "classification": "EXPLICIT",
                    "affected_model_elements": [b.entity_name],
                    "evidence": []
                })

        status = "NOT_VALIDATED" if findings else "VALIDATED"
        severity = "HIGH" if findings else None
        summary = f"Validated dimensional patterns across {len(facts)} facts, {len(dims)} dimensions, {len(bridges)} bridges."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 13: Source Feasibility Validation
    # =========================================================================
    def _check_13_source_feasibility_validation(self) -> ValidationCheckResult:
        check_id = "CHK_13_SOURCE_FEASIBILITY_VALIDATION"
        check_name = "Source Feasibility Validation"
        src_tables = self.source_context.get("tables", [])

        if not src_tables:
            return ValidationCheckResult(
                check_id=check_id,
                check_name=check_name,
                status="UNABLE_TO_VALIDATE",
                summary="No source tables metadata available in validated source context.",
                limitations="Source context contains no tables."
            )

        src_col_set = set()
        for t in src_tables:
            t_name = t.get("table_name", "")
            for col in t.get("associated_attributes", []):
                if isinstance(col, dict):
                    col_name = col.get("column_name", "")
                else:
                    col_name = str(col)
                if col_name:
                    src_col_set.add(f"{t_name}.{col_name}".lower())
                    src_col_set.add(col_name.lower())

        findings = []
        unmapped_attrs = []

        for e in self.model.entities:
            for a in e.attributes:
                ref = a.source_reference
                if ref:
                    ref_clean = ref.lower().strip()
                    if ref_clean not in src_col_set and not any(ref_clean.endswith(f".{sc}") for sc in src_col_set):
                        unmapped_attrs.append(f"{e.entity_name}.{a.attribute_name}")
                        findings.append({
                            "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                            "check_id": check_id,
                            "title": f"Source Column '{ref}' Not Found in Source Context for Attribute '{a.attribute_name}'",
                            "description": f"Attribute '{a.attribute_name}' in entity '{e.entity_name}' references source '{ref}' which was not observed in SSA metadata.",
                            "severity": "HIGH",
                            "classification": "EXPLICIT",
                            "affected_model_elements": [f"{e.entity_name}.{a.attribute_name}"],
                            "evidence": [{
                                "evidence_type": "SOURCE_COLUMN",
                                "source_location": ref,
                                "evidence_text": "Not present in validated source metadata",
                                "classification": "MISSING"
                            }]
                        })

        if unmapped_attrs:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(unmapped_attrs)} model attributes reference unsupported or non-existent source columns."
        else:
            status = "VALIDATED"
            severity = None
            summary = "All model elements are feasible and supported by approved source context."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 14: Model Completeness Validation
    # =========================================================================
    def _check_014_model_completeness_validation(self) -> ValidationCheckResult:
        return self._check_14_model_completeness_validation()

    def _check_14_model_completeness_validation(self) -> ValidationCheckResult:
        check_id = "CHK_14_MODEL_COMPLETENESS_VALIDATION"
        check_name = "Model Completeness Validation"
        facts = [e for e in self.model.entities if e.entity_type == "FACT"]
        dims = [e for e in self.model.entities if e.entity_type in ["DIMENSION", "BRIDGE", "OUTRIGGER"]]
        rels = self.model.relationships

        findings = []
        if not facts:
            findings.append({
                "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                "check_id": check_id,
                "title": "Model Incomplete: Missing Fact Entities",
                "description": "The dimensional model does not contain any fact entities.",
                "severity": "HIGH",
                "classification": "EXPLICIT"
            })
        if not dims:
            findings.append({
                "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                "check_id": check_id,
                "title": "Model Incomplete: Missing Dimension Entities",
                "description": "The dimensional model does not contain any dimension entities.",
                "severity": "HIGH",
                "classification": "EXPLICIT"
            })
        if facts and dims and not rels:
            findings.append({
                "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                "check_id": check_id,
                "title": "Model Incomplete: Missing Relationships",
                "description": "The dimensional model does not connect facts to dimensions via relationships.",
                "severity": "HIGH",
                "classification": "EXPLICIT"
            })

        if findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"Model completeness check identified {len(findings)} missing structural components."
        else:
            status = "VALIDATED"
            severity = None
            summary = f"Model is structurally complete with {len(facts)} facts, {len(dims)} dimensions, and {len(rels)} relationships."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 15: Model Consistency Validation
    # =========================================================================
    def _check_15_model_consistency_validation(self) -> ValidationCheckResult:
        check_id = "CHK_15_MODEL_CONSISTENCY_VALIDATION"
        check_name = "Model Consistency Validation"
        findings = []

        # Check for relationship data type consistency
        entity_map = {e.entity_id: e for e in self.model.entities}
        entity_map.update({e.entity_name: e for e in self.model.entities})

        for r in self.model.relationships:
            from_e = entity_map.get(r.from_entity)
            to_e = entity_map.get(r.to_entity)

            if from_e and to_e:
                from_attr_map = {a.attribute_id: a for a in from_e.attributes}
                from_attr_map.update({a.attribute_name: a for a in from_e.attributes})
                to_attr_map = {a.attribute_id: a for a in to_e.attributes}
                to_attr_map.update({a.attribute_name: a for a in to_e.attributes})

                for fa_name, ta_name in zip(r.from_attributes, r.to_attributes):
                    fa = from_attr_map.get(fa_name)
                    ta = to_attr_map.get(ta_name)
                    if fa and ta:
                        fa_type = fa.data_type.split("(")[0].strip().upper()
                        ta_type = ta.data_type.split("(")[0].strip().upper()
                        if fa_type != ta_type:
                            findings.append({
                                "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                                "check_id": check_id,
                                "title": f"Inconsistent Data Types in Relationship '{r.relationship_id}'",
                                "description": f"Referencing attribute '{from_e.entity_name}.{fa.attribute_name}' ({fa.data_type}) does not match referenced attribute '{to_e.entity_name}.{ta.attribute_name}' ({ta.data_type}).",
                                "severity": "HIGH",
                                "classification": "CONFLICTING",
                                "affected_model_elements": [r.relationship_id],
                                "evidence": [{
                                    "evidence_type": "RELATIONSHIP",
                                    "source_location": r.relationship_id,
                                    "evidence_text": f"{fa.data_type} vs {ta.data_type}",
                                    "classification": "CONFLICTING"
                                }]
                            })

        if any(f.get("classification") == "CONFLICTING" for f in findings):
            status = "CONFLICTING"
            severity = "HIGH"
            summary = f"{len(findings)} internal structural conflicts detected."
        elif findings:
            status = "NOT_VALIDATED"
            severity = "HIGH"
            summary = f"{len(findings)} consistency issues detected."
        else:
            status = "VALIDATED"
            severity = None
            summary = "Model is internally consistent."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )

    # =========================================================================
    # CHECK 16: Unsupported / Orphan Model Elements
    # =========================================================================
    def _check_16_unsupported_orphan_elements(self) -> ValidationCheckResult:
        check_id = "CHK_16_UNSUPPORTED_ORPHAN_ELEMENTS"
        check_name = "Unsupported / Orphan Model Elements"
        findings = []

        all_req_text = " ".join([
            f"{r.get('requirement_name', '')} {r.get('requirement_statement', '')} {r.get('business_context', '')}"
            for r in self.requirement_context.get("requirements", [])
        ]).lower()

        src_tables_text = " ".join([
            f"{t.get('table_name', '')} {t.get('table_description', '')}"
            for t in self.source_context.get("tables", [])
        ]).lower()

        for e in self.model.entities:
            e_name = e.entity_name.lower()
            # Clean dimensional prefixes
            clean_name = e_name.replace("dim_", "").replace("fact_", "").replace("bridge_", "").replace("_", " ")

            is_supported_by_req = clean_name in all_req_text or any(w in all_req_text for w in clean_name.split() if len(w) > 4)
            is_supported_by_src = clean_name in src_tables_text or any(w in src_tables_text for w in clean_name.split() if len(w) > 4)
            has_business_def = bool(e.description or e.business_purpose)

            if not is_supported_by_req and not is_supported_by_src and not has_business_def:
                findings.append({
                    "finding_id": f"find_{uuid.uuid4().hex[:8]}",
                    "check_id": check_id,
                    "title": f"Unsupported / Orphan Entity '{e.entity_name}'",
                    "description": f"Entity '{e.entity_name}' has no defensible basis in approved requirements, source metadata, or business definitions.",
                    "severity": "MEDIUM",
                    "classification": "NOT_SUPPORTED",
                    "affected_model_elements": [e.entity_name],
                    "evidence": [{
                        "evidence_type": "MODEL_ENTITY",
                        "source_location": f"Entity {e.entity_name}",
                        "evidence_text": "No tracing to requirements or source tables",
                        "classification": "NOT_SUPPORTED"
                    }]
                })

        if findings:
            status = "NOT_VALIDATED"
            severity = "MEDIUM"
            summary = f"{len(findings)} orphan or unsupported model elements identified for user review."
        else:
            status = "VALIDATED"
            severity = None
            summary = f"All {len(self.model.entities)} entities have identifiable requirement or source provenance."

        return ValidationCheckResult(
            check_id=check_id,
            check_name=check_name,
            status=status,
            severity=severity,
            summary=summary,
            findings=findings
        )
