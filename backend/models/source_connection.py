"""
Pydantic Models for Source Database Connectivity in BlueprintIQ SSA
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator

class SourceConnectionConfig(BaseModel):
    database_type: str = Field(default="postgresql", description="Source database type. Only 'postgresql' is supported.")
    host: str = Field(..., description="PostgreSQL database hostname or IP address")
    port: int = Field(default=5432, description="PostgreSQL port (default: 5432)")
    database: str = Field(..., description="PostgreSQL database name")
    username: str = Field(..., description="PostgreSQL database username")
    password: str = Field(default="", description="PostgreSQL database password (never persisted)")
    ssl_mode: str = Field(default="prefer", description="SSL mode: disable | allow | prefer | require")
    schema_name: Optional[str] = Field(default="public", description="Initial PostgreSQL schema to discover")
    timeout: Optional[int] = Field(default=15, description="Connection timeout in seconds")

    @validator("username", pre=True, always=True)
    def validate_username(cls, v, values):
        if v is not None:
            v_str = str(v).strip()
            if v_str:
                return v_str
        for alt in ["user", "userName", "user_name"]:
            if alt in values and values[alt]:
                alt_str = str(values[alt]).strip()
                if alt_str:
                    return alt_str
        return v or "postgres"

    @validator("database_type")
    def validate_db_type(cls, v):
        if v.lower() not in ["postgresql", "postgres"]:
            raise ValueError("Only 'postgresql' is supported for Source System Analysis (SSA).")
        return "postgresql"

class SourceTestResponse(BaseModel):
    connected: bool
    database_type: str = "postgresql"
    message: str

class SourceDiscoveryRequest(BaseModel):
    connection: SourceConnectionConfig
    selected_schemas: Optional[List[str]] = Field(default=None, description="Specific schemas to discover (defaults to all user schemas)")
    sample_limit: Optional[int] = Field(default=1000, description="Max rows per table to sample for profiling")

class SourceColumnMeta(BaseModel):
    column_name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_table: Optional[str] = None
    foreign_column: Optional[str] = None
    ordinal_position: Optional[int] = None

class SourceTableMeta(BaseModel):
    schema_name: str
    table_name: str
    table_type: str
    row_count: int
    columns_count: int
    primary_keys: List[str] = []
    foreign_keys: List[Dict[str, Any]] = []
    columns: List[Dict[str, Any]] = []

class SourceDiscoverySummary(BaseModel):
    database_type: str = "postgresql"
    host_masked: str
    database_name: str
    schemas_count: int
    tables_count: int
    views_count: int
    columns_count: int
    relationships_count: int
    profiled_tables_count: int
    feasibility_status: str
    findings_count: int

class SourceSchemasRequest(BaseModel):
    connection: SourceConnectionConfig

class SourceSchemasResponse(BaseModel):
    database: str
    schemas: List[str]

class SourceTablesRequest(BaseModel):
    connection: SourceConnectionConfig
    schema_name: str = "public"

class SourceTableSummary(BaseModel):
    schema_name: str = Field(default="public", alias="schema")
    table_name: str
    table_type: str = Field(default="BASE TABLE") # BASE TABLE | VIEW
    columns_count: Optional[int] = 0

    class Config:
        populate_by_name = True

class SourceTablesResponse(BaseModel):
    schema_name: str
    tables_count: int
    tables: List[SourceTableSummary]
    message: Optional[str] = None

class AnalysisQueryModel(BaseModel):
    query_id: str
    schema_name: str
    table_name: str
    column_name: Optional[str] = None
    check_name: str
    query_purpose: str
    sql_text: str
    status: str = "PENDING"
    execution_duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    result_summary: Optional[Dict[str, Any]] = None

class AnalysisPlanRequest(BaseModel):
    connection: SourceConnectionConfig
    schema_name: str = "public"
    selected_tables: List[str] = Field(..., min_items=1, description="List of table names selected by user")
    sample_limit: Optional[int] = Field(default=1000, description="Max rows per table to sample for profiling")

class AnalysisPlanResponse(BaseModel):
    plan_id: str
    database_name: str
    schema_name: str
    selected_tables: List[str]
    total_queries: int
    queries: List[AnalysisQueryModel]
    created_at: str

class ExecuteAnalysisRequest(BaseModel):
    connection: SourceConnectionConfig
    schema_name: str = "public"
    selected_tables: List[str] = Field(..., min_items=1, description="List of table names to execute analysis for")
    sample_limit: Optional[int] = Field(default=1000, description="Max rows per table to sample for profiling")
    plan_id: Optional[str] = None

