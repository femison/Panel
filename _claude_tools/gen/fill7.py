"""7" panel (18.11, user: «кнопка Заполнить в ванночки; Манипулятор только для админа/сервис; на Анализе без кнопки Обновить,
статус раз в 5 секунд»):
- «Ванночка 1..17»: «Промыть», «Осушить» (gen:drain) and the new «Заполнить» (copy of «Промыть», cmd 145 C_BT_FILL + pr_main,
  gen:fill) in one column, 3 × 62 px (y 60 / 128 / 196); the map has no fill command yet — the button says so.
- «Ванночки» B_4: tile «Манипулятор» -> cmd 146 C_MN_OPEN + pr_main (admin -> window 71 by LW7945, else «Нет доступа» in the
  new message line LW8450 = U_B4MSG in the header, white, x 200..605; the title box is 190 wide).
- «Анализ» B_6: no «Обновить»; window timer: pr_dev every 5 s (ExecutionCycle 50, WindowsOpened / WindowsClose), the macro
  takes LW3000 = 0 in pr_dev as C_AN_TICK 71 (rack registers, panels, percent, journal of results; message lines stay).
Source is the project (HMI/); result in out/ (not cleared: after build_macros), then install.py."""
import os, re, sys, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
BATHS = '4a0ef609-066e-4556-ad67-54f50416fa9d'
ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
MAIN, DEV = 'b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d', 'b7c1d0e2-0006-4a5b-8c6d-7e8f9a0b1c2d'
src = open(os.path.join(TOOLS, 'gen', 'build_ui.py'), encoding='utf-8').read()
BATH_WINDOWS = eval(re.search(r'BATH_WINDOWS\s*=\s*(\[.*?\])', src, re.S).group(1))
os.makedirs(OUT, exist_ok=True)


def split(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]


def geo(p, X=None, Y=None, W=None, H=None):
    m = re.search(r'<Position>(.*?)</Position>', p, re.S)
    d = {k: v for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))}
    d.update({k: str(v) for k, v in (('X', X), ('Y', Y), ('Width', W), ('Height', H)) if v is not None})
    return p[:m.start()] + ('<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                            '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>'
                            % (d['Height'], d['Width'], d.get('X', 0), d.get('Y', 0))) + p[m.end():]


def fresh(p, z, cid, mark):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', '<Comment>%s</Comment>' % mark, p, count=1)


def finish(head, els, new, tail, mark):
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    flood = [p for p in els if 'gen:flood' in p]
    body = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i, mark) for i, p in enumerate(new)]
    flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
    return head + ''.join(body + flood) + tail


def text(p):
    return (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]


_, jels, _ = split(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
UPB = [p for p in jels if '<Text>▲</Text>' in p][0]
ACTS121 = re.search(r'<ActionList>.*?</ActionList>', UPB, re.S).group(0)
assert MAIN in ACTS121
ROW = [p for p in jels if '<MainAddress>6330</MainAddress><RegisterId>65791' in p and 'CharDisplay' in p][0]

# ---- baths: three buttons
for uid in BATH_WINDOWS:
    head, els, tail = split(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    els = [p for p in els if '<Comment>gen:fill</Comment>' not in p]
    wash = [i for i, p in enumerate(els) if 'SwitchInfo' in p[:60] and text(p) == 'Промыть']
    dry = [i for i, p in enumerate(els) if 'SwitchInfo' in p[:60] and text(p) == 'Осушить']
    assert len(wash) == 1 and len(dry) == 1, uid
    els[wash[0]] = geo(els[wash[0]], Y=60, H=62)
    els[dry[0]] = geo(els[dry[0]], Y=128, H=62)
    fill = re.sub(r'<ActionList>.*?</ActionList>', lambda m: ACTS121.replace('XMLSchema">121<', 'XMLSchema">145<', 1),
                  els[wash[0]], count=1, flags=re.S).replace('<Text>Промыть</Text>', '<Text>Заполнить</Text>')
    assert 'XMLSchema">145<' in fill
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(
        finish(head, els, [geo(fill, Y=196, H=62)], tail, 'gen:fill'))
print('Ванночка 1..17: «Промыть», «Осушить», «Заполнить»')

# ---- B_4: manipulator by the macro + message line in the header
head, els, tail = split(open(os.path.join(SRC, BATHS + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if '<Comment>gen:fill</Comment>' not in p]
k = 0
for i, p in enumerate(els):
    if '<Position>' not in p:
        continue
    g = dict(re.findall(r'<(X|Y)>([-\d.E]+)</', re.search(r'<Position>(.*?)</Position>', p, re.S).group(1)))
    if 'SwitchInfo' in p[:60] and float(g.get('X', 0)) > 650 and 250 < float(g.get('Y', 0)) < 260 and 'WindowOperSwitchAction' in p:
        els[i] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: ACTS121.replace('XMLSchema">121<', 'XMLSchema">146<', 1),
                        p, count=1, flags=re.S)
        k += 1
    if 'StaticTextInfo' in p[:60] and '<LabelContent>Ванночки</LabelContent>' in p:
        els[i] = geo(p, W=190)
assert k == 1, k
msg = geo(ROW.replace('<MainAddress>6330</MainAddress>', '<MainAddress>8450</MainAddress>', 1), X=200, Y=4, W=405, H=36)
msg = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', msg)
msg = re.sub(r'<FontColor>[^<]*</FontColor>', '<FontColor>#FFFFFFFF</FontColor>', msg)
open(os.path.join(OUT, BATHS + '.wcfg'), 'w', encoding='utf-8', newline='').write(finish(head, els, [msg], tail, 'gen:fill'))
print('Ванночки: «Манипулятор» -> cmd 146, message line LW8450')

# ---- B_6: no «Обновить», timer pr_dev every 5 s
s = open(os.path.join(SRC, ANALYSIS + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
n0 = len(parts)
parts = [p for p in parts if not ('SwitchInfo' in p[:60] and text(p) == 'Обновить')]
assert len(parts) == n0 - 1
s = ''.join(parts)
TIMER = ('<TimerList><Timers><TimerItemInfo><TimerFunctionInfo><MacroSetting>%s</MacroSetting><RunMacro>true</RunMacro>'
         '<StatusSetting>false</StatusSetting></TimerFunctionInfo><TimerTriggerAndBreakInfo><AutoReset>false</AutoReset>'
         '<CloseCondition>WindowsClose</CloseCondition><EnableHighSpeedTimer>false</EnableHighSpeedTimer><ExecutionCycle>50</ExecutionCycle>'
         '<IsDelay>false</IsDelay><TriggerCondition>WindowsOpened</TriggerCondition></TimerTriggerAndBreakInfo></TimerItemInfo></Timers></TimerList>') % DEV
s, n = re.subn(r'<TimerList><Timers/></TimerList>|<TimerList>.*?</TimerList>', lambda m: TIMER, s, count=1, flags=re.S)
assert n == 1
open(os.path.join(OUT, ANALYSIS + '.wcfg'), 'w', encoding='utf-8', newline='').write(s)
print('Анализ: no «Обновить», timer pr_dev 5 s')
