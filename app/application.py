
import logging

from pathlib import Path
from services.file_collector import discover_files


logger = logging.getLogger(__name__)


def run_application():
    logger.info("Application workflow started")

    # Temporary testing directory
    project_root = Path(__file__).resolve().parent.parent
    catch_dir = project_root / "_CATCH"

    # Discover available source files
    discovered_files = discover_files(catch_dir)

    logger.info(
        "File discovery returned %d files",
        len(discovered_files)
    )

    # Future workflow:
    # 1. Collect machine files
    # 2. Parse CSV and XML
    # 3. Process alarm events
    # 4. Store records in database
    # 5. Generate reports

    logger.info("Application workflow finished")
