"""Wire the three bath commands on the 7-inch panel and install matching macros."""
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import build_ui

COMMANDS = {"Промыть": 140, "Осушить": 139, "Заполнить": 145}


def wire(xml, number):
    found = set()

    def button(match):
        widget = match[0]
        for label, code in COMMANDS.items():
            if f"<Text>{label}</Text>" in widget:
                if label in found:
                    raise ValueError(f"Duplicate {label} in bath {number}")
                found.add(label)
                if number > 15:
                    return ""
                actions = "".join(build_ui.cmd(code, build_ui.a_word(7993, number)))
                return re.sub(r"<ActionList>.*?</ActionList>", "<ActionList>" + actions + "</ActionList>",
                              widget, count=1, flags=re.S)
        return widget

    updated = re.sub(r'<GraphicsBase i:type="SwitchInfo">.*?</GraphicsBase>', button, xml, flags=re.S)
    if number <= 15 and found != COMMANDS.keys():
        raise ValueError(f"Missing bath buttons: {number}")
    return updated


if __name__ == "__main__":
    with TemporaryDirectory(dir=build_ui.TOOLS) as stage:
        build_ui.OUT = stage
        build_ui.build_macros()
        for number, uid in enumerate(build_ui.BATH_WINDOWS, 1):
            rel = Path("HMI/Frame/Basic") / (uid + ".wcfg")
            xml = (Path(build_ui.ROOT) / rel).read_bytes().decode("utf-8")
            updated = wire(xml, number)
            if updated != xml:
                out = Path(stage) / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(updated.encode("utf-8"))
        subprocess.run([sys.executable, str(Path(build_ui.TOOLS) / "install.py"), "--source", stage], check=True)
