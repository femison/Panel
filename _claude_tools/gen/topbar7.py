"""7" panel (16.11, user: «на некоторых страницах интерфейс немного смещён выше верхней полосы»): the blue top bar is the
background window «Фоновое окно» (50001, HMI/Frame/Common/1ead34b2…), 800 × 51. After status7 squeezed the pages into
y 0–390 their content starts at y 42–50, under the bar (Журнал 48, Ванночки и блоки 47, Настройки 43 …). The bar is now
43 px high: headers (titles, «Назад», ▲▼) are 0…43, content starts at ≥ 42. Result in out/ (not cleared), then install.py."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
NAME = '1ead34b2-b89d-4313-bc02-85510945931f.wcfg'
BAR = 43
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Common', NAME), encoding='utf-8-sig').read()
t, n = re.subn(r'<Position><Height>[\d.]+</Height>(<MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>[\d.]+</MinHeight>'
               r'<MinWidth>[\d.]+</MinWidth><Width>800</Width></Position>)', r'<Position><Height>%d</Height>\1' % BAR, s)
assert n == 1, n      # the top rectangle has no <Y> (0); the bottom one has <Y>439…
out = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Common')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, NAME), 'w', encoding='utf-8', newline='').write(t)
print('top bar: %d px' % BAR)
