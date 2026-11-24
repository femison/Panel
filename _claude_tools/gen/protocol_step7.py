"""Generate the FR7 protocol step inputs and matching macros in an isolated stage."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

import build_ui
from manip_layout7 import field, place


def step_window(xml):
    widgets = re.compile(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', re.S)
    if "<Comment>gen:step-tolerance</Comment>" in xml:
        return xml
    items = widgets.findall(xml)
    time, = [w for w in items if "<MainAddress>3022</MainAddress>" in w]
    label, = [w for w in items if "<LabelContent>Время, с</LabelContent>" in w]
    temp, = [w for w in items if "<MainAddress>3880</MainAddress>" in w]
    max_id = max(map(int, re.findall(r"<ComponentId>(\d+)</ComponentId>", xml)))
    max_z = max(map(int, re.findall(r"<ZIndex>(\d+)</ZIndex>", xml)))

    def limits(widget, lo, hi):
        for tag, value in (("MinLimit", lo), ("MaxLimit", hi)):
            widget = re.sub(fr"(<{tag}><Constant [^>]+>)\d+(</Constant>)",
                            lambda m: m[1] + str(value) + m[2], widget)
        return widget

    temperature = limits(time.replace(">3022<", ">3023<"), 200, 800)
    temperature = temperature.replace("<IntegerValue>5", "<DecimalValue>1</DecimalValue><IntegerValue>2")
    for tag in ("UniqueId", "ComponentId", "ZIndex"):
        temperature = field(temperature, tag, re.search(fr"<{tag}>(.*?)</{tag}>", temp)[1])
    xml = xml.replace(temp, place(temperature, 602, 241, 116, 45, 17))
    xml = xml.replace("<LabelContent>Сушка:</LabelContent>", "<LabelContent>Сушка, °C</LabelContent>")
    additions = []
    for i, (w, x, width) in enumerate(((field(label, "LabelContent", "Допуск, с"), 208, 115),
                                       (limits(time.replace(">3022<", ">3028<"), 0, 65535), 327, 113)), 1):
        w = re.sub(r"<Comment\s*/>|<Comment>.*?</Comment>", "<Comment>gen:step-tolerance</Comment>", w, count=1)
        w = field(w, "UniqueId", uuid5(UUID(build_ui.WIN_STEP), f"delta-{i}"))
        w = field(field(w, "ZIndex", max_z+i), "ComponentId", max_id+i)
        additions.append(place(w, x, 344, width, 44, 16))
    for title, x, width in (("OK", 448, 150), ("Отмена", 604, 188)):
        button, = [w for w in items if f"<Text>{title}</Text>" in w]
        xml = xml.replace(button, place(button, x, 344, width, 44, 18))
    return xml.replace("</Graphicses>", "".join(additions) + "</Graphicses>", 1)


if __name__ == "__main__":
    rel = Path("HMI/Frame/Basic") / (build_ui.WIN_STEP + ".wcfg")
    with TemporaryDirectory(dir=build_ui.TOOLS) as stage:
        build_ui.OUT = stage
        build_ui.build_macros()
        out = Path(stage) / rel
        out.parent.mkdir(parents=True)
        out.write_bytes(step_window((Path(build_ui.ROOT) / rel).read_bytes().decode("utf-8")).encode("utf-8"))
        subprocess.run([sys.executable, str(Path(build_ui.TOOLS) / "install.py"), "--source", stage], check=True)
