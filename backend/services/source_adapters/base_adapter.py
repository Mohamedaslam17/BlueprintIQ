"""
BlueprintIQ Source Database Adapter Interface
Provides a generic, extensible contract for Source System Analysis (SSA) database connectivity.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional

class BaseSourceAdapter(ABC):
    """
    Abstract contract for source database adapters.
    Guarantees read-only metadata discovery, structural inspection, and bounded data profiling.
    """

    @abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        """
        Executes a lightweight read-only query (e.g. SELECT 1) to test database reachability.
        Returns a sanitized dictionary with connection status and database type.
        """
        pass

    @abstractmethod
    def get_schemas(self) -> List[str]:
        """Discovers available user schemas in the source database."""
        pass

    @abstractmethod
    def get_tables(self, schema_name: str = "public") -> List[Dict[str, Any]]:
        """
        Discovers tables and views in the specified schema.
        Returns list of dicts: [{'table_name': str, 'table_type': str, 'schema': str}]
        """
        pass

    @abstractmethod
    def get_columns(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """
        Discovers column definitions for a given table.
        Returns list of dicts: [{'column_name': str, 'data_type': str, 'is_nullable': bool, 'column_default': Any, 'ordinal_position': int}]
        """
        pass

    @abstractmethod
    def get_primary_keys(self, schema_name: str, table_name: str) -> List[str]:
        """Discovers primary key column names for a given table."""
        pass

    @abstractmethod
    def get_foreign_keys(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """
        Discovers foreign key constraints for a given table.
        Returns list of dicts: [{
            'constraint_name': str,
            'column_name': str,
            'foreign_schema': str,
            'foreign_table': str,
            'foreign_column': str
        }]
        """
        pass

    @abstractmethod
    def get_unique_constraints(self, schema_name: str, table_name: str) -> List[Dict[str, Any]]:
        """
        Discovers non-PK UNIQUE constraints for a given table.
        Returns list of dicts: [{'constraint_name': str, 'columns': [str]}]
        """
        pass

    @abstractmethod
    def get_relationships(self, schema_name: str = "public") -> List[Dict[str, Any]]:
        """Discovers all inter-table relationships across the schema."""
        pass

    @abstractmethod
    def get_row_count(self, schema_name: str, table_name: str) -> int:
        """Retrieves exact or estimated row count for a table."""
        pass

    @abstractmethod
    def profile_table(self, schema_name: str, table_name: str, sample_limit: int = 1000) -> Dict[str, Any]:
        """
        Executes bounded, safe profiling queries for a table.
        Computes row counts, null counts, null %, distinct counts, min/max, and sample values.
        """
        pass

    @abstractmethod
    def profile_column(self, schema_name: str, table_name: str, column_name: str, data_type: str, row_count: int, sample_limit: int = 1000) -> Dict[str, Any]:
        """Computes statistical metrics for an individual column."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Closes any active database connections and resources."""
        pass
