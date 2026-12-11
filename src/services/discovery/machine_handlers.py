import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from src.services.discovery import nemstek, nordson
from src.services.processing.nordson_processor import process_nordson_files
from src.services.processing.nemstek_processor import process_nemstek_files

logger = logging.getLogger(__name__)

DiscoveryHandler = Callable[[Path], list[dict]]
ProcessorHandler = Callable[[Path, Path], list[Path]]


@dataclass(frozen=True)
class MachineHandlers:
    discovery: DiscoveryHandler
    processor: ProcessorHandler | None = None


_HANDLERS: dict[str, MachineHandlers] = {}


def register_machine_handlers(
    machine_type: str,
    *,
    discovery: DiscoveryHandler,
    processor: ProcessorHandler | None = None,
) -> None:
    """Register handlers for one machine type."""
    if not isinstance(machine_type, str) or not machine_type.strip():
        raise ValueError("Machine type cannot be empty.")

    key = machine_type.strip().lower()

    if key in _HANDLERS:
        raise ValueError(
            f"Handlers already registered for machine type: {key}"
        )

    _HANDLERS[key] = MachineHandlers(
        discovery=discovery,
        processor=processor,
    )

    logger.debug("Registered machine handlers: %s", key)


def get_machine_handlers(machine_type: str) -> MachineHandlers:
    """Resolve handlers using machine_type from application.yml."""
    if not isinstance(machine_type, str) or not machine_type.strip():
        raise ValueError(
            "Machine configuration is missing a valid machine_type."
        )

    key = machine_type.strip().lower()

    try:
        return _HANDLERS[key]
    except KeyError as error:
        supported = ", ".join(sorted(_HANDLERS))

        raise ValueError(
            f"Unsupported machine type '{machine_type}'. "
            f"Registered types: {supported}"
        ) from error


register_machine_handlers(
    "nordson",
    discovery=nordson.discover_source_files,
    processor=process_nordson_files,
)

register_machine_handlers(
    "nemstek",
    discovery=nemstek.discover_source_files,
    processor=process_nemstek_files,

)