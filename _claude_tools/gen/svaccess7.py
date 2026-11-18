"""7" panel (18.11, photo of the panel: Admin logged in, no «Сервисный режим» in the main menu). FStudio rights on the panel
did not follow the project, so the access is now checked by the macro (pr_main C_SV_OPEN 144, usr_admin(): name «Admin» or
role «администратор» in the own registry RW1450):
- main menu: «Сервисный режим» has the condition of the other tiles (somebody logged in) instead of «right 32»; actions:
  coil 0x103 On (light) + cmd 144 + pr_main; the macro switches to window 8 (PLC control LW7945) or writes «Нет доступа» into
  the new message line LW8400 (U_MMMSG); the tiles are 150 px high (rows y 55 / 210) to make room for it (y 362);
- journal B_7: «Очистить» and «Выгрузить и очистить» no longer greyed by «right 32»; the macro refuses them for non-admins.
Elements gen:svaccess. Source is the project (HMI/); result in out/ (not cleared: after build_macros), then install.py."""
import os, re, sys, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:svaccess</Comment>'
MENU = 'ad16075d-af58-45b3-8b28-deba24a30061'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
CC = r'<ConditionControl>.*?</ConditionControl>|<ConditionControl/>'

def split(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]
text = lambda p: (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]
def geo(p, X=None, Y=None, W=None, H=None):
    m = re.search(r'<Position>(.*?)</Position>', p, re.S)
    d = {k: v for k, v in re.findall(r'<(Height|Width|X|Y)>([-\d.E]+)</', m.group(1))}
    d.update({k: str(v) for k, v in (('X', X), ('Y', Y), ('Width', W), ('Height', H)) if v is not None})
    return p[:m.start()] + ('<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                            '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>'
                            % (d['Height'], d['Width'], d.get('X', 0), d.get('Y', 0))) + p[m.end():]

os.makedirs(OUT, exist_ok=True)
# ---- journal
head, els, tail = split(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
free = re.search(CC, [p for p in els if text(p) == 'Выгрузить на USB'][0], re.S).group(0)
assert 'IsUserPermission>true' not in free
k = 0
for i, p in enumerate(els):
    if 'SwitchInfo' in p[:60] and text(p) in ('Очистить', 'Выгрузить и очистить') and 'IsUserPermission>true' in p:
        els[i] = re.sub(CC, lambda m: free, p, count=1, flags=re.S); k += 1
ROW = [p for p in els if '<MainAddress>6330</MainAddress><RegisterId>65791' in p and 'CharDisplay' in p][0]
open(os.path.join(OUT, JOURNAL + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
print('journal: %d buttons without «right 32»' % k)

# ---- main menu
head, els, tail = split(open(os.path.join(SRC, MENU + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
jr = [p for p in els if 'SwitchInfo' in p[:60] and text(p) == 'Журнал'][0]
acts_j = re.split(r'(?=<SwitchActionBase )', jr[jr.index('<ActionList>') + 12:jr.index('</ActionList>')])
word = [a for a in acts_j if 'WordSwitchAction' in a[:60]][0].replace('XMLSchema">120<', 'XMLSchema">144<', 1)
macro = [a for a in acts_j if 'FunctionKeySwitchAction' in a[:60]][0]
assert 'XMLSchema">144<' in word and 'b7c1d0e2-0005' in macro
cond = re.search(CC, jr, re.S).group(0)
for i, p in enumerate(els):
    t = text(p)
    if 'SwitchInfo' not in p[:60] or t not in ('Реагенты', 'Ванночки', 'Протоколы', 'Анализ', 'Журнал', 'Сервисный режим'):
        continue
    row2 = t in ('Анализ', 'Журнал', 'Сервисный режим')
    p = geo(p, Y=210 if row2 else 55, H=150)
    if t == 'Сервисный режим':
        a0, a1 = p.index('<ActionList>') + 12, p.index('</ActionList>')
        acts = re.split(r'(?=<SwitchActionBase )', p[a0:a1])
        light = [a for a in acts if 'BitSwitchAction' in a[:60] and '<MainAddress>103</MainAddress>' in a]
        assert len(light) == 1, acts
        p = p[:a0] + light[0] + word + macro + p[a1:]
        p = re.sub(CC, lambda m: cond, p, count=1, flags=re.S)
    els[i] = p
msg = geo(ROW.replace('<MainAddress>6330</MainAddress>', '<MainAddress>8400</MainAddress>', 1), X=20, Y=362, W=770, H=28)
msg = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', msg)
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
msg = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), msg)
msg = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), msg)
msg = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, msg, count=1)
msg = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, msg, count=1)
msg = re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, msg, count=1)
flood = [p for p in els if 'gen:flood' in p]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + 1 + i), p, count=1) for i, p in enumerate(flood)]
body = [p for p in els if 'gen:flood' not in p] + [msg]
open(os.path.join(OUT, MENU + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(body + flood) + tail)
print('main menu: «Сервисный режим» -> cmd 144, message line LW8400')
