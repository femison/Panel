"""7" panel, «Анализ» (B_6): big percent of the protocol at the top right of each rack panel (12.11, the user's sketch).

- field «  0%».. «100%»: copy of the panel line 0 (CharDisplay), LW 7910 + r*4, 4 characters, font 32, right part of the
  panel over lines 0-1 (pr_main.c.in an_pctbox(), right aligned with spaces);
- line 0 («Штатив 1 — в работе») font 17, so the text ends before the percent.
Updated like the other panel lines: on opening the page and «Обновить». Elements marked gen:pct, recreated on every run.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'
MARK = '<Comment>gen:pct</Comment>'
U_APCT = 3000 + 4910                                   # = pr_main.c.in
PW, PH, PFONT, LINE0_FONT = 95, 64, 32, 17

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

def font(p, n):
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % n, p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

head, els, tail = elements(open(os.path.join(SRC, ANALYSIS + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
line0 = {}
for i, p in enumerate(els):
    for r, a in ((0, 4220), (1, 4340)):
        if '<MainAddress>%d</MainAddress><RegisterId>65791' % a in p and 'NumericCharInfo' in p[:60]:
            line0[r] = i
assert len(line0) == 2
new = []
for r in (0, 1):
    p = els[line0[r]]
    els[line0[r]] = font(p, LINE0_FONT)
    g = geom(p)
    q = p.replace('<MainAddress>%d</MainAddress>' % (4220 + r * 120), '<MainAddress>%d</MainAddress>' % (U_APCT + r * 4), 1)
    q = q.replace('<CharCount>30</CharCount>', '<CharCount>4</CharCount>')
    q = q.replace('<AddressLength>30</AddressLength><Version>5</Version><OccupiedWord>30</OccupiedWord>',
                  '<AddressLength>4</AddressLength><Version>5</Version><OccupiedWord>4</OccupiedWord>')
    assert '<CharCount>4</CharCount>' in q and '<OccupiedWord>4</OccupiedWord>' in q
    new.append(font(place(q, round(g['X'] + g['Width'] - PW, 2), g['Y'], PW, PH), PFONT))

z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, ANALYSIS + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Анализ: percent fields LW %d / %d, %dx%d font %d; line 0 font %d' % (U_APCT, U_APCT + 4, PW, PH, PFONT, LINE0_FONT))
