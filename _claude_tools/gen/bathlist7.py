"""7" panel: reagent drop-down list of the windows «Ванночка N» in order (13.11).

Before: the list showed the raw name memory RW984 + i×16 (9 items: RW984..999, then the names RW1000..): empty names
gave empty rows, the 9th item was memory after the 7 names. Now the items are RW1300 + i×16, built by the macro on every
run (pr_main.c.in rl_build): 0 «— нет —», 1..7 «N · название» («N · —» without a name); 8 items, font 22.
The value written to 4x40200+n is the item index = reagent ID (0 none, N = position N), as before.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
src = open(os.path.join(TOOLS, 'gen', 'build_ui.py'), encoding='utf-8').read()
BATH_WINDOWS = eval(re.search(r'BATH_WINDOWS\s*=\s*(\[.*?\])', src, re.S).group(1))
RL, ITEMS, FONT = 1300, 8, 27                     # 22 had no Cyrillic glyphs (graphic font per size)

def fix(p):
    c = re.search(r'<CharAddressInfo>.*?</CharAddressInfo>', p, re.S).group(0)
    c2 = re.sub(r'RW\d+</Abbreviation>', 'RW%d</Abbreviation>' % RL, c)
    c2 = re.sub(r':RW\d+</DeviceAndAbbreviation>', ':RW%d</DeviceAndAbbreviation>' % RL, c2)
    c2 = re.sub(r'<MainAddress>\d+</MainAddress>', '<MainAddress>%d</MainAddress>' % RL, c2, count=1)
    p = p.replace(c, c2)
    p = re.sub(r'(<ProjectDataInfo><Constant>)\d+(</Constant>)', r'\g<1>%d\2' % ITEMS, p, count=1)
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % FONT, p)

os.makedirs(OUT, exist_ok=True)
for uid in BATH_WINDOWS:
    s = open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read()
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    k = [i for i, p in enumerate(parts) if p.startswith('<GraphicsBase i:type="SingleSelectorInfo"')]
    assert len(k) == 1, uid
    parts[k[0]] = fix(parts[k[0]])
    assert '<MainAddress>%d</MainAddress><RegisterId>65789</RegisterId>' % RL in parts[k[0]]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('Ванночка 1..17: reagent list RW%d, %d items' % (RL, ITEMS))
