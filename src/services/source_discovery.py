import logging
from pathlib import Path

from src.services.discovery import nordson

logger = logging.getLogger(__name__)


def discover_source_files(
    source_type: str,
    machine_root: Path
) -> list[dict]:
    """
    Dispatch file discovery to the appropriate machine-specific module.
    """

    source_type = source_type.strip().lower()

    discovery_handlers = {
        "nordson": nordson.discover_source_files,
    #   "nemstek": nemstek.discover_source_files,

    }

    handler = discovery_handlers.get(source_type)

    if handler is None:
        raise ValueError(
            f"Unsupported source type: {source_type}"
        )

    logger.info(
        "Starting discovery for source type: %s",
        source_type
    )

    return handler(machine_root)
