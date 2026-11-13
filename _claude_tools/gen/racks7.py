"""7" panel: page B_86 «Штативы» (Сервисный режим -> «Штативы»), map of 03.11.

- state of both racks (3x30300.. / 3x30316..: state, protocol, step, phase, place, next place, time left, pause
  reason, reagent ID, START) and the validation error (3x30340..30342) as text lines written by pr_dev;
- commands: load the rack from place 0..1 (4x41091 / 41092), unload at X, Y (41101 / 41102 / 41103),
  unload into bath index 0..14 (41111 / 41112), each with «Выполнить» and the state of its command register;
- «Обновить» = cmd 115 (reads everything), «Выполнить» = 116 / 117 / 118 (pr_main.c.in rk_logic, U_RK*).
All elements are copies of the elements of the 7" page «Алгоритмы» (title, buttons, inputs, text lines), the status
rows of the main menu are added; button «Штативы» on «Сервисный режим» (removed 13.11 by noracks7.py — run it after this). Elements are marked gen:racks.
The result goes to out/ (cleared first; out/fs2.s3db registers B_86); then install.py, status7.py, install.py."""
import os, re, sys, shutil, uuid, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
ALGO = 'c4b65ba5-d42f-4ca4-9c04-fb0926f2c57f'          # «Алгоритмы» (7"): element templates
SERV = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'          # «Сервисный режим»
RACKS, RACKS_NO, RACKS_NAME = '7e2b9c41-5a1d-4f3e-9b86-0c1d2e3f4a86', 86, 'Штативы'
MARK = '<Comment>gen:racks</Comment>'
UI = 3000                                              # LW3000 = UI memory of the macros
U_RKIN, U_RKLINE, RKW, U_RKMSG = 3750, 3800, 60, 4400   # = pr_main.c.in
C_OPEN, C_LOAD, C_UNXY, C_UNB = 115, 116, 117, 118

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def pos(p, X, Y, w, h):
    return re.sub(r'<Position><Height>.*?</Position>', '<Position><Height>%d</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
                  '<MinHeight>10</MinHeight><MinWidth>10</MinWidth><Width>%d</Width><X>%d</X><Y>%d</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)   # graphic refs stay
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    return re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)

def mark(p):
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def font(p, size):
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, p)

ahead, aels, atail = elements(open(os.path.join(SRC, ALGO + '.wcfg'), encoding='utf-8-sig').read())
pick = lambda f: [p for p in aels if f(p) and 'gen:' not in p][0]
TITLE = pick(lambda p: '<LabelContent>Алгоритмы</LabelContent>' in p)
LABEL = pick(lambda p: '<LabelContent>Проверка' in p)
BTN_CMD = pick(lambda p: '<Text>Выполнить</Text>' in p)
BTN_BACK = pick(lambda p: '<Text>Назад</Text>' in p)
NUM_INT = pick(lambda p: '<MainAddress>6110</MainAddress>' in p)
NUM_DEC = pick(lambda p: '<MainAddress>6111</MainAddress>' in p)
LINE = pick(lambda p: '<MainAddress>6120</MainAddress>' in p and '<OperationAttrib>CharDisplay' in p)
_, pels, _ = elements(open(os.path.join(SRC, '1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3.wcfg'), encoding='utf-8-sig').read())
RECT = [p for p in pels if p.startswith('<GraphicsBase i:type="RectangleInfo"') and '#FFE6EDF8' in p and 'gen:' not in p][0]
_, mels, _ = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
STATUS = [p for p in mels if 'gen:status' in p and float((re.search(r'<Y>([\d.]+)</Y>', p) or [0, '0'])[1]) >= 380]   # bottom rows only (the header user name is gen:status too)

def code(p, c):
    return re.sub(r'(<ConstSet><ConstSet><Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+(</Constant>)',
                  r'\g<1>%d\2' % c, p, count=1)

def label(text, X, Y, w, h, size=16):
    return mark(font(pos(re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, LABEL), X, Y, w, h), size))

def button(text, c, X, Y, w, h, size=18):
    return mark(font(pos(code(re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, BTN_CMD), c), X, Y, w, h), size))

