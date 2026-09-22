"""
Pydantic Models for Source Database Connectivity in BlueprintIQ SSA
"""
import os
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

def get_preconfigured_source_config() -> "SourceConnectionConfig":
    """
    Constructs a SourceConnectionConfig instance from secure backend environment variables.
    Never exposes passwords to API responses or frontend clients.
    """
    return SourceConnectionConfig(
        database_type=os.getenv("SSA_SOURCE_DB_TYPE", "postgresql"),
        host=os.getenv("SSA_SOURCE_DB_HOST", "aws-0-ap-southeast-2.pooler.supabase.com"),
        port=int(os.getenv("SSA_SOURCE_DB_PORT", "5432")),
        database=os.getenv("SSA_SOURCE_DB_NAME", "postgres"),
        username=os.getenv("SSA_SOURCE_DB_USER", "postgres.pozenbdtkflahgduhual"),
        password=os.getenv("SSA_SOURCE_DB_PASSWORD", "BPIQdb123.4"),
        ssl_mode=os.getenv("SSA_SOURCE_DB_SSL_MODE", "require"),
        schema_name=os.getenv("SSA_SOURCE_DB_SCHEMA", "public"),
        timeout=int(os.getenv("SSA_SOURCE_DB_TIMEOUT", "15"))
    )

class SourceConnectionConfig(BaseModel):
    database_type: str = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_TYPE", "postgresql"), description="Source database type. Only 'postgresql' is supported.")
    host: Optional[str] = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_HOST", "aws-0-ap-southeast-2.pooler.supabase.com"), description="PostgreSQL database hostname or IP address")
    port: int = Field(default_factory=lambda: int(os.getenv("SSA_SOURCE_DB_PORT", "5432")), description="PostgreSQL port (default: 5432)")
    database: Optional[str] = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_NAME", "postgres"), description="PostgreSQL database name")
    username: Optional[str] = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_USER", "postgres.pozenbdtkflahgduhual"), description="PostgreSQL database username")
    password: str = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_PASSWORD", "BPIQdb123.4"), description="PostgreSQL database password (never persisted)")
    ssl_mode: str = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_SSL_MODE", "require"), description="SSL mode: disable | allow | prefer | require")
    schema_name: Optional[str] = Field(default_factory=lambda: os.getenv("SSA_SOURCE_DB_SCHEMA", "public"), description="Initial PostgreSQL schema to discover")
    timeout: Optional[int] = Field(default_factory=lambda: int(os.getenv("SSA_SOURCE_DB_TIMEOUT", "15")), description="Connection timeout in seconds")

    @validator("host", pre=True, always=True)
    def validate_host(cls, v):
        if v is not None and str(v).strip():
            return str(v).strip()
        return os.getenv("SSA_SOURCE_DB_HOST", "aws-0-ap-southeast-2.pooler.supabase.com")

    @validator("database", pre=True, always=True)
    def validate_database(cls, v):
        if v is not None and str(v).strip():
            return str(v).strip()
        return os.getenv("SSA_SOURCE_DB_NAME", "postgres")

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
        return os.getenv("SSA_SOURCE_DB_USER", "postgres.pozenbdtkflahgduhual")

    @validator("password", pre=True, always=True)
    def validate_password(cls, v):
        if v is not None and str(v).strip():
            return str(v).strip()
        return os.getenv("SSA_SOURCE_DB_PASSWORD", "BPIQdb123.4")

    @validator("database_type")
    def validate_db_type(cls, v):
        if v.lower() not in ["postgresql", "postgres"]:
            raise ValueError("Only 'postgresql' is supported for Source System Analysis (SSA).")
        return "postgresql"

class SourceTestResponse(BaseModel):
    connected: bool
    database_type: str = "PostgreSQL"
    database_name: str = "postgres"
    message: str

class SourceConnectResponse(BaseModel):
    connected: bool
    database_type: str = "PostgreSQL"
    database_name: str = "postgres"
    status: str = "CONNECTED" # CONNECTED | FAILED
    schemas: List[str] = []
    message: str

class SourceDiscoveryRequest(BaseModel):
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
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
    database_type: str = "PostgreSQL"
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
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)

class SourceSchemasResponse(BaseModel):
    database: str
    schemas: List[str]

class SourceTablesRequest(BaseModel):
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
    schema_name: str = "public"

class SourceTableSummary(BaseModel):
    schema_name: str = Field(default="public", alias="schema")
    table_name: str
    table_type: str = Field(default="BASE TABLE") # BASE TABLE | VIEW
    columns_count: Optional[int] = 0
    column_count: Optional[int] = 0
    row_count_estimate: Optional[int] = None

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
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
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
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
    schema_name: str = "public"
    selected_tables: List[str] = Field(..., min_items=1, description="List of table names to execute analysis for")
    sample_limit: Optional[int] = Field(default=1000, description="Max rows per table to sample for profiling")
    plan_id: Optional[str] = None

class StartAnalysisRunRequest(BaseModel):
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
    schema_name: str = Field(default="public", description="Selected PostgreSQL schema name")
    selected_tables: List[str] = Field(..., min_items=1, description="List of selected source table names to analyze")

class StartAnalysisRunResponse(BaseModel):
    run_id: str
    project_id: str
    source_connection_id: Optional[str] = None
    schema_name: str
    selected_tables: List[str]
    status: str
    engine_version: str = "1.0.0"
    started_at: str
    created_at: str
    message: str
    verification: Dict[str, Any]

class QueryExecutionModel(BaseModel):
    query_execution_id: str
    run_id: str
    execution_order: int
    query_type: str
    schema_name: str
    table_name: Optional[str] = None
    sql_text: str
    status: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[float] = None
    rows_returned: Optional[int] = None
    result_preview: Optional[Any] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None

class ExecuteAnalysisRunRequest(BaseModel):
    connection: Optional[SourceConnectionConfig] = Field(default_factory=get_preconfigured_source_config)
    schema_name: str = Field(default="public", description="Selected PostgreSQL schema name")
    selected_tables: List[str] = Field(..., min_items=1, description="List of selected source table names to analyze")

class ExecuteAnalysisRunResponse(BaseModel):
    run_id: str
    project_id: str
    schema_name: str
    status: str # COMPLETED | PARTIAL | FAILED
    total_queries: int
    succeeded_queries: int
    failed_queries: int
    total_duration_ms: float
    started_at: str
    completed_at: str
    executions: List[QueryExecutionModel]
    analysis: Optional[Dict[str, Any]] = None
    discovery: Optional[Dict[str, Any]] = None
    message: str

class AnalysisRunExecutionsResponse(BaseModel):
    run_id: str
    project_id: str
    schema_name: str
    status: str
    total_queries: int
    succeeded_queries: int
    failed_queries: int
    total_duration_ms: float
    executions: List[QueryExecutionModel]




