import json
import logging
import os
import tempfile
from collections import defaultdict
from pathlib import Path

from src.services.outputs.output_model import AlarmOutputRecord


logger = logging.getLogger(__name__)


def export_json(
    records: list[AlarmOutputRecord],
    output_directory: Path,
) -> list[Path]:
    """
    Export Plasma alarm records into one JSON file per date.

    Existing files for the same date are replaced with the supplied
    records. The caller should therefore supply the complete date batch.
    """
    output_directory.mkdir(parents=True, exist_ok=True)

    records_by_date = defaultdict(list)

    for record in records:
        if not isinstance(record, AlarmOutputRecord):
            raise TypeError(
                "JSON exporter expects AlarmOutputRecord instances."
            )

        records_by_date[record.data].append(record)

    exported_files = []

    for alarm_date, date_records in sorted(records_by_date.items()):
        output_path = (
            output_directory
            / f"plasma_alarm_{alarm_date.isoformat()}.json"
        )

        payload = [
            record.to_json_dict()
            for record in date_records
        ]

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=output_directory,
                suffix=".tmp",
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)

                json.dump(
                    payload,
                    temp_file,
                    ensure_ascii=False,
                    indent=4,
                )

                temp_file.write("\n")

            os.replace(temp_path, output_path)
            exported_files.append(output_path)

            logger.info(
                "Exported %s Plasma alarm records to %s",
                len(date_records),
                output_path,
            )

        except Exception:
            if temp_path and temp_path.exists():
                temp_path.unlink()

            logger.exception(
                "Failed to export Plasma alarms for %s",
                alarm_date,
            )
            raise

    return exported_files
