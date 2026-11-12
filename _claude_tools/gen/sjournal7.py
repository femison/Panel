"""7" panel: service journals page (Сервисный режим -> «Журналы», f11a7a63, an empty FStudio page before).

8 rows of the service journal (pr_main codes 128..133, pr_main.c.in sj_*): «! » marks alarms and errors, the other
rows are changes (settings, parameters, coordinates, reagent IDs, protocols to the controller, Flash).
Buttons under the rows: «Фильтр» (all -> alarms and errors -> changes), ▲ ▼, «На USB», «Очистить» (2 presses).
Elements are copies of the 7" page «Журнал» (rows, plate, message, buttons), marked gen:sjournal; the title and the
back arrow of the page stay. The button «Журналы» of «Сервисный режим» sends cmd 128 before opening the page.
Result in out/ (cleared first), then install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'      # «Журнал» (7"): element templates
PAGE = [f[:-5] for f in os.listdir(SRC) if f.startswith('f11a7a63')][0]   # «Журналы(Сервис)»
SERV = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'
MARK = '<Comment>gen:sjournal</Comment>'
UI = 3000
U_SJLINES, SJW, U_SJMSG = 4470, 48, 4860              # = pr_main.c.in
C_OPEN, C_UP, C_DOWN, C_FILTER, C_USB, C_CLEAR = 128, 129, 130, 131, 132, 133

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def pos(p, X, Y, w, h):
    return re.sub(r'<Position><Height>.*?</Position>', '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
                  '<MinHeight>10</MinHeight><MinWidth>10</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def code(p, c):
    return re.sub(r'(<Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+(</Constant>)', r'\g<1>%d\2' % c, p, count=1)

_, jels, _ = elements(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
addr = lambda p: (re.search(r'<MainAddress>(\d+)</MainAddress><RegisterId>65791', p) or [0, '0'])[1]
ROW = [p for p in jels if addr(p) == '6330' and '<OperationAttrib>CharDisplay' in p][0]
MSG = [p for p in jels if addr(p) == '6650' and '<OperationAttrib>CharDisplay' in p][0]
RECT = [p for p in jels if p.startswith('<GraphicsBase i:type="RectangleInfo"') and 'gen:' not in p][0]
BTN = [p for p in jels if '<Text>Выгрузить на USB</Text>' in p][0]     # word cmd + pr_main, no permission condition

def line(lw, X, Y, w, h, size, src):
    p = re.sub(r'<MainAddress>6[36][35]0</MainAddress>', '<MainAddress>%d</MainAddress>' % lw, src, count=1)
    p = p.replace('<CharCount>40</CharCount>', '<CharCount>%d</CharCount>' % SJW)
    p = p.replace('<AddressLength>40</AddressLength><Version>5</Version><OccupiedWord>40</OccupiedWord>',
                  '<AddressLength>%d</AddressLength><Version>5</Version><OccupiedWord>%d</OccupiedWord>' % (SJW, SJW))
    assert '<CharCount>%d</CharCount>' % SJW in p and '<MainAddress>%d</MainAddress>' % lw in p
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, pos(p, X, Y, w, h))

def button(text, c, X, Y, w, h=46, size=18):
    p = code(re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % text, BTN), c)
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, pos(p, X, Y, w, h))

RH = 31
new = [pos(RECT, 8, 48, 783, 8 * RH + 8)]
new += [line(UI + U_SJLINES + r * SJW, 23, 52 + r * RH, 757, RH, 17, ROW) for r in range(8)]
new.append(line(UI + U_SJMSG, 18, 304, 767, 30, 16, MSG))
new += [button('Фильтр', C_FILTER, 8, 340, 140), button('▲', C_UP, 154, 340, 80, size=22), button('▼', C_DOWN, 240, 340, 80, size=22),
        button('На USB', C_USB, 326, 340, 150), button('Очистить', C_CLEAR, 482, 340, 150)]   # «← Назад» (nav7) is at x 652..792

head, els, tail = elements(open(os.path.join(SRC, PAGE + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

# «Сервисный режим»: «Журналы» reads the journal before the page opens (cmd 128 + pr_main, then the window)
shead, sels, stail = elements(open(os.path.join(SRC, SERV + '.wcfg'), encoding='utf-8-sig').read())
acts = re.search(r'<ActionList>(.*?)</ActionList>', code(BTN, C_OPEN), re.S).group(1)
def with_open(p):
    if '<Window>%s</Window>' % PAGE not in p or 'XMLSchema">%d<' % C_OPEN in p:
        return p
    return re.sub(r'<ActionList>', lambda m: '<ActionList>' + acts, p, count=1)
sels2 = [with_open(p) for p in sels]
assert sels2 != sels or any('XMLSchema">%d<' % C_OPEN in p for p in sels), 'button «Журналы» not found'

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, PAGE + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
open(os.path.join(OUT, SERV + '.wcfg'), 'w', encoding='utf-8', newline='').write(shead + ''.join(sels2) + stail)
print('service journals page: %d elements; «Журналы» on «Сервисный режим» sends cmd %d' % (len(new), C_OPEN))
