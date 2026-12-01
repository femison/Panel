"""Correct the K11 ON label without changing its coil or page layout."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
REL = Path('HMI/Frame/Basic/d80f1f3c-e180-4d5d-b147-d0c40c8dd92c.wcfg')
UID = '<UniqueId>5b10a54c-60f3-43af-a526-3404c86b7bf7</UniqueId>'
s = (ROOT / REL).read_text(encoding='utf-8-sig')
def fix(m):
    e = m[0]
    if UID in e:
        assert '<Abbreviation>0X115</Abbreviation>' in e
        e = e.replace('К10 - Вкл', 'К11 - Вкл')
        assert 'К11 - Вкл' in e and 'К11 - Выкл' in e
    return e
assert UID in s
result = re.sub(r'<GraphicsBase\b.*?</GraphicsBase>', fix, s, flags=re.S)
ET.fromstring(result)
out = ROOT / '_claude_tools/k11_fix' / REL
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(result, encoding='utf-8')
print('K11 label corrected:', result != s)
