import logging
import re
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

NORDSON_ALARM_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} "
    r"\d{2}:\d{2}:\d{2},\d{3})"
    r"\s+-\s+"
    r"\[(?P<event_type>[^\]]+)\]"
    r"\s+"
    r"(?P<alarm_code>\S+)"
    r"(?:\s+(?P<message>.*))?$"
)


def parse_nordson_alarm_file(
    file_path: Path,
) -> list[dict]:
    """Parse Nordson alarm records."""

    records = []

    with file_path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            text = line.strip()

            if not text:
                continue

            match = NORDSON_ALARM_PATTERN.fullmatch(text)

            if match is None:
                raise ValueError(
                    f"Invalid Nordson alarm entry: "
                    f"{file_path.name}, line {line_number}: {text}"
                )

            record = match.groupdict()

            record["timestamp"] = datetime.strptime(
                record["timestamp"],
                "%Y-%m-%d %H:%M:%S,%f",
            )

            record["line_number"] = line_number

            records.append(record)

    logger.info(
        "Parsed %d Nordson alarm records from %s",
        len(records),
        file_path.name,
    )

    return records