import json
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).resolve().parent
ENVIRONMENTS_DIR = CONFIG_DIR / "environments"

DEFAULT_ENVIRONMENT = "development"

VALID_ENVIRONMENTS = {
    "development",
    "testing",
    "production"
}


def load_settings() -> dict:
    """
    Load configuration based on ALARM_ENV.
    """

    environment = os.getenv(
        "ALARM_ENV",
        DEFAULT_ENVIRONMENT
    ).lower()

    if environment not in VALID_ENVIRONMENTS:
        raise ValueError(
            f"Invalid environment: {environment}"
        )

    config_file = ENVIRONMENTS_DIR / f"{environment}.json"

    if not config_file.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {config_file}"
        )

    try:
        with config_file.open("r", encoding="utf-8-sig") as file:
            settings = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON configuration: {config_file}"
        ) from error

    interval = settings.get("collection_interval_seconds")

    if not isinstance(interval, int) or isinstance(interval, bool) or interval <= 0:
        raise ValueError("Invalid collection_interval_seconds")

    if not isinstance(settings, dict):
        raise ValueError("Configuration must be a JSON object")

    if settings.get("environment") != environment:
        raise ValueError(
            "Configuration environment does not match ALARM_ENV"
        )

    if not isinstance(settings.get("debug"), bool):
        raise ValueError("Missing or invalid 'debug' setting")

    logger.info(
        "Configuration loaded: %s",
        environment
    )

    return settings


def load_machines() -> list[dict]:
    """
    Load and validate machine inventory.
    Return enabled machines only.
    """

    machines_file = CONFIG_DIR / "machines.json"

    if not machines_file.is_file():
        raise FileNotFoundError(
            f"Machine inventory not found: {machines_file}"
        )

    try:
        with machines_file.open("r", encoding="utf-8-sig") as file:
            inventory = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid machine inventory JSON: {machines_file}"
        ) from error

    if not isinstance(inventory, dict):
        raise ValueError("Machine inventory must be a JSON object")

    machines = inventory.get("machines")

    if not isinstance(machines, list):
        raise ValueError("'machines' must be a list")

    enabled_machines = []
    machine_ids = set()

    for machine in machines:

        if not isinstance(machine, dict):
            raise ValueError("Each machine entry must be an object")

        required_fields = {
            "machine_id",
            "ip_address",
            "share_name",
            "enabled"
        }

        if not required_fields.issubset(machine):
            raise ValueError(
                f"Machine entry missing fields: {machine}"
            )

        machine_id = machine["machine_id"]
        ip_address = machine["ip_address"]
        share_name = machine["share_name"]
        enabled = machine["enabled"]

        if not isinstance(machine_id, str) or not machine_id.strip():
            raise ValueError("Invalid machine_id")

        if machine_id in machine_ids:
            raise ValueError(f"Duplicate machine_id: {machine_id}")

        machine_ids.add(machine_id)

        if not isinstance(ip_address, str):
            raise ValueError(f"Invalid IP address for {machine_id}")

        if not isinstance(share_name, str):
            raise ValueError(f"Invalid share name for {machine_id}")

        if not isinstance(enabled, bool):
            raise ValueError(f"Invalid enabled status for {machine_id}")

        if not enabled:
            continue

        if not ip_address.strip() or not share_name.strip():
            raise ValueError(
                f"Enabled machine has incomplete configuration: {machine_id}"
            )

        enabled_machines.append(machine)

    logger.info(
        "Machine inventory loaded. Enabled machines: %d",
        len(enabled_machines)
    )

    return enabled_machines
