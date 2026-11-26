"""Install the USB picker on FR7 B_5 and rebuild the associated macro code."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

import build_ui
from manip_layout7 import field, place


def import_buttons(xml):
    if "<Comment>gen:usb-import</Comment>" in xml:
        return xml
    widgets = re.findall(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', xml, re.S)
    row = ["Создать", "Открыть", "Копия", "Удалить"]
    for i, label in enumerate(row):
        widget, = [w for w in widgets if f"<Text>{label}</Text>" in w]
        xml = xml.replace(widget, place(widget, 8 + 131*i, 310, 126, 45, 16))
    template, = [w for w in widgets if "<Text>▲</Text>" in w]
    next_id = max(map(int, re.findall(r"<ComponentId>(\d+)</ComponentId>", xml))) + 1
    next_z = max(map(int, re.findall(r"<ZIndex>(\d+)</ZIndex>", xml))) + 1
    buttons = []
    for i, label in enumerate(("Файл USB", "Импорт")):
        button, count = re.subn(r'(<Constant [^>]+>)2(</Constant>)',
                                lambda m: m[1] + str(148+i) + m[2], template)
        assert count == 1
        button = field(button, "Text", label)
        button = re.sub(r"<Comment\s*/>|<Comment>.*?</Comment>", "<Comment>gen:usb-import</Comment>", button, count=1)
        button = field(button, "UniqueId", uuid5(UUID(build_ui.WIN_LIST), label))
        button = field(field(button, "ComponentId", next_id+i), "ZIndex", next_z+i)
        buttons.append(place(button, 532 + 131*i, 310, 126, 45, 16))
    return xml.replace("</Graphicses>", "".join(buttons) + "</Graphicses>", 1)


if __name__ == "__main__":
    rel = Path("HMI/Frame/Basic") / (build_ui.WIN_LIST + ".wcfg")
    with TemporaryDirectory(dir=build_ui.TOOLS) as stage:
        build_ui.OUT = stage
        build_ui.build_macros()
        dest = Path(stage) / rel
        dest.parent.mkdir(parents=True)
        dest.write_bytes(import_buttons((Path(build_ui.ROOT) / rel).read_bytes().decode()).encode())
        subprocess.run([sys.executable, str(Path(build_ui.TOOLS) / "install.py"), "--source", stage], check=True)
