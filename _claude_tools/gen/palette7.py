"""Apply KRAS-A colours to the current FR7 windows without rebuilding their layouts."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
FRAME = ROOT / "HMI/Frame"
NAVY = "#FF092D63"
CYAN_INK = "#FF006A88"
SILVER = "#FFE5E6ED"
MAGENTA = "#FFA10076"
WHITE = "#FFFFFFFF"
COLORS = {
    "FontColor": {
        "#FF000000": NAVY, "#FF3C3C3C": NAVY, "#FF707070": "#FF515769",
        "#FF808080": "#FF515769", "#FF027BD5": CYAN_INK, "#FF027BDF": CYAN_INK,
        "#FF027AD5": CYAN_INK, "#FF0050A0": NAVY, "#FF2050C0": MAGENTA,
        "#FF0080FF": CYAN_INK,
    },
    "BackgroundFillColor": {
        "#FFC0C0C0": SILVER, "#FFE8E8E8": SILVER, "#FFF4F4F4": "#FFF4F6FA",
        "#FFEDEDED": "#FFF0F2F7", "#FFE6EDF8": "#FFE7F4FA", "#FFC8C8C8": SILVER,
        "#FF0080FF": NAVY, "#FF2050C0": MAGENTA, "#FF8090B0": "#FF8997AD",
        "#FFCCE6FF": "#FFD6F4FF", "#FF9FE3F2": "#FF6ED9F4",
        "#FFC8B4F0": "#FFF1C9E6",
    },
    "LineColor": {"#FF8090B0": "#FF8798AF", "#FF909090": "#FF8798AF", "#FFB0B0B0": "#FFB9C2D0"},
    "BorderColor": {"#FF808080": "#FF8798AF", "#FF000000": NAVY},
    "BackgroundColor": {"#FFC0C8C0": SILVER, "#FFF6F6FA": "#FFF5F7FB", "#FFF5F5FA": "#FFF5F7FB"},
}
COLOR = re.compile(r"<(" + "|".join(COLORS) + r")>(#[\da-fA-F]{8})</\1>")
WIDGET = re.compile(r'<GraphicsBase i:type="([^"]+)">.*?</GraphicsBase>', re.S)


def style(path, xml):
    window = xml.rsplit("</Graphicses>", 1)[-1]
    full_page = path.parent.name == "Basic" and "<Height>480</Height>" in window and "<Width>800</Width>" in window

    def widget(match):
        kind, source = match[1], match[0]
        if "<Comment>gen:flood</Comment>" in source:
            return source
        y = re.search(r"<Y>([^<]+)</Y>", source)
        top = float(y[1]) if y else 0
        if path.parent.name == "Common" and kind == "RectangleInfo" and top >= 435:
            source = source.replace("#FF0080FF", "#FFD4F2FB")
        if full_page and kind == "StaticTextInfo" and top < 20:
            source = source.replace("<FontColor>#FF000000</FontColor>", f"<FontColor>{WHITE}</FontColor>")
        return source

    def color(match):
        tag, old = match.groups()
        return f"<{tag}>{COLORS[tag].get(old.upper(), old)}</{tag}>"

    return COLOR.sub(color, WIDGET.sub(widget, xml))


def main():
    with TemporaryDirectory(dir=TOOLS) as stage:
        changed = 0
        for path in sorted(FRAME.rglob("*.wcfg")):
            old = path.read_bytes().decode("utf-8")
            new = style(path, old)
            if old == new:
                continue
            ET.fromstring(new)
            assert style(path, new) == new
            assert COLOR.sub("", old) == COLOR.sub("", new)
            target = Path(stage) / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(new.encode("utf-8"))
            changed += 1
        if changed:
            subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", stage], check=True)
        print(f"Updated windows: {changed}")


if __name__ == "__main__":
    main()
