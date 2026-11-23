"""Fit FStudio window geometry and labels inside their visible bounds."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from xml.parsers import expat
from manip_layout7 import arrange as arrange_manipulator

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
WINDOWS = ROOT / "HMI" / "Frame"
PANEL_SIZE = (800, 480)
HEADER_END = 43
HEADER_INSET = 3
FOOTER_START = 435
FOOTER_INSET = 3
NS = "{http://schemas.flexem.com/fs/model/1}"


def position_spans(data):
    """Find the serialized position of each top-level widget, leaving all other XML intact."""
    parser = expat.ParserCreate()
    stack = []
    positions = {}

    def start(name, _attrs):
        stack.append((name, parser.CurrentByteIndex))

    def end(name):
        if (name == "Position" and len(stack) == 5
                and [name for name, _ in stack[1:3]] == ["Graphicses", "GraphicsBase"]
                and stack[3][0] in ("DisplaySettings", "NormalInfo")):
            widget = stack[2][1]
            kind = stack[3][0]
            end_at = parser.CurrentByteIndex + len(b"</Position>")
            positions.setdefault(widget, {})[kind] = (stack[-1][1], end_at)
        stack.pop()

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(data, True)
    for options in positions.values():
        yield options.get("DisplaySettings") or options["NormalInfo"]


def layout(box, bounds, shared_header, footer, common):
    x, y, width, height = box
    frame_width, frame_height = bounds
    if shared_header and y < HEADER_END / 2:
        center = y + height / 2
        height = min(height, HEADER_END - 2 * HEADER_INSET)
        y = max(HEADER_INSET, min(center - height / 2, HEADER_END - HEADER_INSET - height))
    elif shared_header and y < HEADER_END < y + height:
        height = y + height - HEADER_END
        y = HEADER_END

    if common and x == 0 and width == frame_width and y >= FOOTER_START:
        y = FOOTER_START
        height = frame_height - y
    elif footer and FOOTER_START <= y < frame_height and height >= 28:
        y = FOOTER_START + FOOTER_INSET
        height = min(height, frame_height - y - FOOTER_INSET)

    x = max(0, min(x, frame_width - 1))
    y = max(0, min(y, frame_height - 1))
    return x, y, min(width, frame_width - x), min(height, frame_height - y)


def replace_position(fragment, bounds, shared_header, footer, common):
    fields = dict(re.findall(rb"<(\w+)>([^<]*)</\1>", fragment))
    if b"Width" not in fields or b"Height" not in fields:
        return fragment
    names = (b"X", b"Y", b"Width", b"Height")
    before = tuple(float(fields.get(name, b"0")) for name in names)
    if min(before[2:]) <= 0:
        return fragment
    after = layout(before, bounds, shared_header, footer, common)
    for name, old, new in zip(names, before, after):
        if abs(old - new) < 1e-7:
            continue
        value = f"{new:.7f}".rstrip("0").rstrip(".").encode("ascii")
        tag = b"<" + name + b">" + value + b"</" + name + b">"
        if name in fields:
            fragment = re.sub(rb"<" + name + rb">[^<]*</" + name + rb">", tag, fragment, count=1)
        else:
            insert_before = b"<Y>" if name == b"X" and b"<Y>" in fragment else b"</Position>"
            fragment = fragment.replace(insert_before, tag + insert_before, 1)
        minimum = b"Min" + name
        if name in (b"Width", b"Height") and float(fields.get(minimum, b"0")) > new:
            fragment = re.sub(rb"(<" + minimum + rb">)[^<]*(</" + minimum + rb">)",
                              lambda match: match[1] + value + match[2], fragment, count=1)
    return fragment


def fit_service_label(data):
    # The bevel in button.fsvg leaves less room than the full 260 px touch area.
    def shrink(match):
        tag = match[0]
        if "<Text>Сервисный режим</Text>" not in tag:
            return tag
        return re.sub(r"<FontSize>(\d+)</FontSize>",
                      lambda size: f"<FontSize>{min(18, int(size[1]))}</FontSize>", tag)

    xml = data.decode("utf-8")
    updated = re.sub(r"<TagStatusLanguage>.*?</TagStatusLanguage>", shrink, xml, flags=re.S)
    return updated.encode("utf-8"), int(updated != xml)


def fit_temperature_and_reagent_text(data):
    xml = data.decode("utf-8")

    def adjust(match):
        widget = match[0]
        if "<Comment>gen:status</Comment>" not in widget:
            return re.sub(r"(<LabelContent>(?:Реагент \d+|Название реагента))(?:&#xD;|\s)+</LabelContent>",
                          r"\1</LabelContent>", widget)
        if "<LabelContent>Сушка</LabelContent>" in widget:
            x, width, font = 6, 68, 15
        elif "<MainAddress>30101</MainAddress>" in widget:
            x, width, font = 77, 74, 16
        elif "<LabelContent>Задано</LabelContent>" in widget:
            x, width, font = 500, 70, 14
        elif "<MainAddress>40090</MainAddress>" in widget:
            x, width, font = 573, 66, 15
        elif "<LabelContent>°C</LabelContent>" in widget:
            lower = float(re.search(r"<Y>([^<]+)</Y>", widget)[1]) >= FOOTER_START
            x, width, font = (642, 28, 14) if lower else (154, 29, 15)
        else:
            return widget
        for field, value in (("X", x), ("Width", width), ("FontSize", font)):
            widget = re.sub(fr"<{field}>[^<]+</{field}>", f"<{field}>{value}</{field}>", widget)
        return re.sub(r"<MinWidth>([^<]+)</MinWidth>",
                      lambda m: f"<MinWidth>{min(float(m[1]), width):g}</MinWidth>", widget)

    updated = re.sub(r'<GraphicsBase i:type="(?:StaticTextInfo|NumericCharInfo)">.*?</GraphicsBase>',
                     adjust, xml, flags=re.S)
    return updated.encode("utf-8"), int(updated != xml)


def fit_file(data, family):
    root = ElementTree.fromstring(data)
    bounds = tuple(float(root.findtext(NS + dim)) for dim in ("Width", "Height"))
    window_id = int(root.findtext(NS + "Id"))
    main_window = family == "Basic" and bounds == PANEL_SIZE
    common = family == "Common" and bounds == PANEL_SIZE
    edits = []
    for start, end in position_spans(data):
        original = data[start:end]
        updated = replace_position(original, bounds, main_window and window_id < 29000, main_window, common)
        if original != updated:
            edits.append((start, end, updated))
    for start, end, updated in reversed(edits):
        data = data[:start] + updated + data[end:]
    label_edits = 0
    if main_window and window_id == 1:
        data, label_edits = fit_service_label(data)
    if main_window:
        data, text_edits = fit_temperature_and_reagent_text(data)
        label_edits += text_edits
    if main_window and window_id in (71, 72):
        data, manip_edits = arrange_manipulator(data, window_id)
        label_edits += manip_edits
    return data, len(edits) + label_edits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    paths = sorted(WINDOWS.rglob("*.wcfg"))
    with TemporaryDirectory(prefix="fit7-", dir=TOOLS) as stage:
        windows_changed = layers_changed = 0
        for path in paths:
            data, count = fit_file(path.read_bytes(), path.parent.name)
            if count:
                target = Path(stage) / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                windows_changed += 1
                layers_changed += count
        print(f"Windows: {len(paths)}. Changed: {windows_changed}. Adjustments: {layers_changed}.", flush=True)
        if args.install and windows_changed:
            subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", stage], check=True)


if __name__ == "__main__":
    main()
