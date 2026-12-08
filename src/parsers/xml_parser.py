
import xml.etree.ElementTree as ET
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def parse_alarm_xml(xml_file: Path) -> list[dict]:
    """
    Parse machine alarm XML.
    Handles UTF-8 content with an incorrect UTF-16 declaration.
    Original file remains unchanged.
    """
    raw = xml_file.read_bytes()
    xml_text = raw.decode("utf-8-sig")

    xml_text = xml_text.replace(
        'encoding="utf-16"',
        'encoding="utf-8"',
        1
    )

    root = ET.fromstring(xml_text)

    if root.tag != "ArrayOfAlarmSet":
        raise ValueError(f"Unexpected XML root: {root.tag}")

    records = []

    for alarm in root.findall("AlarmSet"):
        record = {
            field.tag: field.text
            for field in alarm
        }
        records.append(record)

    logger.info("Parsed %d alarm records from %s", len(records), xml_file.name)

    return records
