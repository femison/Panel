"""7" panel: login at start, access rights, journal entries for login / logout, journal on the USB stick.

Roles (user, 09.11; the spec «Структура меню» names roles but not their pages):
- operator = any logged-in user: Анализ, Реагенты, Ванночки, Протоколы, Журнал (view, «Выгрузить на USB»);
- service = FStudio permission 16 «Admin»: also «Сервисный режим», journal «Очистить» and «Выгрузить и очистить».
A button without the permission is inactive (display condition IsUserPermission, as the FStudio system windows).
- start window = «Вход» (B_84); the main menu is reached only through «В главное меню» there (shown after login);
- «В главное меню» on «Вход»: journal entry «Вход: <user>» (pr_main cmd 124) before the window change;
- «Выйти» in the main menu: entry «Выход: <user>» (cmd 125) before the logout (SRB31);
- journal page: rows a little lower, under them «Выгрузить на USB» (cmd 126) and «Выгрузить и очистить» (cmd 127,
  2 presses) - CSV on /disk/usb1 (or usb2), «Очистить» needs «Admin».
Works on the project windows (HMI/), result in out/ (cleared first), then install.py. Idempotent (gen:access marks)."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI')
OUT = os.path.join(TOOLS, 'out', 'HMI')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
LOGIN = '7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84'
JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'
MACRO = 'b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d'          # pr_main (panel memory only)
PERM_ADMIN = 16                                        # UserPermissionConfigInfo: SN 16 «Admin»
MARK = '<Comment>gen:access</Comment>'
C_LOGIN, C_LOGOUT, C_USB, C_USBCLR = 124, 125, 126, 127

def read(rel):
    return open(os.path.join(SRC, rel), encoding='utf-8-sig').read()

def write(rel, s):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='').write(s)

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def text(p):
    m = re.search(r'<Text>([^<]*)</Text>', p)
    return m.group(1) if m else ''

def pos(p, X, Y, w, h):
    return re.sub(r'<Position><Height>.*?</Position>', '<Position><Height>%s</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
                  '<MinHeight>10</MinHeight><MinWidth>10</MinWidth><Width>%s</Width><X>%s</X><Y>%s</Y></Position>' % (h, w, X, Y), p, count=1)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

def admin_only(p):
    """display condition: the logged-in user has «Admin» (the button is inactive otherwise)"""
    cond = ('<Settings><ConditionControl><EffectiveCondition><IsUserPermission>true</IsUserPermission><UserPermissionCondition>'
            '<PermissionId>%d</PermissionId></UserPermissionCondition></EffectiveCondition><EffectiveType>Condition</EffectiveType>'
            '</ConditionControl></Settings>') % PERM_ADMIN
    p = re.sub(r'<Settings><ConditionControl>.*?</ConditionControl></Settings>|<Settings><ConditionControl/></Settings>',
               lambda m: cond, p, count=1, flags=re.S)
    assert cond in p
    return p

# word 124 -> LW3000 + pr_main: the two actions of the journal button «▲» (cmd 121) with another code
_, jels, _ = elements(read('Frame/Basic/%s.wcfg' % JOURNAL))
_up = [p for p in jels if text(p) == '▲'][0]
_acts = re.findall(r'<SwitchActionBase i:type="(?:WordSwitchAction|FunctionKeySwitchAction)">.*?</SwitchActionBase>', _up, re.S)
assert len(_acts) == 2 and MACRO in _acts[1]

def cmd_actions(code):
    a = re.sub(r'(<Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+(</Constant>)', r'\g<1>%d\2' % code, _acts[0], count=1)
    return a + _acts[1]

def prepend(p, code):
    """cmd + pr_main before the button's own actions (journal entry while the user is still logged in)"""
    p = re.sub(r'<SwitchActionBase i:type="(?:WordSwitchAction|FunctionKeySwitchAction)">(?:(?!</SwitchActionBase>).)*?'
               r'<Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">%d</Constant>.*?</SwitchActionBase>'
               r'<SwitchActionBase i:type="FunctionKeySwitchAction">.*?</SwitchActionBase>' % code, '', p, flags=re.S)   # idempotent
    return re.sub(r'<ActionList>', lambda m: '<ActionList>' + cmd_actions(code), p, count=1)

