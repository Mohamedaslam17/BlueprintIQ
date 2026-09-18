"""
BlueprintIQ SSA SQL Source Extractor
Executes read-only catalog queries and data profiling queries against PostgreSQL source databases.
Enforces strict read-only execution, parameterized SQL invocation, and standardized error handling.
"""
import os
import re
import time
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path

from services.source_adapters.postgres_adapter import (
    PostgreSQLSourceAdapter, sanitize_error, classify_column_type, DISALLOWED_PATTERNS
)
from models.source_connection import SourceConnectionConfig

logger = logging.getLogger("blueprintiq.ssa_sql_extractor")

SQL_DIR = Path(__file__).resolve().parent / "sql"


class SQLSourceExtractor:
    """
    Automated SQL-based source extraction engine for SSA.
    Loads parameterized SQL templates and extracts catalog evidence in strictly read-only mode.
    """

    def __init__(
        self,
        adapter: Optional[PostgreSQLSourceAdapter] = None,
        config: Optional[SourceConnectionConfig] = None,
        **kwargs
    ):
        if adapter is not None:
            self.adapter = adapter
            self._owns_adapter = False
        elif config is not None:
            self.adapter = PostgreSQLSourceAdapter(
                host=config.host,
                port=config.port,
                database=config.database,
                username=config.username,
                password=config.password,
                ssl_mode=config.ssl_mode,
                schema_name=config.schema_name or "public",
                timeout=config.timeout or 15
            )
            self._owns_adapter = True
        elif kwargs:
            self.adapter = PostgreSQLSourceAdapter(**kwargs)
            self._owns_adapter = True
        else:
            raise ValueError("SQLSourceExtractor requires either an adapter or connection configuration.")

    def _load_sql(self, filename: str) -> str:
        """Loads SQL query string from the sql/ directory."""
        file_path = SQL_DIR / filename
        if not file_path.exists():
            raise FileNotFoundError(f"SQL extraction script not found: {file_path}")
        return file_path.read_text(encoding="utf-8")

    def _execute_sql_file(self, filename: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Reads SQL file and executes it via the read-only source adapter."""
        sql_text = self._load_sql(filename)
        return self.adapter._execute_read_query(sql_text, params or {})

    # =========================================================================
    # 1. SOURCE IDENTIFICATION & INVENTORY
    # =========================================================================

    def get_source_identification(self) -> Dict[str, Any]:
        """
        Extracts source system identification and environment information:
        - database product ('PostgreSQL')
        - version string
        - database name
        - session user
        - host information (masked where needed)
        """
        try:
            inv_rows = self._execute_sql_file("source_inventory.sql")
            inv = inv_rows[0] if inv_rows else {}
            version_str = inv.get("database_version", "PostgreSQL (unknown version)")
            
            return {
                "database_product": "PostgreSQL",
                "database_version": version_str,
                "database_name": inv.get("database_name", self.adapter.database),
                "session_user": inv.get("session_user", self.adapter.username),
                "host": self.adapter.host,
                "port": self.adapter.port,
                "ssl_mode": self.adapter.ssl_mode,
                "evidence_type": "OBSERVED",
                "source": "PostgreSQL Catalog (version(), current_database())",
                "status": "SUPPORTED"
            }
        except Exception as e:
            logger.warning(f"Could not extract full source inventory: {e}")
            return {
                "database_product": "PostgreSQL",
                "database_version": "PostgreSQL",
                "database_name": self.adapter.database,
                "session_user": self.adapter.username,
                "host": self.adapter.host,
                "port": self.adapter.port,
                "ssl_mode": self.adapter.ssl_mode,
                "evidence_type": "OBSERVED",
                "source": "Connection Config / Fallback",
                "status": "PARTIALLY_SUPPORTED",
                "limitation": sanitize_error(str(e))
            }

    def extract_source_inventory(self) -> Dict[str, Any]:
        """Extracts high-level catalog counts."""
        try:
            rows = self._execute_sql_file("source_inventory.sql")
            return rows[0] if rows else {}
        except Exception as e:
            logger.warning(f"Failed to extract source inventory: {e}")
            return {
                "schemas_count": 0,
                "tables_count": 0,
                "views_count": 0,
                "columns_count": 0,
                "foreign_keys_count": 0,
                "error": sanitize_error(str(e))
            }

    # =========================================================================
    # 2. SCHEMAS & NAMESPACES
    # =========================================================================

    def extract_schemas(self) -> List[Dict[str, Any]]:
        """Discovers non-system user schemas and owners."""
        try:
            return self._execute_sql_file("schemas.sql")
        except Exception as e:
            logger.error(f"Error extracting schemas: {e}")
            # Graceful fallback: return default schema
            return [{
                "schema_name": self.adapter.default_schema,
                "schema_owner": self.adapter.username,
                "schema_type": "DEFAULT_USER_SCHEMA"
            }]

    # =========================================================================
    # 3. TABLES & VIEWS
    # =========================================================================

    def extract_tables(self, schema_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts table metadata (name, type, estimated rows, size)."""
        params = {"schema_name": schema_name}
        try:
            return self._execute_sql_file("tables.sql", params)
        except Exception as e:
            logger.error(f"Error extracting tables for schema {schema_name}: {e}")
            return []

    def extract_views(self, schema_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts views and view definitions."""
        params = {"schema_name": schema_name}
        try:
            return self._execute_sql_file("views.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting views for schema {schema_name}: {e}")
            return []

    def extract_table_metadata(self, schema_name: Optional[str] = None, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts table comments and operational stats."""
        params = {"schema_name": schema_name, "table_name": table_name}
        try:
            return self._execute_sql_file("table_metadata.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting table metadata: {e}")
            return []

    # =========================================================================
    # 4. COLUMNS & DATA ELEMENTS
    # =========================================================================

    def extract_columns(self, schema_name: Optional[str] = None, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts column definitions, data types, nullability, ordinal positions."""
        params = {"schema_name": schema_name, "table_name": table_name}
        try:
            return self._execute_sql_file("columns.sql", params)
        except Exception as e:
            logger.error(f"Error extracting columns for {schema_name}.{table_name}: {e}")
            return []

    # =========================================================================
    # 5. KEYS, IDENTIFIERS & CONSTRAINTS
    # =========================================================================

    def extract_primary_keys(self, schema_name: Optional[str] = None, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts primary keys with column sequencing for composite keys."""
        params = {"schema_name": schema_name, "table_name": table_name}
        try:
            return self._execute_sql_file("primary_keys.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting primary keys for {schema_name}.{table_name}: {e}")
            return []

    def extract_foreign_keys(self, schema_name: Optional[str] = None, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts foreign key definitions mapping source to target columns."""
        params = {"schema_name": schema_name, "table_name": table_name}
        try:
            return self._execute_sql_file("foreign_keys.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting foreign keys for {schema_name}.{table_name}: {e}")
            return []

    def extract_relationships(self, schema_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts inter-table relationships from foreign keys."""
        params = {"schema_name": schema_name}
        try:
            return self._execute_sql_file("relationships.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting relationships for schema {schema_name}: {e}")
            return []

    def extract_indexes(self, schema_name: Optional[str] = None, table_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extracts table indexes and uniqueness metadata."""
        params = {"schema_name": schema_name, "table_name": table_name}
        try:
            return self._execute_sql_file("indexes.sql", params)
        except Exception as e:
            logger.warning(f"Error extracting indexes for {schema_name}.{table_name}: {e}")
            return []

    # =========================================================================
    # 6. DATA PROFILING (STATISTICAL EVIDENCE)
    # =========================================================================

    def profile_data_safely(
        self,
        schema_name: str,
        table_name: str,
        column_name: str,
        data_type: str,
        row_count: int,
        sample_limit: int = 1000
    ) -> Dict[str, Any]:
        """
        Safely profiles a column in read-only mode.
        If profiling is unsupported or fails, returns clear limitation flags
        without failing the overall Source System Analysis.
        """
        try:
            return self.adapter.profile_column(
                schema_name=schema_name,
                table_name=table_name,
                column_name=column_name,
                data_type=data_type,
                row_count=row_count,
                sample_limit=sample_limit
            )
        except Exception as e:
            sanitized = sanitize_error(str(e))
            logger.warning(f"Profiling failed on {schema_name}.{table_name}.{column_name}: {sanitized}")
            return {
                "column_name": column_name,
                "data_type": data_type,
                "type_category": classify_column_type(data_type),
                "status": "PROFILING_UNAVAILABLE",
                "record_count": row_count,
                "null_count": None,
                "null_percentage": None,
                "distinct_count": None,
                "cardinality_ratio": None,
                "min_length": None,
                "max_length": None,
                "min_value": None,
                "max_value": None,
                "applicable_checks": [],
                "evidence_provenance": "OBSERVED",
                "source": "PostgreSQL SQL Extractor",
                "limitation_reason": sanitized
            }

    # =========================================================================
    # 7. FULL SNAPSHOT EXTRACTION
    # =========================================================================

    def extract_full_source_snapshot(
        self,
        selected_schemas: Optional[List[str]] = None,
        selected_tables: Optional[List[str]] = None,
        enable_profiling: bool = True,
        sample_limit: int = 1000
    ) -> Dict[str, Any]:
        """
        Executes comprehensive read-only SQL extraction across all database structures.
        Returns a rich raw extraction bundle ready for SourceContextBuilder.
        """
        extraction_start = time.time()
        
        # 1. System Identification & Inventory
        system_id = self.get_source_identification()
        inventory = self.extract_source_inventory()

        # 2. Schemas
        all_schemas = self.extract_schemas()
        target_schemas = [
            s["schema_name"] for s in all_schemas
            if not selected_schemas or s["schema_name"] in selected_schemas
        ]
        if not target_schemas:
            target_schemas = [self.adapter.default_schema]

        # 3. Gather Tables, Views, Columns, PKs, FKs, Relationships, Indexes
        raw_tables = []
        raw_views = []
        raw_columns = []
        raw_pks = []
        raw_fks = []
        raw_relationships = []
        raw_indexes = []
        raw_metadata = []
        raw_profiles = []
        limitations = []

        for schema in target_schemas:
            # Tables
            tables = self.extract_tables(schema)
            for t in tables:
                t_name = t["table_name"]
                if selected_tables and t_name not in selected_tables:
                    continue
                raw_tables.append(t)

            # Views
            views = self.extract_views(schema)
            for v in views:
                v_name = v["view_name"]
                if selected_tables and v_name not in selected_tables:
                    continue
                raw_views.append(v)

            # Columns
            cols = self.extract_columns(schema)
            for c in cols:
                if selected_tables and c["table_name"] not in selected_tables:
                    continue
                raw_columns.append(c)

            # PKs
            pks = self.extract_primary_keys(schema)
            for pk in pks:
                if selected_tables and pk["table_name"] not in selected_tables:
                    continue
                raw_pks.append(pk)

            # FKs
            fks = self.extract_foreign_keys(schema)
            for fk in fks:
                if selected_tables and fk["source_table"] not in selected_tables:
                    continue
                raw_fks.append(fk)

            # Relationships
            rels = self.extract_relationships(schema)
            for r in rels:
                if selected_tables and (r["from_table"] not in selected_tables and r["to_table"] not in selected_tables):
                    continue
                raw_relationships.append(r)

            # Indexes
            idxs = self.extract_indexes(schema)
            for idx in idxs:
                if selected_tables and idx["table_name"] not in selected_tables:
                    continue
                raw_indexes.append(idx)

            # Metadata Comments & Stats
            meta = self.extract_table_metadata(schema)
            for m in meta:
                if selected_tables and m["table_name"] not in selected_tables:
                    continue
                raw_metadata.append(m)

        # 4. Optional Safe Data Profiling per selected table
        if enable_profiling:
            for t in raw_tables:
                s_name = t["schema_name"]
                t_name = t["table_name"]
                # Get exact row count safely
                try:
                    exact_rows = self.adapter.get_row_count(s_name, t_name)
                    t["exact_rows"] = exact_rows
                except Exception as e:
                    t["exact_rows"] = t.get("estimated_rows", 0)
                    limitations.append({
                        "object": f"{s_name}.{t_name}",
                        "limitation_type": "EXACT_COUNT_UNAVAILABLE",
                        "description": f"Could not obtain exact count for table {t_name}: {sanitize_error(str(e))}",
                        "classification": "OBSERVED"
                    })

                t_cols = [c for c in raw_columns if c["schema_name"] == s_name and c["table_name"] == t_name]
                for col in t_cols:
                    c_name = col["column_name"]
                    c_type = col["data_type"]
                    prof = self.profile_data_safely(
                        schema_name=s_name,
                        table_name=t_name,
                        column_name=c_name,
                        data_type=c_type,
                        row_count=t.get("exact_rows", 0),
                        sample_limit=sample_limit
                    )
                    raw_profiles.append({
                        "schema_name": s_name,
                        "table_name": t_name,
                        **prof
                    })
        else:
            limitations.append({
                "object": "DATA_PROFILING",
                "limitation_type": "PROFILING_UNAVAILABLE",
                "description": "Data profiling was not requested or disabled for this run.",
                "classification": "OBSERVED"
            })

        duration_sec = round(time.time() - extraction_start, 3)

        return {
            "source_identification": system_id,
            "inventory": inventory,
            "schemas": all_schemas,
            "target_schemas": target_schemas,
            "tables": raw_tables,
            "views": raw_views,
            "columns": raw_columns,
            "primary_keys": raw_pks,
            "foreign_keys": raw_fks,
            "relationships": raw_relationships,
            "indexes": raw_indexes,
            "table_metadata": raw_metadata,
            "profiles": raw_profiles,
            "limitations": limitations,
            "extraction_duration_seconds": duration_sec
        }

    def close(self) -> None:
        """Closes adapter if owned by this extractor."""
        if self._owns_adapter and self.adapter:
            self.adapter.close()
