from dataclasses import dataclass
from datetime import datetime


@dataclass
class AlarmRecord:
    date: datetime
    device_ip: str
    machine_name: str
    product_number: str
    recipe: str
    alarm_on: datetime
    alarm_off: datetime | None = None
    alarm_name: str | None = None
    source_file: str | None = None
    alarm_name: str = ""
    source_file: str = ""