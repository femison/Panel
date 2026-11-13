"""7" panel: «Реагенты» (B_3) without «Установить» (13.11, user): «Возврат» writes the reagent IDs into the controller
(cmd 84 + pr_dev: C_RG_YES writes 4x40300.. if they differ) and opens the main menu, no question window.
The hint «Установить — записать в прибор» becomes «Возврат — записать в прибор и выйти».
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
PAGE = '278fa856-2017-4bda-b204-5066ec53d2bb'
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
ASK = '7e2b9c41-5a1d-4f3e-9b80-0c1d2e3f4a80'          # B_80 «Записать реагенты?» (not opened any more)

def parts_of(uid):
    return re.split(r'(?=<GraphicsBase i:type=)', open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())

text = lambda p: (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]
parts = parts_of(PAGE)
back = [i for i, p in enumerate(parts) if text(p) == 'Возврат'][0]
if 'XMLSchema">84<' not in parts[back]:
    setb = [p for p in parts if text(p) == 'Установить'][0]
    mac_dev = re.search(r'<SwitchActionBase i:type="FunctionKeySwitchAction">.*?</SwitchActionBase>', setb, re.S).group(0)
    assert 'b7c1d0e2-0006' in mac_dev
    p = parts[back]
    word = re.search(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>', p, re.S).group(0)
    assert 'XMLSchema">83<' in word
    exit_ = [q for q in parts_of(ASK) if text(q) == 'Выйти'][0]
    win = [a for a in re.findall(r'<SwitchActionBase i:type="WindowOperSwitchAction">.*?</SwitchActionBase>', exit_, re.S)
           if '<Window>%s</Window>' % MAIN in a][0]
    acts = word.replace('XMLSchema">83<', 'XMLSchema">84<', 1) + mac_dev + win
    parts[back] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>' + acts + '</ActionList>', p, count=1, flags=re.S)
parts = [p for p in parts if not (p.startswith('<GraphicsBase i:type="SwitchInfo"') and text(p) == 'Установить')]
parts = [p.replace('<LabelContent>«Установить» — записать в прибор</LabelContent>',
                   '<LabelContent>«Возврат» — записать в прибор и выйти</LabelContent>') for p in parts]
shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
open(os.path.join(OUT, PAGE + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('Реагенты: «Установить» removed, «Возврат» = write IDs + main menu')
