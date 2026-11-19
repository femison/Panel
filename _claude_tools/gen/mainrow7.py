"""7" panel (19.11, user):
- «Затопление» -> «Протечка» in every basic window (status rows), the red bar «ЗАТОПЛЕНИЕ ПРИБОРА!» -> «ПРОТЕЧКА В ПРИБОРЕ!»
  (build_ui.py texts too);
- main menu, 2nd status row: instead of «Ванночки N» / «Реагенты N» — a light switch (coil 0x103, 2 states «Подсветка выкл» /
  «Подсветка вкл», copy of the «Звук» pair with the device address, Switch) and the set dryer temperature 4x40090
  («Задано 60.0 °C», copy of the «Сушка» field with 4x40090, °C × 0.1). Only the main menu (other pages keep their row).
  status7.py copies the main menu row to the pages — do not run it again without care.
Elements gen:status (they are part of the status rows). Source is the project (HMI/); result in out/ (cleared first), then install.py."""
import os, re, sys, glob, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MENU = 'ad16075d-af58-45b3-8b28-deba24a30061'
LOCAL = 'a182eddc-9da2-47b2-8801-49fc23afb14e'
DEV = '65122c5a-7855-4da2-acc8-82a32b927da7'
REPL = [('<Text>Затопление</Text>', '<Text>Протечка</Text>'),
        ('<LabelContent>ЗАТОПЛЕНИЕ ПРИБОРА!</LabelContent>', '<LabelContent>ПРОТЕЧКА В ПРИБОРЕ!</LabelContent>')]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
texts = {}
for f in glob.glob(os.path.join(SRC, '*.wcfg')):
    s = open(f, encoding='utf-8-sig').read()
    t = s
    for a, b in REPL:
        t = t.replace(a, b)
    texts[os.path.basename(f)[:-5]] = t
    if t != s:
        open(os.path.join(OUT, os.path.basename(f)), 'w', encoding='utf-8', newline='').write(t)
print('«Затопление» -> «Протечка»: %d windows' % len(os.listdir(OUT)))

p = os.path.join(TOOLS, 'gen', 'build_ui.py')
s = open(p, encoding='utf-8').read()
s2 = s.replace("STATUS_ROW1 = [('Затопление',", "STATUS_ROW1 = [('Протечка',").replace("esc('ЗАТОПЛЕНИЕ ПРИБОРА!')", "esc('ПРОТЕЧКА В ПРИБОРЕ!')")
if s2 != s:
    open(p, 'w', encoding='utf-8').write(s2)


def split(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]


def geo(p, X=None, Y=None, W=None, H=None):
    m = re.search(r'<Position>(.*?)</Position>', p, re.S)
    d = {k: v for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))}
    d.update({k: str(v) for k, v in (('X', X), ('Y', Y), ('Width', W), ('Height', H)) if v is not None})
    return p[:m.start()] + ('<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                            '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>'
                            % (d['Height'], d['Width'], d.get('X', 0), d.get('Y', 0))) + p[m.end():]


def pos(p):
    m = re.search(r'<Position>(.*?)</Position>', p, re.S)
    return {k: float(v) for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))} if m else {}


def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    return re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)


head, els, tail = split(texts[MENU])
row2 = lambda p: 'gen:status' in p and abs(pos(p).get('Y', 0) - 438) < 3
gone = [p for p in els if row2(p) and 330 < pos(p).get('X', 0) < 670]
assert len(gone) == 4, len(gone)       # «Ванночки», its number, «Реагенты», its number
els = [p for p in els if p not in gone]
sound = [p for p in els if row2(p) and '<MainAddress>10010</MainAddress>' in p]
assert len(sound) == 2
light = []
for p in sound:
    q, n = re.subn(r'<DeviceId>%s</DeviceId>((?:(?!</Raw>).)*?)<MainAddress>10010</MainAddress><RegisterId>257</RegisterId>' % LOCAL,
                   lambda m: '<DeviceId>%s</DeviceId>%s<MainAddress>103</MainAddress><RegisterId>0</RegisterId><StationNo>1</StationNo>' % (DEV, m.group(1)),
                   p, flags=re.S)
    assert n >= 1 and '<MainAddress>10010</MainAddress>' not in q, n
    q = q.replace('<Text>Звук вкл</Text>', '<Text>Подсветка выкл</Text>').replace('<Text>Звук выкл</Text>', '<Text>Подсветка вкл</Text>')
    light.append(geo(q, X=337, W=160))
dry = [p for p in els if 'gen:status' in p and abs(pos(p).get('Y', 0) - 392) < 3]
lbl = [p for p in dry if '<LabelContent>Сушка</LabelContent>' in p][0]
fld = [p for p in dry if '<MainAddress>30101</MainAddress><RegisterId>65539</RegisterId>' in p][0]
unit = [p for p in dry if '<LabelContent>°C</LabelContent>' in p][0]
new = light + [
    geo(lbl.replace('<LabelContent>Сушка</LabelContent>', '<LabelContent>Задано</LabelContent>'), X=502, Y=438, W=80),
    geo(fld.replace('<MainAddress>30101</MainAddress><RegisterId>65539</RegisterId>', '<MainAddress>40090</MainAddress><RegisterId>65540</RegisterId>'),
        X=578, Y=438, W=64),
    geo(unit, X=638, Y=438, W=32)]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
body = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
open(os.path.join(OUT, MENU + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(body + flood) + tail)
print('main menu: light switch 0x103 + set dryer temperature 4x40090 instead of «Ванночки / Реагенты»')
