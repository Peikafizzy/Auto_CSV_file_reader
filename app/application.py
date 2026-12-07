import logging
from threading import Event
import os
from pathlib import Path

from config.settings import load_settings, load_machines
from services.file_collector import discover_files, collect_files

logger = logging.getLogger(__name__)
shutdown_event = Event()

def collect_once(machines):
    """
    Perform one complete collection cycle.
    Move your existing machine/folder collection loop here.
    """

def run_application():
    settings = load_settings()
    interval = settings["collection_interval_seconds"]

    machines = load_machines()

    logger.info("Running environment: %s", settings["environment"])
    logger.info("Collection interval: %d seconds", interval)

    if not machines:
        logger.warning("No enabled machines found")
        return

    logger.info("Periodic collection started")

    try:
        while not shutdown_event.is_set():
            logger.info("Starting collection cycle")

            collect_once(machines)

            logger.info(
                "Collection cycle finished. Next scan in %d seconds",
                interval
            )

            shutdown_event.wait(interval)

    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")

    finally:
        logger.info("AlarmAutomation stopped")
