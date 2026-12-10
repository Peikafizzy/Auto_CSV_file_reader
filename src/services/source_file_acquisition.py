import logging
import shutil
from pathlib import Path
from uuid import uuid4
from src.database.source_registry import (
    find_cached_source,
    register_source_file,
)

logger = logging.getLogger(__name__)


def acquire_source_file(
    machine_id: str,
    machine_root: Path,
    file_info: dict,
    raw_root: Path,
) -> dict:
    """
    Reuse an unchanged local snapshot or replace it with the latest version.

    The remote source is read-only. A local copy is published only after
    the source size and modification timestamp remain stable during copying.
    """

    machine_root = Path(machine_root).resolve(strict=True)
    source = Path(file_info["path"]).resolve(strict=True)
    raw_root = Path(raw_root).resolve()

    try:
        source_relative_path = source.relative_to(machine_root)
    except ValueError as error:
        raise ValueError(
            f"Source file is outside machine root: {source}"
        ) from error

    source_path = str(source)
    expected_size = file_info["size_bytes"]
    expected_mtime_ns = file_info["source_mtime_ns"]

    cached = find_cached_source(
        machine_id=machine_id,
        source_path=source_path,
        source_size_bytes=expected_size,
        source_mtime_ns=expected_mtime_ns,
        raw_root=raw_root,
    )

    if cached is not None:
        logger.info("Unchanged source already available: %s", source.name)
        return {
            "status": "skipped",
            "source_id": cached["source_id"],
            "source": source,
            "local_path": cached["local_path"],
        }

    target_directory = (
        raw_root / machine_id / source_relative_path.parent
    )
    target_directory.mkdir(parents=True, exist_ok=True)

    target_path = target_directory / source.name
    temporary_path = target_directory / f"{source.name}.{uuid4().hex}.part"

    try:
        shutil.copy2(source, temporary_path)

        # Ensure the remote source did not change during copying.
        source_after_copy = source.stat()

        if (
            source_after_copy.st_size != expected_size
            or source_after_copy.st_mtime_ns != expected_mtime_ns
        ):
            raise RuntimeError(
                f"Source changed during acquisition; retry next cycle: {source}"
            )

        copied_size = temporary_path.stat().st_size

        if copied_size != expected_size:
            raise IOError(
                f"Incomplete copy for {source}: "
                f"expected {expected_size} bytes, got {copied_size}"
            )

        # Replace the previous local snapshot.
        temporary_path.replace(target_path)

        source_id = register_source_file(
            machine_id=machine_id,
            file_path=target_path,
            raw_root=raw_root,
            source_path=source_path,
            source_mtime_ns=expected_mtime_ns,
        )

        logger.info("Acquired latest source: %s", target_path)

        return {
            "status": "acquired",
            "source_id": source_id,
            "source": source,
            "local_path": target_path,
        }

    except Exception:
        if temporary_path.exists():
            try:
                temporary_path.unlink()
            except OSError:
                logger.exception(
                    "Failed to remove incomplete temporary copy: %s",
                    temporary_path,
                )
        raise

