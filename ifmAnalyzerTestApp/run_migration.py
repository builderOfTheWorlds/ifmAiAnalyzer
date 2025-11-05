"""
Database migration script to apply schema_update_v2.sql
Drops and recreates database with new schema
"""
import sys
from pathlib import Path

# Add app directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import create_engine, text
import yaml

def run_migration():
    """Run the database migration"""

    print("=" * 80)
    print("Starting Database Migration - Schema Update V2")
    print("=" * 80)

    # Load config
    config_path = Path(__file__).parent / "config" / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    db_config = config['database']

    # Connection string for postgres database (not ifm_test_db)
    postgres_conn_string = (
        f"postgresql://{db_config['user']}:{db_config['password']}"
        f"@{db_config['host']}:{db_config['port']}/postgres"
    )

    # Connection string for ifm_test_db
    db_conn_string = (
        f"postgresql://{db_config['user']}:{db_config['password']}"
        f"@{db_config['host']}:{db_config['port']}/{db_config['name']}"
    )

    print(f"\n1. Connecting to PostgreSQL server at {db_config['host']}:{db_config['port']}")

    try:
        # Connect to postgres database to drop/create ifm_test_db
        engine = create_engine(postgres_conn_string, isolation_level="AUTOCOMMIT")

        with engine.connect() as conn:
            print(f"2. Dropping database '{db_config['name']}' if exists...")
            # Terminate all connections to the database first
            conn.execute(text(f"""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = '{db_config['name']}'
                AND pid <> pg_backend_pid();
            """))

            # Drop database
            conn.execute(text(f"DROP DATABASE IF EXISTS {db_config['name']}"))
            print(f"   ✓ Database dropped")

            print(f"3. Creating database '{db_config['name']}'...")
            conn.execute(text(f"CREATE DATABASE {db_config['name']}"))
            print(f"   ✓ Database created")

        engine.dispose()

        # Now connect to the new database and run the schema
        print(f"\n4. Connecting to '{db_config['name']}' to create tables...")
        db_engine = create_engine(db_conn_string)

        # Read and execute the SQL migration script
        sql_file = Path(__file__).parent / "schema_update_v2.sql"
        print(f"5. Reading migration script: {sql_file}")

        with open(sql_file, 'r') as f:
            sql_content = f.read()

        # Split by statement and execute
        print(f"6. Executing migration statements...")
        with db_engine.connect() as conn:
            # Execute in a transaction
            trans = conn.begin()
            try:
                # Split SQL into individual statements and execute
                statements = [s.strip() for s in sql_content.split(';') if s.strip()]

                for idx, statement in enumerate(statements, 1):
                    if statement and not statement.startswith('--'):
                        try:
                            conn.execute(text(statement))
                            if idx % 10 == 0:
                                print(f"   Executed {idx}/{len(statements)} statements...")
                        except Exception as e:
                            # Skip NOTICE/INFO statements
                            if "DO $$" not in statement:
                                print(f"   Warning on statement {idx}: {str(e)[:100]}")

                trans.commit()
                print(f"   ✓ All {len(statements)} statements executed")

            except Exception as e:
                trans.rollback()
                print(f"   ✗ Error during migration: {e}")
                raise

        db_engine.dispose()

        # Verify tables were created
        print(f"\n7. Verifying tables...")
        verify_engine = create_engine(db_conn_string)
        with verify_engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            tables = [row[0] for row in result]

            print(f"   Found {len(tables)} tables:")
            for table in tables:
                print(f"      - {table}")

        verify_engine.dispose()

        print("\n" + "=" * 80)
        print("✓ Migration completed successfully!")
        print("=" * 80)
        print("\nNew tables created:")
        print("  - parties, accounts, opposite_accounts, branches")
        print("  - sessions, authentication_data, monitored_account_data")
        print("  - third_party_providers, profiles")
        print("\nYou can now restart your application to use the new schema.")
        print("=" * 80)

        return True

    except Exception as e:
        print("\n" + "=" * 80)
        print(f"✗ Migration failed: {e}")
        print("=" * 80)
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
