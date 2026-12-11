
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import src.database.source_registry as source_registry
from src.database.connection import DB_PATH


def test_source_cache():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)

        test_db = temp_root / "test_registry.sqlite3"

        shutil.copy2(DB_PATH, test_db)

        raw_root = temp_root / "raw"
        snapshot = (
            raw_root
            / "CACHE_TEST"
            / "Datalog"
            / "Event"
            / "example.csv"
        )

        snapshot.parent.mkdir(parents=True)
        snapshot.write_text(
            "Timestamp,Event\n2026-12-07,Alarm On\n",
            encoding="utf-8"
        )

        source_path = (
            r"\\TEST-SERVER\PLASMA_1\Datalog\Event\example.csv"
        )

        stat = snapshot.stat()
        size_bytes = stat.st_size
        mtime_ns = stat.st_mtime_ns
        sha256 = source_registry.calculate_sha256(snapshot)

        relative_path = snapshot.relative_to(raw_root).as_posix()

        with sqlite3.connect(test_db) as connection:
            connection.execute(
                """
                INSERT INTO source_files (
                    machine_id,
                    source_path,
                    relative_path,
                    file_type,
                    size_bytes,
                    sha256,
                    source_mtime_ns,
                    registered_at,
                    last_seen_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "CACHE_TEST",
                    source_path,
                    relative_path,
                    "csv",
                    size_bytes,
                    sha256,
                    mtime_ns,
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat()
                )
            )

            connection.commit()

        def get_test_connection():
            connection = sqlite3.connect(test_db)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            return connection

        with patch.object(
                source_registry,
            "get_connection",
            side_effect=get_test_connection
        ):
            # Case 1: Unchanged source and existing local snapshot.
            cached = source_registry.find_cached_source(
                "CACHE_TEST",
                source_path,
                size_bytes,
                mtime_ns,
                raw_root
            )

            assert cached is not None
            assert cached["source_id"] == 104

            print("Cache hit: PASS")

            # Case 2: Source modification timestamp changed.
            changed = source_registry.find_cached_source(
                "CACHE_TEST",
                source_path,
                size_bytes,
                mtime_ns + 1,
                raw_root
            )

            assert changed is None

            print("Changed source detection: PASS")

            # Case 3: Local snapshot is missing.
            snapshot.unlink()

            missing = source_registry.find_cached_source(
                "CACHE_TEST",
                source_path,
                size_bytes,
                mtime_ns,
                raw_root
            )

            assert missing is None

            print("Missing snapshot detection: PASS")

        print("\nAll cache lookup tests passed.")


if __name__ == "__main__":
    test_source_cache()
