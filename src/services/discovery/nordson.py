import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

EVENT_DIRECTORY = Path("Datalog") / "Event"
SUPPORTED_EXTENSIONS = {".csv", ".xml"}


def discover_source_files(machine_root: Path) -> list[dict]:
    """Discover supported files in a machine's Datalog/Event directory."""

    machine_root = Path(machine_root)

    if not machine_root.exists():
        raise FileNotFoundError(f"Directory not found: {machine_root}")

    if not machine_root.is_dir():
        raise NotADirectoryError(f"Not a directory: {machine_root}")

    directory = machine_root / EVENT_DIRECTORY

    if not directory.exists():
        logger.warning("Event directory not found: %s", directory)
        return []

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    logger.info("Scanning Nordson directory: %s", directory)
    discovered = []

    for file_path in sorted(directory.iterdir()):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        file_info = file_path.stat()
        discovered.append({
            "name": file_path.name,
            "path": file_path,
            "extension": file_path.suffix.lower(),
            "size_bytes": file_info.st_size,
            "modified_time": datetime.fromtimestamp(
                file_info.st_mtime
            ).astimezone(),
            "source_mtime_ns": file_info.st_mtime_ns,
        })
        logger.info("Discovered file: %s", file_path.name)

    logger.info(
        "Nordson discovery completed. Found %d supported files.",
        len(discovered),
    )
    return discovered
