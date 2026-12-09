
import hashlib
import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def calculate_file_hash(file_path: Path) -> str:
    """Calculate the SHA-256 checksum of a file."""

    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def copy_source_files(
    discovered_files: list[dict],
    destination: Path,
    on_error=None,
) -> list[dict]:
    """
    Copy discovered files into local storage.

    Each content version receives its own filename based on SHA-256.
    Existing identical snapshots are reused rather than overwritten.
    """

    destination.mkdir(parents=True, exist_ok=True)

    collected = []

    for file_info in discovered_files:
        source = file_info["path"]
        temp_target = destination / f"{source.name}.part"

        try:
            if not source.is_file():
                raise FileNotFoundError(f"Source file not found: {source}")

            # Copy to a temporary file first.
            shutil.copy2(source, temp_target)

            # Hash the copied snapshot, not the original source.
            sha256 = calculate_file_hash(temp_target)

            # Preserve different content versions separately.
            version_name = (
                f"{source.stem}__{sha256}{source.suffix.lower()}"
            )
            target = destination / version_name

            if target.exists():
                temp_target.unlink()
                logger.info(
                    "Identical snapshot already collected: %s",
                    target.name,
                )
                copied = False
            else:
                temp_target.replace(target)
                logger.info("Collected locally: %s", target.name)
                copied = True

            collected.append({
                "source": source,
                "target": target,
                "original_name": source.name,
                "source_mtime_ns": file_info["source_mtime_ns"],
                "size_bytes": target.stat().st_size,
                "sha256": sha256,
                "copied": copied,
            })

        except OSError as error:
            logger.exception("Failed to collect: %s", source.name)

            if temp_target.exists():
                try:
                    temp_target.unlink()
                except OSError:
                    logger.exception(
                        "Failed to remove temporary file: %s",
                        temp_target,
                    )

            if on_error is not None:
                on_error(source, error)

    logger.info(
        "Collection processing completed. "
        "%d file snapshots available locally.",
        len(collected),
    )

    return collected
