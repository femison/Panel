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

# ---- 13.11: only named positions in the list. The item number is no longer the reagent ID, so the list works on
# LW 7950 + n (U_BIDX + n, item of bath n); item count LW7984 (U_BLCNT). The tile of «Ванночки» runs cmd 135 (pr_dev:
# read 4x40200.., item of each bath), «← Назад» of the window runs cmd 136 (pr_dev: changed item -> ID -> 4x40200+n).
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
BATHS_PAGE = '4a0ef609-066e-4556-ad67-54f50416fa9d'
LOCAL = 'a182eddc-9da2-47b2-8801-49fc23afb14e'
U_BIDX, U_BLCNT = 3000 + 4950, 3000 + 4984

def to_lw(block, lw):
    block = re.sub(r'<Abbreviation>[^<]*</Abbreviation>', '<Abbreviation>LW%d</Abbreviation>' % lw, block, count=1)
    block = re.sub(r'<DeviceAndAbbreviation>[^<]*</DeviceAndAbbreviation>',
                   '<DeviceAndAbbreviation>LOCAL: [внутренняя память]:LW%d</DeviceAndAbbreviation>' % lw, block, count=1)
    block = re.sub(r'<DeviceId>[^<]*</DeviceId>', '<DeviceId>%s</DeviceId>' % LOCAL, block, count=1)
    block = re.sub(r'<MainAddress>\d+</MainAddress>', '<MainAddress>%d</MainAddress>' % lw, block, count=1)
    block = re.sub(r'<RegisterId>\d+</RegisterId>', '<RegisterId>65791</RegisterId>', block, count=1)
    return block.replace('<StationNO>1</StationNO>', '')

_, mels, _ = (lambda s: (None, re.split(r'(?=<GraphicsBase i:type=)', s), None))(
    open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
ana = [p for p in mels if '<Text>Анализ</Text>' in p][0]
WORD = re.search(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>', ana, re.S).group(0)
MAC = re.search(r'<SwitchActionBase i:type="FunctionKeySwitchAction">.*?</SwitchActionBase>', ana, re.S).group(0)
assert 'XMLSchema">60<' in WORD and 'b7c1d0e2-0006' in MAC
act = lambda code: WORD.replace('XMLSchema">60<', 'XMLSchema">%d<' % code, 1) + MAC

for k, uid in enumerate(BATH_WINDOWS):
    path = os.path.join(OUT, uid + '.wcfg')
    s = open(path, encoding='utf-8').read()
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    for i, p in enumerate(parts):
        if p.startswith('<GraphicsBase i:type="SingleSelectorInfo"'):
            for tag in ('ReadAddress', 'WriteAddress'):
                b = re.search(r'<%s>.*?</%s>' % (tag, tag), p, re.S).group(0)
                p = p.replace(b, to_lw(b, U_BIDX + k), 1)
            pd = re.search(r'<ProjectDataInfo>.*?</ProjectDataInfo>', p, re.S).group(0)
            v = re.search(r'<Variable>.*?</Variable>', pd, re.S).group(0)
            pd2 = pd.replace('<Type>Constant</Type>', '<Type>Variable</Type>', 1).replace(v, '<Variable>' + to_lw(v[10:-11], U_BLCNT) + '</Variable>', 1)
            parts[i] = p.replace(pd, pd2, 1)
            assert '<MainAddress>%d</MainAddress>' % (U_BIDX + k) in parts[i] and '<Type>Variable</Type>' in parts[i]
        elif p.startswith('<GraphicsBase i:type="SwitchInfo"') and '<Window>%s</Window>' % BATHS_PAGE in p and 'XMLSchema">136<' not in p:
            parts[i] = re.sub(r'<ActionList>', lambda m: '<ActionList>' + act(136), p, count=1)
    assert sum('XMLSchema">136<' in p for p in parts) == 1, uid
    open(path, 'w', encoding='utf-8', newline='').write(''.join(parts))

s = open(os.path.join(SRC, BATHS_PAGE + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
for i, p in enumerate(parts):
    if p.startswith('<GraphicsBase i:type="SwitchInfo"') and any('<Window>%s</Window>' % w in p for w in BATH_WINDOWS) and 'XMLSchema">135<' not in p:
        parts[i] = re.sub(r'<ActionList>', lambda m: '<ActionList>' + act(135), p, count=1)
assert sum('XMLSchema">135<' in p for p in parts) == 17
open(os.path.join(OUT, BATHS_PAGE + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('lists on LW %d.. (count LW %d), tiles cmd 135, back cmd 136' % (U_BIDX, U_BLCNT))
