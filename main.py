import logging

from src.utils.logging_config import setup_logging
from src.app.application import run_application


def main():
    setup_logging()

    logger = logging.getLogger(__name__)
    logger.info("AlarmAutomation starting")

    try:
        run_application()
        logger.info("AlarmAutomation completed successfully")

    except Exception:
        logger.exception("AlarmAutomation terminated unexpectedly")
        raise


if __name__ == "__main__":
    main()
