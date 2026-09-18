"""
BlueprintIQ Regression Test: PostgreSQL Source Connection Pooler Username Propagation

Verifies:
1. Pooler username containing project identifier (e.g., 'postgres.pozenbdtkflahgduhual')
   is correctly propagated through:
   DataModelingReview request payload -> SourceConnectionConfig -> get_source_adapter -> PostgreSQLSourceAdapter -> SQLAlchemy URL / engine.
2. The username is NEVER hard-coded, dropped, or defaulted to 'postgres' when an explicit pooler username is supplied.
3. The password from the source connection form is passed unchanged and is not replaced by any environment/database password.
4. Error sanitizer masks credentials and never logs or leaks raw passwords.
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from sqlalchemy.engine import URL
from models.source_connection import SourceConnectionConfig
from services.source_adapters import get_source_adapter
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter, sanitize_error
from services.data_model_review.ssa_discovery_service import test_source_connection


class TestPostgresSourceConnectionUsernamePropagation(unittest.TestCase):

    def test_pooler_username_in_source_connection_config(self):
        """Test SourceConnectionConfig correctly accepts and preserves Supabase pooler username."""
        pooler_username = "postgres.pozenbdtkflahgduhual"
        form_password = "SecureSourcePassword#2026!"
        
        config = SourceConnectionConfig(
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            username=pooler_username,
            password=form_password,
            ssl_mode="require"
        )
        
        self.assertEqual(config.username, pooler_username)
        self.assertEqual(config.password, form_password)
        self.assertNotEqual(config.username, "postgres")

    def test_get_source_adapter_factory_preserves_pooler_username(self):
        """Test get_source_adapter factory properly initializes PostgreSQLSourceAdapter with pooler username."""
        pooler_username = "postgres.pozenbdtkflahgduhual"
        form_password = "SecureSourcePassword#2026!"
        
        adapter = get_source_adapter(
            db_type="postgresql",
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            username=pooler_username,
            password=form_password,
            ssl_mode="require"
        )
        
        self.assertIsInstance(adapter, PostgreSQLSourceAdapter)
        self.assertEqual(adapter.username, pooler_username)
        self.assertEqual(adapter._password, form_password)

    def test_postgres_adapter_creates_url_with_exact_pooler_username(self):
        """Test PostgreSQLSourceAdapter creates SQLAlchemy URL with the exact pooler username without dropping."""
        pooler_username = "postgres.pozenbdtkflahgduhual"
        form_password = "MyComplexPassword@123!"
        
        adapter = PostgreSQLSourceAdapter(
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            username=pooler_username,
            password=form_password,
            ssl_mode="require"
        )
        
        url = adapter._get_connection_url()
        self.assertIsInstance(url, URL)
        self.assertEqual(url.username, pooler_username)
        self.assertEqual(url.password, form_password)
        self.assertEqual(url.host, "aws-0-us-east-1.pooler.supabase.com")
        self.assertEqual(url.port, 6543)
        self.assertEqual(url.database, "postgres")
        self.assertEqual(url.query.get("sslmode"), "require")

    @patch("services.source_adapters.postgres_adapter.create_engine")
    def test_postgres_adapter_engine_receives_url_with_pooler_username(self, mock_create_engine):
        """Test create_engine is called with URL containing the exact pooler username."""
        pooler_username = "postgres.pozenbdtkflahgduhual"
        form_password = "MySourcePassword2026"
        
        adapter = PostgreSQLSourceAdapter(
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            username=pooler_username,
            password=form_password,
            ssl_mode="require"
        )
        
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        engine = adapter._get_engine()
        self.assertIsNotNone(engine)
        mock_create_engine.assert_called_once()
        
        passed_url = mock_create_engine.call_args[0][0]
        self.assertEqual(passed_url.username, pooler_username)
        self.assertEqual(passed_url.password, form_password)

    @patch("services.source_adapters.postgres_adapter.create_engine")
    def test_end_to_end_test_source_connection_propagates_pooler_user(self, mock_create_engine):
        """Test test_source_connection function receives and passes pooler username through adapter."""
        pooler_username = "postgres.pozenbdtkflahgduhual"
        form_password = "FormSuppliedSecretPassword"
        
        config = SourceConnectionConfig(
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            username=pooler_username,
            password=form_password,
            ssl_mode="require"
        )
        
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_result.returns_rows = True
        mock_result.mappings.return_value.all.return_value = [{"alive": 1}]
        mock_conn.execute.return_value = mock_result
        
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        mock_create_engine.return_value = mock_engine
        
        res = test_source_connection(config)
        
        self.assertTrue(res["connected"])
        passed_url = mock_create_engine.call_args[0][0]
        self.assertEqual(passed_url.username, pooler_username)
        self.assertEqual(passed_url.password, form_password)

    def test_sanitize_error_masks_source_password(self):
        """Test error sanitizer properly masks source connection passwords and does not leak credentials."""
        secret_pass = "SuperSecretSourcePassword!99"
        error_raw = f'FATAL: password authentication failed for user "postgres.pozenbdtkflahgduhual", password={secret_pass}'
        
        sanitized = sanitize_error(error_raw, password=secret_pass)
        self.assertNotIn(secret_pass, sanitized)
        self.assertIn("password=********", sanitized)

    def test_sanitize_error_distinguishes_supabase_password_rejection_from_missing_project_ref(self):
        """Test that when username already includes project_ref, the sanitizer clarifies database password rejection."""
        raw_error = 'connection to server at "aws-0-ap-southeast-2.pooler.supabase.com", port 5432 failed: FATAL: password authentication failed for user "postgres"'
        
        # When username includes tenant ref
        sanitized_with_ref = sanitize_error(raw_error, username="postgres.pozenbdtkflahgduhual")
        self.assertIn("Authentication Note: Connected to Supabase Pooler successfully, but the database password was rejected", sanitized_with_ref)
        self.assertNotIn("Action Required: Supabase Connection Pooler ('pooler.supabase.com') requires the username", sanitized_with_ref)

        # When username lacks tenant ref
        sanitized_without_ref = sanitize_error(raw_error, username="postgres")
        self.assertIn("Action Required: Supabase Connection Pooler ('pooler.supabase.com') requires the username to include your Supabase Project Reference ID", sanitized_without_ref)


if __name__ == "__main__":
    unittest.main()
