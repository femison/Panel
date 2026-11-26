"""Remove the measured dryer temperature from the FR7 footer."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
WIDGET = re.compile(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', re.S)


def remove_group(xml):
    group = []
    for match in WIDGET.finditer(xml):
        widget = match[0]
        y = re.search(r"<Y>([^<]+)</Y>", widget)
        if y and 380 <= float(y[1]) < 435 and any(marker in widget for marker in (
            "<LabelContent>Сушка</LabelContent>", "<MainAddress>30101</MainAddress>",
            "<LabelContent>°C</LabelContent>",
        )):
            group.append(widget)
    if group and len(group) != 3:
        raise ValueError("Incomplete dryer temperature group")
    for widget in group:
        xml = xml.replace(widget, "", 1)
    return xml


if __name__ == "__main__":
    with TemporaryDirectory(dir=TOOLS) as stage:
        changed = 0
        for path in (ROOT / "HMI/Frame").rglob("*.wcfg"):
            old = path.read_bytes().decode()
            new = remove_group(old)
            if old != new:
                dest = Path(stage) / path.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(new.encode())
                changed += 1
        if changed:
            subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", stage], check=True)
        print(f"Updated windows: {changed}")
