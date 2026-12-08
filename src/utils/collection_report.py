import csv
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
JSON_REPORT_DIR = ROOT_DIR / "logs" / "collection" / "json"
CSV_REPORT_DIR = ROOT_DIR / "logs" / "collection" / "csv"

@dataclass
class MachineCollectionResult:
    machine_id: str
    status: str = "success"
    files_collected: int = 0
    files_skipped: int = 0
    error_message: str | None = None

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
            "error_message": self.error_message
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

    json_path = JSON_REPORT_DIR / f"{filename}.json"
    csv_path = CSV_REPORT_DIR / f"{filename}_collection_history.csv"

    # Write one JSON report per collection cycle.
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    # Append one CSV row per machine.
    csv_fields = [
        "started_at",
        "finished_at",
        "cycle_status",
        "machine_id",
        "status",
        "files_collected",
        "files_skipped",
        "error",
        "error_message"
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=csv_fields)
        writer.writeheader()

        for result in results:
            writer.writerow({
                "started_at": report["started_at"],
                "finished_at": report["finished_at"],
                "cycle_status": report["status"],
                **result.to_dict()
            })

    logger.info("Collection CSV report saved: %s", csv_path)
    logger.info("Collection JSON report saved: %s", json_path)
    logger.info("Collection CSV history updated: %s", csv_path)

    return json_path, csv_path