
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


def setup_logging():
    # Project root directory
    project_root = Path(__file__).resolve().parent.parent

    # Create logs directory if it doesn't exist
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "automation.log"

    # Rotate logs daily, retain the latest 30 backup files
    file_handler = TimedRotatingFileHandler(
        filename=log_file,
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8"
    )

    # Log format
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler.setFormatter(formatter)

    # Console output
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            file_handler,
            console_handler
        ],
        force=True
    )

    logging.info("Logging system initialized")
