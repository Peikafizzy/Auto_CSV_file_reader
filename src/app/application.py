import logging
from src.config.paths import RAW_DATA_DIR
from threading import Event
from datetime import datetime
from src.database.connection import initialize_database
from src.config.settings import load_settings, load_machines
from src.services.source_discovery import discover_source_files
from src.services.source_file_acquisition import copy_source_files
from src.utils.collection_report import (
    MachineCollectionResult,
    write_collection_report
)
from src.database.source_registry import (
    register_source_file,
    find_cached_source,
)

logger = logging.getLogger(__name__)

shutdown_event = Event()


def collect_once(machines: list[dict]) -> list[MachineCollectionResult]:
    """Perform one complete CSV collection cycle."""

    results = []

    for machine in machines:
        machine_id = machine["machine_id"]

        if not machine["enabled"]:
            logger.info("Skipping disabled machine: %s", machine_id)
            continue

        result = MachineCollectionResult(machine_id=machine_id)
        errors = []

        source_directory = machine["source_directory"]

        destination = (
            RAW_DATA_DIR
            / machine_id
            / "Datalog"
            / "Event"
        )

        copied_count = 0
        skipped_count = 0
        registered_count = 0

        def record_copy_error(source, error):
            errors.append(f"{source}: {error}")

        try:
            logger.info("Starting collection: %s", machine_id)

            discovered = discover_source_files(
                machine["source_type"],
                source_directory,
            )

            csv_files = [
                file_info
                for file_info in discovered
                if file_info["extension"] == ".csv"
            ]

            for file_info in csv_files:
                source_path = str(file_info["path"])

                try:
                    # 1. Check whether this source version is already cached.
                    cached = find_cached_source(
                        machine_id=machine_id,
                        source_path=source_path,
                        source_size_bytes=file_info["size_bytes"],
                        source_mtime_ns=file_info["source_mtime_ns"],
                        raw_root=RAW_DATA_DIR,
                    )

                    if cached is not None:
                        skipped_count += 1

                        logger.info(
                            "Unchanged file already collected: %s",
                            file_info["name"],
                        )
                        continue

                    # 2. Acquire the file if it is new or changed.
                    acquired_files = copy_source_files(
                        [file_info],
                        destination,
                        on_error=record_copy_error,
                    )

                    if not acquired_files:
                        continue

                    acquired = acquired_files[0]
                    local_file = acquired["target"]

                    if acquired["copied"]:
                        copied_count += 1
                    else:
                        skipped_count += 1

                    # 3. Register the actual versioned local snapshot.
                    source_id = register_source_file(
                        machine_id=machine_id,
                        file_path=local_file,
                        raw_root=RAW_DATA_DIR,
                        source_path=source_path,
                        source_mtime_ns=file_info["source_mtime_ns"],
                    )

                    registered_count += 1

                    logger.debug(
                        "Source registered: %s (ID: %s)",
                        local_file.name,
                        source_id,
                    )

                except Exception as error:
                    logger.exception(
                        "Failed to process file: %s",
                        file_info["name"],
                    )
                    errors.append(
                        f"{file_info['path']}: {error}"
                    )

            result.files_collected = copied_count
            result.files_skipped = skipped_count

            logger.info(
                "Machine %s completed. "
                "Discovered: %d, Newly copied: %d, "
                "Skipped: %d, Registered: %d",
                machine_id,
                len(csv_files),
                copied_count,
                skipped_count,
                registered_count,
            )

            if errors:
                result.status = (
                    "partial"
                    if copied_count or skipped_count or registered_count
                    else "failed"
                )
                result.error_message = "; ".join(errors)

        except Exception as error:
            logger.exception(
                "Collection failed for machine: %s",
                machine_id,
            )
            result.status = "failed"
            result.error_message = str(error)

        results.append(result)

    return results


def run_application() -> None:
    initialize_database()
    settings = load_settings()

    interval = settings["collection_interval_seconds"]

    machines = load_machines()

    logger.info("Running environment: %s", settings["environment"])
    logger.info("Collection interval: %d seconds", interval)

    if not machines:
        logger.warning("No machines configured")
        return

    logger.info("Periodic collection started")

    try:
        while not shutdown_event.is_set():
            logger.info("Starting collection cycle")

            started_at = datetime.now().astimezone()

            results = collect_once(machines)

            try:
                json_path, csv_path = write_collection_report(results, started_at)

                logger.info("Collection reports generated:")
                logger.info("JSON: %s", json_path)
                logger.info("CSV: %s", csv_path)

            except Exception:
                logger.exception("Failed to generate collection reports")

            logger.info(
                "Collection cycle finished. Next scan in %d seconds",
                interval
            )

            shutdown_event.wait(interval)

    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")

    finally:
        logger.info("AlarmAutomation stopped")