"""7" panel (18.11, user: «Admin has no rights on the panel, in the simulator he has; no reset button — make it work»).
The panel keeps its own user list over downloads (the simulator starts from the project every time). Now the macro does it
by itself (pr_main.c.in, C_LG_TICK = timer of the login page): when RW1449 (`urv`) differs from UR_VER, it writes SRB35 = 1
(«restore the users of the HMI project») once and stores UR_VER — after this download the panel has the project users
(Admin with «Суперпривилегия»); users made on the panel stay over later reboots / downloads. Increase UR_VER when the users
of the project settings change. This script removes the button «Сброс пользователей» and its message line (gen:urreset,
18.11 urreset7.py) from «Вход». Source is the project (HMI/); result in out/ (not cleared), then install.py."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
LOGIN = '7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84'
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', LOGIN + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
keep = [p for p in parts if '<Comment>gen:urreset</Comment>' not in p]
print('removed:', len(parts) - len(keep))
out = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, LOGIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(keep))