# ---- start window = «Вход»
g = read('System/GlobalConfigInfo.cfg')
g, n = re.subn(r'<InitWindow>[^<]*</InitWindow>', '<InitWindow>%s</InitWindow>' % LOGIN, g)
assert n == 1
shutil.rmtree(os.path.dirname(OUT), ignore_errors=True)
write('System/GlobalConfigInfo.cfg', g)

# ---- «Вход»: «В главное меню» logs the login
head, els, tail = elements(read('Frame/Basic/%s.wcfg' % LOGIN))
els = [prepend(p, C_LOGIN) if text(p) == 'В главное меню' else p for p in els]
assert any(cmd_actions(C_LOGIN)[:60] in p for p in els)
write('Frame/Basic/%s.wcfg' % LOGIN, head + ''.join(els) + tail)

# ---- main menu: «Выйти» logs the logout, «Сервисный режим» for «Admin» only
head, els, tail = elements(read('Frame/Basic/%s.wcfg' % MAIN))
els = [prepend(p, C_LOGOUT) if text(p) == 'Выйти' else admin_only(p) if text(p) == 'Сервисный режим' else p for p in els]
write('Frame/Basic/%s.wcfg' % MAIN, head + ''.join(els) + tail)

# ---- journal: rows a little lower, USB buttons under the message line, «Очистить» for «Admin» only
head, els, tail = elements(read('Frame/Basic/%s.wcfg' % JOURNAL))
els = [p for p in els if MARK not in p]
ROW0, RH, MSG_Y, BTN_Y = 52, 31, 304, 340
rows = sorted([p for p in els if re.search(r'<MainAddress>(6[3-6]\d\d)</MainAddress><RegisterId>65791', p) and '<OperationAttrib>CharDisplay' in p],
              key=lambda p: int(re.search(r'<MainAddress>(\d+)</MainAddress>', p).group(1)))
assert len(rows) == 9, len(rows)                      # 8 entries (LW6330 + r*40) + message LW6650
out = []
for p in els:
    if p in rows:
        a = int(re.search(r'<MainAddress>(\d+)</MainAddress>', p).group(1))
        if a == 6650:
            p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>16</FontSize>', pos(p, 18, MSG_Y, 767, 30))
        else:
            p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>18</FontSize>', pos(p, 23, ROW0 + (a - 6330) // 40 * RH, 757, RH))
    elif p.startswith('<GraphicsBase i:type="RectangleInfo"'):
        p = pos(p, 8, 48, 783, 8 * RH + 8)
    elif text(p) == 'Очистить':
        p = admin_only(p)
    out.append(p)
clr = [p for p in els if text(p) == 'Очистить'][0]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in out if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(out))) + 1

def usb_button(label, code, X, w, admin):
    p = re.sub(r'<Text>[^<]*</Text>', '<Text>%s</Text>' % label, clr)
    p = re.sub(r'(<Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">)123(</Constant>)', r'\g<1>%d\2' % code, p, count=1)
    p = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>18</FontSize>', pos(p, X, BTN_Y, w, 46))
    return admin_only(p) if admin else p

new = [usb_button('Выгрузить на USB', C_USB, 8, 380, False), usb_button('Выгрузить и очистить', C_USBCLR, 396, 395, True)]
flood = [p for p in out if 'gen:flood' in p]
out = [p for p in out if 'gen:flood' not in p] + [fresh(p, z + i, cid + i) for i, p in enumerate(new)]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + len(new) + i), p, count=1) for i, p in enumerate(flood)]
assert BTN_Y + 46 <= 390
write('Frame/Basic/%s.wcfg' % JOURNAL, head + ''.join(out + flood) + tail)
print('start = «Вход»; login/logout logged; «Сервисный режим», «Очистить», «Выгрузить и очистить» need «Admin»; USB buttons added')
