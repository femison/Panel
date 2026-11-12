"""7" panel, «Анализ» (B_6): progress bars of the racks and the window timer (11.11).

- rack panel lines: y 55 + r*30, height 30 (fonts 19/17/17/16 as layout7 set them), so a bar fits above the buttons;
- bar: 10 segments per rack at y 177, height 12 (copies of the bath state indicator of the bath scheme, LW 7910 + r*10 + i,
  state 3 = green, 0 = grey; written by pr_dev an_bar(): done steps + done part of the soak), marked gen:progress;
- window timer: while B_6 is open, every 2 s (ExecutionCycle 20 x 100 ms) run pr_dev; LW3000 is 0 then and pr_dev takes
  it as C_AN_TICK (pr_main.c.in): panels, bars, journal of rack results; the message lines stay.
  Format of the timer by the DTO classes (TimerItemInfo / TimerFunctionInfo / TimerTriggerAndBreakInfo), there was
  no sample in the project. If FStudio rejects it: window properties of «Анализ» -> timer -> run macro pr_dev,
  trigger «window opened», stop «window closed», cycle 2 s.
The source is the project (HMI/); the result goes to out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'
MACRO_DEV = 'b7c1d0e2-0006-4a5b-8c6d-7e8f9a0b1c2d'
LW_DEV = 'a182eddc-9da2-47b2-8801-49fc23afb14e'       # panel memory (LW) device id, as in the lines of the page
MARK = '<Comment>gen:progress</Comment>'
U_APBAR, APBARN = 3000 + 4910, 10                     # = pr_main.c.in
LINE_Y, LINE_STEP, LINE_H, FONTS = 55, 30, 30, (19, 17, 17, 16)
BAR_Y, BAR_H, CYCLE = 177, 12, 20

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
               '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
               '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)
    if font:
        p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, p)
    return p

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

kind = lambda p: re.search(r'i:type="(\w+)"', p)[1]

head, els, tail = elements(open(os.path.join(SRC, ANALYSIS + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]

# panel lines: the 4 text lines of each rack panel (LW 4220.. / 4340..), 30 apart
lines = {}
for i, p in enumerate(els):
    m = re.search(r'<MainAddress>(\d+)</MainAddress><RegisterId>65791', p)
    if m and kind(p) == 'NumericCharInfo' and 4220 <= int(m[1]) < 4460:
        k = int(m[1]) - 4220
        lines[i] = (k // 120, k % 120 // 30)
assert len(lines) == 8, lines
for i, (r, l) in lines.items():
    els[i] = place(els[i], Y=LINE_Y + l * LINE_STEP, h=LINE_H, font=FONTS[l])
assert LINE_Y + 3 * LINE_STEP + LINE_H <= BAR_Y - 2
panel_x = {r: geom(els[i])['X'] for i, (r, l) in lines.items() if l == 0}
panel_w = geom(els[next(iter(lines))])['Width']

# bar segments: copies of the bath 1 state indicator (3x30200 -> LW), no text
TPL = [p for p in els if '<MainAddress>30200</MainAddress>' in p and kind(p) == 'SwitchInfo'][0]
raw_dev = re.search(r'<Raw><AddressWidth>Word</AddressWidth><DeviceId>[^<]*</DeviceId><MainAddress>30200</MainAddress>'
                    r'<RegisterId>65539</RegisterId><StationNo>1</StationNo>', TPL)
assert raw_dev and TPL.count('<MainAddress>30200</MainAddress>') == 1
def segment(lw, X):
    p = TPL.replace(raw_dev.group(0), '<Raw><AddressWidth>Word</AddressWidth><DeviceId>%s</DeviceId><MainAddress>%d</MainAddress>'
                    '<RegisterId>65791</RegisterId>' % (LW_DEV, lw))
    p = re.sub(r'<Text>[^<]*</Text>', '<Text> </Text>', p)
    return place(p, X=round(X, 2), Y=BAR_Y, w=round(panel_w / APBARN - 3, 2), h=BAR_H)
new = [segment(U_APBAR + r * APBARN + i, panel_x[r] + i * panel_w / APBARN) for r in (0, 1) for i in range(APBARN)]

z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]

# window timer: run pr_dev every 2 s while the window is open
TIMER = ('<TimerList><Timers><TimerItemInfo><TimerFunctionInfo><MacroSetting>%s</MacroSetting><RunMacro>true</RunMacro>'
         '<StatusSetting>false</StatusSetting></TimerFunctionInfo><TimerTriggerAndBreakInfo><AutoReset>false</AutoReset>'
         '<CloseCondition>WindowsClose</CloseCondition><EnableHighSpeedTimer>false</EnableHighSpeedTimer>'
         '<ExecutionCycle>%d</ExecutionCycle><IsDelay>false</IsDelay><TriggerCondition>WindowsOpened</TriggerCondition>'
         '</TimerTriggerAndBreakInfo></TimerItemInfo></Timers></TimerList>') % (MACRO_DEV, CYCLE)
tail, n = re.subn(r'<TimerList>.*?</TimerList>', TIMER, tail, count=1)
assert n == 1

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, ANALYSIS + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els + flood) + tail)
print('Анализ: lines 30 apart, %d bar segments, timer pr_dev every %.1f s' % (len(new), CYCLE / 10))
