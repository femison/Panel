"""7" panel (18.11): after btnstyle7.py (13.11) the Russian keyboard (HMI/Frame/Keyboard/c7a1e5d2…) showed empty keys
(no г х ф ж э ъ, digits 1-9, «Shift» -> «hit», «Готово» -> «отово»). FStudio «Graphic» fonts: the glyph set of a font + size
is built from the texts of the BASIC windows only; the keyboard / system popups (Keyboard/, System/) got their glyphs from
B_73 (Arial 27 keys) and the system user windows B_29xxx (Arial 21/24/27). btnstyle7 changed their sizes -> glyphs lost.
This restores font name and size of the buttons of B_73 and of the B_29xxx windows as they were before btnstyle7 (git 4e07a48^),
matched by UniqueId; graphic (button.fsvg) and black text stay. btnstyle7.py now skips these windows.
Source is the project (HMI/); result in out/ (cleared first), then install.py."""
import os, re, sys, glob, shutil, sqlite3, subprocess
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
REV = '4e07a48^'
db = sqlite3.connect(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db'))
names = {str(w).lower(): n for w, n in db.execute('select WindowId, Name from WindowsInfo')}
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
total = 0
for f in sorted(glob.glob(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', '*.wcfg'))):
    uid = os.path.basename(f)[:-5]
    n = names.get(uid, '')
    if not (n == 'B_73' or (n.startswith('B_') and n[2:].isdigit() and int(n[2:]) >= 29000)):
        continue
    r = subprocess.run(['git', 'show', '%s:HMI/Frame/Basic/%s.wcfg' % (REV, uid)], cwd=ROOT, capture_output=True)
    if r.returncode:
        continue
    old = {re.search(r'<UniqueId>([^<]+)', p).group(1): p
           for p in re.split(r'(?=<GraphicsBase i:type=)', r.stdout.decode('utf-8-sig'))[1:] if '<UniqueId>' in p}
    s = open(f, encoding='utf-8-sig').read()
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    k = 0
    for i, p in enumerate(parts):
        if not p.startswith('<GraphicsBase i:type="SwitchInfo"'):
            continue
        o = old.get(re.search(r'<UniqueId>([^<]+)', p).group(1))
        if not o:
            continue
        fo = re.findall(r'<FontName>[^<]*</FontName><FontSize>\d+</FontSize>', o)
        fn = re.findall(r'<FontName>[^<]*</FontName><FontSize>\d+</FontSize>', p)
        if fo and len(fo) == len(fn) and fo != fn:
            it = iter(fo)
            parts[i] = re.sub(r'<FontName>[^<]*</FontName><FontSize>\d+</FontSize>', lambda m: next(it), p)
            k += 1
    if k:
        open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
        print(n, 'buttons restored:', k)
        total += k
print('total', total)
