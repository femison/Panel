"""7" panel (800x480, the windows reworked by hand in FStudio): status bar of the main menu on every page.

- every full-size page B_* gets the two status rows of the main menu (its elements marked gen:status, y 392..480);
  the page content is squeezed vertically into y 0..390 once (Y, Height, MinHeight x K, font sizes x KF);
- «ЗАТОПЛЕНИЕ ПРИБОРА!» (1x10030) and «НАЖАТА КНОПКА АВАРИИ!» (1x10061) are no longer bars in the middle of the
  page: a red strip over the status rows (flood above the emergency one), shown only while the bit is On.
The source is the project itself (HMI/); the result goes to out/ (cleared first), install.py copies it.
build.py must NOT be run: it still makes 480x272 windows. Idempotent: a page with gen:status is not squeezed again."""
import os, re, sys, glob, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
STATUS_MARK, FLOOD_MARK = '<Comment>gen:status</Comment>', '<Comment>gen:flood</Comment>'
TOP = 390                     # page content goes into y 0..TOP
K, KF = TOP / 480, 0.85       # vertical scale, font scale
STRIP = (0, 392, 800, 88)     # the alarm strip covers both status rows
GR_RECT = 'b8ec661f-fe1e-413e-bdc9-0b01d9933b20'   # background.fsvg (rectangle) from the graphics library
SYSTEM = {'User privilege', 'Import Recipe', 'Export Recipe', 'Export Project'}   # FStudio pages: alarm strip only

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def num(v):
    return ('%d' % v) if abs(v - round(v)) < 1e-9 else repr(round(v, 6))

def scale(p):
    """squeeze one element into the top part of the page"""
    p = re.sub(r'<(Y|Height|MinHeight)>([\d.]+)</\1>', lambda m: '<%s>%s</%s>' % (m.group(1), num(float(m.group(2)) * K), m.group(1)), p)
    return re.sub(r'<FontSize>(\d+)</FontSize>', lambda m: '<FontSize>%d</FontSize>' % max(8, round(int(m.group(1)) * KF)), p)

def place(p, X, Y, w, h, font):
    p = re.sub(r'<Height>[\d.]+</Height>', '<Height>%d</Height>' % h, p, count=1)
    p = re.sub(r'<MinHeight>[\d.]+</MinHeight>', '<MinHeight>%d</MinHeight>' % min(h, 10), p, count=1)
    p = re.sub(r'<Width>[\d.]+</Width>', '<Width>%d</Width>' % w, p, count=1)
    p = re.sub(r'<X>[\d.]+</X>', '', p, count=1)          # X 0 is omitted by FStudio
    p = re.sub(r'<Y>[\d.]+</Y>', '<Y>%d</Y>' % Y, p, count=1)
    # red plate, white text in every state: the graphic «еуыеoo» set in FStudio is empty (no plate at all);
    # background.fsvg takes the fill colour of the state, as the bath tiles
    p = re.sub(r'<Id>[0-9a-f-]{36}</Id><UseGraph>true', '<Id>%s</Id><UseGraph>true' % GR_RECT, p, count=1)
    p = re.sub(r'<BackgroundFillColor>[^<]*</BackgroundFillColor>', '<BackgroundFillColor>#FFD00000</BackgroundFillColor>', p)
    p = re.sub(r'<FontColor>[^<]*</FontColor>', '<FontColor>#FFFFFFFF</FontColor>', p)
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)   # graphic refs stay
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    return re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)

def bit(p):
    m = re.search(r'<MainAddress>(\d+)</MainAddress><RegisterId>1</RegisterId>', p)
    return int(m.group(1)) if m else None

main = open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read()
_, mels, _ = elements(main)
STATUS = [p for p in mels if STATUS_MARK in p]
alarm = {bit(p): p for p in mels if FLOOD_MARK in p}
assert STATUS and 10030 in alarm and 10061 in alarm, (len(STATUS), list(alarm))
# emergency first (lower), flood on top of it
STRIPS = [place(alarm[a], *STRIP, 36) for a in (10061, 10030)]

def has_own_status(els):      # «Анализ»: its own status rows (Сушка + 3x30101) at the bottom
    return any('<LabelContent>Сушка</LabelContent>' in p and float((re.search(r'<Y>([\d.]+)</Y>', p) or [0, '0'])[1]) >= 380 for p in els)

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'HMI', 'Frame', 'Basic'))
done = {}
for f in sorted(glob.glob(os.path.join(SRC, '*.wcfg'))):
    s = open(f, encoding='utf-8-sig').read()
    if '<IsPopup>true</IsPopup>' in s or '<Width>800</Width><WindowBackground>' not in s:
        continue
    m = re.search(r'<Name>([^<]*)</Name><TimerList', s)
    name = m.group(1) if m else os.path.basename(f)
    head, els, tail = elements(s)
    els = [p for p in els if FLOOD_MARK not in p]
    if MAIN in f:
        kind = 'main menu: strips'
    elif name in SYSTEM or has_own_status(els):
        kind = 'strips'
    else:
        if not any(STATUS_MARK in p for p in els):
            els = [scale(p) for p in els]
            kind = 'squeezed + status'
        else:
            els = [p for p in els if STATUS_MARK not in p]
            kind = 'status renewed'
        els += STATUS
    z = max([int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))] or [0]) + 1
    cid = max([int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))] or [0]) + 1
    out, n = [], 0
    for p in els:                     # copies of the main menu status elements get their own ids / Z
        if STATUS_MARK in p and MAIN not in f:
            out.append(fresh(p, z + n, cid + n)); n += 1
        else:
            out.append(p)
    for p in STRIPS:
        out.append(fresh(p, z + n, cid + n)); n += 1
    open(os.path.join(OUT, 'HMI', 'Frame', 'Basic', os.path.basename(f)), 'w', encoding='utf-8', newline='').write(head + ''.join(out) + tail)
    done[kind] = done.get(kind, 0) + 1
    print('%-34s %s' % (name[:34], kind))
print(done)
print('Close FStudio WITHOUT saving, then run: python install.py')
