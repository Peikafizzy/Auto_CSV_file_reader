from pathlib import Path

from src.database.source_registry import (
    register_source_file,
    list_source_files
)


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_ROOT = ROOT_DIR / "data" / "raw"


def test_source_registry():
    csv_files = sorted(
        path for path in RAW_ROOT.rglob("*")
        if path.is_file() and path.suffix.lower() == ".csv"
    )

    if not csv_files:
        raise RuntimeError("No CSV files found in data/raw.")

    sample_file = csv_files[0]
    relative_path = sample_file.relative_to(RAW_ROOT)

    machine_id = relative_path.parts[0]

    first_id = register_source_file(
        machine_id, sample_file, RAW_ROOT
    )

    second_id = register_source_file(
        machine_id, sample_file, RAW_ROOT
    )

    records = list_source_files(machine_id)

    print(f"Sample: {relative_path}")
    print(f"First ID: {first_id}")
    print(f"Second ID: {second_id}")
    print(f"Same ID: {first_id == second_id}")
    print(f"Registered records: {len(records)}")

    assert first_id == second_id


if __name__ == "__main__":
    test_source_registry()