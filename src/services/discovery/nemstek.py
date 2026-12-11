import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

LOG_DIRECTORY = Path("logs")
SUPPORTED_EXTENSIONS = {".log"}


def discover_source_files(machine_root: Path) -> list[dict]:
    """Discover supported Nemstek log files."""

    machine_root = Path(machine_root)

    if not machine_root.exists():
        raise FileNotFoundError(f"Directory not found: {machine_root}")

    if not machine_root.is_dir():
        raise NotADirectoryError(f"Not a directory: {machine_root}")

    directory = machine_root / LOG_DIRECTORY

    if not directory.exists():
        logger.warning("Nemstek log directory not found: %s", directory)
        return []

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    logger.info("Scanning Nemstek directory: %s", directory)

    discovered = []

    for file_path in sorted(directory.iterdir()):
        if not file_path.is_file():
            continue

        extension = file_path.suffix.lower()

        if extension != ".log" or not file_path.name.lower().startswith("alarm_"):
            continue

        try:
            file_info = file_path.stat()

            discovered.append({
                "name": file_path.name,
                "path": file_path,
                "extension": extension,
                "size_bytes": file_info.st_size,
                "modified_time": datetime.fromtimestamp(
                    file_info.st_mtime
                ).astimezone(),
                "source_mtime_ns": file_info.st_mtime_ns,
            })

            logger.info("Discovered Nemstek file: %s", file_path.name)

        except OSError:
            logger.exception(
                "Failed to inspect Nemstek file: %s",
                file_path,
            )

    logger.info(
        "Nemstek discovery completed. Found %d supported files.",
        len(discovered),
    )

    return discovered