import logging

from src.config.settings import load_machines
from src.app.application import collect_once


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)


if __name__ == "__main__":
    machines = load_machines()
    collect_once(machines)