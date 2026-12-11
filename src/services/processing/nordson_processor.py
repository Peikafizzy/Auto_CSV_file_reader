import csv
import logging
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from src.parsers.nordson_csv_parser import parse_event_csv

logger = logging.getLogger(__name__)

EVENT_DIRECTORY = Path("Datalog") / "Event"
ALARM_EVENTS = {"Alarm On", "Alarm Off"}
TIMESTAMP_FORMATS = ("%m/%d/%Y %H:%M",)


def _get_event_date(
    timestamp_value: str,
    source_file: Path,
    row_number: int,
) -> str:
    """Convert a Nordson event timestamp into YYYY-MM-DD."""
    try:
        timestamp = datetime.fromisoformat(timestamp_value)
    except ValueError:
        timestamp = None

    if timestamp is None:
        for timestamp_format in TIMESTAMP_FORMATS:
            try:
                timestamp = datetime.strptime(
                    timestamp_value,
                    timestamp_format,
                )
                break
            except ValueError:
                continue

    if timestamp is None:
        raise ValueError(
            f"Invalid Timestamp in {source_file.name}, "
            f"parsed row {row_number}: {timestamp_value!r}"
        )

    return timestamp.date().isoformat()


def process_nordson_files(
    raw_machine_directory: Path,
    processed_machine_directory: Path,
) -> list[Path]:
    """
    Group Nordson Alarm On/Off event rows into one CSV per event date.

    Reads only Raw/<machine>/Datalog/Event/*.csv.
    Original snapshots are never modified.
    """
    raw_machine_directory = Path(raw_machine_directory)
    processed_machine_directory = Path(processed_machine_directory)

    event_directory = raw_machine_directory / EVENT_DIRECTORY

    logger.info(
        "Starting Nordson processing: %s",
        raw_machine_directory,
    )

    if not event_directory.exists():
        logger.info(
            "Nordson Event directory does not exist: %s",
            event_directory,
        )
        return []

    if not event_directory.is_dir():
        logger.error(
            "Nordson Event path is not a directory: %s",
            event_directory,
        )
        raise NotADirectoryError(
            f"Not a directory: {event_directory}"
        )

    csv_files = sorted(
        path
        for path in event_directory.iterdir()
        if path.is_file() and path.suffix.lower() == ".csv"
    )

    logger.info(
        "Found %d Nordson Event CSV files",
        len(csv_files),
    )

    daily_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    daily_headers: dict[str, list[str]] = defaultdict(list)

    total_alarm_events = 0
    total_ignored_events = 0

    for csv_file in csv_files:
        logger.debug(
            "Reading Nordson source file: %s",
            csv_file,
        )

        try:
            records = parse_event_csv(csv_file)

            if records and not {"Timestamp", "Event"}.issubset(records[0]):
                missing = sorted(
                    {"Timestamp", "Event"} - set(records[0])
                )

                raise ValueError(
                    f"Missing required column(s) in {csv_file.name}: "
                    f"{', '.join(missing)}"
                )

            file_alarm_events = 0

            for row_number, record in enumerate(records, start=2):
                if record.get("Event") not in ALARM_EVENTS:
                    total_ignored_events += 1
                    continue

                timestamp_value = record.get("Timestamp", "").strip()

                if not timestamp_value:
                    raise ValueError(
                        f"Missing Timestamp in {csv_file.name}, "
                        f"parsed row {row_number}"
                    )

                event_date = _get_event_date(
                    timestamp_value,
                    csv_file,
                    row_number,
                )

                daily_rows[event_date].append(record)

                for header in record:
                    if header not in daily_headers[event_date]:
                        daily_headers[event_date].append(header)

                file_alarm_events += 1
                total_alarm_events += 1

            logger.info(
                "Processed Nordson source file: %s | rows=%d | "
                "alarm_events=%d",
                csv_file.name,
                len(records),
                file_alarm_events,
            )

        except Exception:
            logger.exception(
                "Failed to process Nordson source file: %s",
                csv_file,
            )
            raise

    if not daily_rows:
        logger.info(
            "Nordson processing completed: no Alarm On/Off events; "
            "ignored=%d",
            total_ignored_events,
        )
        return []

    processed_machine_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    written_files: list[Path] = []

    for event_date in sorted(daily_rows):
        output_path = (
            processed_machine_directory / f"{event_date}.csv"
        )

        temporary_path = (
            processed_machine_directory
            / f".{event_date}.{uuid4().hex}.tmp"
        )

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=daily_headers[event_date],
                    extrasaction="ignore",
                )

                writer.writeheader()
                writer.writerows(daily_rows[event_date])

            temporary_path.replace(output_path)

        except Exception:
            temporary_path.unlink(missing_ok=True)

            logger.exception(
                "Failed to write Nordson daily outputs: %s",
                output_path,
            )
            raise

        written_files.append(output_path)

        logger.info(
            "Nordson daily outputs written: %s | events=%d",
            output_path,
            len(daily_rows[event_date]),
        )

    logger.info(
        "Nordson processing completed: source_files=%d | "
        "alarm_events=%d | ignored_events=%d | daily_files=%d",
        len(csv_files),
        total_alarm_events,
        total_ignored_events,
        len(written_files),
    )

    return written_files