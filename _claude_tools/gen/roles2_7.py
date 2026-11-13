"""7" panel: roles on rights 16 / 32 (13.11, tested in the simulator).

FStudio adds a user (SRB32) only when his rights contain right 16 (simulator: rights 1, 2, 32 alone -> «Operation failed»,
code 9; 16, 1+16, 2+16, 16+32 -> created; a condition «right 1» on some button did not change it). So:
- every user gets right 16 (SRW422 bit 15), an Admin also right 32 (SRW423 bit 15);
- «Сервисный режим» (main menu), «Очистить» and «Выгрузить и очистить» (journal) need right 32 instead of 16
  (Admin of the project settings has 0, 1, 16, 32; user2 has only 0 and is an operator anyway);
- box «Права Admin» of «Новый» and «Роль пользователя» switches SRW423 bit 15; «Новый» / «Изменить роль» start with
  SRW422 = 0x8000, SRW423 = 0; the macro reads the role from SRW423 (address `urt`).
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
ADD = '9c4fe661-98ca-46e5-b067-65acd6483da7'
ROLE = '7e2b9c41-5a1d-4f3e-9b87-0c1d2e3f4a87'
USERS = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'

def load(uid):
    return open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read()

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
def save(uid, s):
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(s)

for uid in (MAIN, JOURNAL):                      # admin-only buttons: right 32
    s = load(uid)
    n = s.count('<PermissionId>16</PermissionId>')
    save(uid, s.replace('<PermissionId>16</PermissionId>', '<PermissionId>32</PermissionId>'))
    print('%s: %d conditions 16 -> 32' % (uid[:8], n))

for uid in (ADD, ROLE):                          # box «Права Admin»: SRW423 bit 15
    s = load(uid)
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    n = 0
    for i, p in enumerate(parts):
        if ('gen:users' in p or uid == ROLE) and '<SubAddress>15</SubAddress>' in p and 'SwitchInfo' in p[:60]:
            parts[i] = p.replace('<MainAddress>422</MainAddress><RegisterId>65792</RegisterId><SubAddress>15</SubAddress>',
                                 '<MainAddress>423</MainAddress><RegisterId>65792</RegisterId><SubAddress>15</SubAddress>')
            n += parts[i] != p
    assert n == 1 or '<MainAddress>423</MainAddress><RegisterId>65792</RegisterId><SubAddress>15</SubAddress>' in s, (uid, n)
    save(uid, ''.join(parts))
    print('%s: Admin box on SRW423.15' % uid[:8])

s = load(USERS)                                  # «Новый» / «Изменить роль»: SRW422 = 0x8000 (right 16), SRW423 = 0
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
for i, p in enumerate(parts):
    if re.search(r'<Text>(Новый|Изменить роль)</Text>', p):
        acts = re.findall(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>', p, re.S)
        for a in acts:
            if '<MainAddress>422</MainAddress><RegisterId>65792</RegisterId>' in a:
                p = p.replace(a, re.sub(r'(XMLSchema">)\d+(<)', lambda m: m.group(1) + '32768' + m.group(2), a, count=1), 1)
            elif '<MainAddress>423</MainAddress><RegisterId>65792</RegisterId>' in a:
                p = p.replace(a, re.sub(r'(XMLSchema">)\d+(<)', lambda m: m.group(1) + '0' + m.group(2), a, count=1), 1)
        parts[i] = p
        assert 'XMLSchema">32768<' in p, 'button'
save(USERS, ''.join(parts))
print('Пользователи: «Новый» / «Изменить роль» start with right 16 only')
