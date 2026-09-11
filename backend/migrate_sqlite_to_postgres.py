import os, sys, json, logging
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s%] (blueprintiq.migrate) %(message)s')
logger = logging.getLogger('blueprintiq.data_migration')

backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import Base
from models import db_models

 
    
TABLE_ORDER = [
    'users',
    'projects',
    'project_members',
    'artifacts',
    'artifact_versions',
    'project_phases',
    'analysis_runs',
    'analysis_results',
    'findings',
    'evidence',
    'clarifications',
    'decisions',
    'decision_versions',
    'approvals',
    'impact_analysis',
    'traceability',
    'audit_events',
    'requirements',
    'business_rules',
    'source_metadata',
    'source_profiles',
    'data_model_entities',
    'sttm_mappings',
    'requirement_satisfaction',
    'final_contexts'
]

def migrate_sqlite_to_postgres(sqlite_path=None, target_url=None):
    if not target_url:
        from database import DATABASE_URL
        target_url = os.getenv('TARGET_DATABASE_URL') or DATABASE_URL

    if not target_url or 'sqlite' in target_url:
        logger.error('Target PostgreSQL TARGET_DATABASE_URL or PostgreSQL DATABASE_URL must be provided.')
        return False

    if not sqlite_path:
        possible_paths = [
            os.path.join(backend_dir, 'blueprintiq.db'),
            os.path.join(os.getcwd(), 'blueprintiq.db'),
            os.path.join(os.getcwd(), 'backend', 'blueprintiq.db')
        ]
        for p in possible_paths:
            if os.path.exists(p):
                sqlite_path = p
                break
        if not sqlite_path:
            sqlite_path = os.path.join(backend_dir, 'blueprintiq.db')

    if not os.path.exists(sqlite_path):
        logger.error(f'Source SQLite database not found at: {sqlite_path}')
        return False

    logger.info('================================================================')
    logger.info('BLUEPRINTIQ DATA MIGRATION: SQLITE -> MANAGED POSTGRESQL;')
    logger.info('================================================================')
    logger.info(f'Source: {sqlite_path}')
    logger.info('Target: Managed PostgreSQL (Credentials Masked)')

    src_engine = create_engine(f'sqlite:///{sqlite_path}', connect_args={'check_same_thread': False})
    
    if target_url.startswith('postgres://'):
        target_url = target_url.replace('postgres://', 'postgresql://', 1)
    dst_engine = create_engine(target_url, pool_pre_ping=True)

    logger.info('Ensuring 25 PostgreSQL tables exist on target...')
    Base.metadata.create_all(bind=dst_engine)

    src_inspector = inspect(src_engine)
    dst_inspector = inspect(dst_engine)

    total_migrated = 0

    with src_engine.connect() as src_conn, dst_engine.connect() as dst_conn:
        for table_name in TABLE_ORDER:
            if not src_inspector.has_table(table_name):
                continue
            if not dst_inspector.has_table(table_name):
                logger.warning(f'Table {table_name} missing on target, skipping.')
                continue

            src_rows = src_conn.execute(text(f'SELECT * FROM "{table_name}"')).mappings().all()
            if not src_rows:
                logger.info(f'Table {table_name:<28} : 0 rows (skipped)')
                continue

            sa_table = Base.metadata.tables[table_name]
            json_columns = {col.name for col in sa_table.columns if 'JSON' in str(col.type)}

            migrated_table_count = 0
            for row in src_rows:
                row_dict = dict(row)
                
                for j_col in json_columns:
                    if j_col in row_dict and isinstance(row_dict[j_col], str):
                        try:
                            row_dict[j_col] = json.loads(row_dict[j_col])
                        except Exception:
                            pass

                pk_cols = [pk.name for pk in sa_table.primary_key]
                if pk_cols:
                    where_clauses = [f'"{pk}" = :{pk}' for pk in pk_cols]
                    where_sql = ' AND '.join(where_clauses)
                    pk_params = {pk: row_dict[pk] for pk in pk_cols}
                    exists = dst_conn.execute(
                        text(f'SELECT 1 FROM "{table_name}" WHERE {where_sql}'),
                        pk_params
                    ).first()
                    if exists:
                        continue

                try:
                    dst_conn.execute(sa_table.insert().values(row_dict))
                    migrated_table_count += 1
                except Exception as err:
                    logger.warning(f'Error inserting into {table_name}: {err}')

            dst_conn.commit()
            total_migrated += migrated_table_count
            logger.info(f'Table {table_name:<28} : {migrated_table_count}/{len(src_rows)} rows migrated')

    logger.info('================================================================')
    logger.info(f'MIGRATION COMPLETE: {total_migrated} records successfully imported to PostgreSQL.')
    logger.info('Source SQLite database was untouched.')
    logger.info('================================================================')
    return True

if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else None
    migrate_sqlite_to_postgres(target_url=target)
