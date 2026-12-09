from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Runtime data
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Database
DATABASE_DIR = PROJECT_ROOT / "database"
DATABASE_PATH = DATABASE_DIR / "alarm_automation.db"

# Logs and reports
LOG_DIR = PROJECT_ROOT / "logs"
REPORT_DIR = LOG_DIR / "collection"


def create_directories():
    for directory in (
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        DATABASE_DIR,
        LOG_DIR,
        REPORT_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)