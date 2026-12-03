"""Keep rack headings and protocol names outside the percentage area on FR7."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
REL = Path('HMI/Frame/Basic/fde68d36-47cf-4442-a085-f99dde74368a.wcfg')
s = (ROOT / REL).read_text(encoding='utf-8-sig')

def fix(m):
    e = m[0]
    if not e.startswith('<GraphicsBase i:type="NumericCharInfo"'):
        return e
    a = re.search(r'<MainAddress>(\d+)</MainAddress>', e)
    if not a:
        return e
    a = int(a[1])
    if a in (4220, 4250, 4340, 4370):
        e = re.sub(r'<Width>[^<]+</Width>', '<Width>260</Width>', e, count=1)
        e = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', e)
    elif a in (4280, 4310, 4400, 4430):
        e = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>15</FontSize>', e)
    elif a in (7910, 7914):
        e = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>28</FontSize>', e)
    return e

s = re.sub(r'<GraphicsBase\b.*?</GraphicsBase>', fix, s, flags=re.S)
out = ROOT / '_claude_tools/analysis_layout_out' / REL
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(s, encoding='utf-8')
print('Rack panels: reserved percentage area, compact status and hint text.')
