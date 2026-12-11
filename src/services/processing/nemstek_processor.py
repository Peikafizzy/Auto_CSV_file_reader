import csv
import logging
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4


logger = logging.getLogger(__name__)

LOG_DIRECTORY = Path("logs")
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S,%f"

ALARM_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} "
    r"\d{2}:\d{2}:\d{2},\d{3})"
    r" - \[(?P<event_type>[^\]]+)\]"
    r"\s+(?P<alarm_code>\S+)"
    r"(?:\s+(?P<message>.*))?$"
)

CSV_FIELDS = [
    "timestamp",
    "event_type",
    "alarm_code",
    "message",
    "line_number",
]


def _parse_alarm_line(
    line: str,
    source_file: Path,
    line_number: int,
) -> tuple[datetime, dict]:
    """Parse one Nemstek alarm log line."""
    match = ALARM_PATTERN.match(line)

    if not match:
        raise ValueError(
            f"Invalid alarm record in {source_file.name}, "
            f"line {line_number}: {line!r}"
        )

    values = match.groupdict()

    try:
        timestamp = datetime.strptime(
            values["timestamp"],
            TIMESTAMP_FORMAT,
        )
    except ValueError as error:
        raise ValueError(
            f"Invalid timestamp in {source_file.name}, "
            f"line {line_number}: {values['timestamp']!r}"
        ) from error

    record = {
        "timestamp": values["timestamp"],
        "event_type": values["event_type"],
        "alarm_code": values["alarm_code"],
        "message": values["message"] or "",
        "line_number": line_number,
    }

    return timestamp, record


def process_nemstek_files(
    raw_machine_directory: Path,
    processed_machine_directory: Path,
) -> list[Path]:
    """
    Combine acquired Nemstek alarm logs into daily chronological CSV files.

    Reads only Raw/<machine>/logs/alarm_*.log.
    Original source snapshots are never modified.
    """
    raw_machine_directory = Path(raw_machine_directory)
    processed_machine_directory = Path(processed_machine_directory)

    log_directory = raw_machine_directory / LOG_DIRECTORY

    logger.info(
        "Starting Nemstek processing: %s",
        raw_machine_directory,
    )

    if not log_directory.exists():
        logger.info(
            "Nemstek logs directory does not exist: %s",
            log_directory,
        )
        return []

    if not log_directory.is_dir():
        raise NotADirectoryError(
            f"Not a directory: {log_directory}"
        )

    log_files = sorted(
        path
        for path in log_directory.iterdir()
        if (
            path.is_file()
            and path.suffix.lower() == ".log"
            and path.name.lower().startswith("alarm_")
        )
    )

    logger.info("Found %d Nemstek alarm log files", len(log_files))

    daily_records: dict[str, list[tuple[datetime, dict]]] = defaultdict(list)
    total_records = 0

    for log_file in log_files:
        file_records = 0

        logger.debug("Reading Nemstek source file: %s", log_file)

        try:
            with log_file.open(
                "r",
                encoding="utf-8-sig",
                errors="strict",
            ) as source:
                for line_number, raw_line in enumerate(source, start=1):
                    line = raw_line.rstrip("\r\n")

                    if not line.strip():
                        continue

                    timestamp, record = _parse_alarm_line(
                        line,
                        log_file,
                        line_number,
                    )

                    event_date = timestamp.date().isoformat()
                    daily_records[event_date].append((timestamp, record))

                    file_records += 1
                    total_records += 1

            logger.info(
                "Processed Nemstek source file: %s | records=%d",
                log_file.name,
                file_records,
            )

        except Exception:
            logger.exception(
                "Failed to process Nemstek source file: %s",
                log_file,
            )
            raise

    if not daily_records:
        logger.info("Nemstek processing completed: no alarm records found")
        return []

    processed_machine_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    written_files: list[Path] = []

    for event_date in sorted(daily_records):
        records = daily_records[event_date]

        # Python's sort is stable, so equal timestamps retain their
        # original file/discovery order and line order.
        records.sort(key=lambda item: item[0])

        output_path = processed_machine_directory / f"{event_date}.csv"
        temporary_path = (
            processed_machine_directory
            / f".{event_date}.{uuid4().hex}.tmp"
        )

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8-sig",
                newline="",
            ) as output:
                writer = csv.DictWriter(
                    output,
                    fieldnames=CSV_FIELDS,
                )
                writer.writeheader()

                writer.writerows(
                    record
                    for _, record in records
                )

            temporary_path.replace(output_path)

        except Exception:
            temporary_path.unlink(missing_ok=True)
            logger.exception(
                "Failed to write Nemstek daily outputs: %s",
                output_path,
            )
            raise

        written_files.append(output_path)

        logger.info(
            "Nemstek daily outputs written: %s | records=%d",
            output_path,
            len(records),
        )

    logger.info(
        "Nemstek processing completed: source_files=%d | "
        "alarm_records=%d | daily_files=%d",
        len(log_files),
        total_records,
        len(written_files),
    )

    return written_files
