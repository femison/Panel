"""7" panel: limit switches (концевики, 1x10010..10019, map of 03.11 «Концевики») on the page «Датчики» (B_12).

A block «Концевики» in the free right part of the page: X, Y1, Y2, Z1, Z2 in rows, «=0» and «=max» in columns.
Each lamp is a copy of the lamp «Штатив 1» of the main menu status rows (grey = not reached, green = reached),
only the address, text and position change. Elements are marked gen:limits and recreated on every run.
The source is the project itself (HMI/); the result goes to out/ (cleared first), install.py copies it."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
SENSORS = 'c831c502-a325-450f-a17e-eb2fc834ef79'      # B_12 «Датчики»
MARK = '<Comment>gen:limits</Comment>'
X0, Y0, CW, RH, GAP = 440, 57, 100, 40, 6            # block position, lamp width / height, gap
AXES = ['X', 'Y1', 'Y2', 'Z1', 'Z2']                  # 1x10010 + 2*i: axis = 0, + 1: axis = max

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def pos(p, X, Y, w, h):
    return re.sub(r'<Position><Height>.*?</Position>', '<Position><Height>%d</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
                  '<MinHeight>10</MinHeight><MinWidth>10</MinWidth><Width>%d</Width><X>%d</X><Y>%d</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)   # graphic refs stay
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

_, mels, _ = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
LAMP = [p for p in mels if 'gen:status' in p and '<MainAddress>10020</MainAddress>' in p and '<Text>' in p][0]
LABEL = [p for p in mels if 'gen:status' in p and '<LabelContent>Сушка</LabelContent>' in p][0]

def lamp(addr, text, X, Y):
    p = LAMP.replace('<MainAddress>10020</MainAddress>', '<MainAddress>%d</MainAddress>' % addr)
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, p)
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', p)
    return pos(p, X, Y, CW, RH)

def label(text, X, Y, w, h, size):
    p = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, LABEL)
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, p)
    return pos(p, X, Y, w, h)

new = [label('Концевики (зелёный — сработал)', X0, Y0, 2 * CW + GAP + 60, 34, 16)]
for i, ax in enumerate(AXES):
    Y = Y0 + 38 + i * (RH + GAP)
    new += [label(ax, X0, Y, 44, RH, 16),
            lamp(10010 + 2 * i, ax + "=0", X0 + 46, Y),
            lamp(10011 + 2 * i, ax + '=max', X0 + 46 + CW + GAP, Y)]
assert Y + RH <= 390 and X0 + 46 + 2 * CW + GAP <= 700     # above the status rows, left of the page arrow (x 702)

f = os.path.join(SRC, SENSORS + '.wcfg')
head, els, tail = elements(open(f, encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]          # the alarm strips stay on top
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
zf = z + len(new)
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (zf + i), p, count=1) for i, p in enumerate(flood)]
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'HMI', 'Frame', 'Basic'))
open(os.path.join(OUT, 'HMI', 'Frame', 'Basic', SENSORS + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Датчики: %d limit switch elements. Close FStudio WITHOUT saving, then run: python install.py' % len(new))
