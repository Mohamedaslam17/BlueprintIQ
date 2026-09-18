"""
Comprehensive Test Suite for SSA Token-Aware Read-Only SQL Guardrail
Verifies that:
1. Legitimate queries containing keywords in string literals, dollar quotes, comments, or identifiers are allowed.
2. Modifying DDL/DML statements (CREATE, DROP, ALTER, TRUNCATE, INSERT, UPDATE, DELETE, etc.) are strictly blocked.
3. Database-level transaction read-only protection remains enabled.
"""
import os
import sys
import unittest
from unittest import mock

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.source_adapters.postgres_adapter import (
    PostgreSQLSourceAdapter, validate_read_only_sql, strip_sql_literals_and_comments
)


class TestSSAReadOnlySQLGuardrail(unittest.TestCase):

    # =========================================================================
    # 1. ALLOWED: Keywords Inside String Literals, Comments, and Quotes
    # =========================================================================

    def test_01_pg_indexes_query_with_create_unique_index_literal_allowed(self):
        """1. SELECT from pg_indexes containing 'CREATE UNIQUE INDEX%' is allowed."""
        query = """
        SELECT
            schemaname AS schema_name,
            tablename AS table_name,
            indexname AS index_name,
            indexdef AS index_definition,
            CASE
                WHEN indexdef ILIKE 'CREATE UNIQUE INDEX%' THEN TRUE
                ELSE FALSE
            END AS is_unique
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND tablename = 'agentsl'
          AND schemaname NOT IN ('pg_catalog', 'information_schema')
        ORDER BY schemaname, tablename, indexname;
        """
        # Should not raise ValueError
        validate_read_only_sql(query)

    def test_02_select_containing_drop_table_literal_allowed(self):
        """2. SELECT containing 'DROP TABLE foo' string literal is allowed."""
        query = "SELECT 'DROP TABLE foo' AS example_literal;"
        validate_read_only_sql(query)

    def test_03_select_containing_insert_into_literal_allowed(self):
        """3. SELECT containing 'INSERT INTO foo' string literal is allowed."""
        query = "SELECT 'INSERT INTO foo (id) VALUES (1)' AS col;"
        validate_read_only_sql(query)

    def test_04_select_containing_update_set_literal_allowed(self):
        """4. SELECT containing 'UPDATE foo SET' string literal is allowed."""
        query = "SELECT 'UPDATE foo SET status = 1' AS description;"
        validate_read_only_sql(query)

    def test_05_select_containing_delete_from_literal_allowed(self):
        """5. SELECT containing 'DELETE FROM foo' string literal is allowed."""
        query = "SELECT 'DELETE FROM foo WHERE id = 1' AS cleanup_script;"
        validate_read_only_sql(query)

    def test_13_keywords_inside_sql_comments_allowed(self):
        """13. Keywords inside SQL single-line and multi-line comments are not treated as executable SQL."""
        query_line_comment = "-- CREATE TABLE users (id int);\nSELECT * FROM users;"
        validate_read_only_sql(query_line_comment)

        query_block_comment = "/* DROP TABLE users; TRUNCATE TABLE logs; */ SELECT count(*) FROM users;"
        validate_read_only_sql(query_block_comment)

        query_nested_block_comment = "/* /* ALTER TABLE users ADD COLUMN x int; */ */ SELECT 1;"
        validate_read_only_sql(query_nested_block_comment)

    def test_14_escaped_string_literals_allowed(self):
        """14. Escaped string literals containing prohibited words are not treated as executable SQL."""
        query_sql_standard_escape = "SELECT 'It''s a CREATE and DROP test' AS sample_text;"
        validate_read_only_sql(query_sql_standard_escape)

        query_c_style_escape = r"SELECT E'It\'s an INSERT test' AS note;"
        validate_read_only_sql(query_c_style_escape)

    def test_15_dollar_quoted_strings_allowed(self):
        """15. PostgreSQL dollar-quoted strings containing prohibited words are not treated as executable SQL."""
        query_simple_dollar = "SELECT $$DROP TABLE bar; CREATE TABLE foo;$$ AS script;"
        validate_read_only_sql(query_simple_dollar)

        query_tagged_dollar = "SELECT $body$INSERT INTO log VALUES ('test');$body$ AS body_text;"
        validate_read_only_sql(query_tagged_dollar)

    def test_double_quoted_identifiers_allowed(self):
        """Double quoted column / table identifiers containing prohibited words are allowed."""
        query = 'SELECT "create", "alter", "drop" FROM "public"."carrier";'
        validate_read_only_sql(query)

    def test_all_83_star_air_ssa_queries_allowed(self):
        """Verifies that all 83 SSA queries generated for the 10 Star Air tables pass the guardrail with zero false positives."""
        from pathlib import Path
        from services.data_model_review.ssa_execution_service import STAR_AIR_CANDIDATE_GRAINS
        sql_dir = Path(__file__).resolve().parent.parent / "services" / "data_model_review" / "source_analysis" / "sql"
        tables = [
            "agentsl", "airline", "airport", "carrier", "ccd_settlement",
            "cpns", "daily_flight_schedules", "flightmaster", "inward", "sales"
        ]
        
        # 1. Schemas query
        schemas_sql = (sql_dir / "schemas.sql").read_text(encoding="utf-8")
        validate_read_only_sql(schemas_sql)

        # 2. Tables query
        tables_sql = (sql_dir / "tables.sql").read_text(encoding="utf-8").replace(":schema_name", "'public'")
        validate_read_only_sql(tables_sql)

        # 3. Relationships query
        rel_sql = (sql_dir / "relationships.sql").read_text(encoding="utf-8").replace(":schema_name", "'public'")
        validate_read_only_sql(rel_sql)

        # Per-table queries (8 per table * 10 = 80 queries)
        for tbl in tables:
            for template in ["columns.sql", "primary_keys.sql", "foreign_keys.sql", "indexes.sql", "table_metadata.sql"]:
                sql_raw = (sql_dir / template).read_text(encoding="utf-8")
                sql = sql_raw.replace(":schema_name", "'public'").replace(":table_name", f"'{tbl}'")
                validate_read_only_sql(sql)
            
            # Table volume query (Category 08)
            vol_sql = f'SELECT count(*) AS total_rows FROM "public"."{tbl}";'
            validate_read_only_sql(vol_sql)

            # Duplicate analysis (Category 09)
            dup_sql = f'SELECT count(*) AS total_rows, count(DISTINCT c.*) AS distinct_rows FROM "public"."{tbl}" AS c;'
            validate_read_only_sql(dup_sql)

            # Candidate grain uniqueness query (Category 10)
            candidate_cols = STAR_AIR_CANDIDATE_GRAINS.get(tbl.lower(), [f"{tbl}_id"])
            quoted_cols = [f'"{c.replace("\"", "\"\"")}"' for c in candidate_cols]
            if len(candidate_cols) == 1:
                distinct_expr = f'COUNT(DISTINCT {quoted_cols[0]})'
                null_expr = f'SUM(CASE WHEN {quoted_cols[0]} IS NULL THEN 1 ELSE 0 END)'
            else:
                cols_tuple = ", ".join(quoted_cols)
                distinct_expr = f'COUNT(DISTINCT ({cols_tuple}))'
                null_conditions = " OR ".join([f'{c} IS NULL' for c in quoted_cols])
                null_expr = f'SUM(CASE WHEN {null_conditions} THEN 1 ELSE 0 END)'

            grain_sql = f'''SELECT
    COUNT(*) AS total_rows,
    {distinct_expr} AS distinct_grain_combinations,
    COUNT(*) - {distinct_expr} AS duplicate_grain_rows,
    COALESCE({null_expr}, 0) AS null_grain_rows,
    CASE
        WHEN COUNT(*) = 0 THEN 100.0
        ELSE ROUND(({distinct_expr}::numeric / COUNT(*)::numeric) * 100, 2)
    END AS grain_uniqueness_pct
FROM "public"."{tbl}";'''
            validate_read_only_sql(grain_sql)

    # =========================================================================
    # 2. BLOCKED: Actual Modifying DDL/DML Statements
    # =========================================================================

    def test_06_actual_create_statement_blocked(self):
        """6. Actual CREATE statement is blocked."""
        query = "CREATE TABLE users (id serial primary key, name text);"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("CREATE", str(ctx.exception))

    def test_07_actual_drop_statement_blocked(self):
        """7. Actual DROP statement is blocked."""
        query = "DROP TABLE IF EXISTS sales CASCADE;"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("DROP", str(ctx.exception))

    def test_08_actual_alter_statement_blocked(self):
        """8. Actual ALTER statement is blocked."""
        query = "ALTER TABLE flightmaster ADD COLUMN notes text;"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("ALTER", str(ctx.exception))

    def test_09_actual_insert_statement_blocked(self):
        """9. Actual INSERT statement is blocked."""
        query = "INSERT INTO carrier (code, name) VALUES ('SA', 'Star Air');"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("INSERT", str(ctx.exception))

    def test_10_actual_update_statement_blocked(self):
        """10. Actual UPDATE statement is blocked."""
        query = "UPDATE airport SET city = 'Chicago' WHERE code = 'ORD';"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("UPDATE", str(ctx.exception))

    def test_11_actual_delete_statement_blocked(self):
        """11. Actual DELETE statement is blocked."""
        query = "DELETE FROM inward WHERE record_id = 500;"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("DELETE", str(ctx.exception))

    def test_12_actual_truncate_statement_blocked(self):
        """12. Actual TRUNCATE statement is blocked."""
        query = "TRUNCATE TABLE ccd_settlement;"
        with self.assertRaises(ValueError) as ctx:
            validate_read_only_sql(query)
        self.assertIn("TRUNCATE", str(ctx.exception))

    def test_actual_grant_and_revoke_blocked(self):
        """GRANT and REVOKE statements are blocked."""
        with self.assertRaises(ValueError):
            validate_read_only_sql("GRANT SELECT ON carrier TO readonly_user;")
        with self.assertRaises(ValueError):
            validate_read_only_sql("REVOKE ALL ON airport FROM public;")

    # =========================================================================
    # 3. DATABASE-LEVEL READ-ONLY CONFIGURATION
    # =========================================================================

    def test_adapter_enforces_database_level_read_only(self):
        """Verifies adapter configures default_transaction_read_only=on at database connection level."""
        with mock.patch("services.source_adapters.postgres_adapter.create_engine") as mock_create_engine:
            adapter = PostgreSQLSourceAdapter(
                host="localhost",
                port=5432,
                database="testdb",
                username="postgres"
            )
            adapter._get_engine()
            mock_create_engine.assert_called_once()
            _, kwargs = mock_create_engine.call_args
            self.assertEqual(kwargs.get("connect_args", {}).get("options"), "-c default_transaction_read_only=on")


if __name__ == "__main__":
    unittest.main()
