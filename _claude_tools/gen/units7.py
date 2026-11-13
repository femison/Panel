"""7" panel: «Настройки» / «Параметры» — decimal places by the units of the Modbus map (13.11, user's list of units).

Value in the register stays an integer, the field shows it divided (DecimalValue N, IntegerValue 5 − N), the label gets
the real unit:
- 4x40101 «Допустимое отклонение t» and 4x40090 «Температура сушки» — °C × 10^-1 -> °C, 1 decimal (B_2, LW5801 / LW5809);
- 4x40093..96 «Коэф. ШД 1..4» — ед × 10^-3 -> 3 decimals (B_21, LW5812..5815);
- 4x40111..113 «PID Kp/Ki/Kd» — × 0,01 -> 2 decimals (B_21, LW5818..5820).
Already right: seconds (integer), мм × 10^-1 and мм × 10^-1/мин (1 decimal), 4x40110 dT (1 decimal); «Цена шага X/Y/Z»
(мм × 10^-5/шаг) stays an integer with the unit in the label.
Source is the project (HMI/); result in out/ (cleared first), then install.py. Running it again changes nothing."""
import os, re, sys, shutil
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
PAGES = {
    '01d9baca-dc94-4986-9981-d4db7b57f0e9': {5801: (1, 'Допустимое отклонение t, °C×0,1', 'Допустимое отклонение t, °C'),
                                             5809: (1, 'Температура сушки, °C×0,1', 'Температура сушки, °C')},
    'ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e': {5812: (3, 'Коэф. ШД 1, ×0,001', 'Коэф. ШД 1'), 5813: (3, 'Коэф. ШД 2, ×0,001', 'Коэф. ШД 2'),
                                             5814: (3, 'Коэф. ШД 3, ×0,001', 'Коэф. ШД 3'), 5815: (3, 'Коэф. ШД 4, ×0,001', 'Коэф. ШД 4'),
                                             5818: (2, 'PID Kp, ×0,01', 'PID Kp'), 5819: (2, 'PID Ki, ×0,01', 'PID Ki'),
                                             5820: (2, 'PID Kd, ×0,01', 'PID Kd')},
}

def set_dec(p, dec):
    p = re.sub(r'<DecimalValue>\d+</DecimalValue>', '', p)
    return re.sub(r'<IntegerValue>\d+</IntegerValue>', '<DecimalValue>%d</DecimalValue><IntegerValue>%d</IntegerValue>' % (dec, 5 - dec), p)

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for uid, fields in PAGES.items():
    s = open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read()
    parts = re.split(r'(?=<GraphicsBase i:type=)', s)
    for lw, (dec, old, new) in fields.items():
        k = [i for i, p in enumerate(parts) if 'NumericCharInfo' in p[:60] and '<MainAddress>%d</MainAddress>' % lw in p]
        assert len(k) == 1, (uid, lw)
        parts[k[0]] = set_dec(parts[k[0]], dec)
        parts = [p.replace('<LabelContent>%s</LabelContent>' % old, '<LabelContent>%s</LabelContent>' % new) for p in parts]
        assert any('<LabelContent>%s</LabelContent>' % new in p for p in parts), new
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
    print('%s: %d fields' % (uid[:8], len(fields)))
