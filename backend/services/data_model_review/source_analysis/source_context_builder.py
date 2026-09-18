"""
BlueprintIQ Source Context Builder
Transforms raw SQL metadata and data profiling extraction into the structured
Source Context conforming to the authoritative SSA Assessment Standard (13 SSA Checks).
Preserves clear evidence classifications: OBSERVED, PROFILED, DOCUMENTED, INFERRED.
"""
import datetime
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger("blueprintiq.source_context_builder")

def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class SourceContextBuilder:
    """
    Transforms raw database extraction bundles into the canonical Source Context structure.
    Categorizes evidence items with full provenance, object hierarchy, and limitation tracking.
    """

    @staticmethod
    def build_source_context(
        raw_snapshot: Dict[str, Any],
        project_id: Optional[str] = None,
        validated_requirements: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        now = _get_utc_now()
        
        system_id_raw = raw_snapshot.get("source_identification", {})
        inventory_raw = raw_snapshot.get("inventory", {})
        schemas_raw = raw_snapshot.get("schemas", [])
        tables_raw = raw_snapshot.get("tables", [])
        views_raw = raw_snapshot.get("views", [])
        columns_raw = raw_snapshot.get("columns", [])
        pks_raw = raw_snapshot.get("primary_keys", [])
        fks_raw = raw_snapshot.get("foreign_keys", [])
        relationships_raw = raw_snapshot.get("relationships", [])
        indexes_raw = raw_snapshot.get("indexes", [])
        metadata_raw = raw_snapshot.get("table_metadata", [])
        profiles_raw = raw_snapshot.get("profiles", [])
        raw_limitations = raw_snapshot.get("limitations", [])

        # =====================================================================
        # 1. SOURCE SYSTEM IDENTIFICATION
        # =====================================================================
        source_system = {
            "database_product": system_id_raw.get("database_product", "PostgreSQL"),
            "database_version": system_id_raw.get("database_version", "PostgreSQL"),
            "database_name": system_id_raw.get("database_name", "postgres"),
            "session_user": system_id_raw.get("session_user", "postgres"),
            "evidence_type": "OBSERVED",
            "evidence_location": "PostgreSQL Catalog (version(), current_database())",
            "confidence": "HIGH",
            "timestamp": now
        }

        # =====================================================================
        # 2. SOURCE ENVIRONMENT
        # =====================================================================
        schemas_list = [
            {
                "schema_name": s.get("schema_name"),
                "schema_owner": s.get("schema_owner"),
                "schema_type": s.get("schema_type", "USER_SCHEMA"),
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.schemata"
            }
            for s in schemas_raw
        ]

        environment = {
            "host": system_id_raw.get("host", ""),
            "port": system_id_raw.get("port", 5432),
            "ssl_mode": system_id_raw.get("ssl_mode", "prefer"),
            "access_mode": "READ_ONLY",
            "available_schemas": [s.get("schema_name") for s in schemas_raw],
            "schemas": schemas_list,
            "evidence_type": "OBSERVED",
            "timestamp": now
        }

        # =====================================================================
        # 3. SOURCE STRUCTURES (TABLES & VIEWS)
        # =====================================================================
        table_comments_map = {
            f"{m.get('schema_name')}.{m.get('table_name')}": m.get("table_comment")
            for m in metadata_raw if m.get("table_comment")
        }

        structures_tables = []
        for t in tables_raw:
            s_name = t.get("schema_name", "public")
            t_name = t.get("table_name", "")
            full_name = f"{s_name}.{t_name}"
            row_count = t.get("exact_rows", t.get("estimated_rows", 0))
            comment = table_comments_map.get(full_name)

            structures_tables.append({
                "schema": s_name,
                "table_name": t_name,
                "table_type": t.get("table_type", "BASE TABLE"),
                "row_count": row_count,
                "total_bytes": t.get("total_bytes", 0),
                "pretty_size": t.get("pretty_size", "0 bytes"),
                "comment": comment,
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.tables / pg_class"
            })

        structures_views = [
            {
                "schema": v.get("schema_name", "public"),
                "view_name": v.get("view_name", ""),
                "view_definition": v.get("view_definition"),
                "is_updatable": v.get("is_updatable") == "YES",
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.views"
            }
            for v in views_raw
        ]

        # =====================================================================
        # 4. SOURCE DATA ELEMENTS (COLUMNS)
        # =====================================================================
        data_elements = []
        for c in columns_raw:
            data_elements.append({
                "schema": c.get("schema_name", "public"),
                "table_name": c.get("table_name"),
                "column_name": c.get("column_name"),
                "ordinal_position": c.get("ordinal_position"),
                "data_type": c.get("data_type"),
                "udt_name": c.get("udt_name"),
                "max_length": c.get("max_length"),
                "numeric_precision": c.get("numeric_precision"),
                "numeric_scale": c.get("numeric_scale"),
                "is_nullable": c.get("is_nullable", True),
                "column_default": c.get("column_default"),
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.columns"
            })

        # =====================================================================
        # 5. KEYS AND IDENTIFIERS
        # =====================================================================
        # Group PKs by table and constraint
        pks_by_table: Dict[str, List[Dict[str, Any]]] = {}
        for pk in pks_raw:
            tbl_key = f"{pk.get('schema_name', 'public')}.{pk.get('table_name')}"
            if tbl_key not in pks_by_table:
                pks_by_table[tbl_key] = []
            pks_by_table[tbl_key].append(pk)

        keys_and_identifiers = []
        for tbl_key, pk_cols in pks_by_table.items():
            # Sort by key_seq
            sorted_cols = sorted(pk_cols, key=lambda x: x.get("key_seq", 1))
            col_names = [k.get("column_name") for k in sorted_cols]
            c_name = sorted_cols[0].get("constraint_name") if sorted_cols else "pk_constraint"
            parts = tbl_key.split(".")
            s_name = parts[0]
            t_name = parts[1] if len(parts) > 1 else tbl_key

            keys_and_identifiers.append({
                "schema": s_name,
                "table_name": t_name,
                "constraint_name": c_name,
                "key_type": "PRIMARY_KEY",
                "is_composite": len(col_names) > 1,
                "columns": col_names,
                "column_count": len(col_names),
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.table_constraints / key_column_usage"
            })

        # =====================================================================
        # 6. SOURCE RELATIONSHIPS (FOREIGN KEYS)
        # =====================================================================
        # Group FKs by constraint
        fks_by_constraint: Dict[str, List[Dict[str, Any]]] = {}
        for fk in fks_raw:
            c_name = fk.get("constraint_name") or f"{fk.get('source_table')}_{fk.get('source_column')}_fkey"
            if c_name not in fks_by_constraint:
                fks_by_constraint[c_name] = []
            fks_by_constraint[c_name].append(fk)

        relationships = []
        for c_name, fk_list in fks_by_constraint.items():
            sorted_fk = sorted(fk_list, key=lambda x: x.get("fk_column_seq", 1))
            first = sorted_fk[0]
            src_cols = [f.get("source_column") for f in sorted_fk]
            tgt_cols = [f.get("target_column") for f in sorted_fk]

            relationships.append({
                "constraint_name": c_name,
                "relationship_type": "FOREIGN_KEY_CONSTRAINT",
                "relationship_nature": "OBSERVED DATABASE RELATIONSHIP",
                "from_schema": first.get("source_schema", "public"),
                "from_table": first.get("source_table"),
                "from_columns": src_cols,
                "to_schema": first.get("target_schema", "public"),
                "to_table": first.get("target_table"),
                "to_columns": tgt_cols,
                "is_composite": len(src_cols) > 1,
                "evidence_type": "OBSERVED",
                "evidence_location": "information_schema.table_constraints"
            })

        # =====================================================================
        # 7. INDEXES
        # =====================================================================
        indexes = [
            {
                "schema": idx.get("schema_name", "public"),
                "table_name": idx.get("table_name"),
                "index_name": idx.get("index_name"),
                "index_definition": idx.get("index_definition"),
                "is_unique": idx.get("is_unique", False),
                "evidence_type": "OBSERVED",
                "evidence_location": "pg_indexes"
            }
            for idx in indexes_raw
        ]

        # =====================================================================
        # 8. DATA CHARACTERISTICS & PROFILING
        # =====================================================================
        data_characteristics = []
        for prof in profiles_raw:
            p_status = prof.get("status", "PROFILED")
            p_ev_type = "PROFILED" if p_status == "PROFILED" else "OBSERVED"

            data_characteristics.append({
                "schema": prof.get("schema_name", "public"),
                "table_name": prof.get("table_name"),
                "column_name": prof.get("column_name"),
                "data_type": prof.get("data_type"),
                "type_category": prof.get("type_category"),
                "status": p_status,
                "record_count": prof.get("record_count"),
                "null_count": prof.get("null_count"),
                "null_percentage": prof.get("null_percentage"),
                "distinct_count": prof.get("distinct_count"),
                "cardinality_ratio": prof.get("cardinality_ratio"),
                "min_length": prof.get("min_length"),
                "max_length": prof.get("max_length"),
                "min_value": prof.get("min_value"),
                "max_value": prof.get("max_value"),
                "evidence_type": p_ev_type,
                "evidence_location": "Source Data Profiling Aggregate Queries"
            })

        # =====================================================================
        # 9. SOURCE GRANULARITY EVIDENCE
        # =====================================================================
        granularity_evidence = []
        for t in structures_tables:
            s_name = t.get("schema")
            t_name = t.get("table_name")
            tbl_key = f"{s_name}.{t_name}"
            pk_info = next((k for k in keys_and_identifiers if k.get("schema") == s_name and k.get("table_name") == t_name), None)

            if pk_info:
                pks = pk_info.get("columns", [])
                granularity_evidence.append({
                    "schema": s_name,
                    "table_name": t_name,
                    "determined_grain": f"One row per ({', '.join(pks)})",
                    "grain_status": "OBSERVED",
                    "identifying_keys": pks,
                    "evidence_type": "OBSERVED",
                    "confidence": "HIGH"
                })
            else:
                granularity_evidence.append({
                    "schema": s_name,
                    "table_name": t_name,
                    "determined_grain": "UNKNOWN - No explicit primary key constraint defined in source catalog",
                    "grain_status": "INSUFFICIENT",
                    "identifying_keys": [],
                    "evidence_type": "INFERRED",
                    "confidence": "LOW",
                    "clarification_required": True
                })

        # =====================================================================
        # 10. SOURCE DATA COVERAGE
        # =====================================================================
        total_tables = len(structures_tables)
        empty_tables = [t.get("table_name") for t in structures_tables if t.get("row_count") == 0]
        populated_tables = [t.get("table_name") for t in structures_tables if t.get("row_count", 0) > 0]

        coverage = {
            "total_tables_inspected": total_tables,
            "populated_tables_count": len(populated_tables),
            "empty_tables_count": len(empty_tables),
            "empty_tables": empty_tables,
            "populated_tables": populated_tables,
            "views_count": len(structures_views),
            "evidence_type": "PROFILED" if profiles_raw else "OBSERVED",
            "timestamp": now
        }

        # =====================================================================
        # 11. SOURCE LIMITATIONS
        # =====================================================================
        limitations = list(raw_limitations)
        
        # Check for tables without primary keys
        for t in structures_tables:
            s_name = t.get("schema")
            t_name = t.get("table_name")
            has_pk = any(k.get("schema") == s_name and k.get("table_name") == t_name for k in keys_and_identifiers)
            if not has_pk and t.get("table_type") == "BASE TABLE":
                limitations.append({
                    "object": f"{s_name}.{t_name}",
                    "limitation_type": "PRIMARY_KEY_NOT_DEFINED",
                    "support_status": "PARTIALLY_SUPPORTED",
                    "description": f"Table '{t_name}' has no database-enforced primary key constraint.",
                    "evidence_type": "OBSERVED"
                })

        # Check for tables without foreign keys
        for t in structures_tables:
            s_name = t.get("schema")
            t_name = t.get("table_name")
            has_fk = any(r.get("from_schema") == s_name and r.get("from_table") == t_name for r in relationships)
            if not has_fk and t.get("table_type") == "BASE TABLE":
                limitations.append({
                    "object": f"{s_name}.{t_name}",
                    "limitation_type": "NO_OUTBOUND_FOREIGN_KEYS",
                    "support_status": "SUPPORTED",
                    "description": f"Table '{t_name}' has no catalog foreign keys referencing other tables.",
                    "evidence_type": "OBSERVED"
                })

        # =====================================================================
        # 12. EVIDENCE METADATA & SUMMARY
        # =====================================================================
        evidence_metadata = {
            "source_type": "PostgreSQL Read-Only SQL Extraction",
            "extraction_timestamp": now,
            "duration_seconds": raw_snapshot.get("extraction_duration_seconds", 0.0),
            "evidence_classification_summary": {
                "OBSERVED_COUNT": len(structures_tables) + len(data_elements) + len(keys_and_identifiers) + len(relationships) + len(indexes),
                "PROFILED_COUNT": len(data_characteristics),
                "DOCUMENTED_COUNT": len([c for c in structures_tables if c.get("comment")]),
                "INFERRED_COUNT": len([g for g in granularity_evidence if g.get("grain_status") == "INSUFFICIENT"])
            }
        }

        # Full Unified Source Context Object
        return {
            "source_system": source_system,
            "environment": environment,
            "structures": {
                "tables": structures_tables,
                "views": structures_views
            },
            "data_elements": data_elements,
            "keys_and_identifiers": keys_and_identifiers,
            "relationships": relationships,
            "indexes": indexes,
            "data_characteristics": data_characteristics,
            "granularity_evidence": granularity_evidence,
            "coverage": coverage,
            "limitations": limitations,
            "evidence_metadata": evidence_metadata
        }
