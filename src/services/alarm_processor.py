import logging
import re
from collections import deque
from datetime import datetime
from pathlib import Path

from src.models.alarm_record import AlarmRecord

logger = logging.getLogger(__name__)


class AlarmProcessor:

    @staticmethod
    def get_product_number(csv_file: Path) -> str:
        stem = csv_file.stem
        return re.sub(r"_\d{4}-\d{2}-\d{2}$", "", stem)

    def process_file(
        self,
        records: list[dict[str, str]],
        csv_file: Path,
        device_ip: str,
        machine_name: str
    ) -> list[AlarmRecord]:

        pending = deque()
        results = []

        product_number = self.get_product_number(csv_file)

        for record in records:
            event = record.get("Event")

            if event not in {"Alarm On", "Alarm Off"}:
                continue

            timestamp = datetime.fromisoformat(record["Timestamp"])

            if event == "Alarm On":
                alarm = AlarmRecord(
                    date=timestamp.date(),
                    device_ip=device_ip,
                    machine_name=machine_name,
                    product_number=product_number,
                    recipe=record.get("Recipe", ""),
                    alarm_on=timestamp,
                    alarm_name=record.get("Alarms", ""),
                    source_file=csv_file.name
                )

                pending.append(alarm)

            elif event == "Alarm Off":
                if not pending:
                    logger.warning(
                        "Unmatched Alarm Off: %s at %s",
                        csv_file.name,
                        timestamp
                    )
                    continue

                alarm = pending.popleft()

                if timestamp < alarm.alarm_on:
                    raise ValueError(
                        f"Alarm Off precedes Alarm On: {csv_file.name}"
                    )

                alarm.alarm_off = timestamp
                results.append(alarm)

        # Keep alarms without a recorded clearance.
        results.extend(pending)

        return sorted(results, key=lambda alarm: alarm.alarm_on)