"""7" panel (18.11, user: on the panel Admin has no rights, in the simulator he has): the panel keeps its own user list
(a project download does not replace it; the simulator starts from the project every time). «Вход» B_84 gets
«Сброс пользователей» (cmd 143 C_UR_RESET + pr_main; 2 presses within ~10 s) — the macro writes SRB35 = 1 («restore the
users of the HMI project»: Admin / user2 with the project passwords and rights; users made on the panel are gone),
own registry -> Admin / user2, journal «Пользователи восстановлены из проекта» — and a message line LW8400 (U_RSTMSG).
Button = copy of «Войти» right of it, message = copy of the journal row; elements gen:urreset.
Source is the project (HMI/); result in out/ (not cleared: after build_macros), then install.py."""
import os, re, sys, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:urreset</Comment>'
LOGIN = '7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
MAIN = 'b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d'

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def place(p, X, Y, w, h, font=None):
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

_, jels, _ = elements(open(os.path.join(SRC, JOURNAL + '.wcfg'), encoding='utf-8-sig').read())
ROW = [p for p in jels if '<MainAddress>6330</MainAddress><RegisterId>65791' in p and 'CharDisplay' in p][0]
UPB = [p for p in jels if '<Text>▲</Text>' in p][0]          # word 121 -> LW3000 + pr_main
ACTS = re.search(r'<ActionList>.*?</ActionList>', UPB, re.S).group(0).replace('XMLSchema">121<', 'XMLSchema">143<', 1)
assert 'XMLSchema">143<' in ACTS and MAIN in ACTS
MSG = ROW.replace('<MainAddress>6330</MainAddress>', '<MainAddress>8400</MainAddress>', 1)

head, els, tail = elements(open(os.path.join(SRC, LOGIN + '.wcfg'), encoding='utf-8-sig').read())
els = [p for p in els if MARK not in p]
GO = [p for p in els if '<Text>Войти</Text>' in p and 'SwitchInfo' in p[:60]][0]
BTN = re.sub(r'<ActionList>.*?</ActionList>', lambda m: ACTS, GO, count=1, flags=re.S)
BTN = BTN.replace('<Text>Войти</Text>', '<Text>Сброс пользователей</Text>')
BTN = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', BTN)
new = [place(BTN, 545, 247, 245, 57), place(MSG, 20, 306, 770, 30, 16)]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
flood = [p for p in els if 'gen:flood' in p]
body = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, LOGIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(body + flood) + tail)
print('Вход: «Сброс пользователей» + message line LW8400')
