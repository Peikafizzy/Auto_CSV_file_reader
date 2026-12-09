from datetime import datetime, timezone
import traceback
from config.paths import DATABASE_PATH

from src.database.connection import get_connection


VALID_STATUSES = {"success", "partial", "failed"}


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _validate_counter(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer.")


def start_machine_run(
    cycle_id: str,
    machine_id: str,
    stage: str = "collection"
) -> int:
    """Create a machine execution record and return its run ID."""

    if not cycle_id.strip():
        raise ValueError("cycle_id cannot be empty.")

    if not machine_id.strip():
        raise ValueError("machine_id cannot be empty.")

    if not stage.strip():
        raise ValueError("stage cannot be empty.")

    connection = get_connection()

    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO machine_runs (
                    cycle_id,
                    machine_id,
                    stage,
                    started_at,
                    status
                )
                VALUES (?, ?, ?, ?, 'running')
                """,
                (
                    cycle_id,
                    machine_id,
                    stage,
                    _timestamp()
                )
            )

            return cursor.lastrowid

    finally:
        connection.close()


def finish_machine_run(
    run_id: int,
    status: str,
    files_discovered: int = 0,
    files_copied: int = 0,
    files_skipped: int = 0,
    files_failed: int = 0
) -> None:
    """Finish a machine run and save its final counters."""

    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid final status: {status}")

    counters = {
        "files_discovered": files_discovered,
        "files_copied": files_copied,
        "files_skipped": files_skipped,
        "files_failed": files_failed
    }

    for name, value in counters.items():
        _validate_counter(name, value)

    connection = get_connection()

    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE machine_runs
                SET
                    finished_at = ?,
                    status = ?,
                    files_discovered = ?,
                    files_copied = ?,
                    files_skipped = ?,
                    files_failed = ?
                WHERE run_id = ?
                  AND status = 'running'
                  AND finished_at IS NULL
                """,
                (
                    _timestamp(),
                    status,
                    files_discovered,
                    files_copied,
                    files_skipped,
                    files_failed,
                    run_id
                )
            )

            if cursor.rowcount != 1:
                raise ValueError(
                    f"Run {run_id} does not exist or is already finished."
                )

    finally:
        connection.close()


def record_machine_error(
    run_id: int,
    operation: str,
    error: Exception,
    source_path: str | None = None
) -> int:
    """Record an error associated with a machine run."""

    if not operation.strip():
        raise ValueError("operation cannot be empty.")

    if not isinstance(error, Exception):
        raise TypeError("error must be an Exception instance.")

    error_type = type(error).__name__
    error_message = str(error)

    error_traceback = "".join(
        traceback.format_exception(
            type(error),
            error,
            error.__traceback__
        )
    )

    connection = get_connection()

    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO machine_errors (
                    run_id,
                    operation,
                    source_path,
                    error_type,
                    error_message,
                    traceback,
                    occurred_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    operation,
                    source_path,
                    error_type,
                    error_message,
                    error_traceback,
                    _timestamp()
                )
            )

            return cursor.lastrowid

    finally:
        connection.close()


def list_machine_runs(
    machine_id: str | None = None,
    limit: int = 50
) -> list[dict]:
    """Retrieve recent machine execution records."""

    _validate_counter("limit", limit)

    if limit == 0:
        raise ValueError("limit must be greater than zero.")

    connection = get_connection()

    try:
        if machine_id:
            rows = connection.execute(
                """
                SELECT *
                FROM machine_runs
                WHERE machine_id = ?
                ORDER BY run_id DESC
                LIMIT ?
                """,
                (machine_id, limit)
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM machine_runs
                ORDER BY run_id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def list_machine_errors(
    machine_id: str | None = None,
    limit: int = 100
) -> list[dict]:
    """Retrieve recent errors, optionally filtered by machine."""

    _validate_counter("limit", limit)

    if limit == 0:
        raise ValueError("limit must be greater than zero.")

    connection = get_connection()

    try:
        if machine_id:
            rows = connection.execute(
                """
                SELECT
                    e.*,
                    r.machine_id,
                    r.cycle_id,
                    r.stage
                FROM machine_errors e
                JOIN machine_runs r
                    ON e.run_id = r.run_id
                WHERE r.machine_id = ?
                ORDER BY e.error_id DESC
                LIMIT ?
                """,
                (machine_id, limit)
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT
                    e.*,
                    r.machine_id,
                    r.cycle_id,
                    r.stage
                FROM machine_errors e
                JOIN machine_runs r
                    ON e.run_id = r.run_id
                ORDER BY e.error_id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
