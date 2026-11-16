"""7" panel (16.11): «Сведения» (B_16) + «Аналог 2» — second analogue sensor of the dryer unit 3x30105 (°C×0.1, copy of the
row «Аналог» 30102), under «Аналог». Rows were 36 px apart (44 … 332, info7.py); now 10 rows 30.6 px apart, height 29,
so the last row ends at 348, above «← Назад» (y 350). Elements gen:info2. Source is the project (HMI/); result in out/
(cleared first), then install.py. Run once (a second run finds «Аналог 2» and stops)."""
import os, re, sys, shutil, uuid, glob
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:info2</Comment>'
f = glob.glob(os.path.join(SRC, '110c3707-*.wcfg'))[0]
s = open(f, encoding='utf-8-sig').read()
if '<MainAddress>30105</MainAddress>' in s:
    raise SystemExit('«Аналог 2» is already there')
a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
els = [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p]
STEP, H, NEWROW = 30.6, 29, 5

def geo(p):
    m = re.search(r'<Position>(.*?)</Position>', p)
    return {k: float(v) for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))} if m else None

def setrow(p, k):
    g = geo(p)
    return re.sub(r'<Position>.*?</Position>',
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                  '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>'
                  % (H, g['Width'], g.get('X', 0), round(44 + k * STEP, 2)), p, count=1)

def row(p):
    if any(m in p for m in ('gen:status', 'gen:flood', 'gen:nav')):
        return None
    g = geo(p)
    if not g:
        return None
    k = (g.get('Y', 0) - 44) / 36
    return int(round(k)) if abs(k - round(k)) < 0.05 and 0 <= round(k) <= 8 else None

new_els, src_rows = [], {}
for p in els:
    k = row(p)
    if k is None:
        new_els.append(p); continue
    if k == 4:
        src_rows.setdefault(4, []).append(p)
    new_els.append(setrow(p, k + (1 if k >= NEWROW else 0)))
four = src_rows[4]
lbl = [p for p in four if '<LabelContent>Аналог</LabelContent>' in p][0]
fld = [p for p in four if '<MainAddress>30102</MainAddress>' in p][0]
unit = [p for p in four if '<LabelContent>°C</LabelContent>' in p][0]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
add = []
for i, p in enumerate((lbl.replace('<LabelContent>Аналог</LabelContent>', '<LabelContent>Аналог 2</LabelContent>'),
                       fld.replace('<MainAddress>30102</MainAddress>', '<MainAddress>30105</MainAddress>'), unit)):
    p = setrow(p, NEWROW)
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + i), p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % (cid + i), p, count=1)
    add.append(re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1))
assert '<MainAddress>30105</MainAddress>' in add[1]
flood = [p for p in new_els if 'gen:flood' in p]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + 3 + i), p, count=1) for i, p in enumerate(flood)]
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, os.path.basename(f)), 'w', encoding='utf-8', newline='').write(
    s[:a] + ''.join([p for p in new_els if 'gen:flood' not in p] + add + flood) + s[b:])
print('Сведения: + «Аналог 2» 3x30105, rows %.1f px apart' % STEP)
