"""Install the common Off button on both 7-inch device-control pages."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5
from xml.etree import ElementTree as ET

TOOLS = Path(__file__).resolve().parents[1]
BASIC = Path("HMI/Frame/Basic")
WINDOWS = TOOLS.parent / BASIC
PAGES = ("d80f1f3c-e180-4d5d-b147-d0c40c8dd92c", "be49d2dc-aeeb-4f79-90b0-b38641041980")
MARK = "<Comment>gen:device-reset</Comment>"
WIDGET = re.compile(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', re.S)


def read(uid):
    return (WINDOWS / (uid + ".wcfg")).read_bytes().decode("utf-8")


def add_reset(xml, uid, actions):
    existing = WIDGET.sub(lambda m: "" if MARK in m[0] else m[0], xml)
    back, = [g for g in WIDGET.findall(existing) if "<Text>← Назад</Text>" in g]
    button = back.replace("<Text>← Назад</Text>", "<Text>Сброс</Text>")
    button = button.replace("<X>652</X>", "<X>12</X>", 1)
    assert "<X>12</X>" in button
    button = re.sub(r"<Comment>.*?</Comment>", MARK, button, count=1)
    button = re.sub(r"<UniqueId>.*?</UniqueId>", f"<UniqueId>{uuid5(UUID(uid), 'reset')}</UniqueId>", button, count=1)
    for tag in ("ComponentId", "ZIndex"):
        number = max(map(int, re.findall(fr"<{tag}>(\d+)</{tag}>", existing))) + 1
        button = re.sub(fr"<{tag}>\d+</{tag}>", f"<{tag}>{number}</{tag}>", button, count=1)
    button = re.sub(r"<ActionList>.*?</ActionList>", "<ActionList>" + actions + "</ActionList>", button, count=1, flags=re.S)
    return existing.replace("</Graphicses>", button + "</Graphicses>", 1)


def main():
    pages = {uid: read(uid) for uid in PAGES}
    addresses = []
    for xml in pages.values():
        for switch in ET.fromstring(xml).findall(".//{*}SwitchChangeNormalInfo"):
            bit = switch.find("{*}ReadBitAddress")
            addresses.append(int(bit.findtext("{*}MainAddress")))
            assert bit.findtext("{*}Abbreviation") == f"0X{addresses[-1]}"
            assert bit.findtext("{*}DeviceId") == "65122c5a-7855-4da2-acc8-82a32b927da7"
    assert sorted(addresses) == list(range(100, 117))
    baths = read("4a0ef609-066e-4556-ad67-54f50416fa9d")
    off, = [a for a in re.findall(r'<SwitchActionBase i:type="BitSwitchAction">.*?</SwitchActionBase>', baths, re.S)
            if "<MainAddress>103</MainAddress><RegisterId>0</RegisterId>" in a and "<FuncType>Off</FuncType>" in a]
    actions = "".join(off.replace("<MainAddress>103</MainAddress>", f"<MainAddress>{addr}</MainAddress>")
                      for addr in sorted(addresses))
    with TemporaryDirectory(dir=TOOLS) as stage:
        changed = False
        for uid, original in pages.items():
            updated = add_reset(original, uid, actions)
            if updated != original:
                target = Path(stage) / BASIC / (uid + ".wcfg")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(updated.encode("utf-8"))
                changed = True
        if changed:
            subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", stage], check=True)


if __name__ == "__main__":
    main()
