import logging
from src.config.paths import RAW_DATA_DIR
from threading import Event
from datetime import datetime
from src.database.connection import initialize_database

from src.config.settings import load_settings, load_machines
from src.services.source_file_acquisition import (
    discover_source_files,
    copy_source_files
)
from src.database.source_registry import register_source_file
from src.utils.collection_report import (
    MachineCollectionResult,
    write_collection_report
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
        copy_errors = []

        def record_copy_error(source, error):
            message = f"{source}: {error}"
            errors.append(message)
            copy_errors.append(message)

        source_directory = machine["source_directory"]

        destination = (
                RAW_DATA_DIR
                / machine_id
                / source_directory.parent.name
                / source_directory.name
        )

        try:
            logger.info("Starting collection: %s", machine_id)

            discovered = discover_source_files(source_directory)

            csv_files = [
                file_info
                for file_info in discovered
                if file_info["extension"] == ".csv"
            ]

            copied_files = copy_source_files(
                csv_files,
                destination,
                on_error=record_copy_error
            )

            result.files_collected = len(copied_files)
            result.files_skipped = (
                len(csv_files) - len(copied_files) - len(copy_errors)
            )

            registered_count = 0

            for file_info in csv_files:
                local_file = destination / file_info["name"]

                if not local_file.is_file():
                    logger.warning(
                        "Local file unavailable, skipping registration: %s",
                        local_file
                    )
                    continue

                try:
                    source_id = register_source_file(
                        machine_id=machine_id,
                        file_path=local_file,
                        raw_root=RAW_DATA_DIR,
                        source_path=str(file_info["path"]),
                        source_mtime_ns=file_info["source_mtime_ns"],
                    )
                    registered_count += 1

                    logger.debug(
                        "Source registered: %s (ID: %s)",
                        local_file.name,
                        source_id
                    )

                except Exception as error:
                    logger.exception(
                        "Failed to register file: %s",
                        local_file.name
                    )
                    errors.append(f"{local_file}: {error}")

            logger.info(
                "Machine %s completed. Discovered: %d, "
                "Copied: %d, Registered: %d",
                machine_id,
                len(csv_files),
                len(copied_files),
                registered_count
            )

            if errors:
                result.status = (
                    "partial" if copied_files or registered_count else "failed"
                )
                result.error_message = "; ".join(errors)

        except Exception as error:
            logger.exception(
                "Collection failed for machine: %s",
                machine_id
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