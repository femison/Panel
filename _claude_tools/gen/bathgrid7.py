"""800x480 bath reagent selection: two-column persistent list with selection highlight.
Run after bathlist7 when regenerating, then install.py --source _claude_tools/bathgrid_out.
Preserves list mapping, variable item count and write-on-return behavior.
"""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / '_claude_tools/gen/build_ui.py').read_text(encoding='utf-8')
WINDOWS = eval(re.search(r'BATH_WINDOWS\s*=\s*(\[.*?\])', src, re.S)[1])

def tag(s, key, value):
    return re.sub(r'<' + key + r'>[^<]*</' + key + '>', lambda m: f'<{key}>{value}</{key}>', s)

def place(s, x, y, w, h):
    return re.sub(r'<Position>.*?</Position>',
        f'<Position><Height>{h}</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
        f'<MinHeight>1</MinHeight><MinWidth>1</MinWidth><Width>{w}</Width><X>{x}</X><Y>{y}</Y></Position>', s, count=1)

def transform(s):
    def element(m):
        e = m[0]
        if e.startswith('<GraphicsBase i:type="SingleSelectorInfo"'):
            e = place(e, 16, 86, 548, 236)
            for key, value in {'StateAttribType':'ListingAndCheckBox', 'ColumnLinesNum':'2',
                'ColumnLineSpace':'8', 'RowLineSpace':'16', 'IsUseScrollBar':'false',
                'IsUseTouchGesture':'false', 'BackColor':'#FFE5E6ED',
                'SelectedColor':'#FF00B8DD', 'BorderColor':'#FFFFFFFF'}.items():
                e = tag(e, key, value)
        elif '<LabelContent>Реагент</LabelContent>' in e:
            e = place(e, 16, 48, 548, 32)
        elif '<LabelContent>Состояние ванночки</LabelContent>' in e:
            e = place(e, 16, 368, 768, 30)
        elif 'Ванночка пустая' in e:
            e = place(e, 16, 400, 768, 34)
        elif '<MainAddress>8350</MainAddress>' in e:
            e = place(e, 16, 330, 768, 32)
        return e
    result = re.sub(r'<GraphicsBase\b.*?</GraphicsBase>', element, s, flags=re.S)
    ET.fromstring(result)
    assert result.count('<StateAttribType>ListingAndCheckBox</StateAttribType>') == 1
    assert '<StateAttribType>DropDownListing</StateAttribType>' not in result
    return result

if __name__ == '__main__':
    for uid in WINDOWS:
        rel = Path('HMI/Frame/Basic') / (uid + '.wcfg')
        s = (ROOT / rel).read_text(encoding='utf-8-sig')
        result = transform(s)
        assert transform(result) == result
        # Selection, dynamic labels and item count addresses must remain unchanged.
        assert re.findall(r'<MainAddress>.*?</MainAddress>', s) == re.findall(r'<MainAddress>.*?</MainAddress>', result)
        out = ROOT / '_claude_tools/bathgrid_out' / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(result, encoding='utf-8')
    print(f'Validated {len(WINDOWS)} bath windows: two columns, selection highlight, unchanged addresses.')
