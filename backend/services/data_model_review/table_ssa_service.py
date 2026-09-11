"""
BlueprintIQ Table-Level Source System Analysis (SSA) Service
Implements the 8 authoritative Table-Level SSA checks:
1. Table Classification (MASTER, TRANSACTION, REFERENCE)
2. Primary Key
3. Foreign Keys
4. Unique Keys (Non-PK only)
5. Key Dimensions
6. Key Metrics
7. Historical Records
8. Granularity

Provides an LLM-ready service interface contract:
Input: Table metadata, column metadata, profiling results, FK/PK evidence, descriptions, business context.
Output: Standardized recommendation dictionary with evidence, confidence, and ambiguity flags.
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger("blueprintiq.table_ssa")

class TableClassificationService:
    """
    LLM-Ready Table Classification Engine.
    Evaluates evidence against Knowledge Base standards:
    - backend/BlueprintIQ_Knowledge_Base/data_modeling/dimensional_modeling.md
    - backend/BlueprintIQ_Knowledge_Base/data_modeling/source_system_analysis.md
    """

    @staticmethod
    def classify_table(
        table_meta: Dict[str, Any],
        columns_profile: List[Dict[str, Any]],
        relationships: List[Dict[str, Any]],
        business_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        table_name = table_meta.get("table_name", "")
        row_count = table_meta.get("row_count", 0)
        pks = table_meta.get("primary_keys", [])
        fks = table_meta.get("foreign_keys", [])
        
        # Inbound foreign keys (tables that reference this table)
        inbound_fks = [
            r for r in relationships 
            if r.get("to_table") == table_name and r.get("from_table") != table_name
        ]
        # Outbound foreign keys (this table references other tables)
        outbound_fks = fks

        # Assess column characteristics
        has_dates = False
        date_cols = []
        fact_measure_cols = []
        numeric_attr_cols = []
        descriptor_cols = []
        code_cols = []

        for col in columns_profile:
            c_name = col.get("column_name", "").lower()
            dt = (col.get("data_type") or "").lower()
            cat = col.get("type_category") or ""
            
            if any(d in dt for d in ["date", "time", "timestamp"]) or any(d in c_name for d in ["_date", "_at", "_time", "timestamp"]):
                has_dates = True
                date_cols.append(col.get("column_name"))

            # Quantitative Fact Measures vs Numerical Entity Attributes
            if cat == "INTEGER" or any(n in dt for n in ["numeric", "decimal", "float", "double", "real"]):
                if not (c_name.endswith("_id") or c_name.endswith("_code") or c_name == "id" or c_name in [p.lower() for p in pks]):
                    if any(m in c_name for m in ["amount", "qty", "quantity", "total", "tax", "discount", "cost", "price", "revenue", "fee", "balance", "sales", "units", "line_total"]):
                        fact_measure_cols.append(col.get("column_name"))
                    else:
                        numeric_attr_cols.append(col.get("column_name"))
            
            # Descriptors check
            if cat == "TEXT" or "char" in dt or "text" in dt:
                if any(k in c_name for k in ["code", "status", "type", "category"]):
                    code_cols.append(col.get("column_name"))
                else:
                    descriptor_cols.append(col.get("column_name"))

        evidence = []
        alternatives = []
        confidence = "HIGH"
        ambiguity = False
        reasoning_ref = "KB: dimensional_modeling.md (Section 3-4), source_system_analysis.md (Section 3)"

        # Classification Heuristics based on Knowledge Base criteria:
        # Reference Table: Low row count (< 1000), dominated by code/description, no transaction fact metrics, heavily referenced inbound
        is_small_table = row_count < 500
        has_code_desc = len(code_cols) >= 1 and len(descriptor_cols) <= 3 and len(fact_measure_cols) == 0
        has_inbound = len(inbound_fks) >= 1
        has_outbound = len(outbound_fks) >= 1

        if is_small_table and has_code_desc and len(outbound_fks) == 0 and not has_dates and len(fact_measure_cols) == 0:
            classification = "REFERENCE"
            evidence.append(f"Small table cardinality ({row_count} rows) with code/description structure: {', '.join(code_cols[:3])}.")
            evidence.append("No outbound transactional foreign keys or quantitative fact measures.")
            if has_inbound:
                evidence.append(f"Referenced by {len(inbound_fks)} other table(s) as a lookup domain.")
        elif len(descriptor_cols) >= 2 or (len(descriptor_cols) >= 1 and len(fact_measure_cols) == 0 and not has_dates):
            classification = "MASTER"
            evidence.append(f"Contains core entity descriptive attributes: {', '.join(descriptor_cols[:4])}.")
            if has_inbound:
                evidence.append(f"Referenced by {len(inbound_fks)} downstream transaction/operational table(s).")
            if numeric_attr_cols:
                evidence.append(f"Contains entity numerical attributes: {', '.join(numeric_attr_cols[:2])}.")
            if has_dates and len(outbound_fks) >= 2:
                alternatives.append("TRANSACTION")
                ambiguity = True
                confidence = "MEDIUM"
                evidence.append("Ambiguity: Table has multiple foreign keys and date attributes.")
        elif len(fact_measure_cols) >= 1 or any(t in table_name.lower() for t in ["item", "line", "detail", "trans", "order", "fact", "sales", "invoice", "payment"]):
            classification = "TRANSACTION"
            evidence.append(f"Contains quantitative business fact metrics: {', '.join(fact_measure_cols[:4]) if fact_measure_cols else 'Transaction event entity'}.")
            if date_cols:
                evidence.append(f"Contains transaction timestamp/date attributes: {', '.join(date_cols[:3])}.")
            if outbound_fks:
                evidence.append(f"References {len(outbound_fks)} parent entity/dimension table(s).")
            if has_inbound and len(inbound_fks) > 2:
                alternatives.append("MASTER")
                ambiguity = True
                confidence = "MEDIUM"
                evidence.append("Ambiguity: Table is also referenced as a parent by downstream entities.")
        else:
            # Ambiguous default based on available evidence
            if has_dates or len(outbound_fks) >= 1:
                classification = "TRANSACTION"
                alternatives.append("MASTER")
            else:
                classification = "MASTER"
                alternatives.append("REFERENCE")
            ambiguity = True
            confidence = "LOW"
            evidence.append(f"Insufficient distinguishing characteristics ({len(fact_measure_cols)} fact measures, {len(descriptor_cols)} descriptors, {row_count} rows).")

        return {
            "recommended_classification": classification,
            "evidence": evidence,
            "confidence": confidence,
            "ambiguity": ambiguity,
            "alternative_classifications": alternatives,
            "reasoning_reference": reasoning_ref,
            "status": "DECISION_REQUIRED" if ambiguity else "RECOMMENDED"
        }


class TableLevelSSAService:
    """
    Executes the 8 authoritative Table-Level Source System Analysis checks for a given table.
    """

    @classmethod
    def analyze_table(
        cls,
        table_meta: Dict[str, Any],
        columns_profile: List[Dict[str, Any]],
        all_relationships: List[Dict[str, Any]],
        business_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        table_name = table_meta.get("table_name", "")
        schema_name = table_meta.get("schema_name", "public")
        row_count = table_meta.get("row_count", 0)
        pks = table_meta.get("primary_keys", [])
        fks = table_meta.get("foreign_keys", [])
        unique_constraints = table_meta.get("unique_constraints", [])

        # 1. Table Classification
        classification_res = TableClassificationService.classify_table(
            table_meta=table_meta,
            columns_profile=columns_profile,
            relationships=all_relationships,
            business_context=business_context
        )

        # 2. Primary Key Check
        pk_check = cls._check_primary_key(table_name, pks, columns_profile, row_count)

        # 3. Foreign Key Check
        fk_check = cls._check_foreign_keys(table_name, fks, columns_profile)

        # 4. Unique Key Check (Authoritative vs Candidate vs Conflicting)
        unique_check = cls._check_unique_keys(
            table_name=table_name,
            pks=pks,
            fks=fks,
            unique_constraints=unique_constraints,
            columns_profile=columns_profile,
            row_count=row_count,
            business_context=business_context
        )

        # 5. Key Dimensions Check
        dim_check = cls._check_key_dimensions(columns_profile, pks, fks)

        # 6. Key Metrics Check
        metric_check = cls._check_key_metrics(columns_profile, pks, fks)

        # 7. Historical Records Check
        history_check = cls._check_historical_records(columns_profile, row_count, pks)

        # 8. Granularity Check
        grain_check = cls._check_granularity(
            table_name=table_name,
            classification=classification_res["recommended_classification"],
            pks=pks,
            fks=fks,
            columns_profile=columns_profile,
            row_count=row_count
        )

        # Overall Status
        has_decision_required = (
            classification_res.get("status") == "DECISION_REQUIRED"
            or pk_check.get("decision_required", False)
            or any(u.get("decision_required", False) for u in unique_check)
            or history_check.get("decision_required", False)
            or grain_check.get("decision_required", False)
        )

        overall_status = "DECISION_REQUIRED" if has_decision_required else "READY_FOR_APPROVAL"

        authoritative_uks = [u for u in unique_check if u.get("key_type") == "AUTHORITATIVE"]
        candidate_uks = [u for u in unique_check if u.get("key_type") == "CANDIDATE"]
        conflicting_uks = [u for u in unique_check if u.get("key_type") == "CONFLICTING"]

        return {
            "table_name": table_name,
            "schema_name": schema_name,
            "row_count": row_count,
            "columns_count": len(columns_profile),
            "classification": classification_res,
            "primary_key": pk_check,
            "foreign_keys": fk_check,
            "unique_keys": unique_check,
            "authoritative_unique_keys": authoritative_uks,
            "candidate_unique_attributes": candidate_uks,
            "conflicting_unique_keys": conflicting_uks,
            "key_dimensions": dim_check,
            "key_metrics": metric_check,
            "historical_records": history_check,
            "granularity": grain_check,
            "overall_status": overall_status,
            "evidence_provenance": "PROFILED"
        }

    @staticmethod
    def _check_primary_key(
        table_name: str,
        pks: List[str],
        columns_profile: List[Dict[str, Any]],
        row_count: int
    ) -> Dict[str, Any]:
        if not pks:
            return {
                "columns": [],
                "status": "MISSING",
                "evidence": f"No explicit Primary Key constraint defined in database catalog for '{table_name}'.",
                "decision_required": True,
                "clarification_question": f"Which column(s) uniquely identify individual rows in table '{table_name}'?"
            }

        # Validate against profiling evidence
        conflicts = []
        for pk_col in pks:
            col_prof = next((c for c in columns_profile if c.get("column_name") == pk_col), None)
            if col_prof:
                if col_prof.get("null_count", 0) > 0:
                    conflicts.append(f"PK column '{pk_col}' contains {col_prof['null_count']} null values.")
                if row_count > 0 and col_prof.get("distinct_count", 0) < row_count and len(pks) == 1:
                    conflicts.append(f"Single PK column '{pk_col}' has distinct count {col_prof['distinct_count']} < row count {row_count}.")

        if conflicts:
            return {
                "columns": pks,
                "status": "CONFLICTING",
                "evidence": f"Catalog PK defined as ({', '.join(pks)}), but data profiling reveals violations: {'; '.join(conflicts)}",
                "decision_required": True,
                "clarification_question": f"Observed data violates Primary Key uniqueness constraint on '{table_name}'. How should row identity be established?"
            }

        return {
            "columns": pks,
            "status": "OBSERVED",
            "evidence": f"Explicit catalog PRIMARY KEY constraint ({', '.join(pks)}) verified against data profiling (0 nulls, unique).",
            "decision_required": False
        }

    @staticmethod
    def _check_foreign_keys(
        table_name: str,
        fks: List[Dict[str, Any]],
        columns_profile: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        declared_fk_cols = set()

        # Catalog-declared FKs
        for fk in fks:
            col_name = fk.get("column_name")
            declared_fk_cols.add(col_name)
            results.append({
                "column_name": col_name,
                "foreign_table": fk.get("foreign_table"),
                "foreign_column": fk.get("foreign_column"),
                "constraint_name": fk.get("constraint_name"),
                "status": "OBSERVED",
                "evidence": f"Explicit PostgreSQL FOREIGN KEY constraint referencing {fk.get('foreign_table')}.{fk.get('foreign_column')}."
            })

        # Separate Inferred Candidates (never labeled as authoritative FKs)
        for col in columns_profile:
            c_name = col.get("column_name", "")
            if c_name.endswith("_id") and c_name not in declared_fk_cols and not col.get("is_primary_key"):
                inferred_target = c_name[:-3] + "s"  # e.g. customer_id -> customers
                results.append({
                    "column_name": c_name,
                    "foreign_table": inferred_target,
                    "foreign_column": c_name,
                    "status": "INFERRED_CANDIDATE",
                    "evidence": f"Naming pattern suggests relationship to '{inferred_target}', but no formal constraint exists in catalog."
                })

        return results

    @staticmethod
    def _check_unique_keys(
        table_name: str,
        pks: List[str],
        fks: List[Dict[str, Any]],
        unique_constraints: List[Dict[str, Any]],
        columns_profile: List[Dict[str, Any]],
        row_count: int,
        business_context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Authoritative Unique Key evaluation:
        1. AUTHORITATIVE UNIQUE KEY:
           - Explicit database UNIQUE constraint/index from catalog, OR
           - Explicit documented business unique-key evidence.
           - Validated against data profiling.
        2. CANDIDATE_UNIQUE / OBSERVED_UNIQUE:
           - Column demonstrates 100% distinct profiling (distinct_count == record_count, null_count == 0)
             but has NO database UNIQUE constraint or documented unique-key declaration.
           - MUST NOT be classified as an authoritative Unique Key.
        3. PRIMARY KEY:
           - Excluded (never reported as a separate Unique Key).
        4. CONFLICTING UNIQUE KEY:
           - Database UNIQUE constraint or documented unique key violated by duplicates in data.
           - Flagged as CONFLICTING with decision_required = True.
        """
        unique_keys = []
        pk_set = set(pks)
        fk_set = {f.get("column_name") for f in fks}

        # Track columns covered by catalog UNIQUE constraints
        constrained_cols = set()
        
        # 1. Evaluate Catalog-declared Non-PK UNIQUE constraints
        for uc in unique_constraints:
            u_cols = uc.get("columns", [])
            constraint_name = uc.get("constraint_name", "")
            # Skip if this constraint is the Primary Key
            if set(u_cols) == pk_set:
                continue

            for c in u_cols:
                constrained_cols.add(c)

            # Check profiling for violation
            conflicts = []
            for c_name in u_cols:
                col_prof = next((p for p in columns_profile if p.get("column_name") == c_name), None)
                if col_prof:
                    null_cnt = col_prof.get("null_count", 0)
                    distinct_cnt = col_prof.get("distinct_count", 0)
                    if null_cnt > 0:
                        conflicts.append(f"Column '{c_name}' contains {null_cnt} null values")
                    if row_count > 1 and distinct_cnt < row_count and len(u_cols) == 1:
                        conflicts.append(f"Column '{c_name}' contains duplicate values ({distinct_cnt} distinct / {row_count} rows)")

            if conflicts:
                unique_keys.append({
                    "column_name": ", ".join(u_cols),
                    "columns": u_cols,
                    "constraint_name": constraint_name,
                    "key_type": "CONFLICTING",
                    "status": "CONFLICTING_UNIQUE",
                    "evidence_provenance": "CONFLICTING",
                    "evidence": f"PostgreSQL catalog UNIQUE constraint '{constraint_name}' ({', '.join(u_cols)}) violated by data profiling: {'; '.join(conflicts)}.",
                    "decision_required": True,
                    "clarification_question": f"Catalog UNIQUE constraint '{constraint_name}' on table '{table_name}' has duplicate data. How should key uniqueness be enforced?"
                })
            else:
                unique_keys.append({
                    "column_name": ", ".join(u_cols),
                    "columns": u_cols,
                    "constraint_name": constraint_name,
                    "key_type": "AUTHORITATIVE",
                    "status": "AUTHORITATIVE_UNIQUE_KEY",
                    "evidence_provenance": "OBSERVED",
                    "evidence": f"Explicit PostgreSQL catalog UNIQUE constraint '{constraint_name}' ({', '.join(u_cols)}) verified against data profiling (0 nulls, 100% distinct).",
                    "decision_required": False
                })

        # 2. Evaluate Documented Unique Keys (from business_context if provided)
        doc_unique_cols = set()
        if business_context and "documented_unique_keys" in business_context:
            for doc_uk in business_context["documented_unique_keys"]:
                if doc_uk.get("table_name") == table_name:
                    d_cols = doc_uk.get("columns", [doc_uk.get("column_name")])
                    for dc in d_cols:
                        doc_unique_cols.add(dc)
                    if not any(dc in constrained_cols or dc in pk_set for dc in d_cols):
                        has_dup = False
                        for dc in d_cols:
                            col_prof = next((p for p in columns_profile if p.get("column_name") == dc), None)
                            if col_prof and row_count > 1 and col_prof.get("distinct_count", 0) < row_count and len(d_cols) == 1:
                                has_dup = True
                        if has_dup:
                            unique_keys.append({
                                "column_name": ", ".join(d_cols),
                                "columns": d_cols,
                                "key_type": "CONFLICTING",
                                "status": "CONFLICTING_UNIQUE",
                                "evidence_provenance": "CONFLICTING",
                                "evidence": f"Documented business unique key ({', '.join(d_cols)}) is contradicted by observed duplicate values in dataset.",
                                "decision_required": True,
                                "clarification_question": f"Is ({', '.join(d_cols)}) intended to be strictly unique despite observed duplicates?"
                            })
                        else:
                            unique_keys.append({
                                "column_name": ", ".join(d_cols),
                                "columns": d_cols,
                                "key_type": "AUTHORITATIVE",
                                "status": "DOCUMENTED_UNIQUE_KEY",
                                "evidence_provenance": "DOCUMENTED",
                                "evidence": f"Documented business unique key ({', '.join(d_cols)}) verified against data profiling.",
                                "decision_required": False
                            })

        # 3. Evaluate Unconstrained Columns -> OBSERVED_UNIQUE / CANDIDATE_UNIQUE only
        for col in columns_profile:
            c_name = col.get("column_name", "")
            # Primary keys, Foreign keys, Catalog UNIQUE constraints, and Documented UNIQUE keys are excluded from candidate profiling
            if c_name in pk_set or c_name in fk_set or c_name in constrained_cols or c_name in doc_unique_cols:
                continue

            null_cnt = col.get("null_count", 0)
            distinct_cnt = col.get("distinct_count", 0)

            # Unconstrained column happens to have 100% distinct values in the sample
            if row_count > 1 and distinct_cnt == row_count and null_cnt == 0:
                unique_keys.append({
                    "column_name": c_name,
                    "columns": [c_name],
                    "key_type": "CANDIDATE",
                    "status": "CANDIDATE_UNIQUE",
                    "evidence_provenance": "PROFILED",
                    "evidence": f"Demonstrates 100% uniqueness in current dataset sample ({distinct_cnt}/{row_count} distinct rows, 0 nulls), but lacks an authoritative catalog UNIQUE constraint or documented business key declaration.",
                    "decision_required": False
                })

        return unique_keys

    @staticmethod
    def _check_key_dimensions(
        columns_profile: List[Dict[str, Any]],
        pks: List[str],
        fks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        dimensions = []
        fk_col_names = {f.get("column_name") for f in fks}

        for col in columns_profile:
            c_name = col.get("column_name", "")
            dt = (col.get("data_type") or "").lower()
            cat = col.get("type_category", "")

            # Identify key dimensions: Entity descriptors, status codes, categorizations, business dates, foreign keys
            is_pk = c_name in pks
            is_fk = c_name in fk_col_names
            is_text = cat == "TEXT" or "char" in dt or "text" in dt
            is_date = any(d in dt for d in ["date", "time", "timestamp"]) or any(d in c_name.lower() for d in ["_date", "_at"])

            if (is_text or is_date or is_fk) and not (is_pk and len(pks) == 1 and c_name == "id"):
                role = "FOREIGN_KEY_DIMENSION" if is_fk else ("TEMPORAL_DIMENSION" if is_date else "DESCRIPTIVE_ATTRIBUTE")
                dimensions.append({
                    "column_name": c_name,
                    "data_type": col.get("data_type"),
                    "role": role,
                    "distinct_count": col.get("distinct_count"),
                    "null_percentage": col.get("null_percentage"),
                    "evidence": f"{role.replace('_', ' ').title()} supported by data type '{col.get('data_type')}' and {col.get('distinct_count', '-')} distinct values."
                })

        return dimensions

    @staticmethod
    def _check_key_metrics(
        columns_profile: List[Dict[str, Any]],
        pks: List[str],
        fks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        metrics = []
        fk_col_names = {f.get("column_name") for f in fks}
        pk_set = set(pks)

        for col in columns_profile:
            c_name = col.get("column_name", "")
            dt = (col.get("data_type") or "").lower()
            cat = col.get("type_category", "")

            if cat == "INTEGER" or any(n in dt for n in ["numeric", "decimal", "float", "double", "real"]):
                # Filter out surrogate keys, technical IDs, zip codes, phone numbers
                lower_name = c_name.lower()
                is_key = c_name in pk_set or c_name in fk_col_names or lower_name.endswith("_id") or lower_name == "id"
                is_technical = any(t in lower_name for t in ["zip", "postal", "phone", "ssn", "code", "seq"])

                if not is_key and not is_technical:
                    metric_type = "ADDITIVE" if any(a in lower_name for a in ["amount", "qty", "quantity", "total", "count", "cost", "price"]) else "NON_ADDITIVE_OR_SEMI_ADDITIVE"
                    metrics.append({
                        "column_name": c_name,
                        "data_type": col.get("data_type"),
                        "metric_type": metric_type,
                        "min_value": col.get("min_value"),
                        "max_value": col.get("max_value"),
                        "evidence": f"Quantitative measure (Range: [{col.get('min_value')} .. {col.get('max_value')}])."
                    })

        return metrics

    @staticmethod
    def _check_historical_records(
        columns_profile: List[Dict[str, Any]],
        row_count: int,
        pks: List[str]
    ) -> Dict[str, Any]:
        has_effective_start = False
        has_effective_end = False
        has_version = False
        has_audit_dates = False

        for col in columns_profile:
            c_name = col.get("column_name", "").lower()
            if any(s in c_name for s in ["effective_start", "valid_from", "start_date", "from_date"]):
                has_effective_start = True
            if any(e in c_name for e in ["effective_end", "valid_to", "end_date", "to_date"]):
                has_effective_end = True
            if any(v in c_name for v in ["version", "version_no", "revision"]):
                has_version = True
            if any(a in c_name for a in ["created_at", "updated_at", "modified_at", "last_modified"]):
                has_audit_dates = True

        if (has_effective_start and has_effective_end) or has_version:
            return {
                "status": "SUPPORTED",
                "pattern": "TEMPORAL_VALIDITY_OR_VERSIONED",
                "evidence": "Table contains explicit effective validity date range or version indicators.",
                "decision_required": False
            }
        elif has_audit_dates:
            return {
                "status": "AMBIGUOUS",
                "pattern": "CURRENT_STATE_WITH_AUDIT_TIMESTAMPS",
                "evidence": "Table contains mutation timestamps (created_at/updated_at), but it is ambiguous whether history is preserved or overwritten in place.",
                "decision_required": True,
                "clarification_question": "Does this table preserve historical change records, or does it update rows in place?"
            }
        else:
            return {
                "status": "NOT_PRESENT",
                "pattern": "CURRENT_STATE_ONLY",
                "evidence": "No validity range, snapshot dates, or versioning attributes observed.",
                "decision_required": False
            }

    @staticmethod
    def _check_granularity(
        table_name: str,
        classification: str,
        pks: List[str],
        fks: List[Dict[str, Any]],
        columns_profile: List[Dict[str, Any]],
        row_count: int
    ) -> Dict[str, Any]:
        if not pks:
            return {
                "statement": f"Undefined grain for '{table_name}'.",
                "confidence": "LOW",
                "status": "AMBIGUOUS",
                "competing_interpretations": [
                    f"One row per natural business entity in '{table_name}'",
                    f"One row per composite transaction event"
                ],
                "evidence": "No explicit Primary Key constraint available to anchor granularity.",
                "decision_required": True,
                "clarification_question": f"What business entity or event does one record in '{table_name}' represent?"
            }

        if len(pks) == 1:
            pk = pks[0]
            if classification == "MASTER":
                return {
                    "statement": f"One row per individual {table_name.rstrip('s')} entity uniquely identified by '{pk}'.",
                    "confidence": "HIGH",
                    "status": "ESTABLISHED",
                    "competing_interpretations": [],
                    "evidence": f"Single column Primary Key '{pk}' on MASTER classification.",
                    "decision_required": False
                }
            elif classification == "REFERENCE":
                return {
                    "statement": f"One row per lookup/reference category identified by '{pk}'.",
                    "confidence": "HIGH",
                    "status": "ESTABLISHED",
                    "competing_interpretations": [],
                    "evidence": f"Lookup domain Primary Key '{pk}'.",
                    "decision_required": False
                }
            elif classification == "TRANSACTION":
                # Check if this is a header or detail transaction
                return {
                    "statement": f"One row per {table_name.rstrip('s')} transaction event identified by '{pk}'.",
                    "confidence": "HIGH",
                    "status": "ESTABLISHED",
                    "competing_interpretations": [
                        f"One row per transaction header",
                        f"One row per transaction line item"
                    ],
                    "evidence": f"Transaction Primary Key '{pk}' with {len(fks)} outbound relationship(s).",
                    "decision_required": False
                }

        # Composite PK
        return {
            "statement": f"One row per combination of ({', '.join(pks)}).",
            "confidence": "HIGH",
            "status": "ESTABLISHED",
            "competing_interpretations": [],
            "evidence": f"Composite Primary Key constraint across columns ({', '.join(pks)}).",
            "decision_required": False
        }
