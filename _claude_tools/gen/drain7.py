"""7" panel (13.11, new register map «Карта регистров.xlsx»):

- «Ванночка 1..17»: buttons «Промыть» (cmd 140 C_BT_WASH) and «Осушить» under it (cmd 139 C_BT_DRAIN), both + pr_main,
  and a message line (LW8350 = U_BTMSG). The old hand-made «Промыть» of «Ванночка 1» (wrote LB0) is replaced.
  The map has no drain command yet: the button only says «Команда осушки ещё не задана в приборе». When the registers
  come (index + command, like 4x41111/41112), the button gets a pr_dev command with a state line.
- «Параметры» стр. 2 (B_21): rows «Смещение точки откачки X / Y, мм» — 4x40026 / 40027 (мм × 10^-1; Dec16 in the map, but the
  field is UInt16 — Int16 failed to compile), LW5821 / 5822 (PAR_OFF[1] + 26, 27, PAR_N 23).
- «Настройки» (B_2): «T осушки, с» -> «Время откачки, с» (4x40105, name of the new map).
Elements gen:drain. Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py,
then cols7.py + install.py (grid lines of the new rows)."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:drain</Comment>'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
PAR2 = 'ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e'
SETTINGS = '01d9baca-dc94-4986-9981-d4db7b57f0e9'
src = open(os.path.join(TOOLS, 'gen', 'build_ui.py'), encoding='utf-8').read()
BATH_WINDOWS = eval(re.search(r'BATH_WINDOWS\s*=\s*(\[.*?\])', src, re.S).group(1))

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def place(p, X, Y, w, h, font=None):
    p = re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
               '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
               '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)
    if font:
        p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, p)
    return p

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def finish(head, els, new, tail):
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    flood = [p for p in els if 'gen:flood' in p]
    els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
    flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
    return head + ''.join(els + flood) + tail

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
def save(uid, text):
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(text)

# ---- templates from «Журнал»: a row (CharDisplay LW6330) and «▲» (word cmd 121 + pr_main)
_, jels, _ = elements(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
ROW = [p for p in jels if '<MainAddress>6330</MainAddress><RegisterId>65791' in p and 'CharDisplay' in p][0]
UPB = [p for p in jels if '<Text>▲</Text>' in p][0]
ACTS = re.search(r'<ActionList>.*?</ActionList>', UPB, re.S).group(0).replace('XMLSchema">121<', 'XMLSchema">139<', 1)
assert 'XMLSchema">139<' in ACTS
MSG = ROW.replace('<MainAddress>6330</MainAddress>', '<MainAddress>8350</MainAddress>', 1)

# «Промыть» exists only in «Ванночка 1» (a placeholder writing LB0): it is the template; «Осушить» goes under it
# there and to its place (top right) in the other windows
_, b1, _ = elements(open(os.path.join(SRC, BATH_WINDOWS[0] + '.wcfg'), encoding='utf-8-sig').read())
WASH = [p for p in b1 if '<Text>Промыть</Text>' in p][0]   # after the first run: the generated one (same place)
g = dict(re.findall(r'<(Height|Width|X|Y)>([\d.]+)</', re.search(r'<Position><Height>.*?</Position>', WASH).group(0)))
X, Y, W, H = float(g['X']), float(g['Y']), float(g['Width']), float(g['Height'])
DRAIN = re.sub(r'<ActionList>.*?</ActionList>', lambda m: ACTS, WASH, count=1, flags=re.S).replace('<Text>Промыть</Text>', '<Text>Осушить</Text>')
WASHB = re.sub(r'<ActionList>.*?</ActionList>', lambda m: ACTS.replace('XMLSchema">139<', 'XMLSchema">140<', 1), WASH, count=1, flags=re.S)
assert 'XMLSchema">140<' in WASHB
for uid in BATH_WINDOWS:
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    els = [p for p in els if MARK not in p and '<Text>Промыть</Text>' not in p]
    new = [place(WASHB, X, Y, W, H), place(DRAIN, X, round(Y + H + 10, 2), W, H), place(MSG, 20, 268, 760, 32, 18)]
    save(uid, finish(head, els, new, tail))
print('Ванночка 1..17: «Промыть», «Осушить» + message line')

# ---- «Параметры» стр. 2: 40026 / 40027 (signed)
head, els, tail = elements(open(os.path.join(SRC, PAR2 + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
LBL = [p for p in els if '<LabelContent>Уровень заполнения Z, мм</LabelContent>' in p][0]
FLD = [p for p in els if '<MainAddress>5816</MainAddress>' in p and 'NumericCharInfo' in p[:60]][0]
new = []
for k, (lw, text) in enumerate(((5821, 'Смещение точки откачки X, мм'), (5822, 'Смещение точки откачки Y, мм'))):
    Yr = round(44 + (9 + k) * 22.6, 2)
    lb = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, LBL, count=1)
    f = FLD.replace('<MainAddress>5816</MainAddress>', '<MainAddress>%d</MainAddress>' % lw)
    # 13.11: Int16 + limits of type short -> FStudio compile error «Ошибка настройки элемента … в окне B_21»;
    # the fields stay UInt16 0..65535 like the others (a negative offset cannot be entered, as for 4x40014/40015)
    for p, yy in ((lb, Yr), (f, Yr)):
        new.append(re.sub(r'(<Position><Height>[^<]*</Height>.*?<Y>)[^<]*(</Y>)', r'\g<1>%s\2' % yy, p, count=1))
save(PAR2, finish(head, els, new, tail))
print('Параметры стр. 2: + 40026 / 40027')

# ---- «Настройки»: new name of 40105
s = open(os.path.join(SRC, SETTINGS + '.wcfg'), encoding='utf-8-sig').read()
s2 = s.replace('<LabelContent>T осушки, с</LabelContent>', '<LabelContent>Время откачки, с</LabelContent>')
assert '<LabelContent>Время откачки, с</LabelContent>' in s2
open(os.path.join(OUT, SETTINGS + '.wcfg'), 'w', encoding='utf-8', newline='').write(s2)
print('Настройки: «Время откачки, с»')
