"""7" panel: adding a user — role instead of the 32 bare permission boxes (13.11).

System window «Новый» (Add user privilege, 9c4fe661): the button «Права» (it opened «Setup privilege» with 32 unlabeled
boxes) is replaced by one box «Admin (сервисный режим)» — a copy of the system box of permission 16 (SRW422 bit 15,
FuncType Switch, lamp by the same bit). No tick = operator (right 1: FStudio refuses a user without rights), tick = Admin (rights 1 + 16) («Сервисный режим»,
journal «Очистить»). «Новый» on «Пользователи» (B_14) first writes 1 into SRW422 and 0 into SRW423, so a new user starts as operator.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil, uuid, glob
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
ADD = '9c4fe661-98ca-46e5-b067-65acd6483da7'
PRIV = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(SRC, '1e5e91ac*.wcfg'))][0]
USERS = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
MARK = '<Comment>gen:users</Comment>'

def parts_of(uid):
    return re.split(r'(?=<GraphicsBase i:type=)', open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())

def place(p, X, Y, w, h):
    return re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                  '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

text = lambda p: (re.findall(r'<Text>([^<]+)</Text>|<LabelContent>([^<]+)</LabelContent>', p) or [('', '')])[0]
txt = lambda p: text(p)[0] or text(p)[1]
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)

# ---- «Новый»: box «Admin» instead of «Права»
parts = parts_of(ADD)
if not any(MARK in p for p in parts):
    BOX = [p for p in parts_of(PRIV) if '<MainAddress>422</MainAddress>' in p and '<SubAddress>15</SubAddress>' in p
           and 'SwitchInfo' in p[:60]][0]
    LBL = [p for p in parts if txt(p) == 'Выход, мин:'][0]
    rights = [i for i, p in enumerate(parts) if txt(p) == 'Права' and '<Window>%s</Window>' % PRIV in p]
    assert len(rights) == 1
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(parts))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(parts))) + 1
    label = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>Admin (сервисный режим)</LabelContent>', LBL, count=1)
    new = [fresh(place(BOX, 400, 270, 62, 62), z, cid), fresh(place(label, 468, 285, 262, 32), z + 1, cid + 1)]
    parts[rights[0]:rights[0] + 1] = []
    parts = parts[:-1] + [parts[-1].split('</Graphicses>')[0]] + new + ['</Graphicses>' + parts[-1].split('</Graphicses>', 1)[1]] \
        if '</Graphicses>' in parts[-1] else parts + new
# 13.11: «Admin (сервисный режим)» did not fit (centred text ran under the box and out of the window) -> «Права Admin», font 22
for i, p in enumerate(parts):
    if MARK in p and '<LabelContent>' in p:
        p = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>Права Admin</LabelContent>', p, count=1)
        parts[i] = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>22</FontSize>', place(p, 468, 283, 240, 36))
        parts[i] = parts[i].replace('<LeftRightPosition>Center</LeftRightPosition>', '<LeftRightPosition>Left</LeftRightPosition>').replace('<Alignment>Center</Alignment>', '<Alignment>Left</Alignment>')
open(os.path.join(OUT, ADD + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))

# ---- «Пользователи»: «Новый» starts with no rights (SRW422 = SRW423 = 0)
parts = parts_of(USERS)
ana = [p for p in parts_of(MAIN) if '<Text>Анализ</Text>' in p][0]
W = re.search(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>', ana, re.S).group(0)
assert '<MainAddress>3000</MainAddress><RegisterId>65791</RegisterId>' in W and 'XMLSchema">60<' in W
srw = lambda a: W.replace('<MainAddress>3000</MainAddress><RegisterId>65791</RegisterId>',
                          '<MainAddress>%d</MainAddress><RegisterId>65792</RegisterId>' % a, 1).replace('XMLSchema">60<', 'XMLSchema">0<', 1)
for i, p in enumerate(parts):
    if txt(p) == 'Новый' and 'SwitchInfo' in p[:60] and '<MainAddress>422</MainAddress>' not in p:
        parts[i] = re.sub(r'<ActionList>', lambda m: '<ActionList>' + srw(422) + srw(423), p, count=1)
assert sum(txt(p) == 'Новый' and '<MainAddress>422</MainAddress>' in p for p in parts) == 1
# 13.11: FStudio refuses a user without any right («Operation failed», code 9) -> an operator gets right 1 («Разрешения1»,
# SRW422 bit 0): «Новый» writes SRW422 = 1; the box «Права Admin» adds bit 15 (right 16)
for i, p in enumerate(parts):
    if txt(p) == 'Новый' and 'SwitchInfo' in p[:60]:
        acts = re.findall(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>', p, re.S)
        a422 = [a for a in acts if '<MainAddress>422</MainAddress><RegisterId>65792</RegisterId>' in a][0]
        parts[i] = p.replace(a422, a422.replace('XMLSchema">0<', 'XMLSchema">1<', 1), 1)
        assert 'XMLSchema">1<' in parts[i]
open(os.path.join(OUT, USERS + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('«Новый»: box «Admin (сервисный режим)» instead of «Права»; «Пользователи → Новый» clears SRW422/423')
