import csv
from pathlib import Path

file = (
    Path(__file__).resolve().parent.parent
    / "data/raw/PLASMA_1/Datalog/Event/6H0B2-4_2026-10-14.csv"
)

with file.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    print("COLUMN COUNT:", len(reader.fieldnames))

    print("\nHEADERS:")
    for index, name in enumerate(reader.fieldnames):
        print(index, repr(name))

    print("\nFIRST 3 RECORDS:")
    for index, row in enumerate(reader):
        print(row)
        if index == 2:
            break