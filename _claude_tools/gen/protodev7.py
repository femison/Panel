"""7" panel: protocols go into the controller by themselves (13.11, user).

- «Выбор протокола» (B_77): «Выбрать» (cmd 67 C_AL_OK) now runs pr_dev, which writes the chosen protocol (its block
  4x50000 + N×100) into the controller at once (pr_main.c.in: validate, not when the other rack runs it), journal
  «В прибор: ПNN», message «В приборе, готов к запуску». «Запуск» still writes it again if the controller has another one.
- «Протоколы» (B_5): no «Прибор…» button (the page «Протоколы в приборе» B_79 stays in the project, not opened);
  «Создать», «Открыть», «Копия», «Удалить» share the row.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
LIST = '1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3'
CHOOSER = '7e2b9c41-5a1d-4f3e-9b77-0c1d2e3f4a77'
MAIN, DEV = 'b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d', 'b7c1d0e2-0006-4a5b-8c6d-7e8f9a0b1c2d'

def parts_of(uid):
    return re.split(r'(?=<GraphicsBase i:type=)', open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
text = lambda p: (re.findall(r'<Text>([^<]+)</Text>', p) or [''])[0]

os.makedirs(OUT, exist_ok=True)
parts = parts_of(CHOOSER)
k = [i for i, p in enumerate(parts) if 'SwitchInfo' in p[:60] and 'XMLSchema">67<' in p]
assert len(k) == 1, k
parts[k[0]] = parts[k[0]].replace('<Macro>%s</Macro>' % MAIN, '<Macro>%s</Macro>' % DEV)
assert '<Macro>%s</Macro>' % DEV in parts[k[0]]
open(os.path.join(OUT, CHOOSER + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))

parts = [p for p in parts_of(LIST) if not ('SwitchInfo' in p[:60] and text(p) == 'Прибор…')]
names = ['Создать', 'Открыть', 'Копия', 'Удалить']
for i, p in enumerate(parts):
    if 'SwitchInfo' in p[:60] and text(p) in names:
        X = 8 + names.index(text(p)) * 197
        parts[i] = re.sub(r'(<Position><Height>[^<]*</Height>.*?<Width>)[^<]*(</Width><X>)[^<]*(</X>)',
                          r'\g<1>190\g<2>%s\3' % X, p, count=1)
open(os.path.join(OUT, LIST + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('Выбрать -> pr_dev (auto write); «Прибор…» removed from «Протоколы»')
