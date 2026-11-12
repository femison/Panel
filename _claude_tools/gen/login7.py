"""7" panel: «Войти» goes straight to the main menu (13.11).

FStudio has no action «switch the window when the login succeeded» (window actions, timers and register triggers can
set bits/words and run macros, not change windows), so:
- «Войти» (B_84): after SRB30 (login) also the actions of «В главное меню»: cmd 124 + pr_main (journal «Вход: <имя>»,
  skipped by the macro when SRW434 is empty = wrong password) and the main menu window;
- main menu: «Реагенты», «Ванночки», «Протоколы», «Анализ», «Журнал» are active only while somebody is logged in
  (condition SRW434 ≠ 0, copied from «В главное меню»); «Сервисный режим» needs the right «Admin» anyway.
  With a wrong password the panel opens the main menu with grey buttons; «Выйти» returns to «Вход».
«В главное меню» on «Вход» stays. Source is the project (HMI/); result in out/ (cleared first), then build_macros +
install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
LOGIN = '7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84'
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
GUARDED = ('Реагенты', 'Ванночки', 'Протоколы', 'Анализ', 'Журнал')

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

text = lambda p: (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)

head, els, tail = elements(open(os.path.join(SRC, LOGIN + '.wcfg'), encoding='utf-8-sig').read())
iv = [i for i, p in enumerate(els) if text(p) == 'Войти' and 'SwitchInfo' in p[:60]][0]
tomenu = [p for p in els if text(p) == 'В главное меню'][0]
COND = re.search(r'<ConditionControl>.*?</ConditionControl>', tomenu, re.S).group(0)
assert '<MainAddress>434</MainAddress>' in COND
acts = re.search(r'<ActionList>(.*)</ActionList>', tomenu, re.S).group(1)
assert '<Window>%s</Window>' % MAIN in acts
if '<Window>%s</Window>' % MAIN not in els[iv]:
    els[iv] = re.sub(r'</ActionList>', lambda m: acts + '</ActionList>', els[iv], count=1)
open(os.path.join(OUT, LOGIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)

head, els, tail = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
n = 0
for i, p in enumerate(els):
    if text(p) in GUARDED and 'SwitchInfo' in p[:60] and 'gen:' not in p:
        els[i] = re.sub(r'<ConditionControl>.*?</ConditionControl>|<ConditionControl/>', lambda m: COND, p, count=1, flags=re.S)
        n += 1
assert n == len(GUARDED), n
open(os.path.join(OUT, MAIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
print('«Войти» -> main menu; %d main menu buttons active only when logged in' % n)
