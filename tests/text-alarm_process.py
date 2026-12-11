import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.parsers.csv_parser import parse_event_csv
from services.acquisition.alarm_processor import AlarmProcessor

CSV_DIR = ROOT / "data/raw/PLASMA_1/Datalog/Event"

processor = AlarmProcessor()

total_alarms = 0
matched = 0
unresolved = 0

for csv_file in sorted(CSV_DIR.glob("*.csv")):
    records = parse_event_csv(csv_file)

    alarms = processor.process_file(
        records=records,
        csv_file=csv_file,
        device_ip="",
        machine_name="PLASMA_1"

    )

    for alarm in alarms:
        if alarm.alarm_off is None:
            print("\nUNRESOLVED ALARM")
            print("File:", alarm.source_file)
            print("Product:", alarm.product_number)
            print("Alarm:", alarm.alarm_name)
            print("Activated:", alarm.alarm_on)
            print("Recipe:", alarm.recipe)

    total_alarms += len(alarms)
    matched += sum(a.alarm_off is not None for a in alarms)
    unresolved += sum(a.alarm_off is None for a in alarms)

print("Files processed:", len(list(CSV_DIR.glob("*.csv"))))
print("Alarm records:", total_alarms)
print("Matched:", matched)
print("Unresolved:", unresolved)