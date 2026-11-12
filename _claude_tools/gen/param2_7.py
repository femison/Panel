"""7" panel: «Параметры прибора, стр. 2» (B_21, ee4b002e…) — 5 rows added (12.11, map: 4x40109..40113):
Z fill level (mm×0.1, shown in mm), max difference of the dryer sensors dT (°C×0.1, shown in °C), PID Kp, Ki, Kd (×0.01).
Fields LW 5816..5820 = U_PV + 16..20 (pr_main.c.in PAR_OFF[1] / PAR_N 21), rows as layout7 (y 44 + i×22.6, height 21,
font 14). Labels are copies of the page's row 0, fields: copies of row 0 of this page (integer) or of «Ход по OX» of
page 1 (B_9, one decimal). Elements marked gen:par2, recreated on every run.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
PAGE2 = 'ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e'
PAGE1 = '180fefb2-37fd-4caa-ae08-e9d85699202a'
MARK = '<Comment>gen:par2</Comment>'
ROW_Y, ROW_STEP, ROW_H = 44, 22.6, 21
ROWS = [('Уровень заполнения Z, мм', 5816, True), ('Макс. разница датчиков сушки dT, °C', 5817, True),
        ('PID Kp, ×0,01', 5818, False), ('PID Ki, ×0,01', 5819, False), ('PID Kd, ×0,01', 5820, False)]
FIRST = 4                                              # rows 0..3 are «Коэф. ШД 1..4»

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def sety(p, Y):
    return re.sub(r'(<Position><Height>)[^<]*(</Height>.*?<Y>)[^<]*(</Y></Position>)', r'\g<1>%s\g<2>%s\3' % (ROW_H, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

head, els, tail = elements(open(os.path.join(SRC, PAGE2 + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
LABEL = [p for p in els if '<LabelContent>Коэф. ШД 1, ×0,001</LabelContent>' in p][0]
FINT = [p for p in els if '<MainAddress>5812</MainAddress>' in p and 'NumericCharInfo' in p[:60]][0]
_, p1, _ = elements(open(os.path.join(SRC, PAGE1 + '.wcfg'), encoding='utf-8-sig').read())
FDEC = [p for p in p1 if '<MainAddress>5800</MainAddress>' in p and 'NumericCharInfo' in p[:60]][0]
assert '<DecimalValue>1</DecimalValue>' in FDEC or 'Decimal' in FDEC

new = []
for k, (text, lw, dec) in enumerate(ROWS):
    Y = round(ROW_Y + (FIRST + k) * ROW_STEP, 2)
    new.append(sety(re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, LABEL, count=1), Y))
    src, a = (FDEC, 5800) if dec else (FINT, 5812)
    f = src.replace('<MainAddress>%d</MainAddress>' % a, '<MainAddress>%d</MainAddress>' % lw)
    assert '<MainAddress>%d</MainAddress>' % a not in f
    g = re.search(r'<Position>.*?</Position>', FINT).group(0)          # same column as the fields of this page
    f = re.sub(r'<Position>.*?</Position>', g, f, count=1)
    new.append(sety(f, Y))
assert ROW_Y + (FIRST + len(ROWS) - 1) * ROW_STEP + ROW_H <= 317

z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, PAGE2 + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Параметры стр. 2: + %d rows (LW 5816..5820)' % len(ROWS))
