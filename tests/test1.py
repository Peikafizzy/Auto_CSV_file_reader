import csv
from pathlib import Path

csv_dir = Path("data/raw/PLASMA_1/Datalog/Event")

for file in sorted(csv_dir.glob("*.csv")):
    with file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for raw_row in reader:
            row = {
                key.strip(): (value or "").strip()
                for key, value in raw_row.items()
                if key is not None
            }

            if row.get("Event") in {"Alarm On", "Alarm Off"}:
                print("FILE:", file.name)
                print("EVENT:", repr(row.get("Event")))
                print("ALARM:", repr(row.get("Alarms")))
                print()
                break
        else:
            continue

        break