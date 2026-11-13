"""7" panel: rights of new users as bits, like the users of the project settings (13.11).

«Новый» window sets SRW422 = 0 on opening (its window action): right 16 is set by its OK (and by OK of «Роль пользователя»).

Simulator: a user was created only when the box (a bit action on SRW422/423 with SubAddress) set his rights; the word
writes of «Новый» (SRW422 = 1 / 2 / 0x8000) did not reach the system — every such user failed («Operation failed», 9).
So now only bit actions (copies of the box action, UseWordRegisterAsBit + SubAddress):
- «Новый» / «Изменить роль» (B_14): SRW422.0 Off, SRW422.15 On (right 16), SRW423.15 Off, then the window -> operator = «16»;
- box «Права Admin» («Новый», «Роль пользователя»): switches SRW422.0 and SRW423.15 together -> Admin = «1,16,32»
  (Admin of the project settings has 0,1,16,32; right 0 «Суперпривилегия» is not a bit and cannot be given here).
«Сервисный режим» / journal clearing need right 32 (roles2_7.py), the macro reads the role from SRW423 bit 15.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
ADD = '9c4fe661-98ca-46e5-b067-65acd6483da7'
ROLE = '7e2b9c41-5a1d-4f3e-9b87-0c1d2e3f4a87'
USERS = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'

def load(uid):
    return open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read()

parts_add = re.split(r'(?=<GraphicsBase i:type=)', load(ADD))
BOX = [p for p in parts_add if 'gen:users' in p and 'SwitchInfo' in p[:60]][0]
BIT = re.findall(r'<SwitchActionBase i:type="BitSwitchAction">.*?</SwitchActionBase>', BOX, re.S)[0]
assert re.search(r'<MainAddress>42[23]</MainAddress><RegisterId>65792</RegisterId><SubAddress>\d+</SubAddress>', BIT)
def bit(word, sub, func):
    a = re.sub(r'<MainAddress>42[23]</MainAddress><RegisterId>65792</RegisterId><SubAddress>\d+</SubAddress>',
               '<MainAddress>%d</MainAddress><RegisterId>65792</RegisterId><SubAddress>%d</SubAddress>' % (word, sub), BIT, count=1)
    return re.sub(r'<FuncType>\w+</FuncType>', '<FuncType>%s</FuncType>' % func, a, count=1)
# 13.11 (2): an operator with right 1 alone still could not be created (user, simulator); right 16 alone could (first test).
# So right 16 is the base of every user: operator «16», Admin «1,16,32» (box switches right 1 and right 32).
BOX_ACTS = bit(422, 0, 'Switch') + bit(423, 15, 'Switch')
START = bit(422, 0, 'Off') + bit(422, 15, 'On') + bit(423, 15, 'Off')

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for uid in (ADD, ROLE):
    parts = re.split(r'(?=<GraphicsBase i:type=)', load(uid))
    n = 0
    for i, p in enumerate(parts):
        if 'SwitchInfo' in p[:60] and '<SubAddress>15</SubAddress><UseWordRegisterAsBit>true' in p and \
                '<MainAddress>423</MainAddress><RegisterId>65792</RegisterId><SubAddress>15</SubAddress>' in p and 'Права Admin' not in p:
            parts[i] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>' + BOX_ACTS + '</ActionList>', p, count=1, flags=re.S)
            n += 1
    assert n == 1, (uid, n)
    # 13.11 (3): the window itself sets SRW422 = 0 when it opens (window action «SRW422 = 0»), so whatever «Новый» wrote
    # before was lost; right 16 is set by OK, right before the system add (SRB32)
    for i, p in enumerate(parts):
        if '<Text>OK</Text>' in p and 'SwitchInfo' in p[:60] and '<SubAddress>15</SubAddress>' not in p:
            w70 = re.search(r'<SwitchActionBase i:type="WordSwitchAction">(?:(?!</SwitchActionBase>).)*<MainAddress>70</MainAddress>.*?</SwitchActionBase>', p, re.S).group(0)
            parts[i] = p.replace(w70, w70 + bit(422, 15, 'On'), 1)
    assert sum('<Text>OK</Text>' in p and '<SubAddress>15</SubAddress>' in p for p in parts) == 1, uid
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))

parts = re.split(r'(?=<GraphicsBase i:type=)', load(USERS))
n = 0
for i, p in enumerate(parts):
    if re.search(r'<Text>(Новый|Изменить роль)</Text>', p) and 'SwitchInfo' in p[:60]:
        win = re.findall(r'<SwitchActionBase i:type="WindowOperSwitchAction">.*?</SwitchActionBase>', p, re.S)
        parts[i] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>' + START + ''.join(win) + '</ActionList>',
                          p, count=1, flags=re.S)
        n += 1
assert n == 2
open(os.path.join(OUT, USERS + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('rights by bits: operator «16», Admin box adds «1» + «32»')