def numin(tpl, addr, lo, hi, X, Y, w, h):
    p = re.sub(r'<MainAddress>61\d\d</MainAddress>', '<MainAddress>%d</MainAddress>' % addr, tpl)
    if hi is not None:
        p = re.sub(r'(<MaxLimit><Constant [^>]*>)\d+(</Constant>)', r'\g<1>%d\2' % hi, p)
        p = re.sub(r'(<MinLimit><Constant [^>]*>)\d+(</Constant>)', r'\g<1>%d\2' % lo, p)
    return mark(pos(p, X, Y, w, h))

def line(addr, X, Y, w, h, size, nchar=RKW):
    """text line of the macro (LW); FStudio widens a text field by its CharCount, so short fields read fewer characters"""
    p = LINE.replace('<MainAddress>6120</MainAddress>', '<MainAddress>%d</MainAddress>' % addr)
    p = p.replace('<CharCount>40</CharCount>', '<CharCount>%d</CharCount>' % nchar)
    p = p.replace('<AddressLength>40</AddressLength><Version>5</Version><OccupiedWord>40</OccupiedWord>',
                  '<AddressLength>%d</AddressLength><Version>5</Version><OccupiedWord>%d</OccupiedWord>' % (nchar, nchar))
    assert '<CharCount>%d</CharCount>' % nchar in p
    return mark(font(pos(p, X, Y, w, h), size))

title = mark(re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % RACKS_NAME, TITLE))
back = mark(BTN_BACK.replace(re.search(r'<Window>[^<]+</Window>', BTN_BACK).group(0), '<Window>%s</Window>' % SERV)) \
    if '<Window>' in BTN_BACK else None
assert back, 'button «Назад» of «Алгоритмы» opens no window'
def plate(X, Y, w, h):
    """light plate with a frame (the list rows of «Протоколы»)"""
    return mark(pos(RECT, X, Y, w, h))

# text fields: the simulator draws Cyrillic about 0.8 x font size wide and needs ~1.6 x font size of height
page = [title, button('Обновить', C_OPEN, 430, 0, 173, 40, 20), back,
        line(UI + U_RKMSG, 12, 42, 776, 24, 14)]
LH, BH = 25, 3 * 25 + 6                                # rack block: 3 lines + margins
for r in range(2):                                     # rack 1, rack 2: plate + 3 lines
    Y = 68 + r * (BH + 4)
    page.append(plate(6, Y, 788, BH))
    for i in range(3):
        page.append(line(UI + U_RKLINE + (r * 3 + i) * RKW, 14, Y + 3 + i * LH, 772, LH, 14 if i else 15))
page.append(line(UI + U_RKLINE + 6 * RKW, 14, 68 + 2 * (BH + 4), 772, LH, 14))   # validation error
# commands: «what» | value(s) | «Выполнить» | state of the command register, one row each
Y0, RH = 68 + 2 * (BH + 4) + LH + 6, 36
rows = [('Загрузить, место 0–1', C_LOAD, [(NUM_INT, U_RKIN, 0, 1)]),
        ('Выгрузить в X, Y, мм', C_UNXY, [(NUM_DEC, U_RKIN + 1, None, None), (NUM_DEC, U_RKIN + 2, None, None)]),
        ('В ванночку 0–14', C_UNB, [(NUM_INT, U_RKIN + 3, 0, 14)])]
for k, (text, c, inputs) in enumerate(rows):
    Y = Y0 + k * (RH + 4)
    page.append(plate(6, Y - 2, 788, RH + 4))
    page.append(label(text, 10, Y, 205, RH, 15))
    for j, (tpl, addr, lo, hi) in enumerate(inputs):
        page.append(numin(tpl, UI + addr, lo, hi, 218 + j * 88, Y, 84, RH))
    page.append(button('Выполнить', c, 396, Y, 128, RH, 16))
    page.append(line(UI + U_RKLINE + (7 + k) * RKW, 530, Y + 4, 262, 28, 14, 26))
