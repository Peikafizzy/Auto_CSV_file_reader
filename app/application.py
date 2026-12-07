import logging
import os
from pathlib import Path
from services.file_collector import discover_files, collect_files

logger = logging.getLogger(__name__)


network_root_value = os.getenv("ALARM_SOURCE_ROOT")

if not network_root_value:
    raise EnvironmentError(
        "ALARM_SOURCE_ROOT is not configured"
    )

network_root = Path(network_root_value)

def run_application():
    logger.info("Application workflow started")

     # Temporary SMB testing path
    network_path = Path(
        r"\\10.41.7.227\Plasma_1"
    )
    project_root = Path(__file__).resolve().parent.parent

    discovered_files = discover_files(network_path)

    logger.info(
            "Network discovery returned %d files",
            len(discovered_files)
        )
    
    # Collect files into local raw storage
    raw_dir = project_root / "data" / "raw"

    collected_files = collect_files(discovered_files, raw_dir)

    for file in discovered_files:
        logger.info(
            "Found: %s | Size: %d bytes | Modified: %s",
            file["name"],
            file["size_bytes"],
            file["modified_time"]
        )

    

    # Future workflow:
    # 1. Collect machine files
    # 2. Parse CSV and XML
    # 3. Process alarm events
    # 4. Store records in database
    # 5. Generate reports

    logger.info("Application workflow finished")
