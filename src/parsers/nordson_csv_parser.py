
import csv
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def parse_event_csv(csv_file: Path) -> list[dict[str, str]]:
    records = []

    with csv_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)

        headers = next(reader, None)

        if not headers:
            raise ValueError(f"CSV has no headers: {csv_file}")

        headers = [header.strip() for header in headers]

        if len(set(headers)) != len(headers):
            raise ValueError(f"Duplicate headers: {csv_file}")

        for line_number, row in enumerate(reader, start=2):
            if not row or all(not value.strip() for value in row):
                continue

            if len(row) != len(headers):
                raise ValueError(
                    f"Column mismatch in {csv_file.name}, "
                    f"line {line_number}: "
                    f"expected {len(headers)}, got {len(row)}"
                )

            record = {
                header: value.strip()
                for header, value in zip(headers, row)
            }

            records.append(record)

    logger.info("Parsed %d records from %s", len(records), csv_file.name)

    return records
