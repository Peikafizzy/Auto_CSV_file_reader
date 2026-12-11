import logging
from datetime import datetime
from threading import Event
from uuid import uuid4

from src.config.paths import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    create_directories,
)
from src.config.settings import load_machines, load_settings
from src.database.machine_runs import (
    finish_machine_run,
    record_machine_error,
    start_machine_run,
)
from src.database.migrate import migrate_database
from src.services.discovery.machine_handlers import get_machine_handlers
from src.services.source_file_acquisition import acquire_source_file
from src.utils.collection_report import (
    MachineCollectionResult,
    write_collection_report,
)

logger = logging.getLogger(__name__)

shutdown_event = Event()


def collect_once(
    machines: list[dict],
) -> list[MachineCollectionResult]:
    """Run one acquisition and configured processing cycle."""
    results = []
    cycle_id = uuid4().hex

    for machine in machines:
        machine_id = machine["machine_id"]

        if not machine["enabled"]:
            logger.info(
                "Skipping disabled machine: %s",
                machine_id,
            )
            continue

        result = MachineCollectionResult(
            machine_id=machine_id,
        )

        try:
            run_id = start_machine_run(
                cycle_id=cycle_id,
                machine_id=machine_id,
                stage="acquisition",
            )

        except Exception as error:
            result.status = "failed"
            result.error_message = (
                f"Failed to start machine run: {error}"
            )

            logger.exception(
                "Failed to start machine run: %s",
                machine_id,
            )

            results.append(result)
            continue

        discovered_count = 0
        failed_count = 0
        processing_failed = False

        try:
            machine_root = machine["source_directory"]
            machine_type = machine.get("machine_type")

            handlers = get_machine_handlers(machine_type)

            logger.info(
                "Starting acquisition: machine=%s type=%s",
                machine_id,
                machine_type,
            )

            discovered = handlers.discovery(machine_root)
            discovered_count = len(discovered)

            for file_info in discovered:
                try:
                    outcome = acquire_source_file(
                        machine_id=machine_id,
                        machine_root=machine_root,
                        file_info=file_info,
                        raw_root=RAW_DATA_DIR,
                    )

                    if outcome["status"] == "acquired":
                        result.files_collected += 1
                    else:
                        result.files_skipped += 1

                except Exception as error:
                    failed_count += 1

                    message = (
                        f"{file_info['path']}: {error}"
                    )

                    logger.exception(
                        "Failed to acquire source file: %s",
                        file_info["path"],
                    )

                    if result.error_message:
                        result.error_message += "; " + message
                    else:
                        result.error_message = message

                    try:
                        record_machine_error(
                            run_id=run_id,
                            operation="acquisition",
                            error=error,
                            source_path=str(file_info["path"]),
                        )

                    except Exception:
                        logger.exception(
                            "Failed to record acquisition error: %s",
                            machine_id,
                        )

            if handlers.processor is not None:
                try:
                    logger.info(
                        "Starting processing: machine=%s",
                        machine_id,
                    )

                    processed_files = handlers.processor(
                        RAW_DATA_DIR / machine_id,
                        PROCESSED_DATA_DIR / machine_id,
                    )

                    logger.info(
                        "Processing finished: machine=%s "
                        "output_files=%d",
                        machine_id,
                        len(processed_files),
                    )

                except Exception as error:
                    processing_failed = True

                    message = f"Processing failed: {error}"

                    if result.error_message:
                        result.error_message += "; " + message
                    else:
                        result.error_message = message

                    logger.exception(
                        "Processing failed for machine: %s",
                        machine_id,
                    )

                    try:
                        record_machine_error(
                            run_id=run_id,
                            operation="processing",
                            error=error,
                        )

                    except Exception:
                        logger.exception(
                            "Failed to record processing error: %s",
                            machine_id,
                        )

            else:
                logger.info(
                    "No processor registered for machine type '%s'; "
                    "acquisition only: %s",
                    machine_type,
                    machine_id,
                )

            if failed_count or processing_failed:
                result.status = (
                    "partial"
                    if result.files_collected or result.files_skipped
                    else "failed"
                )
            else:
                result.status = "success"

        except Exception as error:
            failed_count += 1

            result.status = (
                "partial"
                if result.files_collected or result.files_skipped
                else "failed"
            )

            if result.error_message:
                result.error_message += "; " + str(error)
            else:
                result.error_message = str(error)

            logger.exception(
                "Acquisition failed for machine: %s",
                machine_id,
            )

            try:
                record_machine_error(
                    run_id=run_id,
                    operation="discovery_or_configuration",
                    error=error,
                )

            except Exception:
                logger.exception(
                    "Failed to record discovery/configuration error: %s",
                    machine_id,
                )

        finally:
            result.files_discovered = discovered_count
            result.files_failed = failed_count

            try:
                finish_machine_run(
                    run_id=run_id,
                    status=result.status,
                    files_discovered=discovered_count,
                    files_copied=result.files_collected,
                    files_skipped=result.files_skipped,
                    files_failed=failed_count,
                )

            except Exception as error:
                logger.exception(
                    "Failed to finish machine run: %s",
                    machine_id,
                )

                message = (
                    f"Failed to finalize machine run: {error}"
                )

                if result.error_message:
                    result.error_message += "; " + message
                else:
                    result.error_message = message

                result.status = (
                    "partial"
                    if result.files_collected or result.files_skipped
                    else "failed"
                )

        logger.info(
            "Machine %s finished: discovered=%d acquired=%d "
            "unchanged=%d failed=%d status=%s",
            machine_id,
            discovered_count,
            result.files_collected,
            result.files_skipped,
            failed_count,
            result.status,
        )

        results.append(result)

    return results


def run_application() -> None:
    create_directories()

    applied = migrate_database()

    if applied:
        logger.info(
            "Database migrations applied: %s",
            ", ".join(applied),
        )

    settings = load_settings()
    machines = load_machines()

    interval = settings["collection_interval_seconds"]

    logger.info(
        "Running environment: %s",
        settings["environment"],
    )

    logger.info(
        "Collection interval: %d seconds",
        interval,
    )

    if not any(machine["enabled"] for machine in machines):
        logger.warning("No enabled machines configured")
        return

    logger.info("Periodic acquisition started")

    try:
        while not shutdown_event.is_set():
            logger.info("Starting acquisition cycle")

            started_at = datetime.now().astimezone()

            results = collect_once(machines)

            try:
                json_path, csv_path = write_collection_report(
                    results,
                    started_at,
                )

                logger.info(
                    "Collection reports generated: %s, %s",
                    json_path,
                    csv_path,
                )

            except Exception:
                logger.exception(
                    "Failed to generate collection reports"
                )

            logger.info(
                "Acquisition cycle finished. Next scan in %d seconds",
                interval,
            )

            shutdown_event.wait(interval)

    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")

    finally:
        logger.info("AlarmAutomation stopped")