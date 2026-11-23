"""Install the discard action in the 7-inch Settings/Parameters exit dialog."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import build_ui

TOOLS = Path(__file__).resolve().parents[1]
DIALOG = Path("HMI/Frame/Basic") / (build_ui.WIN_PASK + ".wcfg")
BUTTON = re.compile(r'<GraphicsBase i:type="SwitchInfo">.*?</GraphicsBase>', re.S)


def patch_dialog(xml):
    exits = [match for match in BUTTON.finditer(xml) if "<Text>Выйти</Text>" in match[0]]
    if len(exits) != 1:
        raise ValueError("Expected one 'Выйти' button in B_81")
    button = exits[0]
    actions = "<ActionList>" + "".join(build_ui.ps_leave_without_saving()) + "</ActionList>"
    updated, count = re.subn(r"<ActionList>.*?</ActionList>", lambda _: actions, button[0], flags=re.S)
    if count != 1:
        raise ValueError("Expected one action list on the B_81 exit button")
    return xml[:button.start()] + updated + xml[button.end():]


def main():
    with TemporaryDirectory(prefix="discard7-", dir=TOOLS) as temp:
        stage = Path(temp)
        target = stage / DIALOG
        target.parent.mkdir(parents=True)
        xml = patch_dialog((TOOLS.parent / DIALOG).read_text(encoding="utf-8-sig"))
        ET.fromstring(xml)
        target.write_text(xml, encoding="utf-8", newline="")
        build_ui.OUT = str(stage)
        (stage / "HMI/Macro").mkdir()
        build_ui.build_macros()
        subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", temp], check=True)


if __name__ == "__main__":
    main()
