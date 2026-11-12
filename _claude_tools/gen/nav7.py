"""7" panel: normal navigation buttons instead of the small blue arrow icons (13.11).

- back: icon 86d333f7… (blue «←», 45×36, bottom right) -> text button «← Назад», right edge x 792, above the status rows
  (y 350..388) or, in the windows without status rows («Ванночка N», «Сушилка», …), at the bottom (y 434..474);
- next page: icon 0661bc9f… (blue «↑»: «Датчики» -> стр. 2, «Устройства» -> стр. 2) -> «Стр. 2 →» at the place of the icon.
The buttons are copies of the text button «Датчики» of «Сервисный режим» (button.fsvg) with the icon's actions (the
action list is kept as it was: window change, macro, light off …). Width shrinks if something else is in the way;
the script prints such pages. Elements marked gen:nav. Running it again changes nothing (no icons left).
Source is the project (HMI/); result in out/ (cleared first), then install.py."""
import os, re, sys, shutil, uuid, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
SERVICE = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'
BACK, NEXT = '86d333f7-7923-415a-a71f-0c01699ddd6b', '0661bc9f-59bd-4421-84da-5d9845506983'
MARK = '<Comment>gen:nav</Comment>'
W, H, FONT = 140, 38, 20
DRY = '--dry' in sys.argv
OLD = {'589074f7'}                                     # old windows that are not opened any more (B_43 «Штатив 1»)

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
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                  '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]

_, sels, _ = elements(open(os.path.join(SRC, SERVICE + '.wcfg'), encoding='utf-8-sig').read())
TPL = [p for p in sels if '<Text>Датчики</Text>' in p and 'SwitchInfo' in p[:60]][0]
TPL = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % FONT, TPL)

def button(icon, text, X, Y, w, h):
    acts = re.search(r'<ActionList>.*?</ActionList>', icon, re.S).group(0)
    p = re.sub(r'<ActionList>.*?</ActionList>', lambda m: acts, TPL, count=1, flags=re.S)
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, p)
    for tag in ('ZIndex', 'ComponentId'):              # keep the icon's place in the drawing order
        v = re.search(r'<%s>\d+</%s>' % (tag, tag), icon).group(0)
        p = re.sub(r'<%s>\d+</%s>' % (tag, tag), v, p, count=1)
    return fresh(place(p, X, Y, w, h))

db = sqlite3.connect(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db'))
names = {w: n.split('(')[0] for w, n in db.execute('select WindowId, FullName from WindowsInfo')}
if not DRY:
    shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
    os.makedirs(OUT)
total = 0
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.wcfg'):
        continue
    uid = f[:-5]
    head, els, tail = elements(open(os.path.join(SRC, f), encoding='utf-8-sig').read())
    icons = [i for i, p in enumerate(els) if p.startswith('<GraphicsBase i:type="SwitchInfo"') and 'gen:' not in p and
             ('<Id>%s</Id><UseGraph>' % BACK in p or '<Id>%s</Id><UseGraph>' % NEXT in p)]
    if not icons:
        continue
    status = any('gen:status' in p for p in els)
    for k, p in enumerate(els):                        # «Манипулятор»: the big button ends 4 px into the back button
        if '<Text>Абсолютное перемещение</Text>' in p and geom(p)['Y'] + geom(p)['Height'] > 346:
            g = geom(p); els[k] = place(p, g['X'], g['Y'], g['Width'], 346 - g['Y'])
    others = [(g['X'], g['Y'], g['Width'], g['Height']) for k, p in enumerate(els)
              if k not in icons and 'gen:flood' not in p and 'gen:status' not in p and (g := geom(p)) and g['Width'] < 700]
    for i in icons:
        p, g = els[i], geom(els[i])
        if '<Id>%s</Id><UseGraph>' % BACK in p:
            text, bottom = '← Назад', (388 if status or g['Y'] < 400 else 474)
            X, Y, w = 792 - W, bottom - H, W
        else:
            text = 'Стр. 2 →'
            X, Y, w = min(g['X'] + g['Width'], 792) - W, g['Y'] + (g['Height'] - H) / 2, W
        while w > 100 and any(overlap((X, Y, w, H), o) for o in others):
            X, w = X + 5, w - 5
        if any(overlap((X, Y, w, H), o) for o in others) and uid[:8] not in OLD:
            print('  !! %s: «%s» overlaps something at %d,%d' % (names.get(uid, uid[:8]), text, X, Y))
        elif w < W:
            print('  %s: «%s» narrowed to %d' % (names.get(uid, uid[:8]), text, w))
        els[i] = button(p, text, round(X, 2), round(Y, 2), w, H)
        total += 1
    if not DRY:
        open(os.path.join(OUT, f), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
print('%d icons -> text buttons%s' % (total, ' (dry run)' if DRY else ''))
