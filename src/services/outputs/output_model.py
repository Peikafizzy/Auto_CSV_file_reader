from dataclasses import asdict, dataclass
from datetime import date, time


@dataclass(frozen=True)
class AlarmOutputRecord:
    data: date
    ip: str
    machine_num: str
    product_num: str
    recipe: str
    alarm_on: time
    alarm_off: time

    def to_dict(self) -> dict:
        """Return the common internal representation."""
        return asdict(self)

    def to_json_dict(self) -> dict:
        """Return the field names used by the Plasma frontend format."""
        return {
            "DATA": self.data.isoformat(),
            "IP": self.ip,
            "Machine Num": self.machine_num,
            "Product Num": self.product_num,
            "Recipe": self.recipe,
            "Alarm On": self.alarm_on.isoformat(),
            "Alarm Off": self.alarm_off.isoformat(),
        }

    def to_mysql_tuple(self) -> tuple:
        return (
            self.data,
            self.ip,
            self.machine_num,
            self.product_num,
            self.recipe,
            self.alarm_on,
            self.alarm_off,
        )
