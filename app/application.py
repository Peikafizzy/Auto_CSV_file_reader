import logging
import os
from pathlib import Path

from config.settings import load_settings, load_machines
from services.file_collector import discover_files, collect_files

logger = logging.getLogger(__name__)


network_root_value = os.getenv("ALARM_SOURCE_ROOT")

def run_application():
    logger.info("Application workflow started")

    # Load configuration
    settings = load_settings()
    machines = load_machines()

    logger.info(
        "Running environment: %s",
        settings["environment"]
    )

    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"

    # Only scan these two source folders
    target_folders = [
        Path("AlarmHistory"),
        Path("Datalog") / "Event"
    ]

    if not machines:
        logger.warning("No enabled machines found")
        return

    # Process each enabled machine
    for machine in machines:

        machine_id = machine["machine_id"]

        network_root = Path(
            f"\\\\{machine['ip_address']}\\{machine['share_name']}"
        )

        logger.info(
            "Starting collection for machine: %s",
            machine_id
        )

        for relative_folder in target_folders:

            source_folder = network_root / relative_folder

            # Preserve machine and source-folder identity
            destination = raw_dir / machine_id / relative_folder

            try:
                discovered_files = discover_files(source_folder)

                logger.info(
                    "%s: discovered %d files in %s",
                    machine_id,
                    len(discovered_files),
                    relative_folder
                )

                collected_files = collect_files(
                    discovered_files,
                    destination
                )

                logger.info(
                    "%s: successfully collected %d files",
                    machine_id,
                    len(collected_files)
                )

            except OSError:
                logger.exception(
                    "Collection failed for %s: %s",
                    machine_id,
                    relative_folder
                )

        logger.info(
            "Finished collection for machine: %s",
            machine_id
        )

    logger.info("Application workflow finished")
