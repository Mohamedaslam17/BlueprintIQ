"""
BlueprintIQ Source Database Adapter Factory
Exports BaseSourceAdapter and PostgreSQLSourceAdapter.
"""
from typing import Dict, Any
from services.source_adapters.base_adapter import BaseSourceAdapter
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter

def get_source_adapter(db_type: str = "postgresql", **kwargs) -> BaseSourceAdapter:
    """
    Factory function for source database adapters.
    Currently only PostgreSQL is supported.
    """
    normalized_type = (db_type or "postgresql").lower().strip()
    if normalized_type == "postgresql" or normalized_type == "postgres":
        return PostgreSQLSourceAdapter(**kwargs)
    
    raise ValueError(
        f"Unsupported source database type: '{db_type}'. "
        "BlueprintIQ SSA currently supports 'postgresql' only."
    )

__all__ = ["BaseSourceAdapter", "PostgreSQLSourceAdapter", "get_source_adapter"]
