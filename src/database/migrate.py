from pathlib import Path
from config.paths import DATABASE_PATH

from src.database.connection import (
    get_connection,
    initialize_database
)

MIGRATIONS_DIR = Path(__file__).with_name("migrations")


def migrate_database() -> list[str]:
    """
    Apply pending database migrations in filename order.

    Each migration and its tracking record are committed
    in the same SQLite transaction.
    """

    # Ensure the original base schema exists.
    initialize_database()

    connection = get_connection()
    applied_migrations = []

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
        """)
        connection.commit()

        migration_files = sorted(
            MIGRATIONS_DIR.glob("*.sql")
        )

        for migration_file in migration_files:
            version = migration_file.stem

            existing = connection.execute(
                """
                SELECT version
                FROM schema_migrations
                WHERE version = ?
                """,
                (version,)
            ).fetchone()

            if existing:
                continue

            sql = migration_file.read_text(encoding="utf-8")

            if not sql.strip():
                raise ValueError(
                    f"Empty migration file: {migration_file}"
                )

            # Version comes from our controlled migration filename.
            safe_version = version.replace("'", "''")

            migration_script = f"""
                BEGIN IMMEDIATE;

                {sql}

                INSERT INTO schema_migrations (
                    version,
                    applied_at
                )
                VALUES (
                    '{safe_version}',
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                );

                COMMIT;
            """

            try:
                connection.executescript(migration_script)

            except Exception:
                if connection.in_transaction:
                    connection.rollback()
                raise

            applied_migrations.append(version)

    finally:
        connection.close()

    return applied_migrations


if __name__ == "__main__":
    applied = migrate_database()

    if applied:
        print("Applied migrations:")
        for version in applied:
            print(f"- {version}")
    else:
        print("Database is already up to date.")