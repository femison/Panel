"""7" panel (13.11, user: «кнопки интерфейса в одном стиле»): every text button (SwitchInfo with a text, not an indicator)
of every window gets one look:
- graphic button.fsvg (6c0b37b8…, light grey) instead of Enter.fsvg (blue: «Изменить название», keyboard B_73, user list),
  button002.fsvg (flat: OK / Отмена of the user windows), OK.fsvg, b3b5a7d0 («Далее»);
- font Arial, black, in every state of the button (Microsoft Sans Serif of the main menu has no ▲ ▼; Arial has ← → − ▲ ▼
  and Cyrillic; texts with CJK characters keep their font);
- size by the height of the button: ≥ 100 px — 22, ≥ 50 — 20, ≥ 34 — 18, smaller — 16; smaller if the text does not
  fit the width (≈ 0.75 × size per character + 12 px) or the lines do not fit the height (1.25 × size per line), min 11.
Not touched: the keyboard B_73 and the system windows B_29xxx — their sizes give the glyphs (FStudio «Graphic» fonts are
built from the texts of the basic windows) to the keyboards / popups in Keyboard/ and System/ (18.11, glyphfix7.py).
Buttons without a graphic (transparent ones over fields, the «X» of B_73) and colour tiles (other graphics) are not touched.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, glob, shutil, collections, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
BUTTON = '6c0b37b8-46de-462f-849b-00c213bbc81b'
OTHER = ('b23340be', '2a5c0892', '9ab39091', 'b3b5a7d0')     # Enter, button002, OK, «Далее»
FONT = 'Arial'
REPORT = '--report' in sys.argv

def tier(h):
    return 22 if h >= 100 else 20 if h >= 50 else 18 if h >= 34 else 16

def fits(lines, size, w, h):
    return all(len(l) * 0.75 * size + 12 <= w for l in lines)   # lines of all states; height: nl below

NAMES = {str(w).lower(): n for w, n in sqlite3.connect(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db')).execute('select WindowId, Name from WindowsInfo')}
def glyph_donor(uid):
    n = NAMES.get(uid, '')
    return n == 'B_73' or (n.startswith('B_') and n[2:].isdigit() and int(n[2:]) >= 29000)
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
stat = collections.Counter(); changed_files = 0; small = []
for f in sorted(glob.glob(os.path.join(SRC, '*.wcfg'))):
    if glyph_donor(os.path.basename(f)[:-5]):
        continue
    s = open(f, encoding='utf-8-sig').read()
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    ch = False
    for i, p in enumerate(parts):
        if not p.startswith('<GraphicsBase i:type="SwitchInfo"') or '<IsIndicator>true' in p:
            continue
        texts = [t for t in re.findall(r'<Text>([^<]*)</Text>', p) if t.strip()]
        g = re.search(r'<Id>([0-9a-f-]{36})</Id><UseGraph>true</UseGraph>', p)
        if not texts or not g or not (g.group(1) == BUTTON or g.group(1)[:8] in OTHER):
            continue
        m = re.search(r'<Position><Height>([\d.]+)</Height>.*?<Width>([\d.]+)</Width>', p)
        h, w = float(m.group(1)), float(m.group(2))
        size = tier(h)
        if os.path.basename(f) == 'ad16075d-af58-45b3-8b28-deba24a30061.wcfg' and 'Сервисный режим' in texts:
            size = min(size, 18)  # leave room for the visible bevel of the main menu tile
        lines = [l for t in texts for l in t.replace('&#xD;', '').split('\n') if l.strip()]
        nl = max(len([l for l in t.replace('&#xD;', '').split('\n') if l.strip()]) for t in texts)
        while size > 11 and not (fits(lines, size, w, h) and nl * 1.25 * size <= h + 2):
            size -= 1
        if size <= 12:
            small.append((os.path.basename(f)[:8], texts[0][:20], round(w), round(h), size))
        q = p.replace('<Id>%s</Id><UseGraph>true' % g.group(1), '<Id>%s</Id><UseGraph>true' % BUTTON, 1)
        tag = re.search(r'<Tag>.*?</Tag>', q, re.S)
        t2 = tag.group(0)
        if not any(ord(c) >= 0x2E80 for t in texts for c in t):
            t2 = re.sub(r'<FontName>[^<]*</FontName>', '<FontName>%s</FontName>' % FONT, t2)
        t2 = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, t2)
        t2 = re.sub(r'<FontColor>[^<]*</FontColor>', '<FontColor>#FF000000</FontColor>', t2)
        q = q[:tag.start()] + t2 + q[tag.end():]
        if q != p:
            parts[i] = q; ch = True
            stat['graphic' if g.group(1) != BUTTON else 'font/size'] += 1
    if ch:
        changed_files += 1
        open(os.path.join(OUT, os.path.basename(f)), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('windows: %d, buttons: %s' % (changed_files, dict(stat)))
if small:
    print('font ≤ 12 (text too long for the button):', small)
