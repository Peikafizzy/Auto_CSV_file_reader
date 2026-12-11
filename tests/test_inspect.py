from pathlib import Path
from src.parsers.csv_parser import parse_event_csv

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "data/raw/PLASMA_1/Datalog/Event"

samples = {"Alarm On": None, "Alarm Off": None}

for file in sorted(CSV_DIR.glob("*.csv")):
    records = parse_event_csv(file)

    for record in records:
        event = record.get("Event")

        if event in samples and samples[event] is None:
            samples[event] = (file.name, record)

    if all(samples.values()):
        break

for event, sample in samples.items():
    print(f"\n===== {event} =====")

    if sample is None:
        print("No record found")
        continue

    filename, record = sample
    print("Source:", filename)

    for field, value in record.items():
        if value:
            print(f"{field}: {value}")