import logging
import os
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = Path(__file__).with_name("application.yml")


def _load_configuration() -> tuple[dict, dict]:
    """Load shared settings and the selected environment profile."""

    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {CONFIG_FILE}"
        )

    try:
        with CONFIG_FILE.open("r", encoding="utf-8-sig") as file:
            documents = list(yaml.safe_load_all(file))
    except yaml.YAMLError as error:
        raise ValueError("Invalid YAML configuration.") from error

    if len(documents) < 2:
        raise ValueError("No environment profiles found in application.yml.")

    shared = documents[0]

    if not isinstance(shared, dict):
        raise ValueError("Shared configuration must be a YAML mapping.")

    application = shared.get("application")

    if not isinstance(application, dict):
        raise ValueError("Missing application configuration.")

    active_environment = (
        os.getenv("ALARM_ENV")
        or application.get("active_environment")
    )

    if not isinstance(active_environment, str) or not active_environment.strip():
        raise ValueError("Invalid active_environment.")

    active_environment = active_environment.strip()

    interval = application.get("collection_interval_seconds")

    if (
        isinstance(interval, bool)
        or not isinstance(interval, int)
        or interval <= 0
    ):
        raise ValueError(
            "collection_interval_seconds must be a positive integer."
        )

    # Build environment lookup.
    profiles = {}

    for profile in documents[1:]:
        if profile is None:
            continue

        if not isinstance(profile, dict):
            raise ValueError("Environment profile must be a YAML mapping.")

        environment = profile.get("environment")

        if not isinstance(environment, str) or not environment.strip():
            raise ValueError("Environment profile has no valid name.")

        environment = environment.strip()

        if environment in profiles:
            raise ValueError(
                f"Duplicate environment profile: {environment}"
            )

        profiles[environment] = profile

    if active_environment not in profiles:
        raise ValueError(
            f"Environment '{active_environment}' not found in application.yml."
        )

    selected_profile = profiles[active_environment]

    if not isinstance(selected_profile.get("debug"), bool):
        raise ValueError("Environment debug must be true or false.")

    logger.info("Loaded environment: %s", active_environment)

    return application, selected_profile


def load_settings() -> dict:
    """Load general application settings."""

    application, profile = _load_configuration()

    return {
        "environment": profile["environment"],
        "debug": profile["debug"],
        "collection_interval_seconds": (
            application["collection_interval_seconds"]
        )
    }


def load_machines() -> list[dict]:
    """Load machine definitions from the selected environment."""

    _, profile = _load_configuration()

    machines = profile.get("machines")

    if not isinstance(machines, list):
        raise ValueError("Environment machines must be a list.")

    validated_machines = []
    machine_ids = set()

    for machine in machines:
        if not isinstance(machine, dict):
            raise ValueError("Machine configuration must be a mapping.")

        machine_id = machine.get("machine_id")
        enabled = machine.get("enabled")

        if not isinstance(machine_id, str) or not machine_id.strip():
            raise ValueError("Machine ID cannot be empty.")

        machine_id = machine_id.strip()

        if machine_id in machine_ids:
            raise ValueError(f"Duplicate machine ID: {machine_id}")

        machine_ids.add(machine_id)

        if not isinstance(enabled, bool):
            raise ValueError(
                f"Machine '{machine_id}': enabled must be true or false."
            )

        source_directory = machine.get("source_directory")

        if enabled:
            if (
                not isinstance(source_directory, str)
                or not source_directory.strip()
            ):
                raise ValueError(
                    f"Machine '{machine_id}' has no source directory."
                )

            source_path = Path(source_directory)

            if not source_path.is_absolute():
                source_path = PROJECT_ROOT / source_path

        else:
            source_path = None

        validated_machines.append({
            **machine,
            "machine_id": machine_id,
            "enabled": enabled,
            "source_directory": source_path
        })

    return validated_machines