"""Display the project logo on FR7 login instead of using the loader bitmap."""
import base64
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
LOGIN = Path("HMI/Frame/Basic/7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84.wcfg")
STARTUP = Path("HMI/Frame/Startup")
MARK = "<Comment>gen:login-logo</Comment>"
WIDGET = re.compile(r'<GraphicsBase i:type="[^"]+">.*?</GraphicsBase>', re.S)


def login_logo(xml, image):
    xml = WIDGET.sub(lambda m: "" if MARK in m[0] else m[0], xml)
    widgets = WIDGET.findall(xml)
    template = next(w for w in widgets if 'i:type="StaticPictureInfo"' in w and "<Comment>gen:flood</Comment>" in w)
    logo = template.replace("<Comment>gen:flood</Comment>", MARK)
    logo = re.sub(r"<DisplaySetting>.*?</DisplaySetting>", "<DisplaySetting><VisibilityInfo><ConditionCollection/></VisibilityInfo></DisplaySetting>", logo)
    logo = re.sub(r"<ImageData>.*?</ImageData>", f"<ImageData>{base64.b64encode(image).decode()}</ImageData>", logo)
    for tag in ("ZIndex", "ComponentId"):
        value = max(map(int, re.findall(fr"<{tag}>(\d+)</{tag}>", xml))) + 1
        logo = re.sub(fr"<{tag}>\d+</{tag}>", f"<{tag}>{value}</{tag}>", logo, count=1)
    uid = uuid5(UUID(LOGIN.stem), "login-logo")
    logo = re.sub(r"<UniqueId>.*?</UniqueId>", f"<UniqueId>{uid}</UniqueId>", logo, count=1)
    logo = logo.replace("<Height>88</Height>", "<Height>51</Height>").replace("<Width>800</Width><Y>392</Y>", "<Width>280</Width><X>260</X><Y>48</Y>")
    assert "<X>260</X><Y>48</Y>" in logo
    for w in widgets:
        if "<LabelContent>Пользователь</LabelContent>" in w or ('i:type="NumericCharInfo"' in w and "<MainAddress>400</MainAddress>" in w):
            xml = xml.replace(w, re.sub(r"<Y>[\d.]+</Y>", "<Y>105</Y>", re.sub(r"<Height>[\d.]+</Height>", "<Height>46</Height>", w, count=1), count=1))
    return xml.replace("</Graphicses>", logo + "</Graphicses>", 1)


if __name__ == "__main__":
    config = STARTUP / "Startup.sscfg"
    changes = {
        LOGIN: login_logo((ROOT / LOGIN).read_bytes().decode(), (ROOT / STARTUP / "Startup.png").read_bytes()),
        config: re.sub(r"<(IsEnabled|IsSplashScreenEnabled)>(true|false)</\1>", r"<\1>false</\1>", (ROOT / config).read_bytes().decode()),
    }
    with TemporaryDirectory(dir=TOOLS) as stage:
        for rel, content in changes.items():
            target = Path(stage) / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode())
        subprocess.run([sys.executable, str(TOOLS / "install.py"), "--source", stage], check=True)
