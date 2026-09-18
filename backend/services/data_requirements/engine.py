"""
BlueprintIQ Dynamic Project Data Requirements Engine
Authoritative Assessment Standard: BlueprintIQ_Knowledge_Base/data_modeling/data_requirements.md

Principles:
1. Business Requirements define WHAT THE BUSINESS NEEDS.
2. Data Requirements define WHAT BUSINESS DATA/INFORMATION IS NEEDED TO SATISFY THOSE REQUIREMENTS.
3. Dimensional Modeling determines HOW THAT DATA WILL BE REPRESENTED IN THE DATA WAREHOUSE.

Features:
- Dynamically extracts Data Requirements from validated project context (BR, FR, RR, Rules, Entities).
- Maintains stable DR-xxx numbering without duplicates.
- Bidirectional traceability (BR/FR/RR -> DR -> Source Evidence).
- Business Entities, Data Elements, Business Measures, Events, Relationships, Granularity, Historical Requirements.
- Compares against SSA Source Context & Data Profiling to evaluate Source Feasibility (SUPPORTED, PARTIALLY_SUPPORTED, NOT_SUPPORTED, UNKNOWN).
- Formulates specific findings referencing exact DR-xxx and BR/FR/RR IDs.
- Natural language clarification interpretation (CORRECTION vs CHANGE).
- Downstream impact identification.
- Final Data Requirements Context construction.
"""

import re
import uuid
import datetime
from typing import Dict, List, Any, Optional, Tuple

