"""7" panel (19.11, user: «сделай кнопку подсветки и на других страницах»): on every page with the 2nd status row (gen:status,
y 438) the 4 elements «Ванночки N / Реагенты N» (x 330..670) are replaced by copies of the main menu ones (mainrow7.py):
light switch 0x103 «Подсветка выкл / вкл» and «Задано NN.N °C» (4x40090). Pages without that row (Анализ has its own
status row without the gen:status mark — handled too) are listed. Source is the project (HMI/); result in out/ (cleared first), then install.py."""
import os, re, sys, glob, shutil, uuid, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MENU = 'ad16075d-af58-45b3-8b28-deba24a30061'
names = {str(w).lower(): n for w, n in sqlite3.connect(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db')).execute('select WindowId, Name from WindowsInfo')}


def split(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]


def pos(p):
    m = re.search(r'<Position>(.*?)</Position>', p, re.S)
    return {k: float(v) for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))} if m else {}


def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    return re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)


ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'   # its status row has no gen:status mark


def row2(p, any_mark=False):
    return (any_mark or 'gen:status' in p) and abs(pos(p).get('Y', 0) - 438) < 3


_, mels, _ = split(open(os.path.join(SRC, MENU + '.wcfg'), encoding='utf-8-sig').read())
NEW = [p for p in mels if row2(p) and 330 < pos(p).get('X', 0) < 671]
assert len(NEW) == 5 and sum('<MainAddress>103</MainAddress><RegisterId>0</RegisterId>' in p for p in NEW) == 2 \
    and any('<MainAddress>40090</MainAddress>' in p for p in NEW), [pos(p) for p in NEW]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
done, skipped = [], []
for f in sorted(glob.glob(os.path.join(SRC, '*.wcfg'))):
    uid = os.path.basename(f)[:-5]
    if uid == MENU:
        continue
    s = open(f, encoding='utf-8-sig').read()
    if 'gen:status' not in s and uid != ANALYSIS:
        continue
    head, els, tail = split(s)
    old = [p for p in els if row2(p, uid == ANALYSIS) and 330 < pos(p).get('X', 0) < 671 and 'gen:flood' not in p]
    if any('<MainAddress>103</MainAddress><RegisterId>0</RegisterId>' in p for p in old):
        continue                           # already done
    if len(old) != 4 or not any('<LabelContent>Ванночки</LabelContent>' in p for p in old):
        skipped.append(names.get(uid, uid))
        continue
    els = [p for p in els if p not in old]
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    flood = [p for p in els if 'gen:flood' in p]
    body = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(NEW)]
    flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(NEW) + i), p, count=1) for i, p in enumerate(flood)]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(body + flood) + tail)
    done.append(names.get(uid, uid))
print('light + set temperature: %d pages' % len(done))
print('without that row (not changed):', skipped)
