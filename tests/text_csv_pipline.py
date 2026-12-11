
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.parsers.csv_parser import parse_event_csv
from services.acquisition.alarm_processor import extract_alarm_events

CSV_DIR = ROOT / "data" / "raw" / "PLASMA_1" / "Datalog" / "Event"

files = sorted(CSV_DIR.glob("*.csv"))

total_records = 0
total_alarm_records = 0
event_counts = Counter()
alarm_counts = Counter()
failures = []

for file in files:
    try:
        records = parse_event_csv(file)

        total_records += len(records)
        event_counts.update(
            record.get("Event", "") for record in records
        )

        alarm_records = extract_alarm_events(records)

        total_alarm_records += len(alarm_records)
        alarm_counts.update(
            record["Event"] for record in alarm_records
        )

    except Exception as exc:
        failures.append((file.name, str(exc)))

print("===== CSV PIPELINE TEST =====")
print("Files:", len(files))
print("Total records:", total_records)
print("Event types:", event_counts)
print()
print("Alarm On:", alarm_counts["Alarm On"])
print("Alarm Off:", alarm_counts["Alarm Off"])
print("Total alarm events:", total_alarm_records)
print("Failures:", len(failures))

for filename, error in failures:
    print(f"[FAIL] {filename}: {error}")

if not failures:
    print("\nAll files parsed successfully.")

    assert total_records == 716
    assert alarm_counts["Alarm On"] == 82
    assert alarm_counts["Alarm Off"] == 81

    print("All validation checks passed.")