class DataRequirementsEngine:
    """
    Executes the dynamic Data Requirements assessment pipeline for a project.
    """

    def __init__(
        self,
        project_id: str,
        requirements: List[Dict[str, Any]],
        business_rules: List[Dict[str, Any]],
        business_context: Optional[Dict[str, Any]] = None,
        source_context: Optional[Dict[str, Any]] = None,
        source_profiles: Optional[List[Dict[str, Any]]] = None,
        existing_drs: Optional[List[Dict[str, Any]]] = None,
        existing_decisions: Optional[List[Dict[str, Any]]] = None
    ):
        self.project_id = project_id
        self.requirements = requirements or []
        self.business_rules = business_rules or []
        self.business_context = business_context or {}
        self.source_context = source_context or {}
        self.source_profiles = source_profiles or []
        self.existing_drs = existing_drs or []
        self.existing_decisions = existing_decisions or []

    def run_assessment(self) -> Dict[str, Any]:
        """
        Executes full data requirements assessment pipeline:
        1. Extract Business Entities & Concepts from project evidence.
        2. Decompose Business, Functional & Reporting Requirements into discrete Data Requirements.
        3. Assign stable DR-xxx numbering preserving existing IDs.
        4. Extract required data elements, measures, events, relationships, grain, and historical expectations.
        5. Map and evaluate source feasibility against SSA metadata and profiling metrics.
        6. Formulate Data Requirement Findings referencing exact DR-xxx and requirement IDs.
        7. Compute phase status and lock readiness.
        8. Construct Final Data Requirements Context.
        """
        # 1. Extract Entities & Concepts
        entities_dict = self._extract_business_entities()

        # 2. Derive dynamic Data Requirements
        derived_drs = self._derive_data_requirements(entities_dict)

        # 3. Align with existing DRs to preserve stable DR-xxx numbering and versions
        stable_drs = self._stabilize_dr_numbering(derived_drs)

        # 4. Map each DR against Source Context and Profile evidence
        profiled_drs = self._evaluate_source_feasibility(stable_drs)

        # 5. Extract domain summaries (Measures, Events, Relationships, Grain, History)
        measures = self._extract_business_measures(profiled_drs)
        events = self._extract_transactions_and_events(profiled_drs)
        relationships = self._extract_required_relationships(profiled_drs, entities_dict)
        grain_summary = self._extract_granularity_summary(profiled_drs)
        history_summary = self._extract_historical_summary(profiled_drs)

        # 6. Formulate structured Findings
        findings = self._generate_findings(profiled_drs, measures, grain_summary, history_summary)

        # 7. Apply approved decisions
        final_drs, resolved_findings = self._apply_decisions(profiled_drs, findings)

        # 8. Compute readiness and phase status
        phase_status, readiness_score, unresolved_critical_count = self._compute_phase_status(final_drs, resolved_findings)

        # 9. Build Final Data Requirements Context
        final_context = {
            "project_id": self.project_id,
            "version": 1,
            "assessment_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "phase_status": phase_status,
            "readiness_score": readiness_score,
            "total_data_requirements": len(final_drs),
            "data_requirements": final_drs,
            "business_entities": list(entities_dict.values()),
            "business_measures": measures,
            "transactions_and_events": events,
            "required_relationships": relationships,
            "granularity_requirements": grain_summary,
            "historical_requirements": history_summary,
            "source_feasibility_summary": self._summarize_source_feasibility(final_drs),
            "findings": resolved_findings,
            "decisions": self.existing_decisions,
            "downstream_impact_matrix": self._compute_downstream_impacts(final_drs, resolved_findings)
        }

        return final_context

    # =========================================================================
    # 1. ENTITY EXTRACTION
    # =========================================================================
    def _extract_business_entities(self) -> Dict[str, Dict[str, Any]]:
        entities = {}

        # Check explicit entities from business context
        raw_ctx_entities = (
            self.business_context.get("business_understanding", {}).get("business_entities", []) or
            self.business_context.get("business_entities", []) or
            []
        )
        for ent in raw_ctx_entities:
            name = ent if isinstance(ent, str) else ent.get("entity_name") or ent.get("name", "")
            if name and name.strip():
                clean_name = name.strip()
                entities[clean_name.lower()] = {
                    "entity_name": clean_name,
                    "description": ent.get("description", f"Core business entity '{clean_name}'") if isinstance(ent, dict) else f"Core business entity '{clean_name}'",
                    "provenance": "EXPLICIT" if isinstance(ent, dict) and ent.get("provenance") == "EXPLICIT" else "INFERRED",
                    "data_elements": []
                }

        # Derive entities from requirements (BR, FR, RR)
        common_entity_keywords = [
            "customer", "account", "product", "order", "sales", "transaction", "payment",
            "invoice", "shipment", "branch", "store", "employee", "agent", "claim",
            "policy", "booking", "flight", "ticket", "coupon", "passenger", "vendor",
            "supplier", "region", "country", "territory", "organization", "department",
            "contract", "subscription", "channel", "campaign", "category", "portfolio"
        ]

        for req in self.requirements:
            stmt = (req.get("requirement_statement") or req.get("statement") or req.get("requirement_name") or "").lower()
            name_text = (req.get("requirement_name") or "").lower()
            combined_text = f"{name_text} {stmt}"

            # Check explicit data requirements field inside requirement
            d_reqs = req.get("data_requirements") or req.get("data_requirement") or []
            if isinstance(d_reqs, list):
                for dr_item in d_reqs:
                    if isinstance(dr_item, str) and len(dr_item.strip()) > 2:
                        clean_item = dr_item.strip()
                        low = clean_item.lower()
                        if low not in entities:
                            entities[low] = {
                                "entity_name": clean_item.title(),
                                "description": f"Entity concept derived from {req.get('requirement_id', 'requirement')} data requirements",
                                "provenance": "EXPLICIT",
                                "data_elements": []
                            }

            for kw in common_entity_keywords:
                if re.search(r'\b' + re.escape(kw) + r's?\b', combined_text):
                    if kw not in entities:
                        entities[kw] = {
                            "entity_name": kw.title(),
                            "description": f"Business entity '{kw.title()}' identified from requirement {req.get('requirement_id', '')}",
                            "provenance": "INFERRED",
                            "data_elements": []
                        }

        # If still empty, derive candidate from project name
        if not entities:
            proj_name = self.business_context.get("project_name") or "Business Domain"
            entities["core_entity"] = {
                "entity_name": proj_name,
                "description": f"Primary domain entity for {proj_name}",
                "provenance": "INFERRED",
                "data_elements": []
            }

        return entities

    # =========================================================================
    # 2. DERIVE DYNAMIC DATA REQUIREMENTS
    # =========================================================================
    def _derive_data_requirements(self, entities_dict: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        candidate_drs = []

        # Process each requirement
        for req in self.requirements:
            req_id = req.get("requirement_id") or "REQ-001"
            req_name = req.get("requirement_name") or "Requirement"
            req_statement = req.get("requirement_statement") or req.get("statement") or req_name
            category = req.get("category") or ("REPORTING" if req_id.startswith("RR") else "FUNCTIONAL")
            associated_rules = req.get("associated_rules") or req.get("business_rules") or []

            # 1. Process explicit data requirements defined in the requirement
            explicit_drs = req.get("data_requirements") or req.get("data_requirement") or []
            if isinstance(explicit_drs, list):
                for item in explicit_drs:
                    if isinstance(item, str) and item.strip():
                        item_str = item.strip()
                        c_type, is_m, is_h = self._classify_concept(item_str, req_statement)
                        candidate_drs.append({
                            "temp_key": f"{req_id}_{item_str.lower()}",
                            "name": item_str if len(item_str.split()) <= 4 else f"{item_str.split()[0]} Attribute",
                            "description": f"Required data element '{item_str}' to satisfy {req_id} ({req_name}).",
                            "business_entity": self._find_matching_entity(item_str, entities_dict),
                            "data_elements": [item_str],
                            "concept_type": c_type,
                            "is_measure": is_m,
                            "is_historical": is_h,
                            "historical_requirement": self._extract_history_text(req_statement) if is_h else None,
                            "required_grain": self._extract_required_grain(req_statement, item_str),
                            "related_requirements": [req_id],
                            "related_rules": associated_rules,
                            "evidence_classification": "EXPLICIT",
                            "provenance": "BRD_DERIVED",
                            "confidence": "HIGH"
                        })

            # 2. Decompose Requirement Statement for Measures, Attributes, Dimensions, and Events
            decomposed = self._decompose_statement(req_id, req_name, req_statement, category, associated_rules, entities_dict)
            for d in decomposed:
                candidate_drs.append(d)

        # Decompose Business Rules
        for rule in self.business_rules:
            r_id = rule.get("rule_id") or "BR-Rule-001"
            r_name = rule.get("rule_name") or "Business Rule"
            r_def = rule.get("rule_definition") or rule.get("definition") or ""
            r_drs = self._decompose_rule(r_id, r_name, r_def, entities_dict)
            for d in r_drs:
                candidate_drs.append(d)

        # Deduplicate and group related requirements
        merged_drs = self._merge_candidate_drs(candidate_drs)
        return merged_drs

    def _classify_concept(self, text: str, context_statement: str) -> Tuple[str, bool, bool]:
        low = text.lower()
        ctx_low = context_statement.lower()

        is_historical = any(h in low or h in ctx_low for h in [
            "history", "historical", "trend", "over time", "scd", "effective", "retention", "prior", "previous", "5 years", "3 years", "monthly trend"
        ])

        if any(m in low for m in ["amount", "revenue", "sales", "total", "qty", "quantity", "cost", "price", "discount", "fee", "tax", "balance", "profit", "margin", "count", "rate"]):
            return "MEASURE", True, is_historical
        elif any(i in low for i in ["_id", " id", "identifier", "code", "number", "key", "uuid", "passport"]):
            return "IDENTIFIER", False, is_historical
        elif any(d in low for d in ["date", "time", "timestamp", "period", "month", "year", "quarter", "day"]):
            return "DATE_TIME", False, is_historical
        elif any(s in low for s in ["status", "state", "flag", "indicator", "active", "is_"]):
            return "STATUS", False, is_historical
        elif any(e in low for e in ["event", "transaction", "order", "payment", "booking", "flight", "claim"]):
            return "EVENT", False, is_historical
        else:
            return "ATTRIBUTE", False, is_historical

    def _find_matching_entity(self, text: str, entities_dict: Dict[str, Dict[str, Any]]) -> str:
        low = text.lower()
        for ent_key, ent_obj in entities_dict.items():
            if ent_key in low or ent_obj["entity_name"].lower() in low:
                return ent_obj["entity_name"]
        
        # Fallback to first available or Generic
        if entities_dict:
            first_val = next(iter(entities_dict.values()))
            return first_val["entity_name"]
        return "Core Business Entity"

    def _extract_history_text(self, statement: str) -> Optional[str]:
        match = re.search(r'(\d+\s*(?:years?|months?|days?|quarters?)\s*(?:of\s+[\w\s]+?)?history)', statement, re.IGNORECASE)
        if match:
            return match.group(1).capitalize()
        match_yr = re.search(r'(\d+\s*(?:years?|months?|days?|quarters?))', statement, re.IGNORECASE)
        if match_yr and any(k in statement.lower() for k in ["history", "historical", "trend", "retention"]):
            return f"{match_yr.group(1).capitalize()} of historical data"
        if "historical" in statement.lower() or "history" in statement.lower():
            return "Historical track of state changes over time"
        return None

    def _extract_required_grain(self, statement: str, concept_name: str) -> str:
        low = statement.lower()
        if "per order line" in low or "order line" in low:
            return "One row per order line item"
        elif "per order" in low or "by order" in low:
            return "One row per individual order"
        elif "per customer" in low or "by customer" in low:
            return "One row per unique customer"
        elif "monthly" in low or "per month" in low:
            return "One row per calendar month"
        elif "daily" in low or "per day" in low:
            return "One row per calendar day"
        elif "per transaction" in low or "transaction" in low:
            return "One row per transaction event"
        elif "per booking" in low:
            return "One row per flight booking"
        elif "region" in low or "regional" in low:
            return "One row per geographical region"
        return f"One row per {concept_name.lower().rstrip('s')} business entity"

    def _decompose_statement(
        self,
        req_id: str,
        req_name: str,
        statement: str,
        category: str,
        rules: List[str],
        entities_dict: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        low = statement.lower()

        measure_patterns = [
            (r'\b(revenue(?:\s+amount)?)\b', "Revenue Amount", "Quantitative financial revenue measure"),
            (r'\b(sales(?:\s+total|\s+amount)?)\b', "Sales Amount", "Quantitative gross/net sales total"),
            (r'\b(quantity|qty|units\s+sold)\b', "Quantity", "Count of product units or items"),
            (r'\b(discount(?:\s+amount|\s+percentage)?)\b', "Discount Amount", "Promotional discount or price reduction value"),
            (r'\b(tax(?:\s+amount)?)\b', "Tax Amount", "Applicable sales or transaction tax value"),
            (r'\b(fare(?:\s+amount)?)\b', "Fare Amount", "Passenger ticket fare value"),
            (r'\b(account\s+balance|balance)\b', "Account Balance", "Snapshot balance of account"),
            (r'\b(cost|unit\s+cost)\b', "Cost Amount", "Operational or manufacturing cost value"),
            (r'\b(fee|transaction\s+fee)\b', "Transaction Fee", "Service or processing fee amount")
        ]

        for pat, m_name, m_desc in measure_patterns:
            if re.search(pat, low):
                results.append({
                    "temp_key": f"{req_id}_{m_name.lower()}",
                    "name": m_name,
                    "description": f"{m_desc} required to support {req_id} ({req_name}).",
                    "business_entity": self._find_matching_entity(m_name, entities_dict),
                    "data_elements": [m_name, f"{m_name} Currency"],
                    "concept_type": "MEASURE",
                    "is_measure": True,
                    "is_historical": "history" in low or "trend" in low,
                    "historical_requirement": self._extract_history_text(statement),
                    "required_grain": self._extract_required_grain(statement, m_name),
                    "related_requirements": [req_id],
                    "related_rules": rules,
                    "evidence_classification": "EXPLICIT" if m_name.lower() in low else "INFERRED",
                    "provenance": "BRD_DERIVED",
                    "confidence": "HIGH"
                })

        dim_patterns = [
            (r'\b(region|regional)\b', "Region", "Geographic sales territory or operating region", "ATTRIBUTE"),
            (r'\b(country)\b', "Country", "National sovereign jurisdiction or customer country", "ATTRIBUTE"),
            (r'\b(city|state|postal\s+code)\b', "Geographic Location", "City, state or postal code attributes", "ATTRIBUTE"),
            (r'\b(customer\s+name|customer\s+type|customer\s+status|customer\s+segment)\b', "Customer Attributes", "Customer name, classification segment and operational status", "ATTRIBUTE"),
            (r'\b(product\s+name|product\s+category|sku|product\s+line)\b', "Product Category & Name", "Product descriptive attributes, SKU and product category", "ATTRIBUTE"),
            (r'\b(transaction\s+date|order\s+date|booking\s+date|created_at|date)\b', "Transaction Date", "Calendar date/timestamp when business event took place", "DATE_TIME"),
            (r'\b(status|operational\s+status|approval\s+status)\b', "Status Code", "Current operational state of business entity", "STATUS"),
            (r'\b(store|branch|channel)\b', "Store / Branch Channel", "Point of sale retail location or digital channel", "ATTRIBUTE")
        ]

        for pat, d_name, d_desc, c_type in dim_patterns:
            if re.search(pat, low):
                results.append({
                    "temp_key": f"{req_id}_{d_name.lower()}",
                    "name": d_name,
                    "description": f"{d_desc} required for {req_id} ({req_name}).",
                    "business_entity": self._find_matching_entity(d_name, entities_dict),
                    "data_elements": [d_name],
                    "concept_type": c_type,
                    "is_measure": False,
                    "is_historical": "history" in low or "scd" in low,
                    "historical_requirement": self._extract_history_text(statement),
                    "required_grain": self._extract_required_grain(statement, d_name),
                    "related_requirements": [req_id],
                    "related_rules": rules,
                    "evidence_classification": "EXPLICIT" if d_name.lower() in low else "INFERRED",
                    "provenance": "BRD_DERIVED",
                    "confidence": "HIGH"
                })

        if not results:
            primary_ent = self._find_matching_entity(req_name, entities_dict)
            results.append({
                "temp_key": f"{req_id}_{primary_ent.lower()}",
                "name": f"{primary_ent} Information",
                "description": f"Core business data elements required to satisfy {req_id} ({statement[:80]}).",
                "business_entity": primary_ent,
                "data_elements": [f"{primary_ent} ID", f"{primary_ent} Name", f"{primary_ent} Status"],
                "concept_type": "ATTRIBUTE",
                "is_measure": False,
                "is_historical": "history" in low,
                "historical_requirement": self._extract_history_text(statement),
                "required_grain": f"One row per {primary_ent.lower()}",
                "related_requirements": [req_id],
                "related_rules": rules,
                "evidence_classification": "INFERRED",
                "provenance": "BRD_DERIVED",
                "confidence": "MEDIUM"
            })

        return results

    def _decompose_rule(
        self,
        rule_id: str,
        rule_name: str,
        definition: str,
        entities_dict: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        low = definition.lower()
        
        if any(c in low for c in ["currency", "usd", "fx rate", "exchange rate", "conversion"]):
            results.append({
                "temp_key": f"{rule_id}_currency_conversion",
                "name": "Currency Code & Exchange Rate",
                "description": f"ISO currency identifier and exchange rate required by business rule {rule_id} ({rule_name}).",
                "business_entity": "Financial Domain",
                "data_elements": ["Currency Code", "Exchange Rate", "Conversion Date"],
                "concept_type": "ATTRIBUTE",
                "is_measure": False,
                "is_historical": True,
                "historical_requirement": "Daily FX rate history for financial conversion",
                "required_grain": "One row per currency per calendar day",
                "related_requirements": [],
                "related_rules": [rule_id],
                "evidence_classification": "EXPLICIT",
                "provenance": "BRD_DERIVED",
                "confidence": "HIGH"
            })

        return results

    def _merge_candidate_drs(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        merged_map = {}

        for c in candidates:
            norm_name = re.sub(r'[^a-z0-9]', '', c["name"].lower())
            if not norm_name:
                norm_name = "generaldata"

            if norm_name in merged_map:
                existing = merged_map[norm_name]
                for req_id in c["related_requirements"]:
                    if req_id and req_id not in existing["related_requirements"]:
                        existing["related_requirements"].append(req_id)
                for r_id in c["related_rules"]:
                    if r_id and r_id not in existing["related_rules"]:
                        existing["related_rules"].append(r_id)
                for elem in c["data_elements"]:
                    if elem and elem not in existing["data_elements"]:
                        existing["data_elements"].append(elem)
                if c["is_historical"]:
                    existing["is_historical"] = True
                    if not existing["historical_requirement"] and c["historical_requirement"]:
                        existing["historical_requirement"] = c["historical_requirement"]
            else:
                merged_map[norm_name] = c

        return list(merged_map.values())

    # =========================================================================
    # 3. STABILIZE DR-xxx NUMBERING
    # =========================================================================
    def _stabilize_dr_numbering(self, derived_drs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        existing_by_name = {}
        max_dr_num = 0

        for edr in self.existing_drs:
            dr_id = edr.get("dr_id") or ""
            match = re.match(r'DR-(\d+)', dr_id)
            if match:
                num = int(match.group(1))
                if num > max_dr_num:
                    max_dr_num = num
            norm_name = re.sub(r'[^a-z0-9]', '', (edr.get("name") or "").lower())
            if norm_name:
                existing_by_name[norm_name] = edr

        final_list = []
        used_ids = set()

        for norm_name, edr in existing_by_name.items():
            dr_id = edr.get("dr_id")
            used_ids.add(dr_id)

        current_counter = max_dr_num + 1

        for d in derived_drs:
            norm_name = re.sub(r'[^a-z0-9]', '', d["name"].lower())
            if norm_name in existing_by_name:
                matched = existing_by_name[norm_name]
                d["dr_id"] = matched.get("dr_id")
                d["version"] = matched.get("version", 1)
                d["provenance"] = matched.get("provenance", d["provenance"])
                d["assessment_status"] = matched.get("assessment_status", "COMPLETED")
                if matched.get("data_elements"):
                    for elem in matched.get("data_elements", []):
                        if elem not in d["data_elements"]:
                            d["data_elements"].append(elem)
            else:
                d["dr_id"] = f"DR-{current_counter:03d}"
                d["version"] = 1
                current_counter += 1

            final_list.append(d)

        for edr in self.existing_drs:
            if edr.get("provenance") == "USER_PROVIDED":
                if not any(f["dr_id"] == edr.get("dr_id") for f in final_list):
                    final_list.append(edr)

        def get_dr_sort_key(item):
            match = re.match(r'DR-(\d+)', item.get("dr_id", ""))
            return int(match.group(1)) if match else 9999

        final_list.sort(key=get_dr_sort_key)
        return final_list

    # =========================================================================
    # 4. SOURCE FEASIBILITY & PROFILE EVALUATION
    # =========================================================================
    def _evaluate_source_feasibility(self, data_reqs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        tables = self.source_context.get("tables", [])
        columns = self.source_context.get("columns", [])
        profiles = self.source_profiles or []

        if not tables and not columns and not profiles:
            for dr in data_reqs:
                dr["source_mapping"] = None
                dr["source_feasibility"] = "UNKNOWN"
                dr["source_grain"] = "Source system not yet connected"
            return data_reqs

        for dr in data_reqs:
            dr_name = dr["name"].lower()
            dr_type = dr.get("concept_type", "ATTRIBUTE")
            is_historical = dr.get("is_historical", False)

            best_col = None
            best_tbl = None
            best_profile = None
            best_score = 0

            for col in columns:
                c_name = col.get("column_name", "").lower()
                t_name = col.get("table_name", "").lower()
                c_type = (col.get("data_type") or "").lower()

                score = self._score_column_match(dr_name, c_name, dr_type, c_type)
                if score > best_score:
                    best_score = score
                    best_col = col
                    best_tbl = t_name
                    best_profile = next(
                        (p for p in profiles if p.get("table_name", "").lower() == t_name and p.get("column_name", "").lower() == c_name),
                        None
                    )

            if best_col and best_score >= 50:
                null_pct = best_profile.get("null_percentage", 0.0) if best_profile else 0.0
                cardinality = best_profile.get("distinct_count", 0) if best_profile else 100

                feasibility = "SUPPORTED"
                limitation_notes = []

                if null_pct > 25.0:
                    feasibility = "PARTIALLY_SUPPORTED"
                    limitation_notes.append(f"High null percentage in source ({null_pct:.1f}%)")

                if is_historical:
                    has_date_in_table = any(
                        c.get("table_name", "").lower() == best_tbl and any(d in (c.get("data_type") or "").lower() for d in ["date", "timestamp"])
                        for c in columns
                    )
                    if not has_date_in_table:
                        feasibility = "PARTIALLY_SUPPORTED"
                        limitation_notes.append("Source table does not contain explicit effective/temporal tracking columns")

                dr["source_mapping"] = {
                    "source_table": best_tbl,
                    "source_column": best_col.get("column_name"),
                    "data_type": best_col.get("data_type"),
                    "null_percentage": null_pct,
                    "distinct_count": cardinality,
                    "limitations": limitation_notes
                }
                dr["source_feasibility"] = feasibility
                dr["source_grain"] = f"One row per record in source table '{best_tbl}'"
            else:
                dr["source_mapping"] = None
                dr["source_feasibility"] = "NOT_SUPPORTED"
                dr["source_grain"] = "Not present in connected source schema"

        return data_reqs

    def _score_column_match(self, dr_name: str, col_name: str, dr_type: str, col_data_type: str) -> int:
        norm_dr = re.sub(r'[^a-z0-9]', '', dr_name.lower())
        norm_col = re.sub(r'[^a-z0-9]', '', col_name.lower())

        if norm_dr == norm_col:
            return 100

        dr_words = set(re.findall(r'[a-z0-9]+', dr_name.lower()))
        col_words = set(re.findall(r'[a-z0-9]+', col_name.lower()))

        if dr_words and dr_words == col_words:
            return 95

        if "discount" in dr_words:
            if "discount" in col_words or "discount" in norm_col:
                return 90
            else:
                return 0

        if "revenue" in dr_words or "sales" in dr_words:
            if "discount" in col_words:
                return 0
            if any(w in col_words for w in ["amount", "revenue", "sales", "total", "fare"]):
                return 85

        if "quantity" in dr_words:
            if any(w in col_words for w in ["qty", "units", "quantity", "count"]):
                return 90

        if "region" in dr_words:
            if any(w in col_words for w in ["region", "regionname", "regionid", "territory"]):
                return 90

        if "country" in dr_words:
            if any(w in col_words for w in ["country", "countryname", "countrycode", "nation"]):
                return 90

        if "date" in dr_words or "time" in dr_words:
            if any(w in col_words for w in ["date", "time", "timestamp", "createdat", "orderdate"]):
                return 90

        common = dr_words.intersection(col_words)
        if common and len(common) >= 1:
            return 60

        if norm_dr in norm_col or norm_col in norm_dr:
            if len(norm_dr) >= 4 and len(norm_col) >= 4:
                return 50

        return 0

    # =========================================================================
    # 5. DOMAIN SUMMARIES
    # =========================================================================
    def _extract_business_measures(self, drs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        measures = []
        for dr in drs:
            if dr.get("is_measure") or dr.get("concept_type") == "MEASURE":
                measures.append({
                    "dr_id": dr.get("dr_id"),
                    "measure_name": dr.get("name"),
                    "business_entity": dr.get("business_entity"),
                    "description": dr.get("description"),
                    "aggregation_type": "SUM" if any(a in dr.get("name", "").lower() for a in ["amount", "total", "revenue", "qty", "quantity", "cost", "fee"]) else "COUNT",
                    "unit": "CURRENCY" if any(c in dr.get("name", "").lower() for c in ["amount", "revenue", "price", "cost", "fee", "tax", "discount", "fare"]) else "UNITS",
                    "source_support": dr.get("source_feasibility"),
                    "related_requirements": dr.get("related_requirements", [])
                })
        return measures

    def _extract_transactions_and_events(self, drs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        events = []
        for dr in drs:
            if dr.get("concept_type") in ["EVENT", "DATE_TIME"] or any(e in dr.get("name", "").lower() for e in ["order", "sales", "transaction", "payment", "booking", "flight"]):
                events.append({
                    "dr_id": dr.get("dr_id"),
                    "event_name": dr.get("name"),
                    "business_entity": dr.get("business_entity"),
                    "description": dr.get("description"),
                    "event_granularity": dr.get("required_grain"),
                    "source_support": dr.get("source_feasibility"),
                    "related_requirements": dr.get("related_requirements", [])
                })
        return events

    def _extract_required_relationships(self, drs: List[Dict[str, Any]], entities_dict: Dict[str, Any]) -> List[Dict[str, Any]]:
        relationships = []
        entity_names = [e["entity_name"] for e in entities_dict.values()]

        for req in self.requirements:
            req_id = req.get("requirement_id")
            stmt = (req.get("requirement_statement") or "").lower()

            matched_in_req = [e for e in entity_names if e.lower() in stmt]
            if len(matched_in_req) >= 2:
                for i in range(len(matched_in_req) - 1):
                    from_ent = matched_in_req[i]
                    to_ent = matched_in_req[i + 1]
                    rel_key = f"{from_ent}->{to_ent}"
                    if not any(r["relationship_key"] == rel_key for r in relationships):
                        relationships.append({
                            "relationship_key": rel_key,
                            "from_entity": from_ent,
                            "to_entity": to_ent,
                            "cardinality": "1:N",
                            "provenance": "INFERRED",
                            "related_requirement": req_id,
                            "description": f"Relationship between {from_ent} and {to_ent} established by {req_id}."
                        })

        return relationships

    def _extract_granularity_summary(self, drs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        grain_map = {}
        for dr in drs:
            grain = dr.get("required_grain") or "One row per transaction"
            ent = dr.get("business_entity") or "Entity"
            if ent not in grain_map:
                grain_map[ent] = {
                    "business_entity": ent,
                    "required_grain": grain,
                    "source_grain": dr.get("source_grain") or "Unspecified",
                    "grain_alignment": "ALIGNED" if dr.get("source_feasibility") == "SUPPORTED" else "POTENTIAL_MISALIGNMENT",
                    "supporting_drs": [dr.get("dr_id")]
                }
            else:
                if dr.get("dr_id") not in grain_map[ent]["supporting_drs"]:
                    grain_map[ent]["supporting_drs"].append(dr.get("dr_id"))

        return list(grain_map.values())

    def _extract_historical_summary(self, drs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        hist_list = []
        for dr in drs:
            if dr.get("is_historical") or dr.get("historical_requirement"):
                hist_list.append({
                    "dr_id": dr.get("dr_id"),
                    "name": dr.get("name"),
                    "business_entity": dr.get("business_entity"),
                    "historical_requirement": dr.get("historical_requirement") or "Historical tracking required",
                    "source_support": dr.get("source_feasibility")
                })
        return hist_list

    # =========================================================================
    # 6. FINDINGS GENERATION
    # =========================================================================
    def _generate_findings(
        self,
        drs: List[Dict[str, Any]],
        measures: List[Dict[str, Any]],
        grain_summary: List[Dict[str, Any]],
        history_summary: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        findings = []
        f_idx = 1

        for dr in drs:
            if dr.get("source_feasibility") == "NOT_SUPPORTED":
                findings.append({
                    "finding_id": f"DR-FIND-{f_idx:03d}",
                    "dr_id": dr.get("dr_id"),
                    "related_requirements": dr.get("related_requirements", []),
                    "finding_type": "SOURCE_LIMITATION",
                    "severity": "HIGH",
                    "finding_statement": f"Data requirement '{dr.get('name')}' ({dr.get('dr_id')}) is required by {', '.join(dr.get('related_requirements', [])) or 'business'} but cannot be supported by connected source tables.",
                    "evidence_classification": "MISSING",
                    "source_feasibility": "NOT_SUPPORTED",
                    "clarification_question": f"Is '{dr.get('name')}' available in another source system or will it be calculated / integrated downstream?",
                    "recommended_interpretation": f"Confirm whether '{dr.get('name')}' will be provided via external file feed or calculated in ETL/ELT pipeline.",
                    "status": "CLARIFICATION_REQUIRED"
                })
                f_idx += 1

            elif dr.get("source_feasibility") == "PARTIALLY_SUPPORTED":
                limitations = dr.get("source_mapping", {}).get("limitations", [])
                findings.append({
                    "finding_id": f"DR-FIND-{f_idx:03d}",
                    "dr_id": dr.get("dr_id"),
                    "related_requirements": dr.get("related_requirements", []),
                    "finding_type": "SOURCE_LIMITATION",
                    "severity": "MEDIUM",
                    "finding_statement": f"Data requirement '{dr.get('name')}' ({dr.get('dr_id')}) is partially supported with source limitations: {'; '.join(limitations)}.",
                    "evidence_classification": "INSUFFICIENT",
                    "source_feasibility": "PARTIALLY_SUPPORTED",
                    "clarification_question": f"How should the solution handle source limitations for '{dr.get('name')}'?",
                    "recommended_interpretation": "Accept partial source coverage with imputation or filter out records with invalid profile metrics.",
                    "status": "CLARIFICATION_REQUIRED"
                })
                f_idx += 1

        for dr in drs:
            if dr.get("evidence_classification") == "INFERRED" and dr.get("provenance") == "BRD_DERIVED":
                findings.append({
                    "finding_id": f"DR-FIND-{f_idx:03d}",
                    "dr_id": dr.get("dr_id"),
                    "related_requirements": dr.get("related_requirements", []),
                    "finding_type": "INFERRED_REQUIREMENT",
                    "severity": "LOW",
                    "finding_statement": f"Data requirement '{dr.get('name')}' ({dr.get('dr_id')}) was inferred from requirement context and requires business confirmation.",
                    "evidence_classification": "INFERRED",
                    "source_feasibility": dr.get("source_feasibility", "UNKNOWN"),
                    "clarification_question": f"Please confirm if '{dr.get('name')}' is an explicit business requirement for {', '.join(dr.get('related_requirements', []))}.",
                    "recommended_interpretation": f"Include '{dr.get('name')}' as a validated data requirement.",
                    "status": "DETECTED"
                })
                f_idx += 1

        for m in measures:
            if not m.get("aggregation_type"):
                findings.append({
                    "finding_id": f"DR-FIND-{f_idx:03d}",
                    "dr_id": m.get("dr_id"),
                    "related_requirements": m.get("related_requirements", []),
                    "finding_type": "UNDEFINED_MEASURE",
                    "severity": "MEDIUM",
                    "finding_statement": f"Calculation logic and default aggregation for measure '{m.get('measure_name')}' is undefined.",
                    "evidence_classification": "AMBIGUOUS",
                    "source_feasibility": m.get("source_support", "UNKNOWN"),
                    "clarification_question": f"What is the mathematical definition and aggregation rule for '{m.get('measure_name')}'?",
                    "recommended_interpretation": f"Use standard additive aggregation (SUM) for '{m.get('measure_name')}'.",
                    "status": "CLARIFICATION_REQUIRED"
                })
                f_idx += 1

        return findings

    # =========================================================================
    # 7. APPLY DECISIONS & CLARIFICATIONS
    # =========================================================================
    def _apply_decisions(
        self,
        drs: List[Dict[str, Any]],
        findings: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        if not self.existing_decisions:
            return drs, findings

        decision_map = {d["finding_id"]: d for d in self.existing_decisions if d.get("status") == "APPROVED"}

        for f in findings:
            f_id = f["finding_id"]
            if f_id in decision_map:
                dec = decision_map[f_id]
                f["status"] = "APPROVED"
                f["user_clarification"] = dec.get("user_clarification")
                f["interpreted_decision"] = dec.get("interpreted_decision")
                f["decision_type"] = dec.get("decision_type", "CORRECTION")

                dr_id = f.get("dr_id")
                matched_dr = next((d for d in drs if d.get("dr_id") == dr_id), None)
                if matched_dr:
                    matched_dr["assessment_status"] = "COMPLETED"
                    matched_dr["evidence_classification"] = "EXPLICIT"
                    matched_dr["provenance"] = "USER_CLARIFIED"

        return drs, findings

    # =========================================================================
    # 8. PHASE STATUS & LOCK READINESS
    # =========================================================================
    def _compute_phase_status(
        self,
        drs: List[Dict[str, Any]],
        findings: List[Dict[str, Any]]
    ) -> Tuple[str, int, int]:
        unresolved_critical = [
            f for f in findings 
            if f.get("status") in ["DETECTED", "CLARIFICATION_REQUIRED", "UNDER_REVIEW"] and f.get("severity") in ["HIGH", "MEDIUM"]
        ]

        total_findings = len(findings)
        approved_findings = len([f for f in findings if f.get("status") == "APPROVED"])
        total_drs = len(drs)
        completed_drs = len([d for d in drs if d.get("assessment_status") == "COMPLETED"])

        dr_ratio = (completed_drs / total_drs) if total_drs > 0 else 1.0
        findings_ratio = (approved_findings / total_findings) if total_findings > 0 else 1.0
        readiness_score = int(round((dr_ratio * 0.6 + findings_ratio * 0.4) * 100))

        if len(unresolved_critical) > 0:
            phase_status = "DECISION_REQUIRED"
        elif readiness_score >= 80:
            phase_status = "READY_FOR_APPROVAL"
        else:
            phase_status = "IN_PROGRESS"

        return phase_status, readiness_score, len(unresolved_critical)

    def _summarize_source_feasibility(self, drs: List[Dict[str, Any]]) -> Dict[str, Any]:
        counts = {"SUPPORTED": 0, "PARTIALLY_SUPPORTED": 0, "NOT_SUPPORTED": 0, "UNKNOWN": 0}
        for dr in drs:
            feas = dr.get("source_feasibility", "UNKNOWN")
            counts[feas] = counts.get(feas, 0) + 1
        return counts

    def _compute_downstream_impacts(self, drs: List[Dict[str, Any]], findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        has_unsupported = any(d.get("source_feasibility") == "NOT_SUPPORTED" for d in drs)
        has_unresolved = any(f.get("status") != "APPROVED" for f in findings)
        return {
            "source_system_analysis": "REASSESSMENT_SUGGESTED" if has_unsupported else "ALIGNED",
            "source_data_profiling": "REASSESSMENT_SUGGESTED" if has_unsupported else "ALIGNED",
            "conceptual_data_model": "REVALIDATION_REQUIRED" if has_unresolved else "READY",
            "logical_data_model": "REVALIDATION_REQUIRED" if has_unresolved else "READY",
            "physical_data_model": "REVALIDATION_REQUIRED" if has_unresolved else "READY",
            "source_to_target_mapping": "DEPENDENT_ON_MODEL_ALIGNMENT",
            "project_readiness": "BLOCKED" if has_unresolved else "UNBLOCKED"
        }
