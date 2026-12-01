"""Remove K12 from the current 800x480 page; stage only that page."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
REL = Path('HMI/Frame/Basic/d80f1f3c-e180-4d5d-b147-d0c40c8dd92c.wcfg')
UID = '<UniqueId>6894cba4-ac1b-4384-981e-21a45ced5e49</UniqueId>'
s = (ROOT / REL).read_text(encoding='utf-8-sig')
result = re.sub(r'<GraphicsBase\b.*?</GraphicsBase>',
                lambda m: '' if UID in m[0] else m[0], s, flags=re.S)
ET.fromstring(result)
assert UID not in result
out = ROOT / '_claude_tools/k12_fix' / REL
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(result, encoding='utf-8')
print('K12 removed:', s != result)
