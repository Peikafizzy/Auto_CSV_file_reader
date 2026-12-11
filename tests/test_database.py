from src.database.connection import (
    initialize_database,
    get_connection,
    DB_PATH
)


def test_database():
    initialize_database()

    print(f"Database: {DB_PATH}")
    print(f"Exists: {DB_PATH.exists()}")

    with get_connection() as connection:
        result = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        print("\nTables:")
        for table in result:
            print(f"- {table['name']}")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        print(f"\nIntegrity: {integrity[0]}")


if __name__ == "__main__":
    test_database()