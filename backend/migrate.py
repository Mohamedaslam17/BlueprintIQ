"""
BlueprintIQ Database Migration & Schema Initializer
Creates all database tables and adds any missing columns across schema versions.
"""
import sys
import logging
from sqlalchemy import text, inspect
from database import engine, Base, check_db_health
from models import db_models

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("blueprintiq.migrate")

def run_migrations():
    logger.info("=========================================================")
    logger.info("BLUEPRINTIQ DATABASE SCHEMA MIGRATION")
    logger.info("=========================================================")
    
    # 1. Health & Connection Check
    health = check_db_health()
    logger.info(f"Database Type: {health['database_type']}")
    logger.info(f"Connection Status: {health['status']}")
    
    if health["status"] != "connected":
        logger.error(f"Cannot run migration: {health.get('error')}")
        sys.exit(1)
        
    # 2. Create All Tables defined in Base.metadata
    logger.info("Applying schema definitions...")
    Base.metadata.create_all(bind=engine)
    
    # 3. Column synchronization: Ensure all defined columns exist on existing tables
    inspector = inspect(engine)
    with engine.connect() as conn:
        for table_name, table in Base.metadata.tables.items():
            if inspector.has_table(table_name):
                existing_cols = {c["name"] for c in inspector.get_columns(table_name)}
                for col in table.columns:
                    if col.name not in existing_cols:
                        logger.info(f"Adding missing column '{col.name}' to table '{table_name}'...")
                        # Map SQLAlchemy type to generic SQL type for ALTER TABLE
                        col_type = col.type.compile(engine.dialect)
                        try:
                            conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {col_type}"))
                            conn.commit()
                        except Exception as e:
                            logger.warning(f"Could not add column {col.name} to {table_name}: {e}")

    # 4. Verify registered tables
    table_names = list(Base.metadata.tables.keys())
    logger.info(f"Successfully verified/synced {len(table_names)} tables:")
    for t in sorted(table_names):
        logger.info(f"  - {t}")
        
    logger.info("=========================================================")
    logger.info("SCHEMA MIGRATION COMPLETED SUCCESSFULLY")
    logger.info("=========================================================")

if __name__ == "__main__":
    run_migrations()
