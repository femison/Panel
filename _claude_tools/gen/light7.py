"""7" panel: backlight (coil 0x103, «включить/выключить подсветку», map: «Сервисный режим и замена реагента») and
the reagent list of the windows «Ванночка N» (12.11).

- main menu «Сервисный режим» and the 17 tiles of «Ванночки» (B_4, they open «Ванночка N» with the reagent choice):
  a bit action «0x103 = On» before opening the window;
- off («0x103 = Off»): «Выход» of «Сервисный режим» (to the main menu; the other service pages return to it), «Гл. меню»
  of «Ванночки» and the back arrow of «Ванночка N» (to «Ванночки»);
- «Ванночка N»: the drop-down list of reagents showed one row (the element is the closed box + the list, 86 px high);
  now down to y 312 (above «Состояние ванночки»), about 6 rows.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil, glob
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
SERVICE = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'
BATHS_PAGE = '4a0ef609-066e-4556-ad67-54f50416fa9d'
DEVICE = '65122c5a-7855-4da2-acc8-82a32b927da7'      # ONI K800
COIL = 103
LIST_BOTTOM = 312
src = open(os.path.join(TOOLS, 'gen', 'build_ui.py'), encoding='utf-8').read()
BATH_WINDOWS = eval(re.search(r'BATH_WINDOWS\s*=\s*(\[.*?\])', src, re.S).group(1))

LIGHT_ON = ('<SwitchActionBase i:type="BitSwitchAction"><Address><CharInputAddressLength/><DataType>UInt16</DataType><Raw>'
            '<AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId><MainAddress>%d</MainAddress><RegisterId>0</RegisterId>'
            '<StationNo>1</StationNo><NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length>'
            '</Raw><RecipeAddress/><RecipePath/><Speed>Normal</Speed><UnionKey/><AddressLength>1</AddressLength><Version>5</Version>'
            '<OccupiedWord>1</OccupiedWord></Address><FuncType>On</FuncType><PulseWidth>2</PulseWidth></SwitchActionBase>') % (DEVICE, COIL)

LIGHT_OFF = LIGHT_ON.replace('<FuncType>On</FuncType>', '<FuncType>Off</FuncType>')
HAS = '<MainAddress>%d</MainAddress><RegisterId>0</RegisterId>' % COIL

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def read(uid):
    return elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())

def write(uid, head, els, tail):
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)

def light_before(p, windows, act=LIGHT_ON):
    """button opening one of the windows: «0x103 = On / Off» first (once)"""
    if not any('<Window>%s</Window>' % w in p for w in windows) or HAS in p:
        return p, 0
    return re.sub(r'<ActionList>', lambda m: '<ActionList>' + act, p, count=1), 1

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)

for uid, windows, want in ((MAIN, [SERVICE], 1), (BATHS_PAGE, BATH_WINDOWS, 17)):
    head, els, tail = read(uid)
    n = 0
    for i, p in enumerate(els):
        if p.startswith('<GraphicsBase i:type="SwitchInfo"'):
            els[i], k = light_before(p, windows); n += k
            if uid == BATHS_PAGE:
                els[i], _ = light_before(els[i], [MAIN], LIGHT_OFF)
    done = sum('<MainAddress>%d</MainAddress><RegisterId>0</RegisterId>' % COIL in p and
               any('<Window>%s</Window>' % w in p for w in windows) for p in els)
    assert done == want, (uid, done)
    write(uid, head, els, tail)
    print('%s: backlight on %d buttons (%d new)' % (uid[:8], done, n))

# off: back to the main menu from the service pages, back from the baths
for uid, windows, want in ((SERVICE, [MAIN], 1),):
    head, els, tail = read(uid)
    for i, p in enumerate(els):
        if p.startswith('<GraphicsBase i:type="SwitchInfo"'):
            els[i], k = light_before(p, windows, LIGHT_OFF)
    done = sum(HAS in p and any('<Window>%s</Window>' % w in p for w in windows) for p in els)
    assert done == want, (uid, done)
    write(uid, head, els, tail)
    print('%s: backlight off on %d buttons' % (uid[:8], done))

for uid in BATH_WINDOWS:
    head, els, tail = read(uid)
    for i, p in enumerate(els):
        if p.startswith('<GraphicsBase i:type="SwitchInfo"'):
            els[i], k = light_before(p, [BATHS_PAGE], LIGHT_OFF)
    assert sum(HAS in p and '<Window>%s</Window>' % BATHS_PAGE in p for p in els) == 1, uid
    k = [i for i, p in enumerate(els) if p.startswith('<GraphicsBase i:type="SingleSelectorInfo"')]
    assert len(k) == 1
    p = els[k[0]]
    y = float(re.search(r'<Position>.*?<Y>([\d.]+)</Y>', p).group(1))
    els[k[0]] = re.sub(r'(<Position><Height>)[\d.]+(</Height>)', r'\g<1>%s\2' % round(LIST_BOTTOM - y, 2), p, count=1)
    write(uid, head, els, tail)
print('Ванночка 1..17: reagent list height to y %d, backlight off on the back arrow' % LIST_BOTTOM)
