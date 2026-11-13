"""7" panel: users page with roles in words and «Изменить роль» (13.11).

FStudio has no «change rights of a user» operation and its user list shows rights as numbers. So:
- «Пользователи» (B_14): the system list is replaced by 10 rows «имя — оператор / администратор (сервис)» (LW 8000 + r×30)
  and a message line (LW 8300) from our own registry RW1450 (pr_main.c.in ur_*), kept by the page timer (pr_main every 0.5 s,
  C_LG_TICK): it applies an operation only when the system says «success» (SRW70 = 3), else shows why;
- «Новый» OK: SRW70 = 0, SRB32 (add), LW7947 = 1; «Удаление» OK: SRW70 = 0, SRB33 (delete by name), LW7947 = 2;
- new popup B_87 «Роль пользователя» (copy of «Новый»): name, new password twice, box «Права Admin»; OK: SRW70 = 0,
  SRB33 (delete), SRB32 (add with the new rights), LW7947 = 3. Button «Изменить роль» (SRW422 = 1, SRW423 = 0 + popup).
Elements gen:users2. Source is the project (HMI/); result in out/ (cleared first; out/fs2.s3db registers B_87),
then build_macros + install.py."""
import os, re, sys, shutil, uuid, sqlite3
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
OUTB = os.path.join(OUT, 'HMI', 'Frame', 'Basic')
USERS = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'
ADD = '9c4fe661-98ca-46e5-b067-65acd6483da7'
DEL = '83e44586-7c01-4024-8566-b66399864391'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
ROLE, ROLE_NO, ROLE_NAME = '7e2b9c41-5a1d-4f3e-9b87-0c1d2e3f4a87', 87, 'Роль пользователя'
MARK = '<Comment>gen:users2</Comment>'
LW_REQ, LW_ROWS, URW, LW_MSG = 7947, 8000, 30, 8300

def split(uid):
    s = open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read()
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def place(p, X, Y, w, h):
    return re.sub(r'<Position><Height>[^<]*</Height>.*?</Position>',
                  '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>5</MinHeight>'
                  '<MinWidth>5</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

txt = lambda p: ((re.findall(r'<Text>([^<]+)</Text>', p) or re.findall(r'<LabelContent>([^<]+)</LabelContent>', p)) or [''])[0]
acts_of = lambda p: re.findall(r'<SwitchActionBase i:type="\w+">.*?</SwitchActionBase>', p, re.S)

# action templates: word write (from «Анализ» of the main menu, LW3000 = 60)
_, mels, _ = split(MAIN)
W = [a for a in acts_of([p for p in mels if txt(p) == 'Анализ'][0]) if 'WordSwitchAction' in a][0]
assert '<MainAddress>3000</MainAddress><RegisterId>65791</RegisterId>' in W and 'XMLSchema">60<' in W
def word(addr, val, srw=False):
    return W.replace('<MainAddress>3000</MainAddress><RegisterId>65791</RegisterId>',
                     '<MainAddress>%d</MainAddress><RegisterId>%d</RegisterId>' % (addr, 65792 if srw else 65791), 1) \
            .replace('XMLSchema">60<', 'XMLSchema">%d<' % val, 1)

def set_ok(parts, req, bits):
    """OK button: SRW70 = 0, the given system bit actions, LW7947 = req, then its window actions"""
    for i, p in enumerate(parts):
        if txt(p) == 'OK' and 'SwitchInfo' in p[:60]:
            win = [a for a in acts_of(p) if 'WindowOperSwitchAction' in a]
            acts = word(70, 0, True) + ''.join(bits) + word(LW_REQ, req) + ''.join(win)
            parts[i] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>' + acts + '</ActionList>', p, count=1, flags=re.S)
            return [a for a in acts_of(p) if 'BitSwitchAction' in a]
    raise SystemExit('OK not found')

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUTB)
def write(uid, head, els, tail):
    open(os.path.join(OUTB, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)

# ---- «Новый» and «Удаление»: report the operation to the page
h, add_els, t = split(ADD)
add_bit = [a for a in acts_of([p for p in add_els if txt(p) == 'OK'][0]) if 'BitSwitchAction' in a]
assert len(add_bit) == 1 and '<MainAddress>32</MainAddress>' in add_bit[0]
set_ok(add_els, 1, add_bit)
write(ADD, h, add_els, t)
h, del_els, t = split(DEL)
del_bit = [a for a in acts_of([p for p in del_els if txt(p) == 'OK'][0]) if 'BitSwitchAction' in a]
assert len(del_bit) == 1 and '<MainAddress>33</MainAddress>' in del_bit[0]
set_ok(del_els, 2, del_bit)
write(DEL, h, del_els, t)

# ---- B_87 «Роль пользователя»: copy of «Новый», OK = delete + add with the new rights
h, els, t = split(ADD)
els = [p.replace('<LabelContent>Новый</LabelContent>', '<LabelContent>Смена роли</LabelContent>') for p in els]
els = [p.replace('<LabelContent>(0 — не выходить; пароль — цифры)</LabelContent>',
                 '<LabelContent>Задайте новый пароль</LabelContent>') for p in els]
set_ok(els, 3, del_bit + add_bit)
h = re.sub(r'<UniqueId>%s</UniqueId>' % ADD, '<UniqueId>%s</UniqueId>' % ROLE, h, count=1)
t = re.sub(r'<Id>\d+</Id>', '<Id>%d</Id>' % ROLE_NO, t, count=1)
t = re.sub(r'<Name>[^<]*</Name>', '<Name>%s</Name>' % ROLE_NAME, t, count=1)
els = [re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p, count=1) for p in els]
write(ROLE, h, els, t)

