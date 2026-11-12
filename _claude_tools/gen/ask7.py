"""7" panel: exit dialogs B_75 (protocol), B_80 (reagents), B_81 (settings / parameters), B_83 (coordinates) (13.11).

Only two buttons now: «Выйти» (the actions of the old «Нет»: leave without writing) and «Остаться» (close the dialog).
History: «Нет» on «Изменений нет. Выйти…?» left the page; a variant with Да/Нет and Выйти/Остаться switched by a
visibility condition (word LW7944 bit 0) did not work — the simulator showed all four buttons, and a hidden button under
a visible one was pressed. The user asked to remove «Да»/«Нет»: saving is done by the page's own «Сохранить» /
«Установить», the dialog only asks whether to leave. Texts (build_macro.py): changes — «… изменён(ы). Выйти без
записи в прибор?» / «Протокол изменён. Выйти без сохранения?»; no changes — «Изменений нет. Выйти …?».
The macro still writes U_QCH (LW7944), nothing reads it. Buttons marked gen:ask; running again gives the same.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
POPUPS = ['7e2b9c41-5a1d-4f3e-9b%d-0c1d2e3f4a%d' % (n, n) for n in (75, 80, 81, 83)]
MARK = '<Comment>gen:ask</Comment>'
XS, BW, BFONT = (124.5, 339.5), 203, 27                 # two buttons centred under the text

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def no_vis(p):
    return re.sub(r'<VisibilityInfo>.*?</VisibilityInfo>', '<VisibilityInfo><ConditionCollection/></VisibilityInfo>', p, count=1, flags=re.S)

def place(p, X):
    p = re.sub(r'(<Position><Height>[^<]*</Height>.*?<Width>)[^<]*(</Width><X>)[^<]*(</X>)', r'\g<1>%s\g<2>%s\3' % (BW, X), p, count=1)
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % BFONT, p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

text = lambda p: (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for uid in POPUPS:
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    by = {text(p): p for p in els if p.startswith('<GraphicsBase i:type="SwitchInfo"')}
    exit_src = by.get('Выйти') or by['Нет'].replace('<Text>Нет</Text>', '<Text>Выйти</Text>')
    stay_src = by.get('Остаться') or by['Отмена'].replace('<Text>Отмена</Text>', '<Text>Остаться</Text>')
    els = [p for p in els if not (p.startswith('<GraphicsBase i:type="SwitchInfo"') and
                                  text(p) in ('Да', 'Нет', 'Отмена', 'Выйти', 'Остаться'))]
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    els += [fresh(place(no_vis(exit_src), XS[0]), z, cid), fresh(place(no_vis(stay_src), XS[1]), z + 1, cid + 1)]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
    print('%s: «Выйти» / «Остаться»' % uid[-4:])
