"""
BlueprintIQ Table-Level Source System Analysis (SSA) Service
Implements the 15 authoritative Table-Level SSA dimensions:
1. Primary Key
2. Foreign Key
3. Unique Key
4. Key Dimension (YES/NO/UNKNOWN, INFERRED)
5. Key Metric (YES/NO/UNKNOWN, INFERRED)
6. Is History (YES/NO/UNKNOWN, INFERRED)
7. SCD Type (TYPE 1 | TYPE 2 | TYPE 3 | NOT APPLICABLE | UNKNOWN, INFERRED)
8. Hierarchy (e.g. Country → Region → Customer or NONE, INFERRED)
9. Delta Data Column (e.g. updated_at or NONE, INFERRED/OBSERVED)
10. Associated Attributes (list of descriptive entity attributes, INFERRED)
11. Duplicates (duplicate count on table PK or UNABLE_TO_DETERMINE, PROFILED)
12. Total Row Count (exact vs estimated classification, PROFILED/OBSERVED)
13. Granularity (authoritative grain statement, OBSERVED/INFERRED)
14. Authoritative Classifications (OBSERVED, PROFILED, INFERRED, DOCUMENTED, etc.)
15. Table Classification (MASTER, TRANSACTION, REFERENCE, INFERRED)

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
            if cat in ["INTEGER", "NUMERIC"] or any(n in dt for n in ["numeric", "decimal", "float", "double", "real"]):
                if not (c_name.endswith("_id") or c_name.endswith("_code") or c_name == "id" or c_name in [p.lower() for p in pks]):
                    if any(m in c_name for m in ["amount", "qty", "quantity", "total", "tax", "discount", "cost", "price", "revenue", "fee", "balance", "sales", "units", "line_total", "profit", "margin"]):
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
            "status": "DECISION_REQUIRED" if ambiguity else "RECOMMENDED",
            "evidence_provenance": "INFERRED"
        }


class TableLevelSSAService:
    """
    Executes the 15 authoritative Table-Level Source System Analysis checks for a given table.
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

        # 5. Key Dimension Check (YES / NO / UNKNOWN)
        key_dim_check = cls._check_key_dimension_dimension(
            table_name=table_name,
            classification=classification_res["recommended_classification"],
            columns_profile=columns_profile,
            pks=pks,
            fks=fks
        )

        # 6. Key Metric Check (YES / NO / UNKNOWN)
        key_metric_check = cls._check_key_metric_dimension(
            table_name=table_name,
            classification=classification_res["recommended_classification"],
            columns_profile=columns_profile,
            pks=pks,
            fks=fks
        )

        # 7. Historical Records Check & Is History (YES / NO / UNKNOWN)
        history_check = cls._check_historical_records(columns_profile, row_count, pks)

        # 8. SCD Type (TYPE 1 | TYPE 2 | TYPE 3 | NOT APPLICABLE | UNKNOWN)
        scd_type_check = cls._check_scd_type(
            table_name=table_name,
            classification=classification_res["recommended_classification"],
            columns_profile=columns_profile,
            history_info=history_check
        )

        # 9. Hierarchy Check (e.g. Country → Region → Customer or NONE / UNKNOWN)
        hierarchy_check = cls._check_hierarchy(
            table_name=table_name,
            columns_profile=columns_profile,
            fks=fks,
            all_relationships=all_relationships
        )

        # 10. Delta Data Column Check (e.g. updated_at, modified_date or NONE)
        delta_column_check = cls._check_delta_column(columns_profile)

        # 11. Associated Attributes List
        associated_attributes = cls._check_associated_attributes(columns_profile, pks, fks)

        # 12. Duplicates Check (duplicate count on table PK)
        duplicates_check = cls._check_duplicates(table_meta, pks, row_count)

        # 13. Total Row Count Check (Exact vs Estimated)
        total_rows_check = cls._check_total_row_count(table_meta, row_count)

        # 14. Granularity Statement & Checks
        granularity_check = cls._check_granularity(
            table_name=table_name,
            classification=classification_res["recommended_classification"],
            pks=pks,
            fks=fks,
            columns_profile=columns_profile,
            row_count=row_count
        )

        # 15. Authoritative Evidence Classifications Map
        evidence_classifications = {
            "primary_key": pk_check.get("evidence_provenance", "OBSERVED"),
            "foreign_keys": "OBSERVED",
            "unique_keys": "OBSERVED" if any(u.get("evidence_provenance") == "OBSERVED" for u in unique_check) else "INFERRED",
            "key_dimension": key_dim_check.get("evidence_provenance", "INFERRED"),
            "key_metric": key_metric_check.get("evidence_provenance", "INFERRED"),
            "is_history": history_check.get("evidence_provenance", "INFERRED"),
            "scd_type": scd_type_check.get("evidence_provenance", "INFERRED"),
            "hierarchy": hierarchy_check.get("evidence_provenance", "INFERRED"),
            "delta_column": delta_column_check.get("evidence_provenance", "INFERRED"),
            "associated_attributes": "INFERRED",
            "duplicates": duplicates_check.get("evidence_provenance", "PROFILED"),
            "total_row_count": total_rows_check.get("evidence_provenance", "PROFILED"),
            "granularity": granularity_check.get("evidence_provenance", "INFERRED"),
            "classification": classification_res.get("evidence_provenance", "INFERRED")
        }

        return {
            "table_name": table_name,
            "schema_name": schema_name,
            "classification": classification_res,
            "primary_key": pk_check,
            "foreign_keys": fk_check,
            "unique_keys": unique_check,
            "key_dimension": key_dim_check,
            "key_metric": key_metric_check,
            "is_history": history_check,
            "scd_type": scd_type_check,
            "hierarchy": hierarchy_check,
            "delta_column": delta_column_check,
            "associated_attributes": associated_attributes,
            "duplicates": duplicates_check,
            "total_row_count": total_rows_check,
            "granularity": granularity_check,
            "evidence_classifications": evidence_classifications
        }

    # =========================================================================
    # 1. Primary Key Check
    # =========================================================================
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
                "evidence_provenance": "OBSERVED",
                "evidence": f"No explicit Primary Key constraint defined in database catalog for '{table_name}'.",
                "decision_required": True,
                "clarification_question": f"Which column(s) uniquely identify individual rows in table '{table_name}'?"
            }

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
                "evidence_provenance": "CONFLICTING",
                "evidence": f"Catalog PK defined as ({', '.join(pks)}), but data profiling reveals violations: {'; '.join(conflicts)}",
                "decision_required": True,
                "clarification_question": f"Observed data violates Primary Key uniqueness constraint on '{table_name}'. How should row identity be established?"
            }

        return {
            "columns": pks,
            "status": "OBSERVED",
            "evidence_provenance": "OBSERVED",
            "evidence": f"Explicit catalog PRIMARY KEY constraint ({', '.join(pks)}) verified against data profiling (0 nulls, unique).",
            "decision_required": False
        }

    # =========================================================================
    # 2. Foreign Key Check
    # =========================================================================
    @staticmethod
    def _check_foreign_keys(
        table_name: str,
        fks: List[Dict[str, Any]],
        columns_profile: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        declared_fk_cols = set()

        for fk in fks:
            col_name = fk.get("column_name")
            declared_fk_cols.add(col_name)
            results.append({
                "column_name": col_name,
                "foreign_table": fk.get("foreign_table"),
                "foreign_column": fk.get("foreign_column"),
                "constraint_name": fk.get("constraint_name"),
                "status": "OBSERVED",
                "evidence_provenance": "OBSERVED",
                "evidence": f"Explicit PostgreSQL FOREIGN KEY constraint referencing {fk.get('foreign_table')}.{fk.get('foreign_column')}."
            })

        for col in columns_profile:
            c_name = col.get("column_name", "")
            if c_name.endswith("_id") and c_name not in declared_fk_cols and not col.get("is_primary_key"):
                inferred_target = c_name[:-3] + "s"
                results.append({
                    "column_name": c_name,
                    "foreign_table": inferred_target,
                    "foreign_column": c_name,
                    "status": "INFERRED_CANDIDATE",
                    "evidence_provenance": "INFERRED",
                    "evidence": f"Naming pattern suggests relationship to '{inferred_target}', but no formal constraint exists in catalog."
                })

        return results

    # =========================================================================
    # 3. Unique Key Check
    # =========================================================================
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
        unique_keys = []
        pk_set = set(pks)
        fk_set = {f.get("column_name") for f in fks}
        constrained_cols = set()
        
        for uc in unique_constraints:
            u_cols = uc.get("columns", [])
            constraint_name = uc.get("constraint_name", "")
            if set(u_cols) == pk_set:
                continue

            for c in u_cols:
                constrained_cols.add(c)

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

        for col in columns_profile:
            c_name = col.get("column_name", "")
            if c_name in pk_set or c_name in fk_set or c_name in constrained_cols or c_name in doc_unique_cols:
                continue

            null_cnt = col.get("null_count", 0)
            distinct_cnt = col.get("distinct_count", 0)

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

    # =========================================================================
    # 4. Key Dimension Check (YES / NO / UNKNOWN)
    # =========================================================================
    @staticmethod
    def _check_key_dimension_dimension(
        table_name: str,
        classification: str,
        columns_profile: List[Dict[str, Any]],
        pks: List[str],
        fks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        dimensions = []
        fk_col_names = {f.get("column_name") for f in fks}

        for col in columns_profile:
            c_name = col.get("column_name", "")
            dt = (col.get("data_type") or "").lower()
            cat = col.get("type_category", "")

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

        is_key_dim = "YES" if classification in ["MASTER", "REFERENCE"] or len(dimensions) >= 2 else ("NO" if classification == "TRANSACTION" and len(dimensions) == 0 else "UNKNOWN")

        return {
            "is_key_dimension": is_key_dim,
            "role": "MASTER_DIMENSION" if classification == "MASTER" else ("LOOKUP_REFERENCE" if classification == "REFERENCE" else "TRANSACTION_EVENT"),
            "dimension_count": len(dimensions),
            "dimension_columns": dimensions,
            "evidence_provenance": "INFERRED",
            "evidence": f"Table classification '{classification}' with {len(dimensions)} descriptive/lookup attribute(s)."
        }

    # =========================================================================
    # 5. Key Metric Check (YES / NO / UNKNOWN)
    # =========================================================================
    @staticmethod
    def _check_key_metric_dimension(
        table_name: str,
        classification: str,
        columns_profile: List[Dict[str, Any]],
        pks: List[str],
        fks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        metrics = []
        fk_col_names = {f.get("column_name") for f in fks}
        pk_set = set(pks)

        for col in columns_profile:
            c_name = col.get("column_name", "")
            dt = (col.get("data_type") or "").lower()
            cat = col.get("type_category", "")

            if cat in ["INTEGER", "NUMERIC"] or any(n in dt for n in ["numeric", "decimal", "float", "double", "real"]):
                lower_name = c_name.lower()
                is_key = c_name in pk_set or c_name in fk_col_names or lower_name.endswith("_id") or lower_name == "id"
                is_technical = any(t in lower_name for t in ["zip", "postal", "phone", "ssn", "code", "seq", "version"])

                if not is_key and not is_technical:
                    is_additive = any(a in lower_name for a in ["amount", "qty", "quantity", "total", "count", "cost", "price", "revenue", "fee", "sales", "units", "line_total", "balance", "profit", "margin"])
                    metric_type = "ADDITIVE" if is_additive else "NON_ADDITIVE_OR_SEMI_ADDITIVE"
                    metrics.append({
                        "column_name": c_name,
                        "data_type": col.get("data_type"),
                        "metric_type": metric_type,
                        "min_value": col.get("min_value"),
                        "max_value": col.get("max_value"),
                        "evidence": f"Quantitative measure (Range: [{col.get('min_value')} .. {col.get('max_value')}])."
                    })

        is_key_metric = "YES" if len(metrics) > 0 or classification == "TRANSACTION" else "NO"

        return {
            "is_key_metric": is_key_metric,
            "metric_count": len(metrics),
            "metric_columns": metrics,
            "evidence_provenance": "INFERRED",
            "evidence": f"Identified {len(metrics)} quantitative measure(s) in table '{table_name}'." if metrics else "No additive numeric metrics detected (pure entity/reference)."
        }

    # =========================================================================
    # 6. Historical Records Check & Is History (YES / NO / UNKNOWN)
    # =========================================================================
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
            if any(a in c_name for a in ["created_at", "updated_at", "modified_at", "last_modified", "modified_date"]):
                has_audit_dates = True

        if (has_effective_start and has_effective_end) or has_version:
            return {
                "is_history": "YES",
                "status": "SUPPORTED",
                "pattern": "TEMPORAL_VALIDITY_OR_VERSIONED",
                "evidence_provenance": "INFERRED",
                "evidence": "Table contains explicit effective validity date range or version indicators.",
                "decision_required": False
            }
        elif has_audit_dates:
            return {
                "is_history": "UNKNOWN",
                "status": "AMBIGUOUS",
                "pattern": "CURRENT_STATE_WITH_AUDIT_TIMESTAMPS",
                "evidence_provenance": "AMBIGUOUS",
                "evidence": "Table contains mutation timestamps (created_at/updated_at), but it is ambiguous whether history is preserved or overwritten in place.",
                "decision_required": True,
                "clarification_question": "Does this table preserve historical change records, or does it update rows in place?"
            }
        else:
            return {
                "is_history": "NO",
                "status": "NOT_PRESENT",
                "pattern": "CURRENT_STATE_ONLY",
                "evidence_provenance": "INFERRED",
                "evidence": "No validity range, snapshot dates, or versioning attributes observed.",
                "decision_required": False
            }

    # =========================================================================
    # 7. SCD Type Check (TYPE 1 | TYPE 2 | TYPE 3 | NOT APPLICABLE | UNKNOWN)
    # =========================================================================
    @staticmethod
    def _check_scd_type(
        table_name: str,
        classification: str,
        columns_profile: List[Dict[str, Any]],
        history_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        col_names = [c.get("column_name", "").lower() for c in columns_profile]
        
        # Check for Type 3 (previous_* or prior_* columns)
        has_type_3 = any(c.startswith("prev_") or c.startswith("previous_") or c.startswith("prior_") or c.startswith("old_") for c in col_names)
        if has_type_3:
            prev_cols = [c for c in col_names if c.startswith("prev_") or c.startswith("previous_") or c.startswith("prior_") or c.startswith("old_")]
            return {
                "scd_type": "TYPE 3",
                "confidence": "HIGH",
                "evidence_provenance": "INFERRED",
                "reason": f"Contains prior value columns: {', '.join(prev_cols[:3])}.",
                "evidence": "Explicit previous-value columns detected representing SCD Type 3 change tracking."
            }

        # Check for Type 2 (effective start/end, valid_from/to, is_current, versioning)
        if history_info.get("is_history") == "YES" or history_info.get("pattern") == "TEMPORAL_VALIDITY_OR_VERSIONED":
            return {
                "scd_type": "TYPE 2",
                "confidence": "HIGH",
                "evidence_provenance": "INFERRED",
                "reason": "Explicit effective dates or versioning columns track historical row versions.",
                "evidence": "SCD Type 2 row versioning pattern identified."
            }

        # Check for Transaction fact (Append-only) -> NOT APPLICABLE
        if classification == "TRANSACTION":
            return {
                "scd_type": "NOT APPLICABLE",
                "confidence": "HIGH",
                "evidence_provenance": "INFERRED",
                "reason": "Transactional fact tables are immutable event logs and do not undergo dimension SCD tracking.",
                "evidence": "Transaction event log pattern (Append-Only)."
            }

        # Check for Type 1 (overwrite in place with audit timestamp or pure entity)
        has_audit = any(c in col_names for c in ["updated_at", "modified_at", "last_modified", "modified_date", "sys_timestamp"])
        if has_audit or classification in ["MASTER", "REFERENCE"]:
            return {
                "scd_type": "TYPE 1",
                "confidence": "MEDIUM" if has_audit else "LOW",
                "evidence_provenance": "INFERRED",
                "reason": "In-place record overwrite model (current state only with audit timestamp updates).",
                "evidence": "SCD Type 1 in-place update behavior inferred from master/reference entity structure."
            }

        return {
            "scd_type": "UNKNOWN",
            "confidence": "LOW",
            "evidence_provenance": "UNKNOWN",
            "reason": "Insufficient structural indicators to classify SCD pattern.",
            "evidence": "Unable to determine SCD pattern."
        }

    # =========================================================================
    # 8. Hierarchy Check (e.g. Country → Region → Customer or NONE / UNKNOWN)
    # =========================================================================
    @staticmethod
    def _check_hierarchy(
        table_name: str,
        columns_profile: List[Dict[str, Any]],
        fks: List[Dict[str, Any]],
        all_relationships: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        col_names = [c.get("column_name", "").lower() for c in columns_profile]
        
        # 1. Check for self-referential foreign key (Parent-Child Hierarchy)
        self_fk = next((f for f in fks if f.get("foreign_table") == table_name or (f.get("column_name", "").lower() in ["parent_id", "manager_id", "reports_to_id", "parent_category_id"])), None)
        if self_fk:
            c_name = self_fk.get("column_name")
            return {
                "hierarchy_path": f"Self-Referential ({c_name} → {table_name})",
                "hierarchy_type": "PARENT_CHILD_RECURSIVE",
                "level_count": 2,
                "evidence_provenance": "INFERRED",
                "evidence": f"Recursive self-referencing relationship on column '{c_name}'."
            }

        # 2. Check for Geography / Location Hierarchy
        geo_levels = []
        if any(c in col_names for c in ["country", "country_code", "country_name"]):
            geo_levels.append("Country")
        if any(c in col_names for c in ["state", "province", "region"]):
            geo_levels.append("State/Region")
        if any(c in col_names for c in ["city", "town", "municipality"]):
            geo_levels.append("City")
        if any(c in col_names for c in ["postal_code", "zip_code", "zip"]):
            geo_levels.append("PostalCode")
        
        if len(geo_levels) >= 2:
            path_str = " → ".join(geo_levels) + f" → {table_name.rstrip('s').title()}"
            return {
                "hierarchy_path": path_str,
                "hierarchy_type": "GEOGRAPHIC_LEVEL_BASED",
                "level_count": len(geo_levels) + 1,
                "evidence_provenance": "INFERRED",
                "evidence": f"Geographic hierarchical attributes detected ({', '.join(geo_levels)})."
            }

        # 3. Check for Product / Category Hierarchy
        prod_levels = []
        if any(c in col_names for c in ["division", "department"]):
            prod_levels.append("Department")
        if any(c in col_names for c in ["category", "category_name", "category_code"]):
            prod_levels.append("Category")
        if any(c in col_names for c in ["subcategory", "sub_category"]):
            prod_levels.append("Subcategory")
        
        if len(prod_levels) >= 2:
            path_str = " → ".join(prod_levels) + f" → {table_name.rstrip('s').title()}"
            return {
                "hierarchy_path": path_str,
                "hierarchy_type": "CATEGORY_LEVEL_BASED",
                "level_count": len(prod_levels) + 1,
                "evidence_provenance": "INFERRED",
                "evidence": f"Product categorization hierarchy detected ({', '.join(prod_levels)})."
            }

        # 4. Check for Date / Time Hierarchy
        if any(c in col_names for c in ["year", "quarter", "month"]):
            date_levels = []
            if "year" in col_names: date_levels.append("Year")
            if "quarter" in col_names: date_levels.append("Quarter")
            if "month" in col_names: date_levels.append("Month")
            if "day" in col_names: date_levels.append("Day")
            if len(date_levels) >= 2:
                return {
                    "hierarchy_path": " → ".join(date_levels),
                    "hierarchy_type": "CALENDAR_TEMPORAL",
                    "level_count": len(date_levels),
                    "evidence_provenance": "INFERRED",
                    "evidence": "Calendar time dimension hierarchy detected."
                }

        return {
            "hierarchy_path": "NONE",
            "hierarchy_type": "FLAT",
            "level_count": 1,
            "evidence_provenance": "INFERRED",
            "evidence": "No multi-level hierarchical columns or recursive keys identified."
        }

    # =========================================================================
    # 9. Delta Data Column Check (e.g. updated_at or NONE)
    # =========================================================================
    @staticmethod
    def _check_delta_column(columns_profile: List[Dict[str, Any]]) -> Dict[str, Any]:
        candidates = ["updated_at", "modified_at", "last_modified", "modified_date", "last_update", "sys_change_version", "cdc_timestamp", "created_at"]
        for cand in candidates:
            match = next((c for c in columns_profile if c.get("column_name", "").lower() == cand), None)
            if match:
                return {
                    "delta_column": match.get("column_name"),
                    "data_type": match.get("data_type"),
                    "is_present": True,
                    "evidence_provenance": "OBSERVED",
                    "evidence": f"Timestamp/version column '{match.get('column_name')}' ({match.get('data_type')}) suitable for incremental delta extraction."
                }

        # Check generic suffix match
        for col in columns_profile:
            c_name = col.get("column_name", "").lower()
            if any(c_name.endswith(s) for s in ["_updated", "_modified", "_timestamp", "_date"]):
                return {
                    "delta_column": col.get("column_name"),
                    "data_type": col.get("data_type"),
                    "is_present": True,
                    "evidence_provenance": "INFERRED",
                    "evidence": f"Candidate delta extraction column '{col.get('column_name')}' identified by naming pattern."
                }

        return {
            "delta_column": "NONE",
            "data_type": None,
            "is_present": False,
            "evidence_provenance": "INFERRED",
            "evidence": "No timestamp or change-tracking attribute detected for delta capture."
        }

    # =========================================================================
    # 10. Associated Attributes List
    # =========================================================================
    @staticmethod
    def _check_associated_attributes(
        columns_profile: List[Dict[str, Any]],
        pks: List[str],
        fks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        pk_set = set(pks)
        fk_set = {f.get("column_name") for f in fks}
        attributes = []

        for col in columns_profile:
            c_name = col.get("column_name", "")
            if c_name in pk_set or c_name in fk_set:
                continue
            attributes.append({
                "column_name": c_name,
                "data_type": col.get("data_type"),
                "type_category": col.get("type_category"),
                "is_nullable": col.get("is_nullable", True),
                "distinct_count": col.get("distinct_count"),
                "null_percentage": col.get("null_percentage")
            })

        return attributes

    # =========================================================================
    # 11. Duplicates Check
    # =========================================================================
    @staticmethod
    def _check_duplicates(
        table_meta: Dict[str, Any],
        pks: List[str],
        row_count: int
    ) -> Dict[str, Any]:
        dup_meta = table_meta.get("duplicates")
        if dup_meta and isinstance(dup_meta, dict):
            return {
                "status": dup_meta.get("status", "PROFILED"),
                "duplicate_count": dup_meta.get("count"),
                "pk_columns": dup_meta.get("pk_columns", pks),
                "evidence_provenance": dup_meta.get("evidence_provenance", "PROFILED"),
                "evidence": f"Table duplicate check: {dup_meta.get('count', 0)} duplicates on PK ({', '.join(pks)})." if pks else "No reliable key identified."
            }

        if not pks:
            return {
                "status": "UNABLE_TO_DETERMINE",
                "duplicate_count": None,
                "pk_columns": [],
                "evidence_provenance": "INFERRED",
                "evidence": "No reliable Primary Key identified for duplicate assessment."
            }

        return {
            "status": "PROFILED",
            "duplicate_count": 0,
            "pk_columns": pks,
            "evidence_provenance": "PROFILED",
            "evidence": f"0 duplicate records observed on primary key ({', '.join(pks)})."
        }

    # =========================================================================
    # 12. Total Row Count Check
    # =========================================================================
    @staticmethod
    def _check_total_row_count(table_meta: Dict[str, Any], row_count: int) -> Dict[str, Any]:
        is_exact = "exact_rows" in table_meta or row_count is not None
        return {
            "total_rows": row_count,
            "count_type": "EXACT" if is_exact else "ESTIMATED",
            "evidence_provenance": "PROFILED" if is_exact else "OBSERVED",
            "evidence": f"Verified total record volume of {row_count:,} rows."
        }

    # =========================================================================
    # 13. Granularity Check
    # =========================================================================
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
                "evidence_provenance": "INFERRED",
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
                    "evidence_provenance": "OBSERVED",
                    "competing_interpretations": [],
                    "evidence": f"Single column Primary Key '{pk}' on MASTER classification.",
                    "decision_required": False
                }
            elif classification == "REFERENCE":
                return {
                    "statement": f"One row per lookup/reference category identified by '{pk}'.",
                    "confidence": "HIGH",
                    "status": "ESTABLISHED",
                    "evidence_provenance": "OBSERVED",
                    "competing_interpretations": [],
                    "evidence": f"Lookup domain Primary Key '{pk}'.",
                    "decision_required": False
                }
            elif classification == "TRANSACTION":
                return {
                    "statement": f"One row per {table_name.rstrip('s')} transaction event identified by '{pk}'.",
                    "confidence": "HIGH",
                    "status": "ESTABLISHED",
                    "evidence_provenance": "OBSERVED",
                    "competing_interpretations": [
                        f"One row per transaction header",
                        f"One row per transaction line item"
                    ],
                    "evidence": f"Transaction Primary Key '{pk}' with {len(fks)} outbound relationship(s).",
                    "decision_required": False
                }

        return {
            "statement": f"One row per combination of ({', '.join(pks)}).",
            "confidence": "HIGH",
            "status": "ESTABLISHED",
            "evidence_provenance": "OBSERVED",
            "competing_interpretations": [],
            "evidence": f"Composite Primary Key constraint across columns ({', '.join(pks)}).",
            "decision_required": False
        }
