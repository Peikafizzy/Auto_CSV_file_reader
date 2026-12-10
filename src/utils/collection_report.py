import csv
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from src.config.paths import REPORT_DIR

logger = logging.getLogger(__name__)

JSON_REPORT_DIR = REPORT_DIR / "json"
CSV_REPORT_DIR = REPORT_DIR / "csv"

@dataclass
class MachineCollectionResult:
    machine_id: str
    status: str = "success"
    files_collected: int = 0
    files_skipped: int = 0
    error_message: str | None = None
    files_discovered: int = 0
    files_failed: int = 0

    @property
    def error(self) -> bool:
        return self.error_message is not None

    def to_dict(self) -> dict:
        return {
            "machine_id": self.machine_id,
            "status": self.status,
            "files_collected": self.files_collected,
            "files_skipped": self.files_skipped,
            "error": self.error,
            "error_message": self.error_message,
            "files_discovered": self.files_discovered,
            "files_failed": self.files_failed
        }

def determine_cycle_status(results: list[MachineCollectionResult]) -> str:
    if not results:
        return "success"

    failed = sum(result.status == "failed" for result in results)

    if failed == len(results):
        return "failed"

    if any(result.status != "success" for result in results):
        return "partial"

    return "success"


def write_collection_report(
    results: list[MachineCollectionResult],
    started_at: datetime
) -> tuple[Path, Path]:
    finished_at = datetime.now().astimezone()

    report = {
        "application": "AlarmAutomation",
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "status": determine_cycle_status(results),
        "machines": [result.to_dict() for result in results]
    }

    JSON_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    CSV_REPORT_DIR.mkdir(parents=True, exist_ok=True)

    filename = started_at.strftime("%Y%m%d_%H%M%S")

    # One JSON report per collection cycle.
    json_path = JSON_REPORT_DIR / f"{filename}.json"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    # One persistent CSV history across all collection cycles.
    csv_path = CSV_REPORT_DIR / "collection_history.csv"

    csv_fields = [
        "started_at",
        "finished_at",
        "cycle_status",
        "machine_id",
        "status",
        "files_discovered",
        "files_collected",
        "files_skipped",
        "files_failed",
        "error",
        "error_message"
    ]

    write_header = not csv_path.exists() or csv_path.stat().st_size == 0

    with csv_path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=csv_fields)

        if write_header:
            writer.writeheader()

        for result in results:
            writer.writerow({
                "started_at": report["started_at"],
                "finished_at": report["finished_at"],
                "cycle_status": report["status"],
                **result.to_dict()
            })

    logger.info("Collection CSV history updated: %s", csv_path)
    logger.info("Collection JSON report saved: %s", json_path)

    return json_path, csv_path
