import xml.etree.ElementTree as TT
from pathlib import Path

xml_file = Path(
    r"/src/data\raw\PLASMA_1\AlarmHistory\2026-09-21-AlarmHistory.xml"
)
with xml_file.open("rb") as f:
    raw = f.read()

print("File size:", len(raw))
print("First 32 bytes:", raw[:32].hex(" "))

try:
    text = raw.decode("utf-16")
    print("UTF-16 decoding: SUCCESS")
    print("XML preview:")
    print(repr(text[:200]))
except UnicodeError as e:
    print("UTF-16 decoding failed:", e)