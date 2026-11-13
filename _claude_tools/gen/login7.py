"""7" panel: «Войти» goes straight to the main menu, only when the login succeeded (13.11).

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
tomenu = [p for p in els if text(p) == 'В главное меню']
if tomenu:                                 # first run: take the condition and the actions from «В главное меню»
    tomenu = tomenu[0]
    COND = re.search(r'<ConditionControl>.*?</ConditionControl>', tomenu, re.S).group(0)
    acts = re.search(r'<ActionList>(.*)</ActionList>', tomenu, re.S).group(1)
else:                                      # the button is gone (13.11): «Войти» already has them, COND from the menu
    _, mels, _ = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
    COND = re.search(r'<ConditionControl>.*?</ConditionControl>', [p for p in mels if text(p) == 'Реагенты'][0], re.S).group(0)
    acts = re.search(r'<ActionList>(.*)</ActionList>', els[iv], re.S).group(1)
assert '<MainAddress>434</MainAddress>' in COND
# 13.11: no window switch on «Войти» (a wrong password opened the menu too): only cmd 124 + pr_main; the macro writes
# the main menu number into LW7945 when SRW434 is not empty, PLC control «switch base window» does the rest
acts = re.sub(r'<SwitchActionBase i:type="WindowOperSwitchAction">.*?</SwitchActionBase>', '', acts, flags=re.S)
assert 'XMLSchema">124<' in acts and 'Macro' in acts
els[iv] = re.sub(r'<SwitchActionBase i:type="WindowOperSwitchAction">(?:(?!</SwitchActionBase>).)*<Window>%s</Window>.*?</SwitchActionBase>' % MAIN,
                 '', els[iv], flags=re.S)
if 'XMLSchema">124<' not in els[iv]:
    els[iv] = re.sub(r'</ActionList>', lambda m: acts + '</ActionList>', els[iv], count=1)
els = [p for p in els if text(p) != 'В главное меню']   # 13.11: the user asked to remove it
# «Войти» also writes 1 into LW7946 (U_LGREQ): the page timer runs pr_main every 0.5 s until SRW434 is filled (the login
# takes a moment, the immediate check of cmd 124 is often too early) or ~4 s passed (wrong password)
if '<MainAddress>7946</MainAddress>' not in els[iv]:
    w = re.search(r'<SwitchActionBase i:type="WordSwitchAction">(?:(?!</SwitchActionBase>).)*XMLSchema">124<.*?</SwitchActionBase>', els[iv], re.S).group(0)
    req = w.replace('<MainAddress>3000</MainAddress>', '<MainAddress>7946</MainAddress>', 1)
    req = req.replace('XMLSchema">124<', 'XMLSchema">1<', 1)
    assert '<MainAddress>7946</MainAddress>' in req and 'XMLSchema">1<' in req
    els[iv] = els[iv].replace(w, req + w, 1)
TIMER = ('<TimerList><Timers><TimerItemInfo><TimerFunctionInfo><MacroSetting>b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d</MacroSetting>'
         '<RunMacro>true</RunMacro><StatusSetting>false</StatusSetting></TimerFunctionInfo><TimerTriggerAndBreakInfo>'
         '<AutoReset>false</AutoReset><CloseCondition>WindowsClose</CloseCondition><EnableHighSpeedTimer>false</EnableHighSpeedTimer>'
         '<ExecutionCycle>5</ExecutionCycle><IsDelay>false</IsDelay><TriggerCondition>WindowsOpened</TriggerCondition>'
         '</TimerTriggerAndBreakInfo></TimerItemInfo></Timers></TimerList>')   # pr_main every 5 x 100 ms
tail, k = re.subn(r'<TimerList>.*?</TimerList>|<TimerList/>', TIMER, tail, count=1, flags=re.S)
assert k == 1
open(os.path.join(OUT, LOGIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)

head, els, tail = elements(open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read())
n = 0
for i, p in enumerate(els):
    if text(p) in GUARDED and 'SwitchInfo' in p[:60] and 'gen:' not in p:
        els[i] = re.sub(r'<ConditionControl>.*?</ConditionControl>|<ConditionControl/>', lambda m: COND, p, count=1, flags=re.S)
        n += 1
assert n == len(GUARDED), n
open(os.path.join(OUT, MAIN + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
# PLC control: writing a window number into LW7945 switches the base window, the panel clears LW7945 on a page change
PLC = ('<PLCControlConfigInfo xmlns="http://schemas.flexem.com/fs/model/1" xmlns:i="http://www.w3.org/2001/XMLSchema-instance">'
       '<PLCControlInfos><PLCControlInfo><IsClearAddressWhenChangePage>true</IsClearAddressWhenChangePage><TriggerAddress>'
       '<Abbreviation>LW7945</Abbreviation><AddressType>Word</AddressType><DeviceAndAbbreviation>LOCAL: [внутренняя память]:LW7945'
       '</DeviceAndAbbreviation><DeviceId>a182eddc-9da2-47b2-8801-49fc23afb14e</DeviceId><Id>bcb11447-be73-452b-bb26-1595d6d53c6a</Id>'
       '<MainAddress>7945</MainAddress><RegisterId>65791</RegisterId><WordCount>1</WordCount></TriggerAddress></PLCControlInfo>'
       '</PLCControlInfos></PLCControlConfigInfo>')
os.makedirs(os.path.join(os.path.dirname(os.path.dirname(OUT)), 'System'), exist_ok=True)
open(os.path.join(os.path.dirname(os.path.dirname(OUT)), 'System', 'PLCControlConfigInfo.cfg'), 'w', encoding='utf-8', newline='').write(PLC)
print('«Войти»: login + cmd 124 (macro opens the main menu via LW7945 only when logged in); %d main menu buttons guarded' % n)
