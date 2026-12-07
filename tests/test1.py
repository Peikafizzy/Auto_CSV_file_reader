import xml.etree.ElementTree as ET
from pathlib import Path

xml_file = Path(
    r"\\10.41.7.227\Plasma_1\AlarmHistory\ANOTHER_FILE.xml"
)

tree = ET.parse(xml_file)
root = tree.getroot()

print(root.tag)