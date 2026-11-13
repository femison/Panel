"""7" panel: «Журнал» (B_7) — selection by date (13.11).

Row under the entries (right of the message line, which becomes narrower): «Дата: [день] . [месяц]  [Показать] [Все]».
Number inputs LW6321 (day, 0..31) / LW6322 (month, 0..12) — copies of the «Проверка №» input of «Алгоритмы»;
0 = any day / month. «Показать» = cmd 138 (C_LG_DATE) + pr_main, «Все» = cmd 120 (as from the main menu: all entries,
filter off). The macro (pr_main.c.in lg_match / lg_fcount / lg_refresh) shows only matching entries, ▲▼ page through
them, the message reads «Дата 29.10: Записи 1-2 из 2». USB export writes the whole journal, as before.
Elements gen:lgdate. Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
ALGO = 'c4b65ba5-d42f-4ca4-9c04-fb0926f2c57f'
MARK = '<Comment>gen:lgdate</Comment>'
Y, H = 310, 28

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def place(p, X, Yy, w, h, font=None):
    p = re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
               '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
               '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Yy), p, count=1)
    if font:
        p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, p)
    return p

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

head, els, tail = elements(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
_, aels, _ = elements(open(os.path.join(SRC, ALGO + '.wcfg'), encoding='utf-8-sig').read())
INP = [p for p in aels if '<MainAddress>6110</MainAddress>' in p][0]
UPB = [p for p in els if '<Text>▲</Text>' in p][0]
TITLE = [p for p in els if '<LabelContent>Журнал</LabelContent>' in p][0]

def inp(lw, mx, X, w):
    p = INP.replace('<MainAddress>6110</MainAddress>', '<MainAddress>%d</MainAddress>' % lw)
    p = re.sub(r'(<MaxLimit><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+', r'\g<1>%d' % mx, p)
    p = re.sub(r'<IntegerValue>\d+</IntegerValue>', '<IntegerValue>2</IntegerValue>', p)
    return place(p, X, Y, w, H, 18)

def btn(text, code, X, w):
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, UPB)
    p = re.sub(r'(XMLSchema">)121(<)', lambda m: m.group(1) + str(code) + m.group(2), p, count=1)
    assert 'XMLSchema">%d<' % code in p
    return place(p, X, Y, w, H, 16)

def label(text, X, w):
    p = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, TITLE, count=1)
    return place(p, X, Y, w, H, 17)

# own row for the date: entries 28 px apart (51..275), plate 48..280, message 282 (full width), date row 310
for i, p in enumerate(els):
    m = re.search(r'<MainAddress>(6\d\d\d)</MainAddress><RegisterId>65791', p)
    if 'NumericCharInfo' in p[:60] and m:
        a = int(m.group(1))
        if 6330 <= a <= 6610 and (a - 6330) % 40 == 0:
            els[i] = place(p, 23, 51 + (a - 6330) // 40 * 28, 757, 28)
        elif a == 6650:
            els[i] = place(p, 18, 282, 767, 26)
    elif p.startswith('<GraphicsBase i:type="RectangleInfo"') and 'gen:' not in p and '<Width>783</Width>' in p:
        els[i] = place(p, 8, 48, 783, 232)
new = [label('Дата:', 400, 62), inp(6321, 31, 462, 56), label('.', 520, 14), inp(6322, 12, 536, 56),
       btn('Показать', 138, 600, 110), btn('Все', 120, 716, 76)]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, JOURNAL + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Журнал: date selection (day LW6321, month LW6322, «Показать» 138, «Все» 120)')
