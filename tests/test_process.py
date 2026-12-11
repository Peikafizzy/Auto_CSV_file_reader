from src.config.paths import RAW_DATA_DIR, PROCESSED_DATA_DIR
from src.services.processing.nordson_processor import process_nordson_files


def main():
    machine_id = "PLASMA_1"

    raw_directory = RAW_DATA_DIR / machine_id
    processed_directory = PROCESSED_DATA_DIR / machine_id

    print(f"Reading raw files from: {raw_directory}")

    output_files = process_nordson_files(
        raw_directory,
        processed_directory,
    )

    if not output_files:
        print("No outputs files generated.")
        return

    print(f"\nGenerated {len(output_files)} daily CSV file(s):")

    for output_file in output_files:
        print(f"  {output_file}")


if __name__ == "__main__":
    main()