# ---- «Пользователи»: rows instead of the system list, «Изменить роль», page timer
h, els, t = split(USERS)
els = [p for p in els if MARK not in p and 'UserRightsBrowserInfo' not in p[:70]]
_, jels, _ = split(JOURNAL)
ROW = [p for p in jels if '<MainAddress>6330</MainAddress><RegisterId>65791' in p and 'CharDisplay' in p][0]
PLATE = [p for p in jels if p.startswith('<GraphicsBase i:type="RectangleInfo"') and 'gen:' not in p][0]
def row(lw, n, X, Y, w, hh, font):
    p = ROW.replace('<MainAddress>6330</MainAddress>', '<MainAddress>%d</MainAddress>' % lw, 1)
    p = p.replace('<CharCount>40</CharCount>', '<CharCount>%d</CharCount>' % n)
    p = p.replace('<AddressLength>40</AddressLength><Version>5</Version><OccupiedWord>40</OccupiedWord>',
                  '<AddressLength>%d</AddressLength><Version>5</Version><OccupiedWord>%d</OccupiedWord>' % (n, n))
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % font, place(p, X, Y, w, hh))
new = [place(PLATE, 8, 43, 500, 300)]
new += [row(LW_ROWS + r * URW, URW, 16, 47 + r * 27, 486, 27, 18) for r in range(10)]
new.append(row(LW_MSG, 40, 12, 318, 494, 26, 16))
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
btn = {txt(p): i for i, p in enumerate(els) if 'SwitchInfo' in p[:60] and txt(p) in ('Новый', 'Сменить пароль', 'Срок пароля', 'Удалить', 'Выход')}
assert len(btn) == 5, btn
newb = els[btn['Срок пароля']]
win = [a for a in acts_of(newb) if 'WindowOperSwitchAction' in a][0].replace('234aad10-5448-4d12-a118-66dc32a42ccb', ROLE)
newb = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>' + word(422, 1, True) + word(423, 0, True) + win + '</ActionList>',
              newb, count=1, flags=re.S).replace('<Text>Срок пароля</Text>', '<Text>Изменить роль</Text>')
for k, name in enumerate(['Новый', 'Изменить роль', 'Сменить пароль', 'Срок пароля', 'Удалить', 'Выход']):
    if name == 'Изменить роль':
        new.append(place(newb, 520, 43 + k * 51, 272, 47))
    else:
        els[btn[name]] = place(els[btn[name]], 520, 43 + k * 51, 272, 47)
flood = [p for p in els if 'gen:flood' in p]
els = [p for p in els if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
TIMER = ('<TimerList><Timers><TimerItemInfo><TimerFunctionInfo><MacroSetting>b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d</MacroSetting>'
         '<RunMacro>true</RunMacro><StatusSetting>false</StatusSetting></TimerFunctionInfo><TimerTriggerAndBreakInfo>'
         '<AutoReset>false</AutoReset><CloseCondition>WindowsClose</CloseCondition><EnableHighSpeedTimer>false</EnableHighSpeedTimer>'
         '<ExecutionCycle>5</ExecutionCycle><IsDelay>false</IsDelay><TriggerCondition>WindowsOpened</TriggerCondition>'
         '</TimerTriggerAndBreakInfo></TimerItemInfo></Timers></TimerList>')
t, k = re.subn(r'<TimerList>.*?</TimerList>|<TimerList/>', TIMER, t, count=1, flags=re.S)
assert k == 1
write(USERS, h, els + flood, t)

# ---- register B_87
db_out = os.path.join(OUT, 'fs2.s3db')
shutil.copy2(os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db'), db_out)
db = sqlite3.connect(db_out)
if not db.execute('select 1 from WindowsInfo where WindowId=?', (ROLE,)).fetchone():
    busy = db.execute('select WindowId from WindowsInfo where OrderId=? and WindowType="Basic"', (ROLE_NO,)).fetchone()
    assert not busy, busy
    db.execute('insert into WindowsInfo(WindowId,Name,FullName,WindowType,OrderId) values(?,?,?,?,?)',
               (ROLE, 'B_%d' % ROLE_NO, 'B_%d:%s(%d)' % (ROLE_NO, ROLE_NAME, ROLE_NO), 'Basic', ROLE_NO))
    db.execute('insert into BuildCacheWindowInfo(WindowId,HasDataSample,HasPicture,HasTextLib,HasAddressLabel,HasAudio,'
               'HasWatchAddress,HasTagDevice,HasStructTagDevice,HasMacro,HasFomular,HasStringTable,HasFontStyle) '
               'values(?,0,1,0,0,0,0,0,0,1,0,0,0)', (ROLE,))
    db.commit(); print('fs2.s3db: B_%d registered' % ROLE_NO)
else:
    db.close(); os.remove(db_out)
db.close()
print('Пользователи: rows with roles, «Изменить роль» (B_%d), page timer' % ROLE_NO)
