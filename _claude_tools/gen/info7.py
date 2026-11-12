"""7" panel: «Сведения» (B_16, 110c3707…) — average temperature of the dryer 3x30103 (°C×0.1) and dryer unit error
3x30104 (0 = no error, else error; reset by restarting the controller), map of 12.11.

Rows 36 apart (y 44 … 332), fields font 20 in 34 px:
  protocols in memory | start address | battery mV | dryer t° «Цифра» | «Аналог» | «Средняя» (new, 30103) |
  «Ошибка сушильного узла» (new, 30104: grey «нет» / red «ОШИБКА») | coordinates XYZ (label + 3 fields in one row) | status.
New elements are copies of the page's own ones (gen:info) and of the bath state indicator of «Анализ» (word states).
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again gives the same page."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
INFO = '110c3707-0f06-4aeb-a37c-1339d9f623d1'
ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'
MARK = '<Comment>gen:info</Comment>'
Y0, STEP, H, FFONT = 44, 36, 34, 20

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def geom(p):
    m = re.search(r'<Position><Height>[^<]*</Height>.*?</Position>', p)
    g = dict(re.findall(r'<(Height|Width|X|Y)>([\d.-]+)</', m.group(0)))
    return {k: float(g.get(k, 0)) for k in ('Height', 'Width', 'X', 'Y')}

def place(p, X=None, Y=None, w=None, h=None, font=None):
    g = geom(p)
    X, Y = g['X'] if X is None else X, g['Y'] if Y is None else Y
    w, h = g['Width'] if w is None else w, g['Height'] if h is None else h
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

def label(p, text):
    return re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, p, count=1)

head, els, tail = elements(open(os.path.join(SRC, INFO + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]

def idx(pred):
    r = [i for i, p in enumerate(els) if pred(p) and 'gen:' not in p]
    assert len(r) == 1, r
    return r[0]
lab = lambda t: idx(lambda p: '<LabelContent>%s</LabelContent>' % t in p)
fld = lambda a: idx(lambda p: '<MainAddress>%d</MainAddress>' % a in p and 'NumericCharInfo' in p[:60])
deg = [i for i, p in enumerate(els) if '<LabelContent>°C</LabelContent>' in p and 'gen:' not in p]
deg.sort(key=lambda i: geom(els[i])['Y'])
assert len(deg) == 2
row = lambda r: Y0 + r * STEP

moves = [  # (element, row, x, width, font) — None keeps
    (lab('Количество протоколов в памяти'), 0, None, None, None), (fld(30010), 0, 555, 200, FFONT),
    (lab('Начальный адрес регистра хранения протоколов'), 1, None, None, None), (fld(30011), 1, 555, 200, FFONT),
    (lab('Напряжения АКБ'), 2, None, None, None), (fld(30100), 2, 555, 160, FFONT), (lab('мВ'), 2, 720, None, None),
    (lab('Температура сушильной камеры'), 3, None, None, None), (lab('Цифра'), 3, 440, None, None),
    (fld(30101), 3, 555, 160, FFONT), (deg[0], 3, 720, None, None),
    (lab('Аналог'), 4, 440, None, None), (fld(30102), 4, 555, 160, FFONT), (deg[1], 4, 720, None, None),
    (lab('Текущие координаты(XYZ)'), 7, 16.67, 270, None),
    (fld(30110), 7, 300, 150, FFONT), (fld(30111), 7, 455, 150, FFONT), (fld(30112), 7, 610, 150, FFONT),
    (lab('Статус прибора'), 8, None, None, None),
    (idx(lambda p: '<MainAddress>31001</MainAddress>' in p), 8, None, None, FFONT),
]
for i, r, X, w, f in moves:
    els[i] = place(els[i], X=X, Y=row(r), w=w, h=H, font=f)

# new: «Средняя» t° (30103), «Ошибка сушильного узла» (30104)
new = [place(label(els[lab('Аналог')], 'Средняя'), Y=row(5)),
       place(els[fld(30101)].replace('<MainAddress>30101</MainAddress>', '<MainAddress>30103</MainAddress>', 1), Y=row(5)),
       place(els[deg[0]], Y=row(5)),
       place(label(els[lab('Температура сушильной камеры')], 'Ошибка сушильного узла'), Y=row(6))]
assert '<MainAddress>30103</MainAddress>' in new[1]
_, aels, _ = elements(open(os.path.join(SRC, ANALYSIS + '.wcfg'), encoding='utf-8-sig').read())
IND = [p for p in aels if '<MainAddress>30200</MainAddress>' in p and 'SwitchInfo' in p[:60]][0]
assert IND.count('<MainAddress>30200</MainAddress>') == 1
e = IND.replace('<MainAddress>30200</MainAddress>', '<MainAddress>30104</MainAddress>')
fills = iter(['#FFEDEDED'] + ['#FFFF9A9A'] * 5)
e = re.sub(r'<BackgroundFillColor>[^<]*</BackgroundFillColor>', lambda m: '<BackgroundFillColor>%s</BackgroundFillColor>' % next(fills), e)
texts = iter(['нет'] + ['ОШИБКА'] * 5)
e = re.sub(r'<Text>[^<]*</Text>', lambda m: '<Text>%s</Text>' % next(texts), e)
colors = iter(['#FF808080'] + ['#FFB00000'] * 5)
e = re.sub(r'<FontColor>[^<]*</FontColor>', lambda m: '<FontColor>%s</FontColor>' % next(colors), e)
new.append(place(e, X=555, Y=row(6), w=200, h=H, font=18))
assert row(8) + H <= 390

z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, INFO + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Сведения: rows %d apart, + «Средняя» 3x30103, + «Ошибка сушильного узла» 3x30104' % STEP)
