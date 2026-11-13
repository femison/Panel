"""7" panel (13.11, user: «кнопка Штативы в Сервисном режиме не нужна»): removes the button «Штативы» (gen:racks)
from «Сервисный режим» B_8. The page B_86 stays in the project (not opened). racks7.py would add the button again —
run this after it. Source is the project (HMI/); result in out/, then install.py."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
UID = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', UID + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
keep = [p for p in parts if '<Comment>gen:racks</Comment>' not in p]
print('removed:', len(parts) - len(keep))
tail = parts[-1]
if '<Comment>gen:racks</Comment>' in tail:   # never: the last element is a flood banner
    raise SystemExit('last element is gen:racks')
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, UID + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(keep))
