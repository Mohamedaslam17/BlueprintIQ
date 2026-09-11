import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Load environment variables from backend/.env or root .env (for local development)
if os.getenv("ENVIRONMENT") != "production" and os.getenv("VERCEL") != "1":
    load_dotenv()
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

logger = logging.getLogger("blueprintiq.database")

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
IS_VERCEL = os.getenv("VERCEL") == "1"
RAW_DATABASE_URL = os.getenv("DATABASE_URL")

# Auto-construct Supabase connection string if SUPABASE_DB_PASSWORD is provided without full DATABASE_URL
if not RAW_DATABASE_URL and os.getenv("SUPABASE_DB_PASSWORD"):
    supabase_password = os.getenv("SUPABASE_DB_PASSWORD")
    # Default to Session Pooler host (port 5432) or direct (port 5432)
    supabase_project_ref = os.getenv("SUPABASE_PROJECT_REF", "eoxoklqgujdlwrvgsqf")
    supabase_region = os.getenv("SUPABASE_REGION", "ap-northeast-1")
    supabase_host = os.getenv("SUPABASE_HOST", f"aws-0-{supabase_region}.pooler.supabase.com")
    supabase_port = os.getenv("SUPABASE_PORT", "5432")
    supabase_user = os.getenv("SUPABASE_USER", f"postgres.{supabase_project_ref}")
    supabase_db = os.getenv("SUPABASE_DB", "postgres")
    
    RAW_DATABASE_URL = f"postgresql://{supabase_user}:{supabase_password}@{supabase_host}:{supabase_port}/{supabase_db}?sslmode=require"

# Production Guardrail: Require real PostgreSQL connection in production/Vercel
if ENVIRONMENT == "production" or IS_VERCEL:
    if not RAW_DATABASE_URL:
        raise RuntimeError(
            "CRITICAL CONFIGURATION ERROR: The 'DATABASE_URL' environment variable is required in production / Vercel. "
            "BlueprintIQ is prohibited from falling back to SQLite in production. "
            "Please configure a managed PostgreSQL connection string in your Vercel Project Settings."
        )
    if RAW_DATABASE_URL.startswith("sqlite"):
        raise RuntimeError(
            "CRITICAL CONFIGURATION ERROR: SQLite database is prohibited in production / Vercel environments. "
            "Please configure a real managed PostgreSQL database (e.g., Neon, Supabase, AWS RDS)."
        )
    DATABASE_URL = RAW_DATABASE_URL
else:
    # Development / local test environment fallback
    DATABASE_URL = RAW_DATABASE_URL or "sqlite:///./blueprintiq.db"

# Normalize postgres:// to postgresql:// for compatibility with modern SQLAlchemy & cloud providers
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Connection engine parameters
engine_kwargs = {}

if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Managed PostgreSQL connection pooling settings optimized for cloud / serverless
    engine_kwargs.update({
        "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),
        "pool_pre_ping": True,       # Detect disconnects proactively
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", "300")),  # Recycle connections every 5 mins
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT", "30")),
    })

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """FastAPI dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def ensure_schema_migrations():
    """
    Idempotent schema migration to ensure recently added DMR governance columns
    exist in the platform database (PostgreSQL / Supabase or SQLite).
    """
    try:
        with engine.begin() as conn:
            # PostgreSQL column additions using IF NOT EXISTS
            if "postgresql" in DATABASE_URL or "postgres" in DATABASE_URL:
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS model_id VARCHAR;"))
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS model_version INTEGER;"))
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS decision_type VARCHAR;"))
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS rationale TEXT;"))
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS revalidation_required BOOLEAN DEFAULT FALSE;"))
                conn.execute(text("ALTER TABLE decisions ADD COLUMN IF NOT EXISTS metadata_json JSON;"))

                conn.execute(text("ALTER TABLE decision_versions ADD COLUMN IF NOT EXISTS decision_type VARCHAR;"))
                conn.execute(text("ALTER TABLE decision_versions ADD COLUMN IF NOT EXISTS decision_text TEXT;"))
                conn.execute(text("ALTER TABLE decision_versions ADD COLUMN IF NOT EXISTS rationale TEXT;"))
                conn.execute(text("ALTER TABLE decision_versions ADD COLUMN IF NOT EXISTS metadata_json JSON;"))

                conn.execute(text("ALTER TABLE findings ADD COLUMN IF NOT EXISTS model_id VARCHAR;"))
                conn.execute(text("ALTER TABLE findings ADD COLUMN IF NOT EXISTS model_version INTEGER;"))
                conn.execute(text("ALTER TABLE findings ADD COLUMN IF NOT EXISTS model_element VARCHAR;"))
                conn.execute(text("ALTER TABLE findings ADD COLUMN IF NOT EXISTS model_element_type VARCHAR;"))
                conn.execute(text("ALTER TABLE findings ADD COLUMN IF NOT EXISTS source_feasibility VARCHAR;"))
                conn.execute(text("ALTER TABLE requirements ADD COLUMN IF NOT EXISTS parent_requirement_id VARCHAR;"))
                conn.execute(text("ALTER TABLE requirements ADD COLUMN IF NOT EXISTS order_index INTEGER DEFAULT 0;"))
                conn.execute(text("ALTER TABLE requirement_versions ADD COLUMN IF NOT EXISTS parent_requirement_id VARCHAR;"))
    except Exception as e:
        logger.warning(f"Schema migration check skipped/failed: {e}")

# Run schema migrations once at startup
try:
    ensure_schema_migrations()
except Exception:
    pass

def check_db_health() -> dict:
    """
    Executes a lightweight query to test database connectivity.
    Returns status dict without leaking credentials or connection strings.
    """
    db_type = "postgresql" if "postgresql" in DATABASE_URL else "sqlite"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "connected",
            "database_type": db_type,
            "error": None
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "disconnected",
            "database_type": db_type,
            "error": "Database connectivity check failed"
        }


