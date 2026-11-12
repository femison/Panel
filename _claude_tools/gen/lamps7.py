"""7" panel: the red round lamps (graphic 5c332db2…, «Датчики» B_12 and «Датчики стр. 2» B_19) replaced (12.11).

Each lamp -> a rectangle tile «нет» (light grey) / «да» (green; red for alarms: перегрев 1x10060, протечка 1x10030),
same address, at the place of the lamp (page 2: all tiles in one column). Tiles are copies of the liquid strip of
«Ванночки» (B_4) with other colours and texts. Elements marked gen:lamp, the old lamps are removed.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
BATHS = '4a0ef609-066e-4556-ad67-54f50416fa9d'
RED = '5c332db2-b89f-44ac-a565-7922be15e5d7'          # red ellipse lamp graphic
PAGES = {'c831c502': None, '77ed2d8c': 340}           # page -> common x of the tiles (None = x of the lamp)
ALARM = {10060, 10030}
MARK = '<Comment>gen:lamp</Comment>'
TW, TH, FONT = 100, 34, 17
OFF = ('#FFEDEDED', '#FF808080')
ON, ON_ALARM = ('#FFC8F0C8', '#FF006E00'), ('#FFFFD0D0', '#FFB00000')

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def geom(p):
    m = re.search(r'<Position><Height>[^<]*</Height>.*?</Position>', p)
    g = dict(re.findall(r'<(Height|Width|X|Y)>([\d.-]+)</', m.group(0)))
    return {k: float(g.get(k, 0)) for k in ('Height', 'Width', 'X', 'Y')}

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

_, bels, _ = elements(open(os.path.join(SRC, BATHS + '.wcfg'), encoding='utf-8-sig').read())
STRIP = [p for p in bels if '<MainAddress>10040</MainAddress>' in p][0]
RAW = re.search(r'<Raw>(?:(?!</Raw>).)*<MainAddress>10040</MainAddress>.*?</Raw>', STRIP).group(0)
fills = re.findall(r'<BackgroundFillColor>[^<]*</BackgroundFillColor>', STRIP)
fonts = re.findall(r'<FontColor>[^<]*</FontColor>', STRIP)
assert STRIP.count(RAW) == 1 and len(fills) >= 2 and len(fonts) == 2

def tile(raw, addr, X, Y):
    on = ON_ALARM if addr in ALARM else ON
    p = STRIP.replace(RAW, raw)
    # state 0 / state 1 colours (first two fills, the two font colours), texts
    it = iter([OFF[0], on[0]])
    p = re.sub(r'<BackgroundFillColor>[^<]*</BackgroundFillColor>',
               lambda m: '<BackgroundFillColor>%s</BackgroundFillColor>' % next(it, m.group(0)[21:-22]), p, count=2)
    it = iter([OFF[1], on[1]])
    p = re.sub(r'<FontColor>[^<]*</FontColor>', lambda m: '<FontColor>%s</FontColor>' % next(it), p, count=2)
    p = p.replace('<Text>нет жидк.</Text>', '<Text>нет</Text>').replace('<Text>жидкость</Text>', '<Text>да</Text>')
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % FONT, p)
    return place(p, X, Y, TW, TH)

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for pre, cx in PAGES.items():
    uid = [f[:-5] for f in os.listdir(SRC) if f.startswith(pre)][0]
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    lamps = [p for p in els if '<Id>%s</Id><UseGraph>' % RED in p and 'gen:' not in p]
    old_tiles = [p for p in els if MARK in p]
    if not lamps:                      # already done: keep as is
        print('%s: no red lamps left (%d tiles)' % (uid[:8], len(old_tiles))); continue
    els = [p for p in els if p not in lamps and MARK not in p]
    new = []
    for p in lamps:
        g = geom(p)
        raw = [r for r in re.findall(r'<Raw>.*?</Raw>', p) if '<MainAddress>' in r][0]
        addr = int(re.search(r'<MainAddress>(\d+)</MainAddress>', raw).group(1))
        X = cx if cx is not None else g['X']
        new.append(tile(raw, addr, X, round(g['Y'] + g['Height'] / 2 - TH / 2, 2)))
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    flood = [p for p in els if 'gen:flood' in p]
    els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
    flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
    print('%s: %d red lamps -> tiles' % (uid[:8], len(new)))
