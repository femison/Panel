"""7" panel: overlapping texts fixed (10.11).

- «Настройки» (B_2), «Параметры» (B_9, B_21): the labels had MinHeight 28 in rows of 23 (FStudio draws them 28 high,
  the rows overlapped), the numbers in the fields (font 18 in 23 px) were cut at the bottom, the hint line went under
  the buttons. Rows: y 44 + i*22.6, height 21, font 14 (labels and fields), hint y 317, height 27, font 15.
- Main menu header: the name field (SRW434) started right after «Польз.:» and was 690 wide; the title «Главное меню»
  went under «Выйти». Now «Польз.:» 0..88, name 92..292, title 300..509, buttons from 536.
The source is the project (HMI/); the result goes to out/ (cleared first), then install.py."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
PAGES = ['01d9baca-f63a-4c53-9da2-5edd0e5e3f9d', '180fefb2', 'ee4b002e']   # B_2, B_9, B_21 (prefixes)
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'
ROW_Y, ROW_STEP, ROW_H, ROW_FONT = 44, 22.6, 21, 14

def find(prefix):
    return [f[:-5] for f in os.listdir(SRC) if f.startswith(prefix[:8])][0]

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def geom(p):
    m = re.search(r'<Position><Height>[^<]*</Height>.*?</Position>', p)
    if not m:
        return {'Height': 0, 'Width': 0, 'X': 0, 'Y': -1}
    g = dict(re.findall(r'<(Height|Width|X|Y)>([\d.-]+)</', m.group(0)))
    return {k: float(g.get(k, 0)) for k in ('Height', 'Width', 'X', 'Y')}

def place(p, X=None, Y=None, w=None, h=None, font=None):
    g = geom(p)
    X, Y = g['X'] if X is None else X, g['Y'] if Y is None else Y
    w, h = g['Width'] if w is None else w, g['Height'] if h is None else h
    p = re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
               '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>10</MinHeight>'
               '<MinWidth>10</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)
    if font:
        p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, p)
    return p

def kind(p):
    return re.search(r'i:type="(\w+)"', p)[1]

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)

for pre in PAGES:
    uid = find(pre)
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    rows, n = {}, 0
    for i, p in enumerate(els):
        if 'gen:' in p:
            continue
        g = geom(p)
        if 38 <= g['Y'] < 316 and g['Height'] < 30 and kind(p) in ('StaticTextInfo', 'NumericCharInfo'):
            rows.setdefault(round(g['Y'], 1), []).append(i)
        elif kind(p) == 'NumericCharInfo' and 316 <= g['Y'] < 345:          # hint / message line
            els[i] = place(p, Y=317, h=27, font=15); n += 1
    for r, y in enumerate(sorted(rows)):
        for i in rows[y]:
            els[i] = place(els[i], Y=round(ROW_Y + r * ROW_STEP, 2), h=ROW_H, font=ROW_FONT); n += 1
    assert len(rows) <= 12 and ROW_Y + (len(rows) - 1) * ROW_STEP + ROW_H <= 317, (uid, len(rows))
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
    print('%s: %d rows, %d elements moved' % (uid[:8], len(rows), n))

# «Анализ»: the 4 text lines of each rack panel (fonts 22/21/21/19 in lines of 30) were cut at the bottom,
# «Продолжить» (font 22) was wider than its button
uid = find(ANALYSIS)
head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
n = 0
for i, p in enumerate(els):
    g = geom(p)
    if 'gen:' in p or not 50 <= g['Y'] < 300:
        continue
    if kind(p) == 'NumericCharInfo' and g['Height'] < 35:
        r = round((g['Y'] - 56) / 34)
        els[i] = place(p, Y=55 + r * 34, h=32, font=(19, 17, 17, 16)[r]); n += 1
    elif kind(p) == 'SwitchInfo' and re.search(r'<Text>(Выбрать|Запуск|Продолжить|Прервать)</Text>', p):
        els[i] = place(p, font=19); n += 1
assert n == 16, n
open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
print('Анализ: rack panel lines and buttons, %d elements' % n)

# message lines just above the status rows (Протоколы, редактор, выбор протокола, …): descenders went under the rows
for f in sorted(os.listdir(SRC)):
    uid = f[:-5]
    if not f.endswith('.wcfg') or uid.startswith(MAIN[:8]) or any(uid.startswith(x[:8]) for x in PAGES + [ANALYSIS]):
        continue
    head, els, tail = elements(open(os.path.join(SRC, f), encoding='utf-8-sig').read())
    n = 0
    for i, p in enumerate(els):
        g = geom(p)
        fs = [int(v) for v in re.findall(r'<FontSize>(\d+)</FontSize>', p)]
        if ('gen:' not in p and kind(p) == 'NumericCharInfo' and 345 <= g['Y'] < 392 and g['Y'] + g['Height'] > 384
                and fs and max(fs) > 17):
            els[i] = place(p, Y=min(g['Y'], 360), h=min(g['Height'], 28), font=17); n += 1
    if n:
        open(os.path.join(OUT, f), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
        print('%s: message line font 17' % uid[:8])

head, els, tail = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
done = set()
for i, p in enumerate(els):
    g = geom(p)
    if g['Y'] > 20:
        continue
    if '<LabelContent>Польз.:</LabelContent>' in p:
        els[i] = place(p, X=0, w=88, font=18); done.add('label')
    elif '<LabelContent>Главное меню</LabelContent>' in p:
        els[i] = place(p, X=300); done.add('title')
    elif kind(p) == 'NumericCharInfo' and 'gen:status' in p:
        els[i] = place(p, X=92, w=200, font=18); done.add('name')
assert done == {'label', 'title', 'name'}, done
open(os.path.join(OUT, MAIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
print('main menu header: «Польз.:» 0..88, name 92..292, title 300..509')
