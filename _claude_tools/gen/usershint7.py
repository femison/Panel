"""7" panel (18.11): «Пользователи» B_14 — hint under the list. Tested in the simulator (copy of the project): adding / deleting /
changing role works only for a user with «Суперпривилегия» from the project settings (Admin); an administrator created on
the panel (rights 1, 16, 32 — and even all 32 rights) gets SRW70 = 10 (no rights). Message S_U_EDENIED says so too.
Source is the project (HMI/); result in out/ (not cleared), then install.py."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
UID = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', UID + '.wcfg'), encoding='utf-8-sig').read()
OLD = 'Изменять список может администратор («Выйти» в гл. меню → вход)'
NEW = 'Менять список может только Admin из настроек проекта, не администратор с панели'
if OLD in s:
    s = s.replace(OLD, NEW)
assert NEW in s
out = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, UID + '.wcfg'), 'w', encoding='utf-8', newline='').write(s)
print('hint:', NEW)
