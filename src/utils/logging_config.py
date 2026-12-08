import logging
from datetime import datetime
from pathlib import Path


def setup_logging():
    project_root = Path(__file__).resolve().parent.parent

    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    # One new log file per application launch
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = log_dir / f"{timestamp}_automation.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File output: exclusive creation prevents accidental reuse
    file_handler = logging.FileHandler(
        filename=log_file,
        mode="x",
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # Console output
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            file_handler,
            console_handler
        ],
        force=True
    )

    logging.info("Logging system initialized")
    logging.info("Log file: %s", log_file)
