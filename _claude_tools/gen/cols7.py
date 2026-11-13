"""7" panel: tables with columns (13.11, user: «разделение столбцов … везде»).

- «Протоколы» (B_5), «Редактор протокола» (B_74), «Выбор протокола» (B_77): the one text field of a row (40 characters,
  LW base + r×40) becomes one field per column (the macro writes the columns zero-terminated inside the same 40 words,
  pr_main.c.in CN_W / CL_* / CE_*) + thin vertical lines between the columns inside the row plate:
    list / chooser: № | название | шаги | базовый / длительность;   editor: № | время | операция
- «Настройки» (B_2), «Параметры» (B_9, B_21): grid — a line under every row and a vertical line between the name and
  the value.
Lines are thin rectangles (copy of a row plate, colour of its border). Elements gen:cols; running it again gives the same.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:cols</Comment>'
LINE = '#FF8090B0'
# page: (first row LW, columns [(offset, width, x, w)], separators x)
LIST_COLS = [(0, 4, 18, 58), (4, 18, 88, 346), (22, 6, 444, 100), (28, 12, 556, 230)]
EDIT_COLS = [(0, 4, 18, 58), (4, 10, 88, 112), (14, 26, 212, 574)]
TABLES = {'1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3': (3100, LIST_COLS, (80, 436, 548)),
          '7e2b9c41-5a1d-4f3e-9b74-0c1d2e3f4a74': (3500, EDIT_COLS, (80, 204)),
          '7e2b9c41-5a1d-4f3e-9b77-0c1d2e3f4a77': (4460, LIST_COLS, (80, 436, 548))}
SETTINGS = ['01d9baca-dc94-4986-9981-d4db7b57f0e9', '180fefb2-37fd-4caa-ae08-e9d85699202a', 'ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e']

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def geom(p):
    m = re.search(r'<Position><Height>[^<]*</Height>.*?</Position>', p)
    if not m:
        return None
    g = dict(re.findall(r'<(Height|Width|X|Y)>([\d.-]+)</', m.group(0)))
    return {k: float(g.get(k, 0)) for k in ('Height', 'Width', 'X', 'Y')}

def place(p, X, Y, w, h):
    return re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>1</MinHeight>'
                  '<MinWidth>1</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def line_tpl(plate):
    p = re.sub(r'(<NormalInfo><BorderStyle><LineColor>)[^<]*(</LineColor><LineWidth>)\d+', r'\g<1>%s\g<2>0' % LINE, plate, count=1)
    p = re.sub(r'(<NormalInfo>.*?<BackgroundFillColor>)[^<]*(</BackgroundFillColor>)', r'\g<1>%s\2' % LINE, p, count=1, flags=re.S)
    return p.replace('<UseRadius>true</UseRadius>', '<UseRadius>false</UseRadius>').replace('<ShadowX>4</ShadowX><ShadowY>4</ShadowY>', '<ShadowX>0</ShadowX><ShadowY>0</ShadowY>')

def column(p, base, off, w, X):
    q = p.replace('<MainAddress>%d</MainAddress>' % base, '<MainAddress>%d</MainAddress>' % (base + off), 1)
    q = q.replace('<CharCount>40</CharCount>', '<CharCount>%d</CharCount>' % w)
    q = q.replace('<AddressLength>40</AddressLength><Version>5</Version><OccupiedWord>40</OccupiedWord>',
                  '<AddressLength>%d</AddressLength><Version>5</Version><OccupiedWord>%d</OccupiedWord>' % (w, w))
    assert '<CharCount>%d</CharCount>' % w in q
    g = geom(p)
    return place(q, X[0], g['Y'], X[1], g['Height'])

def finish(head, els, new, tail):
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    flood = [p for p in els if 'gen:flood' in p]
    els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
    flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
    return head + ''.join(els + flood) + tail

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for uid, (first, cols, seps) in TABLES.items():
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    els = [p for p in els if MARK not in p]          # a second run: start again from the one-field rows... (kept below)
    rows = [i for i, p in enumerate(els) if 'NumericCharInfo' in p[:60] and '<CharCount>40</CharCount>' in p and
            any('<MainAddress>%d</MainAddress>' % (first + r * 40) in p for r in range(6))]
    if len(rows) != 6:
        print('%s: already in columns (%d one-field rows) — skipped' % (uid[:8], len(rows))); continue
    plate = [p for p in els if p.startswith('<GraphicsBase i:type="RectangleInfo"') and geom(p) and geom(p)['Width'] > 700][0]
    LT = line_tpl(plate)
    new = []
    for r, i in enumerate(sorted(rows, key=lambda k: geom(els[k])['Y'])):
        p, base = els[i], first + r * 40
        g = geom(p)
        new += [column(p, base, off, w, (X, W)) for off, w, X, W in cols]
        new += [place(LT, x, round(g['Y'] + 4, 2), 2, round(g['Height'] - 8, 2)) for x in seps]
    rowset = set(rows)
    els = [p for k, p in enumerate(els) if k not in rowset]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(finish(head, els, new, tail))
    print('%s: 6 rows -> %d columns + lines' % (uid[:8], len(cols)))

# settings / parameters: grid
_, lels, _ = elements(open(os.path.join(SRC, '1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3.wcfg'), encoding='utf-8-sig').read())
PLATE = [p for p in lels if p.startswith('<GraphicsBase i:type="RectangleInfo"') and geom(p) and geom(p)['Width'] > 700][0]
LT = line_tpl(PLATE)
for uid in SETTINGS:
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    els = [p for p in els if MARK not in p]
    ys = sorted({round(geom(p)['Y'], 2) for p in els if 'NumericCharInfo' in p[:60] and geom(p) and
                 re.search(r'<MainAddress>58\d\d</MainAddress>', p) and 40 <= geom(p)['Y'] < 316})
    assert ys, uid
    h = 21
    new = [place(LT, 8, round(y + h, 2), 784, 1) for y in ys]                       # under every row
    new.append(place(LT, 8, round(ys[0] - 1, 2), 784, 1))                          # above the first row
    new.append(place(LT, 549, round(ys[0] - 1, 2), 1, round(ys[-1] + h - ys[0] + 2, 2)))   # name | value
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(finish(head, els, new, tail))
    print('%s: grid for %d rows' % (uid[:8], len(ys)))
