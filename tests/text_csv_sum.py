import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "data/raw/PLASMA_1/Datalog/Event"
OUTPUT = ROOT / "data/processed/alarm_on_off_events.csv"

wanted = {"Alarm On", "Alarm Off"}
counts = Counter()

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as output:
    writer = None
    expected_headers = None

    for file in sorted(CSV_DIR.glob("*.csv")):
        with file.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source)
            headers = [h.strip() for h in next(reader)]

            event_index = headers.index("Event")
            timestamp_index = headers.index("Timestamp")

            if expected_headers is None:
                expected_headers = headers
                writer = csv.writer(output)
                writer.writerow(["Source File"] + headers)
            elif headers != expected_headers:
                raise ValueError(f"CSV structure mismatch: {file.name}")

            for line_number, row in enumerate(reader, start=2):
                if not row:
                    continue

                if len(row) != len(headers):
                    raise ValueError(
                        f"Invalid row: {file.name}, line {line_number}"
                    )

                row = [value.strip() for value in row]
                event = row[event_index]

                if event not in wanted:
                    continue

                writer.writerow([file.name] + row)
                counts[event] += 1

                print(
                    f"{file.name} | "
                    f"{row[timestamp_index]} | {event}"
                )

print("\n===== EXTRACTION SUMMARY =====")
print("Alarm On:", counts["Alarm On"])
print("Alarm Off:", counts["Alarm Off"])
print("Total:", sum(counts.values()))
print("Output:", OUTPUT)