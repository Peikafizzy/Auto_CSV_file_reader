import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Machine:
    machine_id: str
    machine_type: str | None
    ip: str | None
    enabled: bool
    source_directory: Path


class MachineRegistry:
    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)

        self.application: dict[str, Any] = {}
        self.environment: str = ""
        self.debug: bool = False
        self.collection_interval_seconds: int = 300

        self.machines: dict[str, Machine] = {}

        logger.info("Initializing machine registry")
        self._load()

    def _load(self) -> None:
        logger.info("Loading machine configuration: %s", self.config_path)

        if not self.config_path.is_file():
            logger.error(
                "Configuration file not found: %s",
                self.config_path
            )
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )

        with self.config_path.open("r", encoding="utf-8") as file:
            documents = list(yaml.safe_load_all(file))

        if not documents or not isinstance(documents[0], dict):
            logger.error("Invalid YAML configuration: %s", self.config_path)
            raise ValueError("Invalid YAML configuration.")

        # Document 1: Shared configuration
        shared = documents[0]
        self.application = shared.get("application", {})

        self.environment = self.application.get(
            "active_environment"
        )

        if not self.environment:
            logger.error("application.active_environment is missing")
            raise ValueError("application.active_environment is missing.")

        self.collection_interval_seconds = self.application.get(
            "collection_interval_seconds", 300
        )

        logger.info(
            "Active environment selected: %s",
            self.environment
        )

        # Find the selected environment document
        environment_config = next(
            (
                doc for doc in documents[1:]
                if isinstance(doc, dict)
                and doc.get("environment") == self.environment
            ),
            None,
        )

        if environment_config is None:
            logger.error(
                "Environment '%s' not found in YAML",
                self.environment
            )
            raise ValueError(
                f"Environment '{self.environment}' not found in YAML."
            )

        self.debug = environment_config.get("debug", False)

        # Register machines from the selected environment only
        for item in environment_config.get("machines", []):
            machine_id = item.get("machine_id")

            if not machine_id:
                logger.error("Machine entry is missing machine_id")
                raise ValueError("Machine entry is missing machine_id.")

            if machine_id in self.machines:
                logger.error(
                    "Duplicate machine_id found: %s",
                    machine_id
                )
                raise ValueError(
                    f"Duplicate machine_id: {machine_id}"
                )

            machine = Machine(
                machine_id=machine_id,
                machine_type=item.get("machine_type"),
                ip=item.get("ip"),
                enabled=item.get("enabled", True),
                source_directory=Path(item["source_directory"]),
            )

            self.machines[machine_id] = machine

            if machine.enabled:
                logger.info(
                    "Machine registered: %s | Type: %s | Source: %s",
                    machine.machine_id,
                    machine.machine_type,
                    machine.source_directory
                )
            else:
                logger.warning(
                    "Machine registered but disabled: %s",
                    machine.machine_id
                )

        logger.info(
            "Machine registry loaded: %d machines registered",
            len(self.machines)
        )

    def get_machine(self, machine_id: str) -> Machine:
        try:
            return self.machines[machine_id]
        except KeyError:
            logger.error(
                "Machine '%s' is not registered",
                machine_id
            )
            raise KeyError(
                f"Machine '{machine_id}' is not registered."
            ) from None

    def get_enabled_machines(self) -> list[Machine]:
        enabled_machines = [
            machine
            for machine in self.machines.values()
            if machine.enabled
        ]

        logger.info(
            "Retrieved %d enabled machines",
            len(enabled_machines)
        )

        return enabled_machines

    def get_processor_type(self, machine_id: str) -> str:
        machine = self.get_machine(machine_id)

        if not machine.machine_type:
            logger.error(
                "Machine '%s' has no machine_type configured "
                "for environment '%s'",
                machine_id,
                self.environment
            )
            raise ValueError(
                f"Machine '{machine_id}' has no machine_type "
                f"configured for environment '{self.environment}'."
            )

        logger.debug(
            "Processor type for machine '%s': %s",
            machine_id,
            machine.machine_type
        )

        return machine.machine_type
