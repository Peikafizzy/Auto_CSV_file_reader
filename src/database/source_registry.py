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
    sha256: str | None = None,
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

    if file_type not in SUPPORTED_FILE_TYPES:
        raise ValueError(f"Unsupported file type: {file_path.suffix}")

    try:
        relative_path = file_path.relative_to(raw_root).as_posix()
    except ValueError as error:
        raise ValueError("File must be inside raw storage.") from error

    size_bytes = file_path.stat().st_size
    if sha256 is None:
        sha256 = calculate_sha256(file_path)
    elif (
        not isinstance(sha256, str)
        or len(sha256) != 64
        or any(character not in "0123456789abcdef" for character in sha256)
    ):
        raise ValueError("Invalid SHA-256 digest.")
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
                """,
                (machine_id, source_path),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE source_files
                    SET relative_path   = ?,
                        file_type       = ?,
                        size_bytes      = ?,
                        sha256          = ?,
                        source_mtime_ns = ?,
                        last_seen_at    = ?
                    WHERE source_id = ?
                    """,
                    (
                        relative_path,
                        file_type,
                        size_bytes,
                        sha256,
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
    source_sha256: str,
    raw_root: Path,
) -> dict | None:

    """
    Find the registered source version by identity and content hash.

    A matching registry SHA-256 is sufficient to skip acquisition, even if
    the local Raw snapshot is missing. If the local file exists, verify its
    checksum before treating it as a valid cached copy.
    """

    if not isinstance(machine_id, str) or not machine_id.strip():
        raise ValueError("machine_id cannot be empty.")

    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("source_path cannot be empty.")

    if (
        not isinstance(source_sha256, str)
        or len(source_sha256) != 64
        or any(character not in "0123456789abcdef" for character in source_sha256)
    ):
        raise ValueError("Invalid source SHA-256 digest.")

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
            if row["sha256"] != source_sha256:
                continue

            relative_path = Path(row["relative_path"])

            if relative_path.is_absolute():
                continue

            local_path = (raw_root / relative_path).resolve()

            try:
                local_path.relative_to(raw_root)
            except ValueError:
                continue

            # A matching registry SHA-256 is sufficient to skip acquisition.
            # The local Raw snapshot may be absent; the agreed cache policy
            # still treats unchanged source content as skipped.
            if local_path.is_file() and calculate_sha256(local_path) != source_sha256:
                logger.warning(
                    "Cached snapshot checksum mismatch; reacquisition required: %s",
                    local_path,
                )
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