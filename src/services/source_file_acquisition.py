
import logging
import shutil
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

EVENT_DIRECTORY = Path("Datalog") / "Event"

def discover_source_files(machine_root: Path) -> list[dict]:
    """
    Discover CSV and XML files.
    Only reads file information; does not modify source files.
    """

    if not machine_root.exists():
        raise FileNotFoundError(f"Directory not found: {machine_root}")

    if not machine_root.is_dir():
        raise NotADirectoryError(f"Not a directory: {machine_root}")

    logger.info("Scanning directory: %s", machine_root)

    directory = machine_root / EVENT_DIRECTORY

    for file_path in sorted(directory.iterdir()):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in {".csv", ".xml"}:
            continue

        file_info = file_path.stat()

        machine_root.append({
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
        "Discovery completed. Found %d supported files.",
        len(machine_root)
    )

    return machine_root


def copy_source_files(
    discovered_files: list[dict],
    destination: Path,
    on_error=None
) -> list[dict]:

    destination.mkdir(parents=True, exist_ok=True)

    collected = []

    for file_info in discovered_files:
        source = file_info["path"]
        target = destination / file_info["name"]
        temp_target = target.with_name(target.name + ".part")

        # Avoid overwriting an existing local copy
        if target.exists():
            logger.info("Already collected, skipping copy: %s", source.name)

            collected.append({
                "source": source,
                "target": target,
                "source_mtime_ns": file_info["source_mtime_ns"],
            })
            continue

        try:
            shutil.copy2(source, temp_target)
            temp_target.replace(target)

            collected.append({
                "source": source,
                "target": target,
                "source_mtime_ns": file_info["source_mtime_ns"],
            })

            logger.info("Collected locally: %s", source.name)

        except OSError as error:
            logger.exception("Failed to collect: %s", source.name)

            if temp_target.exists():
                try:
                    temp_target.unlink()
                except OSError:
                    logger.exception(
                        "Failed to remove temporary file: %s",
                        temp_target
                    )

            if on_error is not None:
                on_error(source, error)

    logger.info(
        "Collection processing completed. %d files available locally.",
        len(collected)
    )

    return collected