assert Y + RH + 2 <= 390, Y + RH + 2
page += STATUS
page = [fresh(p, i + 1, i + 1) for i, p in enumerate(page)]
head = ahead.replace('<UniqueId>%s</UniqueId>' % ALGO, '<UniqueId>%s</UniqueId>' % RACKS, 1)
tail = re.sub(r'<Id>\d+</Id>', '<Id>%d</Id>' % RACKS_NO, atail, count=1)
tail = re.sub(r'<Name>[^<]*</Name>', '<Name>%s</Name>' % RACKS_NAME, tail, count=1)

# ---- «Сервисный режим»: button «Штативы» (a copy of its button «Датчики», which opens B_12)
shead, sels, stail = elements(open(os.path.join(SRC, SERV + '.wcfg'), encoding='utf-8-sig').read())
sels = [p for p in sels if MARK not in p]
tpl = [p for p in sels if '<Text>Датчики</Text>' in p][0]
other = [p for p in sels if '<Window>' in p and 'gen:' not in p and '<Text>' in p]
geo = lambda p: [float((re.search(r'<%s>([\d.]+)</%s>' % (k, k), p) or [0, '0'])[1]) for k in ('X', 'Y', 'Width', 'Height')]
X, Y, W, H = geo(tpl)
bottom = max(g[1] + g[3] for g in map(geo, other))
sb = re.sub(r'<Window>[^<]+</Window>', '<Window>%s</Window>' % RACKS, tpl, count=1)
# read the controller before the page opens (as «Алгоритмы»: cmd + pr_dev, then the window)
_acts = re.search(r'<ActionList>(.*?)</ActionList>', code(BTN_CMD, C_OPEN), re.S).group(1)
sb = re.sub(r'<ActionList>', lambda m: '<ActionList>' + _acts, sb, count=1)
sb = mark(pos(re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % RACKS_NAME, sb), int(X), int(bottom) + 4, int(W), int(min(H, 386 - bottom))))
assert bottom + 4 + 30 <= 390, ('no room for «Штативы» on «Сервисный режим»', bottom)
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in sels if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(sels))) + 1
flood = [p for p in sels if 'gen:flood' in p]
sels = [p for p in sels if 'gen:flood' not in p] + [fresh(sb, z, cid)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + 1 + i), p, count=1) for i, p in enumerate(flood)]

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'HMI', 'Frame', 'Basic'))
for uid, text in ((RACKS, head + ''.join(page) + tail), (SERV, shead + ''.join(sels + flood) + stail)):
    open(os.path.join(OUT, 'HMI', 'Frame', 'Basic', uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(text)

db_out = os.path.join(OUT, 'fs2.s3db')
shutil.copy2(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db'), db_out)
db = sqlite3.connect(db_out)
if not db.execute('select 1 from WindowsInfo where WindowId=?', (RACKS,)).fetchone():
    busy = db.execute('select WindowId from WindowsInfo where OrderId=? and WindowType="Basic"', (RACKS_NO,)).fetchone()
    assert not busy, 'B_%d is taken by %s' % (RACKS_NO, busy[0])
    db.execute('insert into WindowsInfo(WindowId,Name,FullName,WindowType,OrderId) values(?,?,?,?,?)',
               (RACKS, 'B_%d' % RACKS_NO, 'B_%d:%s(%d)' % (RACKS_NO, RACKS_NAME, RACKS_NO), 'Basic', RACKS_NO))
    db.execute('insert into BuildCacheWindowInfo(WindowId,HasDataSample,HasPicture,HasTextLib,HasAddressLabel,HasAudio,'
               'HasWatchAddress,HasTagDevice,HasStructTagDevice,HasMacro,HasFomular,HasStringTable,HasFontStyle) '
               'values(?,0,1,0,0,0,0,0,0,1,0,0,0)', (RACKS,))
    db.commit(); db.close(); print('fs2.s3db: B_%d registered' % RACKS_NO)
else:
    db.close(); os.remove(db_out); print('fs2.s3db: B_%d already registered' % RACKS_NO)
print('Штативы: %d elements; «Штативы» on «Сервисный режим» at y %d' % (len(page), bottom + 4))
