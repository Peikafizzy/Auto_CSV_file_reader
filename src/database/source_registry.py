import hashlib
from datetime import datetime, timezone
from pathlib import Path
import logging
from src.database.connection import get_connection

SUPPORTED_FILE_TYPES = {
    'csv',
    'xml',
    'log',
    'txt',
    'json',
    'parquet',
    'avro',
    'orc'
}

logger = logging.getLogger(__name__)

def calculate_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 checksum of a file."""
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def register_source_file(
    machine_id: str,
    file_path: Path,
    raw_root: Path,
    source_path: str,
    source_mtime_ns: int,
) -> int:
    """Register a local snapshot and return its source ID."""

    if not isinstance(machine_id, str) or not machine_id.strip():
        raise ValueError("machine_id cannot be empty.")

    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("source_path cannot be empty.")

    if (
        isinstance(source_mtime_ns, bool)
        or not isinstance(source_mtime_ns, int)
        or source_mtime_ns < 0
    ):
        raise ValueError("Invalid source modification timestamp.")

    file_path = file_path.resolve(strict=True)
    raw_root = raw_root.resolve(strict=True)

    if not file_path.is_file():
        raise ValueError(f"Not a file: {file_path}")

    file_type = file_path.suffix.lower().lstrip(".")

    if f".{file_type}" not in SUPPORTED_FILE_TYPES:
        raise ValueError(f"Unsupported file type: {file_path.suffix}")

    try:
        relative_path = file_path.relative_to(raw_root).as_posix()
    except ValueError as error:
        raise ValueError("File must be inside raw storage.") from error

    size_bytes = file_path.stat().st_size
    sha256 = calculate_sha256(file_path)
    registered_at = datetime.now(timezone.utc).isoformat()

    connection = get_connection()

    try:
        with connection:
            existing = connection.execute(
                """
                SELECT source_id
                FROM source_files
                WHERE machine_id = ?
                  AND source_path = ?
                  AND sha256 = ?
                """,
                (machine_id, source_path, sha256),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE source_files
                    SET relative_path = ?,
                        file_type = ?,
                        size_bytes = ?,
                        source_mtime_ns = ?,
                        last_seen_at = ?
                    WHERE source_id = ?
                    """,
                    (
                        relative_path,
                        file_type,
                        size_bytes,
                        source_mtime_ns,
                        registered_at,
                        existing["source_id"],
                    ),
                )

                return existing["source_id"]

            cursor = connection.execute(
                """
                INSERT INTO source_files (
                    machine_id,
                    relative_path,
                    file_type,
                    size_bytes,
                    sha256,
                    registered_at,
                    source_path,
                    source_mtime_ns,
                    last_seen_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    machine_id,
                    relative_path,
                    file_type,
                    size_bytes,
                    sha256,
                    registered_at,
                    source_path,
                    source_mtime_ns,
                    registered_at,
                ),
            )

            return cursor.lastrowid

    finally:
        connection.close()


def list_source_files(machine_id: str | None = None) -> list[dict]:
    """Retrieve registered source files."""

    connection = get_connection()

    try:
        if machine_id:
            rows = connection.execute(
                """
                SELECT *
                FROM source_files
                WHERE machine_id = ?
                ORDER BY source_id
                """,
                (machine_id,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM source_files
                ORDER BY source_id
                """
            ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def find_cached_source(
    machine_id: str,
    source_path: str,
    source_size_bytes: int,
    source_mtime_ns: int,
    raw_root: Path,
) -> dict | None:

    """
    Find an unchanged source-file version in local storage.

    Returns the registry record when:
    - Machine ID matches.
    - Original source path matches.
    - File size matches.
    - Source modification timestamp matches.
    - Local snapshot still exists inside raw storage.

    Returns None when collection is required.
    """

    if not isinstance(machine_id, str) or not machine_id.strip():
        raise ValueError("machine_id cannot be empty.")

    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("source_path cannot be empty.")

    if (
        isinstance(source_size_bytes, bool)
        or not isinstance(source_size_bytes, int)
        or source_size_bytes < 0
    ):
        raise ValueError("Invalid source file size.")

    if (
        isinstance(source_mtime_ns, bool)
        or not isinstance(source_mtime_ns, int)
        or source_mtime_ns < 0
    ):
        raise ValueError("Invalid source modification timestamp.")

    raw_root = raw_root.resolve(strict=True)

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT *
            FROM source_files
            WHERE machine_id = ?
              AND source_path = ?
            ORDER BY source_id DESC
            """,
            (machine_id, source_path),
        ).fetchall()

        for row in rows:
            if row["size_bytes"] != source_size_bytes:
                continue

            if row["source_mtime_ns"] != source_mtime_ns:
                continue

            relative_path = Path(row["relative_path"])

            if relative_path.is_absolute():
                continue

            local_path = (raw_root / relative_path).resolve()

            try:
                local_path.relative_to(raw_root)
            except ValueError:
                continue

            if not local_path.is_file():
                if calculate_sha256(local_path) != row["sha256"]:
                    logger.warning("Cached snapshot checksum mismatch: %s", local_path)
                continue

            last_seen_at = datetime.now(timezone.utc).isoformat()

            with connection:
                connection.execute(
                    """
                    UPDATE source_files
                    SET last_seen_at = ?
                    WHERE source_id = ?
                    """,
                    (last_seen_at, row["source_id"]),
                )

            result = dict(row)
            result["last_seen_at"] = last_seen_at
            result["local_path"] = local_path

            return result

        return None

    finally:
        connection.close()
