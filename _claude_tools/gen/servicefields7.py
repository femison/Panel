"""Paginate service settings and parameters on the 800x480 panel."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5
from xml.etree import ElementTree as ET

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
FRAME = Path("HMI/Frame/Basic")
DB = ROOT / "HMI/System/fs2.s3db"
SET = "01d9baca-dc94-4986-9981-d4db7b57f0e9"
PAR = "180fefb2-37fd-4caa-ae08-e9d85699202a"
PAR_COEFF = "ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e"
SET_NEXT = "78509450-e88c-4fce-8c26-000000000088"
PAR_NEXT = "78509450-e88c-4fce-8c26-000000000089"
PAR_LAST = "78509450-e88c-4fce-8c26-000000000090"

# The third parameter page keeps the existing coefficient window and its ID.
SETTINGS = [(SET, 2, 0, 6), (SET_NEXT, 88, 6, 12)]
PARAMETERS = [(PAR, 9, 0, 6), (PAR_NEXT, 89, 6, 12),
              (PAR_COEFF, 21, 12, 18), (PAR_LAST, 90, 18, 23)]
POSITION = re.compile(r"<Position><Height>[^<]+</Height>[^<]*(?:<(?!/Position>)[^>]+>[^<]*)*</Position>")
WIDGET = re.compile(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', re.S)


def split(uid):
    xml = (ROOT / FRAME / (uid + ".wcfg")).read_text(encoding="utf-8-sig")
    start = xml.index("<Graphicses>") + len("<Graphicses>")
    end = xml.rindex("</Graphicses>")
    body = xml[start:end]
    widgets = WIDGET.findall(body)
    if "".join(widgets) != body:
        raise ValueError(f"Unexpected graphics structure in {uid}")
    return xml[:start], widgets, xml[end:]


def geom(widget):
    match = POSITION.search(widget)
    if match:
        return {key: float(value) for key, value in
                re.findall(r"<(X|Y|Height|Width)>([\d.-]+)</", match[0])}
    return {}


def place(widget, x, y, w, h):
    pos = (f"<Position><Height>{h}</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>"
           f"<MinHeight>5</MinHeight><MinWidth>1</MinWidth><Width>{w}</Width><X>{x}</X><Y>{y}</Y></Position>")
    result, count = POSITION.subn(pos, widget, count=1)
    if count != 1:
        raise ValueError("Widget has no position")
    return result


def font(widget, size):
    return re.sub(r"<FontSize>\d+</FontSize>", f"<FontSize>{size}</FontSize>", widget)


def value_address(widget):
    if widget.startswith('<GraphicsBase i:type="NumericCharInfo">'):
        address = re.search(r"<MainAddress>(\d+)</MainAddress>", widget)
        if address:
            return int(address[1])
    return None


def page_rows(widgets):
    labels = {geom(w).get("Y"): w for w in widgets if w.startswith('<GraphicsBase i:type="StaticTextInfo">')
              and 43 <= geom(w).get("Y", 0) < 317 and "gen:status" not in w and "gen:flood" not in w}
    return {address - 5800: (labels[geom(widget)["Y"]], widget)
            for widget in widgets if (address := value_address(widget)) is not None and 5800 <= address <= 5822}


def text_button(widget):
    match = re.search(r"<Text>([^<]+)</Text>", widget)
    return match[1] if widget.startswith('<GraphicsBase i:type="SwitchInfo">') and match else None


def fresh(widget, uid, role):
    return re.sub(r"<UniqueId>([^<]+)</UniqueId>",
                  lambda m: f"<UniqueId>{uuid5(UUID(uid), role + m[1])}</UniqueId>", widget)


def set_number(widget, name, value):
    return re.sub(fr"<{name}>\d+</{name}>", f"<{name}>{value}</{name}>", widget, count=1)


def rename(text, tag, value):
    return re.sub(fr"<{tag}>[^<]*</{tag}>", lambda _: f"<{tag}>{value}</{tag}>", text, count=1)


def build_page(source, spec, group, index, rows, nav_template):
    uid, number, first, last = spec
    head, widgets, tail = source
    labels_and_fields = {widget for pair in page_rows(widgets).values() for widget in pair}
    old_nav = re.compile(r"(?:← )?Стр\. \d+(?: →)?")
    title = "Настройки" if group == SETTINGS else "Параметры прибора"
    caption = f"{title} · {index + 1}/{len(group)}"
    name = f"{title}, стр. {index + 1}"
    output = []
    buttons = {"Изменить": 8, "Сохранить": 168, "Выход": 648}
    for widget in widgets:
        label = text_button(widget)
        pos = geom(widget)
        if widget in labels_and_fields or "gen:cols" in widget or "gen:servicefields-nav" in widget:
            continue
        if label and old_nav.fullmatch(label):
            continue
        if label in buttons:
            widget = font(place(widget, buttons[label], 346, 144, 42), 16)
        elif value_address(widget) == 5840:
            widget = place(widget, 8, 318, 784, 24)
        elif widget.startswith('<GraphicsBase i:type="StaticTextInfo">') and pos.get("Y", 480) < 20:
            widget = font(place(rename(widget, "LabelContent", caption), 8, 3, 784, 37), 22)
        output.append(widget)
    for row, address in enumerate(range(first, last)):
        label, field = rows[address]
        y = 46 + row * 45
        output.extend([fresh(font(place(label, 8, y, 520, 42), 16), uid, f"row-{address}-label"),
                       fresh(font(place(field, 536, y, 256, 42), 19), uid, f"row-{address}-field")])

    for slot, neighbor, x in (("prev", index - 1, 328), ("next", index + 1, 488)):
        if not 0 <= neighbor < len(group):
            continue
        label = f"← Стр. {neighbor + 1}" if slot == "prev" else f"Стр. {neighbor + 1} →"
        widget = re.sub(r"<Text>[^<]*</Text>", f"<Text>{label}</Text>", nav_template)
        widget = rename(widget, "Window", group[neighbor][0])
        widget = re.sub(r"<Comment(?:/>|>[^<]*</Comment>)", "<Comment>gen:servicefields-nav</Comment>", widget, count=1)
        widget = fresh(font(place(widget, x, 346, 144, 42), 16), uid, slot)
        output.append(widget)

    # Keep alarms above every widget and give cloned windows independent IDs.
    output.sort(key=lambda w: "gen:flood" in w)
    is_clone = f"<UniqueId>{uid}</UniqueId>" not in head
    if is_clone:
        output = [fresh(widget, uid, str(i)) for i, widget in enumerate(output)]
    output = [set_number(set_number(widget, "ZIndex", i), "ComponentId", i)
              for i, widget in enumerate(output, 1)]
    xml = rename(head, "UniqueId", uid) + "".join(output) + rename(rename(tail, "Name", name), "Id", str(number))
    ET.fromstring(xml)
    return xml, name


def register(db, group, names):
    columns = "WindowId,Name,FullName,WindowType,OrderId"
    cache_columns = [row[1] for row in db.execute("pragma table_info(BuildCacheWindowInfo)")
                     if row[1] != "WindowId" and not row[5]]
    cache_fields = ",".join(cache_columns)
    for uid, number, *_ in group:
        name = names[uid]
        short = f"B_{number}"
        full = f"{short}:{name}({number})"
        conflict = db.execute("select WindowId from WindowsInfo where WindowType='Basic' and OrderId=?", (number,)).fetchone()
        if conflict and conflict[0] != uid:
            raise ValueError(f"{short} already belongs to {conflict[0]}")
        if db.execute("select 1 from WindowsInfo where WindowId=?", (uid,)).fetchone():
            db.execute("update WindowsInfo set Name=?,FullName=? where WindowId=?", (short, full, uid))
        else:
            db.execute(f"insert into WindowsInfo({columns}) values(?,?,?,?,?)", (uid, short, full, "Basic", number))
            db.execute(f"insert into BuildCacheWindowInfo(WindowId,{cache_fields}) "
                       f"select ?,{cache_fields} from BuildCacheWindowInfo where WindowId=?", (uid, group[0][0]))


def main():
    existing = {uid: split(uid) for uid, *_ in SETTINGS + PARAMETERS if (ROOT / FRAME / (uid + ".wcfg")).exists()}
    nav = next(w for w in existing[PAR][1] if text_button(w) == "Стр. 2 →")
    with TemporaryDirectory(prefix="servicefields7-", dir=TOOLS) as tmp:
        stage = Path(tmp)
        (stage / FRAME).mkdir(parents=True)
        names = {}
        for group in (SETTINGS, PARAMETERS):
            rows = {}
            for uid, *_ in group:
                if uid in existing:
                    rows.update(page_rows(existing[uid][1]))
            if set(rows) != set(range(group[-1][3])):
                raise ValueError(f"Incomplete service fields: {sorted(rows)}")
            for index, spec in enumerate(group):
                uid = spec[0]
                xml, names[uid] = build_page(existing.get(uid, existing[group[0][0]]), spec, group, index, rows, nav)
                (stage / FRAME / (uid + ".wcfg")).write_text(xml, encoding="utf-8", newline="")
        with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as source, \
                closing(sqlite3.connect(stage / "fs2.s3db")) as db:
            source.backup(db)
            with db:
                register(db, SETTINGS, names)
                register(db, PARAMETERS, names)
        print("Service pages: 2 settings, 4 parameters, 35 input fields, height 42 px.", flush=True)
        subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", str(stage)], check=True)


if __name__ == "__main__":
    main()
