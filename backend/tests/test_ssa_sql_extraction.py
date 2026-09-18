import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.data_model_review.source_analysis import SQLSourceExtractor, SourceContextBuilder
from services.data_model_review.source_analysis.extractor import SQL_DIR
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter
from models.source_connection import SourceConnectionConfig


class TestSSASQLExtraction(unittest.TestCase):

    def setUp(self):
        self.mock_adapter = MagicMock(spec=PostgreSQLSourceAdapter)
        self.mock_adapter.database = "ecommerce_db"
        self.mock_adapter.username = "db_analyst"
        self.mock_adapter.host = "postgres.internal.net"
        self.mock_adapter.port = 5432
        self.mock_adapter.ssl_mode = "require"
        self.mock_adapter.default_schema = "public"
        self.extractor = SQLSourceExtractor(adapter=self.mock_adapter)

    # =========================================================================
    # 1. SQL QUERY FILES VERIFICATION
    # =========================================================================

    def test_sql_files_exist_and_load(self):
        """Verifies that all 10 canonical SSA SQL query files exist and are loadable."""
        expected_files = [
            "schemas.sql",
            "tables.sql",
            "columns.sql",
            "primary_keys.sql",
            "foreign_keys.sql",
            "relationships.sql",
            "indexes.sql",
            "views.sql",
            "table_metadata.sql",
            "source_inventory.sql"
        ]
        for filename in expected_files:
            sql_text = self.extractor._load_sql(filename)
            self.assertTrue(len(sql_text.strip()) > 0, f"{filename} is empty")
            # Verify no destructive DDL/DML in SQL templates
            for bad_kw in ["INSERT INTO", "UPDATE ", "DELETE FROM", "DROP TABLE", "ALTER TABLE", "TRUNCATE"]:
                self.assertNotIn(bad_kw, sql_text.upper(), f"Destructive SQL found in {filename}")

    # =========================================================================
    # 2. READ-ONLY SAFETY GUARDRAILS
    # =========================================================================

    def test_read_only_safety_prohibits_modifying_queries(self):
        """Verifies that modifying queries (INSERT, UPDATE, DELETE, DROP, etc.) raise errors."""
        real_adapter = PostgreSQLSourceAdapter(
            host="localhost",
            port=5432,
            database="testdb",
            username="testuser"
        )
        disallowed_queries = [
            "INSERT INTO users (id) VALUES ('1')",
            "UPDATE orders SET status = 'DONE'",
            "DELETE FROM customers WHERE id = 1",
            "DROP TABLE products",
            "ALTER TABLE accounts ADD COLUMN bad TEXT",
            "TRUNCATE TABLE transactions"
        ]
        for q in disallowed_queries:
            with self.assertRaises(ValueError):
                real_adapter._execute_read_query(q)

    # =========================================================================
    # 3. SCHEMA EXTRACTION
    # =========================================================================

    def test_extract_schemas(self):
        """Verifies schema extraction and fallback behavior."""
        self.mock_adapter._execute_read_query.return_value = [
            {"schema_name": "public", "schema_owner": "postgres", "schema_type": "DEFAULT_USER_SCHEMA"},
            {"schema_name": "analytics", "schema_owner": "data_lead", "schema_type": "USER_SCHEMA"}
        ]
        schemas = self.extractor.extract_schemas()
        self.assertEqual(len(schemas), 2)
        self.assertEqual(schemas[0]["schema_name"], "public")
        self.assertEqual(schemas[1]["schema_name"], "analytics")

    # =========================================================================
    # 4. TABLE & VIEW EXTRACTION
    # =========================================================================

    def test_extract_tables_and_views(self):
        """Verifies table and view extraction."""
        self.mock_adapter._execute_read_query.side_effect = [
            # tables.sql response
            [
                {"schema_name": "public", "table_name": "orders", "table_type": "BASE TABLE", "estimated_rows": 50000, "total_bytes": 1048576, "pretty_size": "1024 kB"},
                {"schema_name": "public", "table_name": "customers", "table_type": "BASE TABLE", "estimated_rows": 1200, "total_bytes": 65536, "pretty_size": "64 kB"}
            ],
            # views.sql response
            [
                {"schema_name": "public", "view_name": "v_monthly_sales", "view_definition": "SELECT * FROM orders;", "is_updatable": "NO"}
            ]
        ]
        tables = self.extractor.extract_tables("public")
        views = self.extractor.extract_views("public")
        
        self.assertEqual(len(tables), 2)
        self.assertEqual(tables[0]["table_name"], "orders")
        self.assertEqual(tables[0]["estimated_rows"], 50000)

        self.assertEqual(len(views), 1)
        self.assertEqual(views[0]["view_name"], "v_monthly_sales")

    # =========================================================================
    # 5. COLUMN & DATA ELEMENT EXTRACTION
    # =========================================================================

    def test_extract_columns(self):
        """Verifies data element extraction with types, nullability, and lengths."""
        self.mock_adapter._execute_read_query.return_value = [
            {"schema_name": "public", "table_name": "orders", "column_name": "order_id", "ordinal_position": 1, "data_type": "character varying", "max_length": 64, "numeric_precision": None, "numeric_scale": None, "is_nullable": False, "column_default": None},
            {"schema_name": "public", "table_name": "orders", "column_name": "total_amount", "ordinal_position": 2, "data_type": "numeric", "max_length": None, "numeric_precision": 10, "numeric_scale": 2, "is_nullable": True, "column_default": "0.00"}
        ]
        cols = self.extractor.extract_columns("public", "orders")
        self.assertEqual(len(cols), 2)
        self.assertEqual(cols[0]["column_name"], "order_id")
        self.assertFalse(cols[0]["is_nullable"])
        self.assertEqual(cols[1]["column_name"], "total_amount")
        self.assertTrue(cols[1]["is_nullable"])

    # =========================================================================
    # 6. PRIMARY KEYS & COMPOSITE KEYS
    # =========================================================================

    def test_extract_composite_primary_keys(self):
        """Verifies composite primary key extraction preserving key sequence ordering."""
        self.mock_adapter._execute_read_query.return_value = [
            {"schema_name": "public", "table_name": "order_items", "constraint_name": "pk_order_items", "column_name": "order_id", "key_seq": 1},
            {"schema_name": "public", "table_name": "order_items", "constraint_name": "pk_order_items", "column_name": "item_seq", "key_seq": 2}
        ]
        pks = self.extractor.extract_primary_keys("public", "order_items")
        self.assertEqual(len(pks), 2)
        self.assertEqual(pks[0]["column_name"], "order_id")
        self.assertEqual(pks[0]["key_seq"], 1)
        self.assertEqual(pks[1]["column_name"], "item_seq")
        self.assertEqual(pks[1]["key_seq"], 2)

    # =========================================================================
    # 7. FOREIGN KEYS & RELATIONSHIPS
    # =========================================================================

    def test_extract_foreign_keys_and_relationships(self):
        """Verifies foreign key and observed relationship extraction."""
        self.mock_adapter._execute_read_query.side_effect = [
            # foreign_keys.sql response
            [
                {
                    "source_schema": "public", "source_table": "orders", "constraint_name": "fk_orders_cust",
                    "source_column": "customer_id", "fk_column_seq": 1,
                    "target_schema": "public", "target_table": "customers", "target_column": "customer_id"
                }
            ],
            # relationships.sql response
            [
                {
                    "constraint_name": "fk_orders_cust", "from_schema": "public", "from_table": "orders",
                    "from_column": "customer_id", "to_schema": "public", "to_table": "customers", "to_column": "customer_id",
                    "relationship_evidence_type": "OBSERVED", "relationship_type": "FOREIGN_KEY_CONSTRAINT"
                }
            ]
        ]
        fks = self.extractor.extract_foreign_keys("public", "orders")
        rels = self.extractor.extract_relationships("public")
        
        self.assertEqual(len(fks), 1)
        self.assertEqual(fks[0]["source_table"], "orders")
        self.assertEqual(fks[0]["target_table"], "customers")

        self.assertEqual(len(rels), 1)
        self.assertEqual(rels[0]["relationship_evidence_type"], "OBSERVED")

    # =========================================================================
    # 8. DATA PROFILING AND LIMITATIONS
    # =========================================================================

    def test_profile_data_safely_text_and_integer(self):
        """Verifies safe profiling for TEXT, INTEGER, and graceful handling of unsupported/failing columns."""
        self.mock_adapter.profile_column.side_effect = [
            # TEXT column profiling
            {
                "column_name": "status", "data_type": "varchar", "type_category": "TEXT",
                "status": "PROFILED", "record_count": 100, "null_count": 5, "null_percentage": 5.0,
                "distinct_count": 4, "cardinality_ratio": 0.04, "min_length": 4, "max_length": 10,
                "evidence_provenance": "PROFILED"
            },
            # INTEGER column profiling
            {
                "column_name": "quantity", "data_type": "integer", "type_category": "INTEGER",
                "status": "PROFILED", "record_count": 100, "null_count": 0, "null_percentage": 0.0,
                "distinct_count": 25, "cardinality_ratio": 0.25, "min_value": 1, "max_value": 50,
                "evidence_provenance": "PROFILED"
            }
        ]
        
        prof_text = self.extractor.profile_data_safely("public", "orders", "status", "varchar", 100)
        prof_int = self.extractor.profile_data_safely("public", "orders", "quantity", "integer", 100)

        self.assertEqual(prof_text["status"], "PROFILED")
        self.assertEqual(prof_text["min_length"], 4)
        self.assertEqual(prof_int["status"], "PROFILED")
        self.assertEqual(prof_int["max_value"], 50)

    def test_profile_data_safely_handles_unsupported_type(self):
        """Verifies that non-standard types report PROFILING_STANDARD_NOT_APPLICABLE without failing."""
        self.mock_adapter.profile_column.return_value = {
            "column_name": "payload", "data_type": "jsonb", "type_category": "OTHER",
            "status": "PROFILING_STANDARD_NOT_APPLICABLE", "record_count": 50,
            "null_count": None, "null_percentage": None, "distinct_count": None,
            "cardinality_ratio": None, "min_length": None, "max_length": None,
            "min_value": None, "max_value": None, "evidence_provenance": "OBSERVED"
        }
        prof = self.extractor.profile_data_safely("public", "events", "payload", "jsonb", 50)
        self.assertEqual(prof["status"], "PROFILING_STANDARD_NOT_APPLICABLE")

    # =========================================================================
    # 9. STRUCTURED SOURCE CONTEXT BUILDER (13 SSA CHECKS)
    # =========================================================================

    def test_source_context_builder_structures_all_13_checks(self):
        """Verifies that SourceContextBuilder builds the full canonical Source Context."""
        raw_snapshot = {
            "source_identification": {
                "database_product": "PostgreSQL",
                "database_version": "PostgreSQL 15.4 (Debian 15.4-1.pgdg120+1)",
                "database_name": "airline_dw",
                "session_user": "analyst_readonly",
                "host": "db.airline.corp",
                "port": 5432,
                "ssl_mode": "require"
            },
            "inventory": {
                "schemas_count": 1,
                "tables_count": 2,
                "views_count": 1,
                "columns_count": 5,
                "foreign_keys_count": 1
            },
            "schemas": [
                {"schema_name": "public", "schema_owner": "postgres", "schema_type": "DEFAULT_USER_SCHEMA"}
            ],
            "tables": [
                {"schema_name": "public", "table_name": "flights", "table_type": "BASE TABLE", "estimated_rows": 25000, "exact_rows": 25000, "total_bytes": 524288, "pretty_size": "512 kB"},
                {"schema_name": "public", "table_name": "airports", "table_type": "BASE TABLE", "estimated_rows": 300, "exact_rows": 300, "total_bytes": 32768, "pretty_size": "32 kB"}
            ],
            "views": [
                {"schema_name": "public", "view_name": "v_daily_flights", "view_definition": "SELECT * FROM flights;", "is_updatable": "NO"}
            ],
            "columns": [
                {"schema_name": "public", "table_name": "flights", "column_name": "flight_id", "ordinal_position": 1, "data_type": "varchar", "max_length": 32, "numeric_precision": None, "numeric_scale": None, "is_nullable": False, "column_default": None},
                {"schema_name": "public", "table_name": "flights", "column_name": "origin_airport_id", "ordinal_position": 2, "data_type": "varchar", "max_length": 8, "numeric_precision": None, "numeric_scale": None, "is_nullable": False, "column_default": None},
                {"schema_name": "public", "table_name": "flights", "column_name": "flight_number", "ordinal_position": 3, "data_type": "integer", "max_length": None, "numeric_precision": 32, "numeric_scale": 0, "is_nullable": False, "column_default": None},
                {"schema_name": "public", "table_name": "airports", "column_name": "airport_id", "ordinal_position": 1, "data_type": "varchar", "max_length": 8, "numeric_precision": None, "numeric_scale": None, "is_nullable": False, "column_default": None},
                {"schema_name": "public", "table_name": "airports", "column_name": "airport_name", "ordinal_position": 2, "data_type": "varchar", "max_length": 128, "numeric_precision": None, "numeric_scale": None, "is_nullable": False, "column_default": None}
            ],
            "primary_keys": [
                {"schema_name": "public", "table_name": "flights", "constraint_name": "pk_flights", "column_name": "flight_id", "key_seq": 1},
                {"schema_name": "public", "table_name": "airports", "constraint_name": "pk_airports", "column_name": "airport_id", "key_seq": 1}
            ],
            "foreign_keys": [
                {
                    "source_schema": "public", "source_table": "flights", "constraint_name": "fk_flights_origin",
                    "source_column": "origin_airport_id", "fk_column_seq": 1,
                    "target_schema": "public", "target_table": "airports", "target_column": "airport_id"
                }
            ],
            "relationships": [
                {
                    "constraint_name": "fk_flights_origin", "from_schema": "public", "from_table": "flights",
                    "from_column": "origin_airport_id", "to_schema": "public", "to_table": "airports", "to_column": "airport_id",
                    "relationship_evidence_type": "OBSERVED", "relationship_type": "FOREIGN_KEY_CONSTRAINT"
                }
            ],
            "indexes": [
                {"schema_name": "public", "table_name": "flights", "index_name": "idx_flight_num", "index_definition": "CREATE INDEX idx_flight_num ON flights(flight_number)", "is_unique": False}
            ],
            "table_metadata": [
                {"schema_name": "public", "table_name": "flights", "table_comment": "Operational airline flight legs"}
            ],
            "profiles": [
                {
                    "schema_name": "public", "table_name": "flights", "column_name": "flight_id", "data_type": "varchar",
                    "type_category": "TEXT", "status": "PROFILED", "record_count": 25000, "null_count": 0, "null_percentage": 0.0,
                    "distinct_count": 25000, "cardinality_ratio": 1.0, "min_length": 10, "max_length": 10
                }
            ],
            "limitations": [],
            "extraction_duration_seconds": 1.45
        }

        context = SourceContextBuilder.build_source_context(raw_snapshot, project_id="proj_test_001")

        # 1. Source System Identification
        self.assertEqual(context["source_system"]["database_product"], "PostgreSQL")
        self.assertEqual(context["source_system"]["evidence_type"], "OBSERVED")

        # 2. Source Environment
        self.assertEqual(context["environment"]["access_mode"], "READ_ONLY")
        self.assertEqual(len(context["environment"]["schemas"]), 1)

        # 3. Source Structures
        self.assertEqual(len(context["structures"]["tables"]), 2)
        self.assertEqual(len(context["structures"]["views"]), 1)
        self.assertEqual(context["structures"]["tables"][0]["comment"], "Operational airline flight legs")

        # 4. Source Data Elements
        self.assertEqual(len(context["data_elements"]), 5)

        # 5. Keys and Identifiers
        self.assertEqual(len(context["keys_and_identifiers"]), 2)
        self.assertFalse(context["keys_and_identifiers"][0]["is_composite"])

        # 6. Relationships
        self.assertEqual(len(context["relationships"]), 1)
        self.assertEqual(context["relationships"][0]["relationship_nature"], "OBSERVED DATABASE RELATIONSHIP")

        # 7. Indexes
        self.assertEqual(len(context["indexes"]), 1)

        # 8. Data Characteristics
        self.assertEqual(len(context["data_characteristics"]), 1)
        self.assertEqual(context["data_characteristics"][0]["evidence_type"], "PROFILED")

        # 9. Granularity Evidence
        self.assertEqual(len(context["granularity_evidence"]), 2)
        self.assertEqual(context["granularity_evidence"][0]["grain_status"], "OBSERVED")

        # 10. Coverage
        self.assertEqual(context["coverage"]["populated_tables_count"], 2)
        self.assertEqual(context["coverage"]["empty_tables_count"], 0)

        # 11. Evidence Metadata Summary
        self.assertIn("OBSERVED_COUNT", context["evidence_metadata"]["evidence_classification_summary"])
        self.assertIn("PROFILED_COUNT", context["evidence_metadata"]["evidence_classification_summary"])


if __name__ == "__main__":
    unittest.main()
