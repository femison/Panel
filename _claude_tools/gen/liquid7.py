"""7" panel: B_15 «Датчики наличия жидкости» (47eb659b…) made tidier (12.11).

Before: two columns of small labels «Ванночка N» and small red lamps beside them, not on the same lines.
Now: a hint line and a 5-column grid of 17 tiles «N · нет» (light grey) / «N · есть» (light blue), sensor 1x10040 + (N − 1);
the tiles are copies of the liquid strip of «Ванночки» (B_4), so the colours are the same as there.
Title, back arrow, status rows and alarm strips stay. Elements marked gen:liquid, recreated on every run.
Source is the project (HMI/); result in out/ (cleared first), then install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
PAGE = '47eb659b-9ccf-42d0-8703-d86952fa98bb'
BATHS = '4a0ef609-066e-4556-ad67-54f50416fa9d'
MARK = '<Comment>gen:liquid</Comment>'
COLS, TW, TH, GAP, Y0, RSTEP, FONT = 5, 144, 54, 10, 90, 60, 18

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def place(p, X, Y, w, h):
    return re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                  '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def font(p, n):
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % n, p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

page = [f[:-5] for f in os.listdir(SRC) if f.startswith(PAGE[:8])][0]
head, els, tail = elements(open(os.path.join(SRC, page + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
LABEL = [p for p in els if '<LabelContent>Ванночка 1</LabelContent>' in p][0]
# old labels «Ванночка N» and lamps 1x10040..10056 go
old = lambda p: ('gen:' not in p and (re.search(r'<LabelContent>Ванночка \d+</LabelContent>', p) or
                 re.search(r'<MainAddress>100[45]\d</MainAddress><RegisterId>1</RegisterId>', p)))
n_old = sum(1 for p in els if old(p))
els = [p for p in els if not old(p)]

_, bels, _ = elements(open(os.path.join(SRC, BATHS + '.wcfg'), encoding='utf-8-sig').read())
STRIP = [p for p in bels if '<MainAddress>10040</MainAddress>' in p][0]
assert STRIP.count('<Text>нет жидк.</Text>') == 1 and STRIP.count('<Text>жидкость</Text>') == 1

def tile(n, X, Y):
    p = STRIP.replace('<MainAddress>10040</MainAddress>', '<MainAddress>%d</MainAddress>' % (10039 + n))
    p = p.replace('<Text>нет жидк.</Text>', '<Text>%d · нет</Text>' % n).replace('<Text>жидкость</Text>', '<Text>%d · есть</Text>' % n)
    return font(place(p, X, Y, TW, TH), FONT)

x0 = (800 - COLS * TW - (COLS - 1) * GAP) / 2
new = [font(place(re.sub(r'<LabelContent>[^<]*</LabelContent>',
                         '<LabelContent>Голубой — в ванночке есть жидкость, серый — нет</LabelContent>', LABEL),
                  x0, 48, COLS * TW + (COLS - 1) * GAP, 34), 18)]
for k in range(15):
    new.append(tile(k + 1, round(x0 + (k % COLS) * (TW + GAP), 2), Y0 + (k // COLS) * RSTEP))
assert Y0 + 2 * RSTEP + TH <= 345

z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, page + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Датчики наличия жидкости: %d old elements removed, hint + %d tiles' % (n_old, len(new) - 1))
