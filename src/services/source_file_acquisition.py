import logging
import shutil
from pathlib import Path
from uuid import uuid4

from src.database.source_registry import (
    calculate_sha256,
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
    """Reuse an unchanged snapshot or atomically publish the latest version.

    The remote source is read-only. Size and modification time are used only
    to detect changes during discovery, hashing, and copying. SHA-256 is the
    content identity used by the source registry.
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

    # Discovery metadata must still describe the source before hashing it.
    source_before_hash = source.stat()
    if (
        source_before_hash.st_size != expected_size
        or source_before_hash.st_mtime_ns != expected_mtime_ns
    ):
        raise RuntimeError(
            f"Source changed after discovery; retry next cycle: {source}"
        )

    source_sha256 = calculate_sha256(source)

    # Detect a write that happened while the source was being hashed.
    source_after_hash = source.stat()
    if (
        source_after_hash.st_size != expected_size
        or source_after_hash.st_mtime_ns != expected_mtime_ns
    ):
        raise RuntimeError(
            f"Source changed while calculating checksum; retry next cycle: {source}"
        )

    cached = find_cached_source(
        machine_id=machine_id,
        source_path=source_path,
        source_sha256=source_sha256,
        raw_root=raw_root,
    )

    if cached is not None:
        logger.info("Unchanged source already registered: %s", source.name)
        return {
            "status": "skipped",
            "source_id": cached["source_id"],
            "source": source,
            "local_path": cached["local_path"],
        }

    target_directory = raw_root / machine_id / source_relative_path.parent
    target_directory.mkdir(parents=True, exist_ok=True)

    target_path = target_directory / source.name
    temporary_path = target_directory / f"{source.name}.{uuid4().hex}.part"
    backup_path = target_directory / f"{source.name}.{uuid4().hex}.bak"
    backup_created = False

    try:
        shutil.copy2(source, temporary_path)

        # Ensure the remote source remained stable during the copy.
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

        copied_sha256 = calculate_sha256(temporary_path)
        if copied_sha256 != source_sha256:
            raise IOError(
                f"Copied content checksum mismatch for {source}; "
                "retry acquisition next cycle."
            )

        # Keep a temporary rollback copy until the registry update succeeds.
        # It is removed after success and is not retained as a raw-file archive.
        if target_path.is_file():
            shutil.copy2(target_path, backup_path)
            backup_created = True

        temporary_path.replace(target_path)

        try:
            source_id = register_source_file(
                machine_id=machine_id,
                file_path=target_path,
                raw_root=raw_root,
                source_path=source_path,
                source_mtime_ns=expected_mtime_ns,
                sha256=source_sha256,
            )
        except Exception:
            # Keep the prior local snapshot consistent with the prior registry
            # record if registration fails.
            if backup_created:
                try:
                    backup_path.replace(target_path)
                    backup_created = False
                except OSError:
                    # Preserve the rollback file if restoration itself fails.
                    logger.exception(
                        "Failed to restore previous snapshot; "
                        "rollback copy preserved at: %s",
                        backup_path,
                    )
            else:
                target_path.unlink(missing_ok=True)
            raise

        # Registration succeeded; the rollback copy can now be discarded.
        backup_created = False
        logger.info("Acquired latest source: %s", target_path)
        return {
            "status": "acquired",
            "source_id": source_id,
            "source": source,
            "local_path": target_path,
        }

    finally:
        cleanup_files = [temporary_path]
        if not backup_created:
            cleanup_files.append(backup_path)

        for temporary_file in cleanup_files:
            if temporary_file.exists():
                try:
                    temporary_file.unlink()
                except OSError:
                    logger.exception(
                        "Failed to remove temporary acquisition file: %s",
                        temporary_file,
                    )