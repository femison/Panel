"""7" panel (18.11, user: «не работает изменение роли»): «Смена роли» B_87 wrote SRB33 (delete) and SRB32 (add) in one
press — the system did only the delete (tested in a copy of the project: the user was gone, old and new password refused).
Now OK = SRW70 = 0, SRW422.15 On, SRB33, LW7947 = 3; the users page timer (pr_main, C_LG_TICK) waits for SRW70 = 3, then
writes SRW70 = 0 and SRB32 = 1 itself (macro bit address `sadd`, LW7947 = 4) and on the next SRW70 = 3 shows «Сохранено».
This script removes the SRB32 action from OK. Source is the project (HMI/); result in out/ (not cleared), then build_macros
(+ the new macro) and install.py."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
UID = '7e2b9c41-5a1d-4f3e-9b87-0c1d2e3f4a87'
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', UID + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
k = 0
for i, p in enumerate(parts):
    if p.startswith('<GraphicsBase i:type="SwitchInfo"') and '<Text>OK</Text>' in p and '<ActionList>' in p:
        acts = re.split(r'(?=<SwitchActionBase )', p[p.index('<ActionList>'):p.index('</ActionList>')])
        keep = [a for a in acts if not ('BitSwitchAction' in a[:60] and '<MainAddress>32</MainAddress><RegisterId>257</RegisterId>' in a)]
        if len(keep) != len(acts):
            parts[i] = p[:p.index('<ActionList>')] + ''.join(keep) + p[p.index('</ActionList>'):]
            k += 1
assert k == 1 or '<MainAddress>32</MainAddress><RegisterId>257</RegisterId>' not in s, k
out = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, UID + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('«Смена роли»: OK without SRB32 (%d)' % k)
