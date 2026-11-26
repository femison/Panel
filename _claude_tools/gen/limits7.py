"""7" panel: limit switches (концевики, 1x10010..10019, map of 03.11 «Концевики») on a page of their own.

- new page B_85 «Концевики»: X, Y1, Y2, Z1, Z2 in rows, «=0» and «=max» in columns (grey = not reached,
  green = reached), the status rows of the main menu at the bottom, button «Назад» -> «Датчики»;
- page «Датчики» (B_12): button «Концевики» next to «Сведения»; the old block gen:limits is removed.
Lamps are copies of the lamp «Штатив 1» of the main menu status rows, buttons and title copies of the elements
of «Датчики», so the page looks like the reworked 7" pages. Elements are marked gen:limits, recreated on every run.
The source is the project itself (HMI/); the result goes to out/ (cleared first; out/fs2.s3db registers B_85),
install.py copies it. Then run status7.py + install.py once more: it puts the alarm strips on the new page."""
import os, re, sys, shutil, uuid, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
SENSORS = 'c831c502-a325-450f-a17e-eb2fc834ef79'      # B_12 «Датчики»
INFO = '110c3707-0f06-4aeb-a37c-1339d9f623d1'         # «Сведения» (its button on «Датчики» is the button template)
LIMITS, LIMITS_NO, LIMITS_NAME = '7e2b9c41-5a1d-4f3e-9b85-0c1d2e3f4a85', 85, 'Концевики'
MARK = '<Comment>gen:limits</Comment>'
AXES = ['X', 'Y1', 'Y2', 'Z1', 'Z2']                  # 1x10010 + 2*i: axis = 0, + 1: axis = max
CX, CW, RY, RH, RS = (150, 380), 210, 118, 46, 54    # lamp columns x, lamp width, first row y, lamp height, row step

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

_, mels, _ = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
STATUS = [p for p in mels if 'gen:status' in p and float((re.search(r'<Y>([\d.]+)</Y>', p) or [0, '0'])[1]) >= 380]   # bottom rows only (the header user name is gen:status too)
LAMP = [p for p in STATUS if '<MainAddress>10020</MainAddress>' in p and '<Text>' in p][0]
LABEL = next(p for p in STATUS if '<LabelContent>Задано</LabelContent>' in p or '<LabelContent>Сушка</LabelContent>' in p)
shead, sels, stail = elements(open(os.path.join(SRC, SENSORS + '.wcfg'), encoding='utf-8-sig').read())
BUTTON = [p for p in sels if '<Window>%s</Window>' % INFO in p][0]
TITLE = [p for p in sels if '<LabelContent>Датчики' in p][0]

def lamp(addr, text, X, Y):
    p = LAMP.replace('<MainAddress>10020</MainAddress>', '<MainAddress>%d</MainAddress>' % addr)
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, p)
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>20</FontSize>', p)
    return mark(pos(p, X, Y, CW, RH))

def label(text, X, Y, w, h, size):
    p = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, LABEL)
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, p)
    return mark(pos(p, X, Y, w, h))

def button(text, window, X, Y, w=167, h=72):
    p = BUTTON.replace('<Window>%s</Window>' % INFO, '<Window>%s</Window>' % window)
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, p)
    return mark(pos(p, X, Y, w, h))

# ---- page B_85 «Концевики»
title = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % LIMITS_NAME, TITLE)
page = [mark(title), label('Зелёный — концевик сработал', 20, 48, 400, 32, 18),
        label('= 0', CX[0], RY - 34, CW, 32, 18), label('= max', CX[1], RY - 34, CW, 32, 18)]
for i, ax in enumerate(AXES):
    Y = RY + i * RS
    page += [label(ax, 40, Y, 100, RH, 22), lamp(10010 + 2 * i, ax + ' = 0', CX[0], Y), lamp(10011 + 2 * i, ax + ' = max', CX[1], Y)]
page.append(button('Назад', SENSORS, 615, 300))
assert Y + RH <= 390
page += STATUS
page = [fresh(p, i + 1, i + 1) for i, p in enumerate(page)]
head = shead.replace('<UniqueId>%s</UniqueId>' % SENSORS, '<UniqueId>%s</UniqueId>' % LIMITS, 1)
tail = re.sub(r'<Id>12</Id>', '<Id>%d</Id>' % LIMITS_NO, stail, count=1)
tail = re.sub(r'<Name>[^<]*</Name>', '<Name>%s</Name>' % LIMITS_NAME, tail, count=1)

# ---- page «Датчики»: button «Концевики», no limit switch block
sels = [p for p in sels if MARK not in p]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in sels if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(sels))) + 1
flood = [p for p in sels if 'gen:flood' in p]          # the alarm strips stay on top
sels = [p for p in sels if 'gen:flood' not in p] + [fresh(button(LIMITS_NAME, LIMITS, 380, 57), z, cid)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + 1 + i), p, count=1) for i, p in enumerate(flood)]

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'HMI', 'Frame', 'Basic'))
for uid, text in ((LIMITS, head + ''.join(page) + tail), (SENSORS, shead + ''.join(sels + flood) + stail)):
    open(os.path.join(OUT, 'HMI', 'Frame', 'Basic', uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(text)

# ---- register B_85 in a copy of fs2.s3db (as build.py does)
db_out = os.path.join(OUT, 'fs2.s3db')
shutil.copy2(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db'), db_out)
db = sqlite3.connect(db_out)
if not db.execute('select 1 from WindowsInfo where WindowId=?', (LIMITS,)).fetchone():
    busy = db.execute('select WindowId from WindowsInfo where OrderId=? and WindowType="Basic"', (LIMITS_NO,)).fetchone()
    assert not busy, 'B_%d is taken by %s' % (LIMITS_NO, busy[0])
    db.execute('insert into WindowsInfo(WindowId,Name,FullName,WindowType,OrderId) values(?,?,?,?,?)',
               (LIMITS, 'B_%d' % LIMITS_NO, 'B_%d:%s(%d)' % (LIMITS_NO, LIMITS_NAME, LIMITS_NO), 'Basic', LIMITS_NO))
    db.execute('insert into BuildCacheWindowInfo(WindowId,HasDataSample,HasPicture,HasTextLib,HasAddressLabel,HasAudio,'
               'HasWatchAddress,HasTagDevice,HasStructTagDevice,HasMacro,HasFomular,HasStringTable,HasFontStyle) '
               'values(?,0,1,0,0,0,0,0,0,1,0,0,0)', (LIMITS,))
    db.commit(); print('fs2.s3db: B_%d registered' % LIMITS_NO)
else:
    db.close(); os.remove(db_out); print('fs2.s3db: B_%d already registered' % LIMITS_NO)
db.close()
print('Концевики: %d elements. Close FStudio WITHOUT saving, run install.py, then status7.py + install.py' % len(page))
