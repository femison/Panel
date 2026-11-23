"""Compact axis tables for the two FR7 manipulator windows."""
import re
from uuid import UUID, uuid5


def field(xml, name, value):
    return re.sub(fr"<{name}>[^<]*</{name}>", lambda _: f"<{name}>{value}</{name}>", xml)


def place(widget, x, y, w, h, font):
    def box(match):
        pos = match[0]
        for name, value in (("X", x), ("Y", y), ("Width", w), ("Height", h)):
            if f"<{name}>" not in pos:
                before = "<Y>" if name == "X" and "<Y>" in pos else "</Position>"
                pos = pos.replace(before, f"<{name}>{value}</{name}>" + before, 1)
            else:
                pos = field(pos, name, value)
        for name, limit in (("MinWidth", w), ("MinHeight", h)):
            pos = re.sub(fr"<{name}>([^<]+)</{name}>",
                         lambda m: f"<{name}>{min(float(m[1]), limit):g}</{name}>", pos)
        return pos

    widget = re.sub(r"<Position><Height>.*?</Position>", box, widget, count=1, flags=re.S)
    return field(widget, "FontSize", font)


def arrange(data, window):
    xml = data.decode("utf-8")
    manual = window == 71
    columns = (464, 572, 680) if manual else (260, 432, 604)
    width = 100 if manual else 148
    rows = (110, 181, 252)
    labels = ("Цена шага", "Координата", "Цель")
    aliases = {"Шаг,мм": 0, "Текущая координата": 1, "Переместить на:": 2}
    aliases.update({name: i for i, name in enumerate(labels)})
    axes_exist = "<Comment>gen:manip-axis</Comment>" in xml
    max_id = max(map(int, re.findall(r"<ComponentId>(\d+)</ComponentId>", xml)))
    max_z = max(map(int, re.findall(r"<ZIndex>(\d+)</ZIndex>", xml)))

    def update(match):
        g = match[0]
        if "<Comment>gen:" in g:
            return g
        if '<GraphicsBase i:type="LineInfo">' in g and window == 72:
            return ""
        label = re.search(r"<LabelContent>(.*?)</LabelContent>", g, re.S)
        if label:
            name = label[1].replace("&#xD;", "").strip()
            if name in ("Манипулятор", "Абсолютное перемещение"):
                title = "Манипулятор" if manual else "Абсолютное перемещение"
                return place(field(g, "LabelContent", title), 150, 3, 500, 37, 18)
            if name in aliases:
                row = aliases[name]
                result = place(field(g, "LabelContent", labels[row]),
                               330 if manual else 24, rows[row], 128 if manual else 208, 52, 16)
                if row == 0 and not axes_exist:
                    uid = UUID(re.search(r"<UniqueId>(.*?)</UniqueId>", g)[1])
                    for i, axis in enumerate("XYZ", 1):
                        axis_label = field(g, "LabelContent", axis)
                        axis_label = field(axis_label, "UniqueId", uuid5(uid, axis))
                        axis_label = field(field(axis_label, "ComponentId", max_id+i), "ZIndex", max_z+i)
                        axis_label = axis_label.replace("<Comment/>", "<Comment>gen:manip-axis</Comment>")
                        result += place(axis_label, columns[i-1], 66, width, 32, 16)
                return result
        if '<GraphicsBase i:type="NumericCharInfo">' in g:
            address = int(re.search(r"<MainAddress>(\d+)</MainAddress>", g)[1])
            for row, base in enumerate((40016, 30110, 41001)):
                if base <= address < base + 3:
                    return place(g, columns[address-base], rows[row], width, 52, 18)
        if "<Text>Абсолютное перемещение</Text>" in g:
            return place(g, 476, 275, 304, 54, 16)
        if "<Text>Старт</Text>" in g:
            return place(g, 604, 312, width, 38, 16)
        return g

    result = re.sub(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', update, xml, flags=re.S)
    return result.encode("utf-8"), int(result != xml)
