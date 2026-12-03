"""Generates FStudio window files (.wcfg) and macro files for the protocol pages."""
import re, uuid, html, os, sys, json, glob

import os as _os
TOOLS = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))   # .../_claude_tools
ROOT = _os.path.dirname(TOOLS)                                            # FStudio project folder (test)
W = _os.path.join(TOOLS, 'templates')
SRC = _os.path.join(ROOT, 'HMI')                 # current project files (input)
OUT = _os.path.join(TOOLS, 'out')                 # generated files (install.py copies them into HMI)

LOCAL = 'a182eddc-9da2-47b2-8801-49fc23afb14e'
DEV = '65122c5a-7855-4da2-acc8-82a32b927da7'
RID_LW, RID_RW, RID_4X = 65791, 65789, 65540

WIN_LIST = '1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3'   # B_5 Протоколы (existing)
WIN_MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'   # B_1 main menu
WIN_NAME = '5e0a7c31-8d2b-4f6a-b9e4-1c3d5a7f9b20'   # B_73 name keyboard popup
WIN_ED = '7e2b9c41-5a1d-4f3e-9b74-0c1d2e3f4a74'     # B_74 new
WIN_ASK = '7e2b9c41-5a1d-4f3e-9b75-0c1d2e3f4a75'    # B_75 new
WIN_REAG = '278fa856-2017-4bda-b204-5066ec53d2bb'    # B_3 Реагенты (FStudio-made, now generated)
WIN_RASK = '7e2b9c41-5a1d-4f3e-9b80-0c1d2e3f4a80'    # B_80 new popup: write reagents?
REAGENT_WINDOWS = {1: '04afbd12-a322-40ff-b550-0993ec7b3c37', 2: '9a3e2524-0b20-43db-ba58-74d347ef9bfc',   # "Реагент N"
                   3: '1297e4c9-b746-4ed3-943e-7039a3237807', 4: 'f8a22b1d-6a94-409c-bd7d-f38060f996dd',
                   5: 'ed3b4234-f2a7-4248-b34c-38f32d095022', 6: '25b9dbcd-3638-4e33-a8e1-6dce7f51f4d7',
                   7: '4fdb688c-aa12-4e38-92c5-f621796800fd'}
MACRO = 'b7c1d0e2-0005-4a5b-8c6d-7e8f9a0b1c2d'      # pr_main (panel memory only)
MACRO_DEV = 'b7c1d0e2-0006-4a5b-8c6d-7e8f9a0b1c2d'  # pr_dev: same logic + controller I/O

UI = 3000
GUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')

def esc(t):
    return html.escape(t, quote=False)

def tpl(name):
    return open(os.path.join(W, name), encoding='utf-8').read()

def fresh_ids(x):
    """new GUIDs for <Id> and <UniqueId> elements only (references stay)."""
    x = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), x)
    # <Id> right before <UseGraph> is a reference to the graphic of the component - keep it
    x = re.sub(r'<Id>(' + GUID.pattern + r')</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), x)
    return x

def set_pos(x, X, Y, w, h, first_only=True):
    def rep(m):
        body = '<Height>%d</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth><MinHeight>%d</MinHeight><MinWidth>%d</MinWidth><Width>%d</Width>' % (h, min(h, 10), min(w, 10), w)
        if X: body += '<X>%d</X>' % X
        if Y: body += '<Y>%d</Y>' % Y
        return '<Position>' + body + '</Position>'
    return re.sub(r'<Position><Height>.*?</Position>', rep, x, count=1, flags=re.S)

class Win:
    def __init__(self):
        self.items = []
        self.z = 1
        self.cid = {}
    def add(self, x, kind):
        self.cid[kind] = self.cid.get(kind, 0) + 1
        x = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % self.z, x, count=1)
        x = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % self.cid[kind], x, count=1)
        self.z += 1
        self.items.append(fresh_ids(x))

# ---------------------------------------------------------------- components
T_TEXT = tpl('t_text.xml')
T_BTN = tpl('t_switch.xml')
T_CHAR = tpl('t_chardisp.xml')
T_NUM = tpl('t_numin.xml')

def font_size(x, size, count=None):
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, x, count=count or 0)

def static_text(win, X, Y, w, h, text, size=14, border=False, align='Center'):
    size = fit(text, size, w, pad=4)
    x = T_TEXT
    x = set_pos(x, X, Y, w, h)
    x = re.sub(r'<LabelContent>.*?</LabelContent>', '<LabelContent>%s</LabelContent>' % esc(text), x, flags=re.S)
    x = font_size(x, size)
    x = x.replace('<Alignment>Center</Alignment>', '<Alignment>%s</Alignment>' % align)
    x = x.replace('<Position><LeftRightPosition>Center</LeftRightPosition>', '<Position><LeftRightPosition>%s</LeftRightPosition>' % ('Left' if align == 'Left' else 'Center'))
    if not border:
        x = x.replace('<IsLineUsed>true</IsLineUsed>', '<IsLineUsed>false</IsLineUsed>')
    win.add(x, 'text')

def a_word(addr, value, reg=RID_LW, dev=LOCAL):
    """'set word = constant' in the exact form used by the working keyboard window B_73 (LW addresses)"""
    assert dev == LOCAL and reg == RID_LW
    return ('<SwitchActionBase i:type="WordSwitchAction"><Address><AddressLabelId>00000000-0000-0000-0000-000000000000</AddressLabelId>'
            '<AddressType>Word</AddressType><CharInputAddressLength/><DataType>UInt16</DataType><Raw><AddressWidth>Word</AddressWidth>'
            '<DeviceId>%s</DeviceId><FomulaId>00000000-0000-0000-0000-000000000000</FomulaId><FormulaRegisterType>Word</FormulaRegisterType>'
            '<MainAddress>%d</MainAddress><RegisterId>%d</RegisterId><NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version>'
            '<Length>1</Length></Raw><RecipeAddress/><RecipePath/><Speed>Normal</Speed><UnionKey/><AddressLength>1</AddressLength><Version>5</Version>'
            '<OccupiedWord>1</OccupiedWord></Address><Function>Word</Function><Usage><ConstSet><ConstSet>'
            '<Constant i:type="a:double" xmlns:a="http://www.w3.org/2001/XMLSchema">%d</Constant></ConstSet></ConstSet>'
            '<FuncType>Constant</FuncType></Usage></SwitchActionBase>') % (dev, addr, reg, value)

def a_macro(mid=MACRO):
    return '<SwitchActionBase i:type="FunctionKeySwitchAction"><Function>Macro</Function><MacroFunc><Macro>%s</Macro></MacroFunc></SwitchActionBase>' % mid

def a_window(wid, functype=None):
    ft = '<FuncType>%s</FuncType>' % functype if functype else ''
    return ('<SwitchActionBase i:type="WindowOperSwitchAction">%s<Function>Window</Function>'
            '<IsAutoPopupPasswordWindow>true</IsAutoPopupPasswordWindow><Window>%s</Window></SwitchActionBase>') % (ft, wid)

DEV_CODES = {10, 11, 12, 13, 14, 15, 60, 62, 63, 67, 70, 80, 82, 84, 90, 91, 93, 100, 101, 102, 103, 104, 105, 106, 107, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 71, 135, 136, 139, 140, 141, 142, 145}   # must match is_devcmd() in pr_main.c.in

def cmd(code, *extra_before):
    """actions: [extra words] + cmd word + macro (pr_dev for commands that talk to the controller)"""
    return list(extra_before) + [a_word(UI + 0, code), a_macro(MACRO_DEV if code in DEV_CODES else MACRO)]

# ---- text width estimate (measured on the simulator: Cyrillic ~0.75 x point size)
def text_w(text, size):
    k = 0.0
    for ch in text:
        if ch == ' ': k += 0.33
        elif ch in '.,:;!|·\'': k += 0.35
        elif ch in '▲▼': k += 0.9
        elif ch.isdigit(): k += 0.62
        elif ch.isupper() or ch in 'шщжмыюфШЩЖМЫЮФ—«»%': k += 0.85
        else: k += 0.72
    return k * size

FIT_LOG = []
def fit(text, size, w, pad=12, minsize=9):
    s0 = size
    while size > minsize and text_w(text, size) > w - pad:
        size -= 1
    if text_w(text, size) > w - pad:
        FIT_LOG.append('DOES NOT FIT: %r in %d px' % (text, w))
    elif size != s0:
        FIT_LOG.append('font %d->%d: %r (%d px)' % (s0, size, text, w))
    return size

def button(win, X, Y, w, h, text, actions, size=14, transparent=False):
    if text:
        size = fit(text, size, w)
    x = T_BTN
    x = set_pos(x, X, Y, w, h)
    x = x.replace('<Text>Старт</Text>', '<Text>%s</Text>' % esc(text) if text else '<Text/>')
    x = font_size(x, size)
    x = x.replace('<IconKey>Icon.FlexemStudio.WordSetup</IconKey>', '<IconKey>Icon.FlexemStudio.FunKey</IconKey>')
    if transparent:
        x = x.replace('<UseGraph>true</UseGraph>', '<UseGraph>false</UseGraph>')
    x = re.sub(r'<ActionList>.*?</ActionList>', '<ActionList>%s</ActionList>' % ''.join(actions), x, flags=re.S)
    win.add(x, 'switch')

def chardisp(win, X, Y, w, h, addr, nchar, size=14, align='Left', reg=RID_LW, bg='#FFF4F4F4', fill=True, bytes1=False):
    """bytes1: single-byte text, 2 characters per word (system strings: user name SRW434), as the system name field"""
    x = T_CHAR
    if not fill:
        x = x.replace('<UseGraph>true</UseGraph>', '<UseGraph>false</UseGraph>')
    x = set_pos(x, X, Y, w, h)
    x = x.replace('<CharCount>32</CharCount>', '<CharCount>%d</CharCount>' % nchar)
    x = re.sub(r'(<ReadAddress>.*?<MainAddress>)\d+(</MainAddress><RegisterId>)\d+', lambda m: '%s%d%s%d' % (m.group(1), addr, m.group(2), reg), x, flags=re.S)
    x = re.sub(r'<AddressLength>16</AddressLength>(<Version>5</Version>)<OccupiedWord>16</OccupiedWord>',
               lambda m: '<AddressLength>%d</AddressLength>%s<OccupiedWord>%d</OccupiedWord>' % (nchar, m.group(1), nchar), x)
    x = font_size(x, size)
    x = x.replace('<HorizontalAlignmentType>Center</HorizontalAlignmentType>', '<HorizontalAlignmentType>%s</HorizontalAlignmentType>' % align)
    x = x.replace('<Alignment>Center</Alignment>', '<Alignment>%s</Alignment>' % align)
    x = x.replace('<BackgroundFillColor>#FFC0C0C0</BackgroundFillColor><FillType>Gradient</FillType><ForegroundFillColor>#FFFFFFFF</ForegroundFillColor>',
                  '<BackgroundFillColor>%s</BackgroundFillColor><FillType>Gradient</FillType><ForegroundFillColor>#FFFFFFFF</ForegroundFillColor>' % bg)
    x = x.replace('<UsePopKeyBoard>Yes</UsePopKeyBoard>', '<UsePopKeyBoard>No</UsePopKeyBoard>')
    assert ('<MainAddress>%d</MainAddress>' % addr) in x
    if bytes1:
        x = subst(x, '<Encoding><IsUnicode>true</IsUnicode></Encoding>', ['<Encoding/>'])
        x = re.sub(r'<AddressLength>%d</AddressLength>(<Version>5</Version>)<OccupiedWord>%d</OccupiedWord>' % (nchar, nchar),
                   lambda m: '<AddressLength>%d</AddressLength>%s<OccupiedWord>%d</OccupiedWord>' % ((nchar + 1) // 2, m.group(1), (nchar + 1) // 2), x)
    win.add(x, 'numchar')

T_NUM_LOCAL = tpl('t_numin_local.xml')   # FStudio-made UInt16 input on LW (window "Параметры (Сервис)")

def with_decimals(x, dec):
    """dec digits after the point: the register keeps the integer (mm x 10), the field shows/accepts 123.4 (as 3x30101)"""
    return subst(x, '<IntegerValue>', ['<DecimalValue>%d</DecimalValue><IntegerValue>' % dec] * 2) if dec else x

def numinput(win, X, Y, w, h, addr, lo, hi, digits=5, size=16, dec=0):
    x = T_NUM_LOCAL
    x = set_pos(x, X, Y, w, h)
    x = x.replace('<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">9999</Constant>',
                  '<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">%d</Constant>' % hi)
    x = x.replace('<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">0</Constant>',
                  '<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">%d</Constant>' % lo)
    x = x.replace('<IntegerValue>4</IntegerValue>', '<IntegerValue>%d</IntegerValue>' % digits)
    x = x.replace('<MainAddress>200</MainAddress><RegisterId>65791</RegisterId>', '<MainAddress>%d</MainAddress><RegisterId>65791</RegisterId>' % addr)
    x = font_size(x, size)
    assert x.count('<MainAddress>%d</MainAddress>' % addr) == 1 and x.count('>%d</Constant>' % hi) == 2
    assert '<DataType>UInt16</DataType>' in x
    win.add(with_decimals(x, dec), 'numchar')

# ---------------------------------------------------------------- windows
def window_xml(uid, wid, name, win, width=480, height=272, popup=False, bg='White'):
    return ('<HMIWindowInfo xmlns="http://schemas.flexem.com/fs/model/1" xmlns:i="http://www.w3.org/2001/XMLSchema-instance">'
            '<ComponentStyleType/><GraphicsName/><IconKey/><UniqueId>%s</UniqueId><Graphicses>%s</Graphicses><Actions/>'
            '<DataTransmissionListInfo><DataTransmission/></DataTransmissionListInfo><Height>%d</Height><Id>%d</Id><IdPattern>Custom</IdPattern>%s'
            '<Name>%s</Name><TimerList><Timers/></TimerList><TitleSettingInfo><TitleSettingContentInfos/><Type>Label</Type>'
            '<BackgroundColor>#FFC0C8C0</BackgroundColor><Version>1</Version></TitleSettingInfo><UseCustomDescription>true</UseCustomDescription>'
            '<Width>%d</Width><WindowBackground><BackgroundColor>%s</BackgroundColor><ForegroundColor>Black</ForegroundColor>'
            '<GradientMode>BackgroundEnds</GradientMode><IsAutoFit>true</IsAutoFit><Texture>pack://application:,,,/Flexem.Studio.Models;component/Images/Textures/texture00200.png</Texture>'
            '<StatusId>-1</StatusId></WindowBackground><WindowBorder><BorderColor>%s</BorderColor></WindowBorder><Version>3</Version><WindowEffects/>'
            '<IsTransparentPng>true</IsTransparentPng></HMIWindowInfo>') % (
        uid, ''.join(win.items), height, wid, '<IsPopup>true</IsPopup>' if popup else '', esc(name), width, bg, 'Black' if popup else 'Gray')

WIN_STEP = '7e2b9c41-5a1d-4f3e-9b76-0c1d2e3f4a76'    # B_76 new: step editor

T_RECT = tpl('t_rect.xml')

def bg(win, X, Y, w, h, fill='#FFE6EDF8', line='#FF8090B0'):
    """rounded rectangle used as a visual plate (a switch without actions is a build error)"""
    x = T_RECT
    x = set_pos(x, X, Y, w, h)
    x = x.replace('<LineColor>#FFFFFFFF</LineColor>', '<LineColor>%s</LineColor>' % line)
    x = x.replace('<BackgroundFillColor>#FF0080FF</BackgroundFillColor>', '<BackgroundFillColor>%s</BackgroundFillColor>' % fill)
    x = x.replace('<Radius/>', '<Radius><Radius>5</Radius><UseRadius>true</UseRadius></Radius>')
    assert fill in x and '<UseRadius>' in x
    win.add(x, 'rect')

def field(win, X, Y, w, h, addr, nchar, size, actions=None, plate=True):
    """text from LW without own fill (FStudio widens char fields by CharCount),
    optional plate under it and a transparent touch zone above it"""
    if plate:
        bg(win, X, Y, w, h)
    chardisp(win, X + 6, Y + 1, w - 10, h - 2, addr, nchar, size, align='Left', fill=False)
    if actions is not None:
        button(win, X, Y, w, h, '', actions, transparent=True)

def build_list():
    w = Win()
    static_text(w, 5, 2, 122, 26, 'Протоколы', 16)
    button(w, 130, 0, 60, 30, '▲', cmd(2), 16)
    button(w, 195, 0, 60, 30, '▼', cmd(3), 16)
    button(w, 260, 0, 100, 30, 'Базовые', cmd(9), 14)
    button(w, 365, 0, 110, 30, 'Гл. меню', [a_window(WIN_MAIN)], 14)
    for r in range(6):
        field(w, 5, 34 + r * 30, 470, 28, UI + 100 + r * 40, 40, 15, cmd(4, a_word(UI + 3, r)))
    xs = [5, 100, 195, 290, 385]
    labels = [('Создать', cmd(5) + [a_window(WIN_ED)]), ('Открыть', cmd(6) + [a_window(WIN_ED)]),
              ('Копия', cmd(7)), ('Удалить', cmd(8)), ('Прибор…', cmd(12) + [a_window(WIN_DEV)])]
    for x0, (t, acts) in zip(xs, labels):
        button(w, x0, 216, 90, 32, t, acts, 13)
    field(w, 5, 250, 470, 22, UI + 340, 40, 13, plate=False)
    return window_xml(WIN_LIST, 5, 'Протоколы', w)

WIN_DEV = '7e2b9c41-5a1d-4f3e-9b79-0c1d2e3f4a79'     # B_79 new: protocols in the controller

def build_dev():
    w = Win()
    static_text(w, 5, 2, 250, 26, 'Протоколы в приборе', 16, align='Left')
    button(w, 260, 0, 100, 30, 'Обновить', cmd(12), 14)
    button(w, 365, 0, 110, 30, 'Назад', cmd(1) + [a_window(WIN_LIST)], 14)
    bg(w, 5, 33, 470, 98, fill='#FFF2F5FA')
    for i in range(4):
        field(w, 7, 35 + i * 24, 466, 24, UI + 1960 + i * 48, 48, 13 if i else 14, plate=False)
    btns = [('Проверить выбранный', 13), ('Проверить все', 14),
            ('Записать и сохранить', 10), ('Считать из прибора', 11),
            ('Восстановить из памяти', 15)]
    for i, (t, c) in enumerate(btns):
        col, row = i % 2, i // 2
        button(w, 5 + col * 237, 136 + row * 37, 233, 34, t, cmd(c), 13)
    static_text(w, 242, 210, 233, 34, 'Состояние — по «Обновить»', 11, align='Left')
    field(w, 5, 248, 470, 23, UI + 2160, 48, 13, plate=False)
    return window_xml(WIN_DEV, 79, 'Протоколы в приборе', w)

def build_editor():
    w = Win()
    field(w, 5, 1, 260, 30, 9210, 16, 15, cmd(35) + [a_window(WIN_NAME, 'Popup')])
    button(w, 270, 0, 100, 31, 'Сохранить', cmd(34), 14)
    button(w, 375, 0, 100, 31, 'Назад', cmd(31) + [a_window(WIN_ASK, 'Popup')], 14)
    for r in range(6):
        field(w, 5, 34 + r * 30, 470, 28, UI + 500 + r * 40, 40, 15,
              cmd(20, a_word(UI + 15, r)) + [a_window(WIN_STEP)])
    button(w, 5, 216, 80, 30, '▲', cmd(21), 16)
    button(w, 90, 216, 80, 30, '▼', cmd(22), 16)
    button(w, 175, 216, 300, 30, '+ Добавить шаг', cmd(27) + [a_window(WIN_STEP)], 14)
    field(w, 5, 249, 470, 22, UI + 840, 40, 13, plate=False)
    return window_xml(WIN_ED, 74, 'Редактор протокола', w)

def build_step():
    w = Win()
    field(w, 5, 0, 470, 28, UI + 900, 40, 14, plate=False)
    # operation: 3 options in one row
    for i, x0 in enumerate([5, 162, 319]):
        field(w, x0, 30, 156 if i == 2 else 152, 32, UI + 940 + i * 16, 16, 15,
              [a_word(UI + 25, i)] + cmd(40))
    # reagents 1..7 in two columns
    for i in range(7):
        col, row = i // 4, i % 4
        field(w, 5 + col * 237, 66 + row * 34, 233, 32, UI + 990 + i * 30, 30, 11,
              [a_word(UI + 26, i + 1)] + cmd(41))
    # dry temperature in the 8th cell
    static_text(w, 242, 168, 72, 32, 'Сушка:', 14, align='Left')
    button(w, 314, 168, 44, 32, '-5', cmd(44), 14)
    field(w, 361, 168, 70, 32, UI + 880, 6, 15)
    button(w, 434, 168, 41, 32, '+5', cmd(45), 14)
    # time + step moves
    static_text(w, 5, 204, 76, 32, 'Время, с', 13, align='Left')
    numinput(w, 82, 204, 92, 32, UI + 22, 1, 65535, 5, 16)
    button(w, 179, 204, 96, 32, '▲ Раньше', cmd(29), 13)
    button(w, 279, 204, 96, 32, '▼ Позже', cmd(30), 13)
    button(w, 379, 204, 96, 32, 'Удалить', cmd(28) + [a_window(WIN_ED)], 13)
    static_text(w, 5, 240, 32, 31, 'ID:', 14, align='Left')
    numinput(w, 38, 240, 82, 31, UI + 24, 1, 255, 5, 16)          # manual reagent ID
    button(w, 124, 240, 174, 31, 'OK', cmd(42) + [a_window(WIN_ED)], 15)
    button(w, 302, 240, 173, 31, 'Отмена', cmd(43) + [a_window(WIN_ED)], 15)
    return window_xml(WIN_STEP, 76, 'Шаг протокола', w)

# ---------------------------------------------------------------- controller indicators (read directly by the window)
# templates are elements of FStudio-made windows: lamp "Датчики (Сервис)", value and device status "Сведения (Сервис)",
# bath state "Ванночки". The window polls these addresses itself while it is open (no macro involved).
RID_0X, RID_1X, RID_3X = 0, 1, 65539
GR_RECT = 'b8ec661f-fe1e-413e-bdc9-0b01d9933b20'     # background.fsvg (rectangle) from the graphics library
T_LAMP = tpl('t_lamp_dev.xml')
T_BATH = tpl('t_bathstate.xml')
T_DEVST = tpl('t_devstatus.xml')
T_NUMD = tpl('t_num_dev.xml')

def graph(x, gid):
    x, n = re.subn(r'<Id>' + GUID.pattern + r'</Id><UseGraph>', '<Id>%s</Id><UseGraph>' % gid, x)
    assert n == 1
    return x

def dev_addr(x, old, new):
    """old/new = (address, register id[, device]); the controller address carries <StationNo>, LW does not"""
    def raw(a, r, d=DEV):
        return '<DeviceId>%s</DeviceId><MainAddress>%d</MainAddress><RegisterId>%d</RegisterId>%s' % (
            d, a, r, '<StationNo>1</StationNo>' if d == DEV else '')
    assert x.count(raw(*old)) == 1, old
    return x.replace(raw(*old), raw(*new))

def subst(x, old, new_list):
    """replace the occurrences of old one by one with the values of new_list (their count must match)"""
    parts = x.split(old)
    assert len(parts) == len(new_list) + 1, (old, len(parts) - 1, len(new_list))
    return parts[0] + ''.join(n + p for n, p in zip(new_list, parts[1:]))

def lamp(win, X, Y, w, h, addr, reg, text, st0, st1, size=10, dev=DEV):
    """bit indicator: state 0 = bit 0, state 1 = bit 1; st = (fill, text colour); text = one text or (text0, text1)"""
    assert not (reg == RID_0X and dev == DEV and addr in COILS_NOT_IN_FIRMWARE), 'coil %d is not in the firmware (Modbus map)' % addr
    x = set_pos(T_LAMP, X, Y, w, h)
    x = graph(x, GR_RECT)
    x = dev_addr(x, (10033, RID_1X), (addr, reg, dev))
    x = subst(x, '<BackgroundFillColor>#FFFF0000</BackgroundFillColor>', ['<BackgroundFillColor>%s</BackgroundFillColor>' % st0[0]])
    x = subst(x, '<BackgroundFillColor>#FF00FF00</BackgroundFillColor>', ['<BackgroundFillColor>%s</BackgroundFillColor>' % st1[0]])
    x = subst(x, '<FontColor>#FF000000</FontColor>', ['<FontColor>%s</FontColor>' % c for c in (st0[1], st1[1])])
    texts = text if isinstance(text, tuple) else (text, text)
    x = subst(x, '<Text/>', ['<Text>%s</Text>' % esc(t) if t else '<Text/>' for t in texts])
    x = font_size(x, min(fit(t, size, w, pad=4) for t in texts) if texts[0] else size)
    win.add(x, 'switch')

# bath state 3x30200+n: 0 пустая, 1 чистая, 2 почти пустая, 3 полная, 4 промывка, 5 штатив - (fill, legend)
BATH_STATES = [('#FFC8C8C8', 'Пустая'), ('#FF9FE3F2', 'Чистая'), ('#FFFF9A9A', 'Мало'),
               ('#FF9BE09B', 'Полная'), ('#FFC8B4F0', 'Промывка'), ('#FFFFE070', 'Штатив')]

def bath_cell(win, X, Y, w, h, n, size=11, text=None):
    """bath n (1..17): colour by the bath state 3x30200+n-1 (BATH_STATES), text = number"""
    x = set_pos(T_BATH, X, Y, w, h)
    x = graph(x, GR_RECT)
    x = dev_addr(x, (30200, RID_3X), (30200 + n - 1, RID_3X))
    for old in ['#FFC0C0C0', '#FF80FFFF', '#FFFF0000']:
        x = subst(x, '<BackgroundFillColor>%s</BackgroundFillColor>' % old, ['<BackgroundFillColor>%s</BackgroundFillColor>' % BATH_STATES[['#FFC0C0C0', '#FF80FFFF', '#FFFF0000'].index(old)][0]])
    x = subst(x, '<BackgroundFillColor>#FFFFFF00</BackgroundFillColor>', ['<BackgroundFillColor>%s</BackgroundFillColor>' % f for f, _ in BATH_STATES[3:]])
    x = subst(x, '<Text/>', ['<Text>%s</Text>' % esc(text or str(n))] * 6)
    x = font_size(x, size)
    win.add(x, 'switch')

def lw_state(win, X, Y, w, h, addr, fills):
    """plate coloured by a panel word LW<addr>: fills[v] for v = 0..4, fills[5] for anything else (bath template)"""
    x = set_pos(T_BATH, X, Y, w, h)
    x = graph(x, GR_RECT)
    x = dev_addr(x, (30200, RID_3X), (addr, RID_LW, LOCAL))
    for old, new in zip(['#FFC0C0C0', '#FF80FFFF', '#FFFF0000', '#FFFFFF00'], [fills[0], fills[1], fills[2], None]):
        if new: x = subst(x, '<BackgroundFillColor>%s</BackgroundFillColor>' % old, ['<BackgroundFillColor>%s</BackgroundFillColor>' % new])
    x = subst(x, '<BackgroundFillColor>#FFFFFF00</BackgroundFillColor>', ['<BackgroundFillColor>%s</BackgroundFillColor>' % c for c in fills[3:6]])
    win.add(x, 'switch')

def dev_status(win, X, Y, w, h, size=10):
    """device status 3x31001 with the texts of the window 'Сведения (Сервис)'"""
    x = set_pos(T_DEVST, X, Y, w, h)
    x = x.replace('<BackgroundFillColor>#FFC0C0C0</BackgroundFillColor>', '<BackgroundFillColor>#FFE6EDF8</BackgroundFillColor>')
    k = x.index('<Text>авария</Text>')
    j = x.index('<FontColor>#FF000000</FontColor>', k)
    x = x[:j] + '<FontColor>#FFC00000</FontColor>' + x[j + len('<FontColor>#FF000000</FontColor>'):]
    x = font_size(x, fit('обслуживание ванночек', size, w, pad=4))
    win.add(x, 'switch')

def numdisp(win, X, Y, w, h, addr, reg, dev=DEV, digits=3, dec=0, size=11, align='Center'):
    """value display (no input), transparent; dev=LOCAL for LW"""
    x = set_pos(T_NUMD, X, Y, w, h)
    x = dev_addr(x, (30101, RID_3X), (addr, reg, dev))
    x = subst(x, '<DecimalValue>1</DecimalValue>', ['<DecimalValue>%d</DecimalValue>' % dec] * 2)
    x = subst(x, '<IntegerValue>4</IntegerValue>', ['<IntegerValue>%d</IntegerValue>' % digits] * 2)
    x = x.replace('<UseGraph>true</UseGraph>', '<UseGraph>false</UseGraph>')
    x = x.replace('<UsePopKeyBoard>Yes</UsePopKeyBoard>', '<UsePopKeyBoard>No</UsePopKeyBoard>')
    x = x.replace('<HorizontalAlignmentType>Center</HorizontalAlignmentType>', '<HorizontalAlignmentType>%s</HorizontalAlignmentType>' % align)
    x = font_size(x, size)
    win.add(x, 'numchar')

def spread(items, x0=5, width=470, gap_max=10):
    """items: [(width, draw(x, w))] - place in a row, the free space goes into the gaps"""
    tot = sum(w for w, _ in items)
    gap = min(gap_max, (width - tot) / max(1, len(items) - 1))
    assert gap >= 3, 'row does not fit: %d px' % tot
    x = x0
    for w, draw in items:
        draw(int(x), w)
        x += w + gap

# lamp states: (fill, text colour)
L_OK, L_BAD = ('#FFDDF2DD', '#FF006E00'), ('#FFFFDADA', '#FFC00000')
L_OFF, L_BUSY = ('#FFE8E8E8', '#FF707070'), ('#FFFFEEBB', '#FF8A5200')
# status bar: (text, address, register, state for bit 0, state for bit 1) - Modbus map (docs/Карта Modbus.xlsx)
STATUS_ROW1 = [('Протечка', 10030, RID_1X, L_OK, L_BAD),     # 1x10030 протечка в прибор
               ('Вентиляция', 10034, RID_1X, L_BAD, L_OK),     # 1x10034 поток воздуха на выходе
               ('Вода', 10031, RID_1X, L_BAD, L_OK),           # 1x10031 прессостат подачи воды
               ('220 В', 10035, RID_1X, L_BAD, L_OK),          # 1x10035 наличие 220 В
               (('Крышка открыта', 'Крышка закрыта'), 10033, RID_1X, L_BAD, L_OK)]   # 1x10033 датчик закрытия крышки (1 = закрыта), ПМИ 6.13
STATUS_ROW2 = [('Штатив 1', 10020, RID_1X, L_OFF, L_OK),       # 1x10020 штатив 1 на месте установки
               ('Штатив 2', 10021, RID_1X, L_OFF, L_OK),       # 1x10021
               ('Перегрев', 10060, RID_1X, L_OK, L_BAD),       # 1x10060 перегрев сушильной камеры
               ('Сушилка', 41, RID_0X, L_OK, L_BUSY),          # 0x41 сушильный блок занят
               ('Промывка', 42, RID_0X, L_OK, L_BUSY)]         # 0x42 узел промывки занят
# Coils marked "not implemented on the MCU" in the Modbus map: reading them fails and, merged into one request with
# the neighbours, breaks the whole window ("Communication error"). Their elements are hidden until the firmware has them.
def coils_not_in_firmware():
    """coils (0x) marked «Реализовано на МК» = нет in docs/Карта Modbus.xlsx - read at every build"""
    import openpyxl
    wb = openpyxl.load_workbook(os.path.join(TOOLS, 'docs', 'Карта Modbus.xlsx'), read_only=True, data_only=True)
    out = set()
    for r in list(wb.worksheets[0].iter_rows(values_only=True))[1:]:
        r = tuple(r) + (None,) * 10
        if isinstance(r[2], (int, float)) and r[2] < 10000 and r[7] is not True:
            out.add(int(r[2]))
    return out
COILS_NOT_IN_FIRMWARE = coils_not_in_firmware()
STATUS_ROW2 = [r for r in STATUS_ROW2 if not (r[2] == RID_0X and r[1] in COILS_NOT_IN_FIRMWARE)]
NBATH = 15
RID_SRB, SRB_MUTE = 257, 10010      # system bits; SRB10010 = buzzer mute
U_NREAG, U_NBATH = 2233, 2234      # counters written by the macro (pr_main.c.in U_NREAG / U_NBATH)

def status_bar(w, y1, y2, h=23):
    # the simulator draws ~15 % wider than text_w(): reserve that, lamp text 9 pt
    tw = lambda t: int(1.15 * max(text_w(s, 9) for s in (t if isinstance(t, tuple) else (t,))))
    lamps = lambda row: [(tw(t) + 6, lambda x, ww, a=a, r=r, t=t, s0=s0, s1=s1: lamp(w, x, Y, ww, h, a, r, t, s0, s1, size=9))
                         for t, a, r, s0, s1 in row]
    Y = y1
    spread([(46, lambda x, ww: static_text(w, x, Y, ww, h, 'Сушка', 11, align='Left')),
            (30, lambda x, ww: numdisp(w, x, Y, ww, h, 30101, RID_3X, digits=3, dec=1, size=12)),   # 3x30101 °C x 10
            (22, lambda x, ww: static_text(w, x, Y, ww, h, '°C', 11, align='Left'))] + lamps(STATUS_ROW1))
    Y = y2
    spread(lamps(STATUS_ROW2) +
           [(76, lambda x, ww: static_text(w, x, Y, ww, h, 'Ванночки', 11, align='Left')),
            (20, lambda x, ww: numdisp(w, x, Y, ww, h, UI + U_NBATH, RID_LW, LOCAL, digits=2, size=12, align='Left')),
            (76, lambda x, ww: static_text(w, x, Y, ww, h, 'Реагенты', 11, align='Left')),
            (16, lambda x, ww: numdisp(w, x, Y, ww, h, UI + U_NREAG, RID_LW, LOCAL, digits=1, size=12, align='Left')),
            (tw(SOUND_TEXTS) + 6, lambda x, ww: sound_toggle(w, x, Y, ww, h))])

SOUND_TEXTS = ('Звук вкл', 'Звук выкл')

def sound_toggle(w, x, y, ww, h):
    """SRB10010 buzzer mute (0 = sound on, 1 = off; kept after power-off): lamp + transparent button that inverts it"""
    lamp(w, x, y, ww, h, SRB_MUTE, RID_SRB, SOUND_TEXTS, L_OK, L_OFF, size=9, dev=LOCAL)
    button(w, x, y, ww, h, '', [a_sysbit(SRB_MUTE, switch=True)], transparent=True)

def bath_scheme(w, y):
    """17 baths in a row: number coloured by state (3x30200+), reagent ID (4x40200+), busy strip (0x10+)"""
    bg(w, 5, y, 470, 47, fill='#FFF2F5FA')
    x0 = 5 + (470 - (NBATH - 1) * 27 - 26) // 2
    for i in range(NBATH):
        x = x0 + i * 27
        bath_cell(w, x, y + 2, 26, 19, i + 1)
        numdisp(w, x, y + 22, 26, 17, 40200 + i, RID_4X, digits=3, size=11)
        lamp(w, x, y + 40, 26, 5, 10 + i, RID_0X, '', L_OFF, ('#FF2050C0', '#FF2050C0'))

WIN_ANALYSIS = 'fde68d36-47cf-4442-a085-f99dde74368a'   # B_6 Анализ (existing)
WIN_ABORT = '7e2b9c41-5a1d-4f3e-9b78-0c1d2e3f4a78'    # B_78 new popup: confirm abort
WIN_CHOOSE = '7e2b9c41-5a1d-4f3e-9b77-0c1d2e3f4a77'   # B_77 new: protocol chooser for a rack

def build_analysis():
    w = Win()
    static_text(w, 5, 1, 80, 26, 'Анализ', 16, align='Left')
    dev_status(w, 86, 2, 168, 25)                                          # 3x31001 статус прибора
    button(w, 258, 0, 104, 28, 'Обновить', cmd(60), 14)
    button(w, 366, 0, 109, 28, 'Гл. меню', [a_window(WIN_MAIN)], 14)
    for r, x0 in enumerate([5, 242]):
        bg(w, x0, 30, 233, 140, fill='#FFF2F5FA')
        base = UI + 1220 + r * 120
        field(w, x0 + 2, 31, 229, 20, base, 30, 13, plate=False)          # rack + state
        field(w, x0 + 2, 51, 229, 19, base + 30, 30, 12, plate=False)     # protocol
        field(w, x0 + 2, 70, 229, 19, base + 60, 30, 12, plate=False)     # progress / estimate
        field(w, x0 + 2, 89, 229, 19, base + 90, 30, 11, plate=False)     # message
        sel = [a_word(UI + 1200, r)]
        button(w, x0 + 4, 109, 111, 29, 'Выбрать', sel + cmd(61) + [a_window(WIN_CHOOSE)], 13)
        button(w, x0 + 118, 109, 111, 29, 'Запуск', sel + cmd(62), 13)
        button(w, x0 + 4, 140, 111, 28, 'Продолжить', sel + cmd(70), 13)
        button(w, x0 + 118, 140, 111, 28, 'Прервать', sel + cmd(69) + [a_window(WIN_ABORT, 'Popup')], 13)
    bath_scheme(w, 172)
    status_bar(w, 222, 248)
    return window_xml(WIN_ANALYSIS, 6, 'Анализ', w)

def build_chooser():
    w = Win()
    field(w, 5, 0, 470, 30, UI + 1700, 40, 15, plate=False)
    for r in range(6):
        field(w, 5, 32 + r * 30, 470, 28, UI + 1460 + r * 40, 40, 15, cmd(66, a_word(UI + 1204, r)))
    button(w, 5, 215, 80, 32, '▲', cmd(64), 16)
    button(w, 90, 215, 80, 32, '▼', cmd(65), 16)
    button(w, 175, 215, 150, 32, 'Выбрать', cmd(67) + [a_window(WIN_ANALYSIS)], 15)
    button(w, 330, 215, 145, 32, 'Отмена', cmd(68) + [a_window(WIN_ANALYSIS)], 15)
    field(w, 5, 250, 470, 22, UI + 1740, 40, 13, plate=False)
    return window_xml(WIN_CHOOSE, 77, 'Выбор протокола', w)

def build_abort():
    w = Win()
    bg(w, 6, 6, 328, 86, fill='#FFFFFFFF')
    for i in range(3):
        field(w, 12, 10 + i * 26, 318, 26, UI + 1830 + i * 40, 40, 12, plate=False)
    button(w, 6, 100, 160, 44, 'Да, прервать', cmd(63) + [a_window(WIN_ABORT, 'Close')], 15)
    button(w, 174, 100, 160, 44, 'Нет', [a_window(WIN_ABORT, 'Close')], 15)
    return window_xml(WIN_ABORT, 78, 'Прервать выполнение?', w, 340, 150, popup=True, bg='#FFF6F6FA')

def build_ask():
    w = Win()
    field(w, 10, 12, 380, 46, UI + 800, 40, 13)
    button(w, 10, 72, 122, 44, 'Да', cmd(32) + [a_window(WIN_LIST), a_window(WIN_ASK, 'Close')], 15)
    button(w, 139, 72, 122, 44, 'Нет', cmd(33) + [a_window(WIN_LIST), a_window(WIN_ASK, 'Close')], 15)
    button(w, 268, 72, 122, 44, 'Отмена', [a_window(WIN_ASK, 'Close')], 15)
    return window_xml(WIN_ASK, 75, 'Сохранить протокол?', w, 400, 128, popup=True, bg='#FFF6F6FA')

U_RST, U_RLINE, RLW, U_RMSG, U_RQ = 2260, 2270, 28, 2670, 2710    # pr_main.c.in reagent page
R_FILLS = ['#FFE6EDF8', '#FFFFE27A', '#FFF4F4F4', '#FFE6EDF8', '#FFE6EDF8', '#FFE6EDF8']   # ok / differs / empty

def build_reagents():
    """B_3: 7 positions (name, ID, ID in the controller; yellow = differs), "Установить", "Возврат" -> B_80"""
    w = Win()
    static_text(w, 5, 1, 140, 26, 'Реагенты', 16, align='Left')
    button(w, 230, 0, 120, 30, 'Установить', cmd(82), 14)
    button(w, 355, 0, 120, 30, 'Возврат', cmd(83) + [a_window(WIN_RASK, 'Popup')], 14)
    for i in range(7):
        col, row = i // 4, i % 4
        x0, y0 = 5 + col * 237, 33 + row * 53
        lw_state(w, x0, y0, 233, 50, UI + U_RST + i, R_FILLS)
        o = UI + U_RLINE + i * 2 * RLW
        field(w, x0 + 2, y0 + 2, 229, 24, o, RLW, 15, plate=False)
        field(w, x0 + 2, y0 + 26, 229, 22, o + RLW, RLW, 11, plate=False)
        button(w, x0, y0, 233, 50, '', [a_window(REAGENT_WINDOWS[i + 1])], transparent=True)
    static_text(w, 244, 195, 229, 22, 'Жёлтым — не как в приборе', 11, align='Left')
    static_text(w, 244, 217, 229, 22, '«Установить» — записать в прибор', 11, align='Left')
    field(w, 5, 248, 470, 23, UI + U_RMSG, 40, 13, plate=False)
    return window_xml(WIN_REAG, 3, 'Реагенты', w)

# ---------------------------------------------------------------- service pages "Настройки" / "Параметры"
WIN_SET = '01d9baca-dc94-4986-9981-d4db7b57f0e9'     # B_2 Настройки(Сервис) (FStudio-made, now generated)
WIN_PAR = '180fefb2-37fd-4caa-ae08-e9d85699202a'     # B_9 Параметры(Сервис)
WIN_PAR2 = 'ee4b002e-e830-4dd4-9c2c-6f53fb47cc2e'    # B_21 Параметры(Стр2)
WIN_SERV = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'    # B_8 Сервисный режим
WIN_PASK = '7e2b9c41-5a1d-4f3e-9b81-0c1d2e3f4a81'    # B_81 new popup: save changes?
U_PV, U_PPAGE, U_PMSG, U_PQ = 2800, 2832, 2840, 2880  # pr_main.c.in service pages
LB_EDIT = 100                                         # LB100 = editing allowed (as in the FStudio-made windows)
PS_DISCARD = 147                                      # C_PS_DISCARD in pr_main.c.in, local memory only
# rows: (label, register 4x400nn) - the order must match PAR_OFF in pr_main.c.in
SET_ROWS = [('Время нагрева при включении, с', 40100), ('Допустимое отклонение t, °C×0,1', 40101),
            ('Уровень осушки начальный, мм×0,1', 40102), ('Уровень осушки конечный, мм×0,1', 40103),
            ('Скорость погружения, мм×0,1/мин', 40104), ('T осушки, с', 40105), ('T заполнения, с', 40106),
            ('T промывки, с', 40107), ('dT операции, с', 40108), ('Температура сушки, °C×0,1', 40090),
            ('Таймаут нет воды в трубке, с', 40091), ('Время промывки штатива, с', 40092)]
PAR_ROWS = [('Ход по OX, мм×0,1', 40010), ('Ход по OY, мм×0,1', 40011), ('Ход по OZ, мм×0,1', 40012),
            ('Высота OZ до трансп. положения, мм×0,1', 40013), ('Ход до захвата по OY, мм×0,1', 40014),
            ('Ход до захвата по OZ, мм×0,1', 40015), ('Цена шага X, мм·10^-5/шаг', 40016),
            ('Цена шага Y, мм·10^-5/шаг', 40017), ('Цена шага Z, мм·10^-5/шаг', 40018),
            ('Сервисная позиция X, мм×0,1', 40023), ('Сервисная позиция Y, мм×0,1', 40024),
            ('Сервисная позиция Z, мм×0,1', 40025),
            ('Коэф. ШД 1, ×0,001', 40093), ('Коэф. ШД 2, ×0,001', 40094), ('Коэф. ШД 3, ×0,001', 40095), ('Коэф. ШД 4, ×0,001', 40096),
            ('Уровень заполнения Z, мм×0,1', 40109), ('Макс. разница датчиков сушки dT, °C×0,1', 40110),
            ('PID Kp, ×0,01', 40111), ('PID Ki, ×0,01', 40112), ('PID Kd, ×0,01', 40113),   # 12.11
            ('Смещение точки откачки X, мм×0,1', 40026), ('Смещение точки откачки Y, мм×0,1', 40027)]   # 13.11
T_NUM_LB = tpl('t_numin_lb.xml')     # LW input enabled by LB100 (window "Параметры (Сервис)")

def a_bit(addr, on):
    """set LB<addr> on / off - the form of the FStudio-made buttons «Изменить» / «Сохранить»"""
    return ('<SwitchActionBase i:type="BitSwitchAction"><Address><CharInputAddressLength/><DataType>UInt16</DataType><Raw>'
            '<AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId><MainAddress>%d</MainAddress><RegisterId>254</RegisterId>'
            '<NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length></Raw><RecipeAddress/>'
            '<RecipePath/><UnionKey/><AddressLength>1</AddressLength><Version>5</Version><OccupiedWord>1</OccupiedWord></Address>'
            '%s<PulseWidth>2</PulseWidth></SwitchActionBase>') % (LOCAL, addr, '' if on else '<FuncType>Off</FuncType>')

def ps_leave_without_saving():
    return [a_bit(LB_EDIT, False)] + cmd(PS_DISCARD) + [a_window(WIN_SERV), a_window(WIN_PASK, 'Close')]

def numinput_lb(win, X, Y, w, h, addr, size=12, dec=0):
    x = set_pos(T_NUM_LB, X, Y, w, h)
    x = subst(x, '<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">9999</Constant>',
              ['<Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">65535</Constant>'] * 2)
    x = subst(x, '<IntegerValue>4</IntegerValue>', ['<IntegerValue>%d</IntegerValue>' % (4 if dec else 5)] * 2)
    x = with_decimals(x, dec)
    x = subst(x, '<MainAddress>200</MainAddress><RegisterId>65791</RegisterId>', ['<MainAddress>%d</MainAddress><RegisterId>65791</RegisterId>' % addr])
    assert '<MainAddress>%d</MainAddress><RegisterId>254</RegisterId>' % LB_EDIT in x
    win.add(font_size(x, size), 'numchar')

def service_page(uid, wid, name, title, rows, first, nav):
    """rows of label + input (LW U_PV + first + i), message, Изменить / Сохранить / [nav] / Выход"""
    w = Win()
    static_text(w, 5, 0, 330, 26, title, 16, align='Left')
    for i, (label, reg) in enumerate(rows):
        y = 28 + i * 16
        dec = 1 if 'мм×0,1' in label else 0
        static_text(w, 5, y, 325, 16, label.replace('мм×0,1', 'мм'), 11, align='Left')
        numinput_lb(w, 332, y, 143, 16, UI + U_PV + first + i, dec=dec)
    field(w, 5, 222, 470, 19, UI + U_PMSG, 40, 12, plate=False)
    button(w, 5, 243, 112, 28, 'Изменить', [a_bit(LB_EDIT, True)], 14)
    button(w, 121, 243, 112, 28, 'Сохранить', cmd(91) + [a_bit(LB_EDIT, False)], 14)
    if nav:
        button(w, 237, 243, 122, 28, nav[0], [a_window(nav[1])], 14)
    button(w, 363, 243, 112, 28, 'Выход', cmd(92) + [a_window(WIN_PASK, 'Popup')], 14)
    return window_xml(uid, wid, name, w)

def build_settings():
    return service_page(WIN_SET, 2, 'Настройки(Сервис)', 'Настройки', SET_ROWS, 0, None)

def build_params():
    return service_page(WIN_PAR, 9, 'Параметры(Сервис)', 'Параметры прибора', PAR_ROWS[:12], 0, ('Стр. 2 →', WIN_PAR2))

def build_params2():
    return service_page(WIN_PAR2, 21, 'Параметры(Стр2)', 'Параметры прибора, стр. 2', PAR_ROWS[12:], 12, ('← Стр. 1', WIN_PAR))

def build_par_ask():
    w = Win()
    bg(w, 10, 8, 380, 56)
    field(w, 12, 10, 376, 26, UI + U_PQ, 40, 14, plate=False)
    field(w, 12, 36, 376, 26, UI + U_PQ + 40, 40, 14, plate=False)
    out = [a_bit(LB_EDIT, False), a_window(WIN_SERV), a_window(WIN_PASK, 'Close')]
    button(w, 10, 72, 122, 44, 'Да', cmd(93) + out, 15)
    button(w, 139, 72, 122, 44, 'Нет', ps_leave_without_saving(), 15)
    button(w, 268, 72, 122, 44, 'Отмена', [a_window(WIN_PASK, 'Close')], 15)
    return window_xml(WIN_PASK, 81, 'Сохранить изменения?', w, 400, 128, popup=True, bg='#FFF6F6FA')

def patch_service_menu():
    """B_8: «Настройки» / «Параметры» set the page, switch editing off and read the controller (cmd 90); idempotent"""
    s = open(SRC + '/Frame/Basic/%s.wcfg' % WIN_SERV, encoding='utf-8-sig').read()
    for wid, page in [(WIN_SET, 0), (WIN_PAR, 1)]:
        # the whole action list of the button (FStudio's «Параметры» also copied 4x40010.. into LW200.. - now the macro reads)
        old = [a for a in re.findall(r'<ActionList>.*?</ActionList>', s, re.S) if '<Window>%s</Window>' % wid in a]
        assert len(old) == 1, 'service menu button for %s' % wid
        new = '<ActionList>%s</ActionList>' % ''.join(cmd(90, a_word(UI + U_PPAGE, page)) + [a_bit(LB_EDIT, False), a_window(wid)])
        s = s.replace(old[0], new, 1)
    # «Пользователи» opened the English system window "User privilege" (04ed0362) - now the page B_14
    s = s.replace('<ActionList>%s</ActionList>' % a_window('04ed0362-b3f6-4dc6-bfa2-38f1e2205d2b'),
                  '<ActionList>%s</ActionList>' % a_window(WIN_USERS), 1)
    assert s.count('<Window>%s</Window>' % WIN_USERS) == 1, 'service menu button «Пользователи»'
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_SERV), 'w', encoding='utf-8', newline='').write(s)

# ---------------------------------------------------------------- service "Ванночки и блоки": object window
WIN_BLOCKS = 'b731d32a-ae32-43f0-8a29-3e23d8d5171d'   # B_10 Ванночки блоки(Сервис) (FStudio-made, cells patched)
WIN_OBJ = '7e2b9c41-5a1d-4f3e-9b82-0c1d2e3f4a82'      # B_82 new: object (coordinates, manipulator)
WIN_OASK = '7e2b9c41-5a1d-4f3e-9b83-0c1d2e3f4a83'     # B_83 new popup: save coordinates?
U_OBJ, U_OX, U_OSTEP, U_ONAME, U_OMSG, U_OQ = 2960, 2961, 2968, 2970, 2990, 3030   # pr_main.c.in object window
# windows the cells of B_10 opened before -> object index of pr_main.c.in (0..16 baths, 17-18 racks, 19 dryer, 20 washer)
OBJ_OF_WINDOW = {'b8e4603a-d95e-4b8f-9794-afd6e26672ce': 0, '3979e486-5a63-4809-8fd9-4e993f4217c0': 1,
                 '0af25031-046b-4ba1-9f56-c27cb2d927b0': 2, '2d38a379-2370-47cb-8ac3-2ca808f56b2d': 3,
                 'ff6b7d13-f861-4ecd-8567-0521245c2019': 4, '8f7e9e14-4193-4a66-a619-0cae75197607': 5,
                 'fc50ff2f-aa9f-4db9-a056-99ae74d15df9': 6, '6739539a-1b56-4684-ac4b-5f2059b9f183': 7,
                 'aa2fdea5-4282-4c18-a012-ed6152d1d33e': 8, '56236686-3b10-4da7-8976-4965e275955f': 9,
                 '2699b5c6-9d61-40a2-8346-0e360fa6e731': 10, '3e067114-c529-4449-a07b-cae5d9973be6': 11,
                 'f5202f13-5784-4d54-9b2f-05bb3594ec13': 12, 'eab65b0d-8584-4a82-b7ef-4ef6787a1d3c': 13,
                 'ca88932d-905a-4ad7-b9dc-51a101f50bfa': 14, 'a39bc72d-f16c-4f36-a19b-c713e017819c': 15,
                 '3a834ad7-a267-423e-a681-0dbe55e80580': 16, '589074f7-0fbd-41a6-9235-1edbe69a60ad': 17,
                 'e2f27faa-c760-4e9b-aec6-8a5212edc83c': 18, 'c0f2e95e-fc8c-496b-bcca-f17570100cb8': 19,
                 '8d6bcd97-6b0d-40d0-9019-359286a59859': 20}

def a_devbit(addr):
    """set coil 0x<addr> of the controller - the form of «Остановить» in the window «Штатив 1»"""
    return ('<SwitchActionBase i:type="BitSwitchAction"><Address><CharInputAddressLength/><DataType>UInt16</DataType><Raw>'
            '<AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId><MainAddress>%d</MainAddress><RegisterId>0</RegisterId>'
            '<StationNo>1</StationNo><NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length>'
            '</Raw><RecipeAddress/><RecipePath/><Speed>Normal</Speed><UnionKey/><AddressLength>1</AddressLength><Version>5</Version>'
            '<OccupiedWord>1</OccupiedWord></Address><PulseWidth>2</PulseWidth></SwitchActionBase>') % (DEV, addr)

def build_object():
    """B_82: X, Y of the object (+ reagent ID of a bath), manipulator position, step, arrows, Стоп, Записать"""
    w = Win()
    field(w, 5, 1, 300, 28, UI + U_ONAME, 20, 16, plate=False)
    button(w, 365, 0, 110, 28, 'Выход', cmd(108) + [a_window(WIN_OASK, 'Popup')], 14)
    rows = [('Объект X / Y, мм', 31), ('ID реагента (ванночка)', 60), ('Манипулятор, мм', 89), ('Шаг, мм', 118)]
    for t, y in rows:
        static_text(w, 5, y, 145, 26, t, 11, align='Left')
    numinput(w, 152, 31, 75, 26, UI + U_OX, 0, 65535, 4, 14, dec=1)        # mm x 0.1 in the register, shown in mm
    numinput(w, 231, 31, 75, 26, UI + U_OX + 1, 0, 65535, 4, 14, dec=1)
    button(w, 310, 31, 80, 26, 'Сохранить', cmd(101), 12)
    button(w, 394, 31, 81, 26, 'Перейти', cmd(106), 12)
    numinput(w, 152, 60, 75, 26, UI + U_OX + 2, 0, 255, 5, 14)
    for i in range(3):                                    # 3x30110..30112 current X, Y, Z (polled by the window)
        bg(w, 152 + i * 79, 89, 75, 26, fill='#FFF2F5FA')
        numdisp(w, 152 + i * 79, 89, 75, 26, 30110 + i, RID_3X, digits=4, dec=1, size=14)
    numinput(w, 152, 118, 75, 26, UI + U_OSTEP, 1, 1000, 4, 14, dec=1)
    button(w, 310, 118, 165, 26, 'Стоп', [a_devbit(1001)], 14)    # 0x1001: 1 = stop the movement
    button(w, 190, 148, 72, 42, 'Y +', cmd(104), 15)
    button(w, 112, 194, 72, 42, 'X −', cmd(102), 15)
    button(w, 190, 194, 72, 42, 'Y −', cmd(105), 15)
    button(w, 268, 194, 72, 42, 'X +', cmd(103), 15)
    button(w, 352, 148, 123, 88, 'Записать', cmd(107), 15)
    field(w, 5, 245, 470, 26, UI + U_OMSG, 40, 13, plate=False)
    return window_xml(WIN_OBJ, 82, 'Объект (Сервис)', w)

def build_obj_ask():
    w = Win()
    bg(w, 10, 8, 380, 56)
    field(w, 12, 10, 376, 26, UI + U_OQ, 40, 14, plate=False)
    field(w, 12, 36, 376, 26, UI + U_OQ + 40, 40, 14, plate=False)
    out = [a_window(WIN_BLOCKS), a_window(WIN_OASK, 'Close')]
    button(w, 10, 72, 122, 44, 'Да', cmd(109) + out, 15)
    button(w, 139, 72, 122, 44, 'Нет', out, 15)
    button(w, 268, 72, 122, 44, 'Отмена', [a_window(WIN_OASK, 'Close')], 15)
    return window_xml(WIN_OASK, 83, 'Сохранить координаты?', w, 400, 128, popup=True, bg='#FFF6F6FA')

def obj_name(o):
    return 'Ванночка %d' % (o + 1) if o < 17 else ('Штатив %d' % (o - 16) if o < 19 else ('Сушилка' if o == 19 else 'Промывка'))

def obj_actions(o):
    """the button writes the name and clears the values itself (at once, before the window opens);
    the macro (pr_dev, cmd 100) then reads the coordinates - it may wait for the controller"""
    name = [ord(c) for c in obj_name(o)] + [0]
    acts = [a_word(UI + U_OBJ, o)] + [a_word(UI + U_ONAME + i, c) for i, c in enumerate(name)]
    acts += [a_word(UI + U_OX + i, 0) for i in range(3)] + [a_word(UI + U_OMSG, 0)]
    return acts + cmd(100) + [a_window(WIN_OBJ)]

def patch_blocks():
    """B_10: a cell opens the object window B_82 (object index -> U_OBJ, cmd 100 reads its coordinates); idempotent"""
    s = open(SRC + '/Frame/Basic/%s.wcfg' % WIN_BLOCKS, encoding='utf-8-sig').read()
    for wid, o in OBJ_OF_WINDOW.items():
        new = '<ActionList>%s</ActionList>' % ''.join(obj_actions(o))
        old = [a for a in re.findall(r'<ActionList>.*?</ActionList>', s, re.S)
               if '<Window>%s</Window>' % wid in a or a_word(UI + U_OBJ, o) in a]
        assert len(old) == 1, 'B_10 cell for object %d' % o
        s = s.replace(old[0], new, 1)
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_BLOCKS), 'w', encoding='utf-8', newline='').write(s)

# ---------------------------------------------------------------- service "Пользователи": FStudio user accounts
# The project uses FStudio's user permission (HMI/System/UserPermissionConfigInfo.cfg). The page shows the user list
# widget of the system window "User privilege" and opens the system popups (they save at once by «OK»).
WIN_USERS = 'a8467b0d-afc8-4f9b-80f3-e114f1c13c4c'     # B_14 Пользователи(Сервис) (FStudio-made, now generated)
WIN_U_ADD = '9c4fe661-98ca-46e5-b067-65acd6483da7'     # B_29003 Add user privilege
WIN_U_DEL = '83e44586-7c01-4024-8566-b66399864391'     # B_29004 Delete user privilege
WIN_U_PWD = '8484df36-a916-4ba9-a9e0-16fedf7a2f46'     # B_29005 Change password
WIN_U_EXP = '234aad10-5448-4d12-a118-66dc32a42ccb'     # B_29036 Password validity
T_USERLIST = tpl('t_userlist.xml')                     # UserRightsBrowserInfo of "User privilege"
USERLIST_TITLES = {'Serial No.': '№', 'User Name': 'Пользователь', 'User Privilege': 'Права',
                   'Automatic Log-out Time': 'Автовыход, мин'}
# texts of the system user windows -> Russian (whole text of an element)
USER_TEXTS = {'Add user privilege': 'Новый', 'Delete user privilege': 'Удаление',
              'Change password': 'Смена пароля', 'Setup privilege': 'Права', 'User:': 'Имя:', 'User': 'Имя',
              'Password:': 'Пароль:', 'New password:': 'Новый пароль:', 'confirmation:': 'Повтор:',
              'Confirmation:': 'Повтор:', 'Logout time:': 'Выход, мин:',
              '(Logout time:   0 means never logout!)': '(0 — не выходить; пароль — цифры)',
              'Pwd Exp:': 'Срок:', 'Pwd Exp': 'Срок', 'Enable': 'Вкл', 'Disable': 'Выкл',
              'Cancel': 'Отмена', 'Next': 'Далее', 'Change Password Validity': 'Срок действия пароля',
              'No Password Expiration': 'Бессрочный', 'Enable Password Expiration': 'С ограничением срока'}
# earlier translations that did not fit the system windows (they are in the project now) -> shorter ones
USER_TEXTS.update({'Новый пользователь': 'Новый', 'Удалить пользователя': 'Удаление', 'Сменить пароль': 'Смена пароля',
                   'Автовыход, мин:': 'Выход, мин:', '(0 — без автоматического выхода)': '(0 — не выходить; пароль — цифры)',
                   'Срок пароля:': 'Срок:', 'Срок пароля': 'Срок'})
PWD_REGS = (416, 426, 430)        # SRW: password, new password, confirmation - digits only (FStudio), up to 8
KB_DIGITS = 'f72a47a0-3dad-4983-ba94-73f4b6515e81'   # K_1 decimal keyboard
USER_WINDOWS = [WIN_U_ADD, WIN_U_DEL, WIN_U_PWD, WIN_U_EXP, '1e5e91ac-a6d0-4931-88ed-19f83a5e59e2']   # + Setup privilege

def build_users():
    w = Win()
    static_text(w, 5, 0, 300, 28, 'Пользователи', 16, align='Left')
    x = set_pos(T_USERLIST, 5, 30, 300, 212)
    for en, ru in USERLIST_TITLES.items():
        x = subst(x, '<a:Value>%s</a:Value>' % en, ['<a:Value>%s</a:Value>' % ru])
    w.add(x, 'userlist')
    for i, (t, wid) in enumerate([('Новый', WIN_U_ADD), ('Сменить пароль', WIN_U_PWD),
                                  ('Срок пароля', WIN_U_EXP), ('Удалить', WIN_U_DEL)]):
        button(w, 312, 30 + i * 44, 163, 40, t, [a_window(wid, 'Popup')], 14)
    button(w, 312, 206, 163, 36, 'Выход', [a_window(WIN_SERV)], 14)
    static_text(w, 5, 245, 470, 26, 'Изменять список может администратор («Выйти» в гл. меню → вход)', 11, align='Left')
    return window_xml(WIN_USERS, 14, 'Пользователи(Сервис)', w)

def patch_user_windows():
    """system user windows: English texts -> Russian; idempotent (only exact whole texts are replaced)"""
    for wid in USER_WINDOWS:
        f = glob.glob(SRC + '/Frame/Basic/%s.wcfg' % wid)[0]
        s = open(f, encoding='utf-8-sig').read()
        s = re.sub(r'<(Text|LabelContent)>([^<]+)</\1>',
                   lambda m: '<%s>%s</%s>' % (m.group(1), esc(USER_TEXTS.get(html.unescape(m.group(2)), html.unescape(m.group(2)))), m.group(1)), s)
        # password fields: digit keyboard (letters make "Operation failed, code 9") and masked input
        def pwd_field(m):
            e = m.group(0)
            a = re.search(r'<ReadAddress>.*?<MainAddress>(\d+)</MainAddress><RegisterId>65792</RegisterId>', e, re.S)
            if not a or int(a.group(1)) not in PWD_REGS:
                return e
            e = re.sub(r'<(CharKeyBoardId|NumberKeyBoardId)>[^<]*<', lambda k: '<%s>%s<' % (k.group(1), KB_DIGITS), e)
            if '<IsPassWord>' not in e:
                e = re.sub(r'(<NormalData><IntegerValue>\d+</IntegerValue>)', r'\1<IsPassWord>true</IsPassWord>', e, count=1)
            return e
        s = re.sub(r'<GraphicsBase i:type="NumericCharInfo">.*?</GraphicsBase>', pwd_field, s, flags=re.S)
        open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, wid), 'w', encoding='utf-8', newline='').write(s)

# ---------------------------------------------------------------- login window (FStudio user permission)
# System registers (ONI Visual Studio, Device/HMI/SysRegs.CFG): SRW400 user name, SRW416 password (digits, 8),
# SRB30 = 1 log in, SRB31 = 1 log out, SRW434 current user name (15 words), SRW70 system message (7 = bad password).
WIN_LOGIN = '7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84'    # B_84 new: start window «Вход»
RID_SRW = 65792
PERM_ENTER = 0          # permission index needed to see «В главное меню» (all project users have 0)
T_USERNAME = tpl('t_username.xml')   # user name input of "User login" (SRW400, 16 characters)
T_PWD = tpl('t_pwd.xml')             # password input of "User login" (SRW416), masked, digit keyboard

def a_sysbit(addr, switch=False):
    """SRB<addr> := 1 - the form of the system windows (login: FuncType Switch, logout: plain)"""
    return ('<SwitchActionBase i:type="BitSwitchAction"><Address><CharInputAddressLength/><DataType>UInt16</DataType><Raw>'
            '<AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId><FomulaId>00000000-0000-0000-0000-000000000000</FomulaId>'
            '<FormulaRegisterType>Word</FormulaRegisterType><MainAddress>%d</MainAddress><RegisterId>257</RegisterId>'
            '<NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length></Raw><RecipeAddress/>'
            '<RecipePath/><Speed>Normal</Speed><UnionKey/><AddressLength>1</AddressLength><Version>5</Version><OccupiedWord>1</OccupiedWord>'
            '</Address>%s<PulseWidth>2</PulseWidth></SwitchActionBase>') % (LOCAL, addr, '<FuncType>Switch</FuncType>' if switch else '')

def only_with_permission(x, perm):
    """display condition of an element: the logged-in user has permission <perm> (DisplaySettings.ConditionControl)"""
    cond = ('<Settings><ConditionControl><EffectiveCondition><IsUserPermission>true</IsUserPermission><UserPermissionCondition>'
            '<PermissionId>%d</PermissionId></UserPermissionCondition></EffectiveCondition><EffectiveType>Condition</EffectiveType>'
            '</ConditionControl></Settings>') % perm
    return subst(x, '<Settings><ConditionControl/></Settings>', [cond])

def only_when_logged_in(x):
    """display condition: the current user name SRW434 is not empty (any logged-in user, whatever permissions).
    The form is copied from the FStudio system window 2a95a05f (word logic, NotEqual 0)."""
    cond = ('<Settings><ConditionControl><EffectiveCondition><IsLogicControl>true</IsLogicControl><LogicControlCondition>'
            '<LogicConditionItems><LogicConditionItem><LogicCondition>Word</LogicCondition><WordLogic><Address>'
            '<AddressLabelId>00000000-0000-0000-0000-000000000000</AddressLabelId><AddressType>Word</AddressType>'
            '<CharInputAddressLength/><DataType>Int16</DataType><Raw><AddressWidth>Word</AddressWidth><DeviceId>%s</DeviceId>'
            '<MainAddress>434</MainAddress><RegisterId>%d</RegisterId><NewSubAddressIndexType>Constant</NewSubAddressIndexType>'
            '<Version>4</Version><Length>1</Length></Raw><RecipeAddress/><RecipePath/><UnionKey/><AddressLength>1</AddressLength>'
            '<Version>5</Version><OccupiedWord>1</OccupiedWord></Address><WordCondition><ComparatorA>NotEqual</ComparatorA>'
            '<ComparatorB>Equal</ComparatorB><VariableA><Constant i:type="a:short" xmlns:a="http://www.w3.org/2001/XMLSchema">0'
            '</Constant></VariableA></WordCondition></WordLogic></LogicConditionItem></LogicConditionItems></LogicControlCondition>'
            '</EffectiveCondition><EffectiveType>Condition</EffectiveType></ConditionControl></Settings>') % (LOCAL, RID_SRW)
    return subst(x, '<Settings><ConditionControl/></Settings>', [cond])

def build_login():
    w = Win()
    static_text(w, 5, 0, 300, 30, 'Вход в систему', 18, align='Left')
    static_text(w, 20, 60, 140, 36, 'Пользователь', 15, align='Left')
    w.add(font_size(set_pos(T_USERNAME, 165, 60, 290, 36), 16), 'numchar')      # SRW400, typed by the user
    static_text(w, 20, 110, 140, 36, 'Пароль', 15, align='Left')
    w.add(font_size(set_pos(T_PWD, 165, 110, 290, 36), 16), 'numchar')           # SRW416, digits only
    static_text(w, 165, 148, 290, 20, 'пароль — только цифры', 11, align='Left')
    button(w, 165, 172, 140, 40, 'Войти', [a_sysbit(30, switch=True)], 16)       # SRB30: the HMI checks name + password
    static_text(w, 20, 236, 70, 32, 'Вошёл:', 13, align='Left')
    chardisp(w, 92, 238, 200, 28, 434, 30, 13, reg=RID_SRW, fill=False, bytes1=True)   # SRW434 current user name (15 words)
    n = len(w.items)
    button(w, 300, 230, 175, 40, 'В главное меню', [a_window(WIN_MAIN)], 15)
    w.items[n] = only_when_logged_in(w.items[n])                                  # shown only after a successful login
    return window_xml(WIN_LOGIN, 84, 'Вход', w)

def patch_global_config():
    """the panel starts with the login window"""
    f = SRC + '/System/GlobalConfigInfo.cfg'
    if not os.path.exists(f):     # not in the public repository (panel passwords): copy GlobalConfigInfo.cfg.example
        print('GlobalConfigInfo.cfg missing - start window not set (copy HMI/System/GlobalConfigInfo.cfg.example)'); return
    s = open(f, encoding='utf-8-sig').read()
    s, n = re.subn(r'<InitWindow>[^<]*</InitWindow>', '<InitWindow>%s</InitWindow>' % WIN_LOGIN, s)
    assert n == 1
    s, n = re.subn(r'<BuzzerIsEnabled>\w+</BuzzerIsEnabled>', '<BuzzerIsEnabled>true</BuzzerIsEnabled>', s)   # buzzer on; «Звук вкл/выкл» = SRB10010
    assert n == 1
    os.makedirs(OUT + '/HMI/System', exist_ok=True)
    open(OUT + '/HMI/System/GlobalConfigInfo.cfg', 'w', encoding='utf-8', newline='').write(s)

# ---------------------------------------------------------------- service "Алгоритмы": known controller commands
# Commands with registers in the Modbus map; the rest of the command table (ТЗ стр. 11) is not known yet.
WIN_ALGO = 'c4b65ba5-d42f-4ca4-9c04-fb0926f2c57f'     # B_20 Алгоритмы (Управление) (was empty, opened by B_13)
WIN_CTRL = '5030937d-34ba-437d-8428-e7cd3c1c8beb'     # B_13 Управление(Сервис)
U_AGN, U_AGXYZ, U_AGST, U_AGMSG = 3110, 3111, 3120, 3280   # pr_main.c.in algorithms page

def build_algorithms():
    w = Win()
    static_text(w, 5, 0, 250, 28, 'Алгоритмы', 16, align='Left')
    button(w, 258, 0, 104, 28, 'Обновить', cmd(110), 14)
    button(w, 366, 0, 109, 28, 'Назад', [a_window(WIN_CTRL)], 14)
    rows = [('Проверка, № (0 — все)', 111), ('Сохранить протоколы во Flash', 112),
            ('Восстановить из Flash (2 нажатия)', 113), ('Перемещение, мм', 114)]
    for i, (t, code) in enumerate(rows):
        y = 31 + i * 50
        static_text(w, 5, y, {0: 190, 3: 140}.get(i, 250), 26, t, 11, align='Left')
        if i == 0:
            numinput(w, 198, y, 60, 26, UI + U_AGN, 0, 40, 4, 14)          # 4x41021: 0 = all, 1..40
        if i == 3:
            for k in range(3):                                            # 4x41001..41003
                numinput(w, 148 + k * 74, y, 70, 26, UI + U_AGXYZ + k, 0, 65535, 4, 14, dec=1)
        bx = 370 if i == 3 else 262
        button(w, bx, y, 475 - bx, 26, 'Выполнить', cmd(code), 13)
        field(w, 5, y + 27, 470, 20, UI + U_AGST + i * 40, 40, 12, plate=False)   # state of the command register
    button(w, 5, 232, 150, 36, 'Стоп перемещения', [a_devbit(1001)], 13)          # 0x1001 := 1
    field(w, 160, 236, 315, 30, UI + U_AGMSG, 40, 12, plate=False)
    return window_xml(WIN_ALGO, 20, 'Алгоритмы (Управление)', w)

WIN_JOURNAL = '3d3e3a0a-0b79-488a-bacf-50e076b5e0ea'  # B_7 Журнал (FStudio-made empty table, now generated)
U_LGLINES, U_LGMSG = 3330, 3650            # pr_main.c.in journal page

def build_journal():
    """panel journal: 8 entries «дд.мм чч:мм событие», newest first (ring RW6000.., kept at power-off)"""
    w = Win()
    static_text(w, 5, 0, 120, 30, 'Журнал', 16, align='Left')
    button(w, 130, 0, 60, 30, '▲', cmd(121), 16)
    button(w, 195, 0, 60, 30, '▼', cmd(122), 16)
    button(w, 260, 0, 100, 30, 'Очистить', cmd(123), 14)
    button(w, 365, 0, 110, 30, 'Гл. меню', [a_window(WIN_MAIN)], 14)
    bg(w, 5, 34, 470, 8 * 26 + 4)
    for r in range(8):
        field(w, 8, 36 + r * 26, 464, 26, UI + U_LGLINES + r * 40, 40, 13, plate=False)
    field(w, 5, 248, 470, 22, UI + U_LGMSG, 40, 12, plate=False)
    return window_xml(WIN_JOURNAL, 7, 'Журнал', w)

def patch_control_menu():
    """B_13: «Алгоритмы» reads the command registers (cmd 110) before opening B_20; idempotent"""
    s = open(SRC + '/Frame/Basic/%s.wcfg' % WIN_CTRL, encoding='utf-8-sig').read()
    old = [a for a in re.findall(r'<ActionList>.*?</ActionList>', s, re.S) if '<Window>%s</Window>' % WIN_ALGO in a]
    assert len(old) == 1, 'B_13 button «Алгоритмы»'
    s = s.replace(old[0], '<ActionList>%s</ActionList>' % ''.join(cmd(110) + [a_window(WIN_ALGO)]), 1)
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_CTRL), 'w', encoding='utf-8', newline='').write(s)

# ---------------------------------------------------------------- service "Управление → Устройства" + device link
WIN_DEVICES = 'd80f1f3c-e180-4d5d-b147-d0c40c8dd92c'   # B_17 Управление(Устройства) (FStudio-made)
WIN_DEVICES2 = 'be49d2dc-aeeb-4f79-90b0-b38641041980'  # B_63 page 2: coils 100..104, none in the firmware yet

def patch_devices():
    """B_17: drop the toggles of COILS_NOT_IN_FIRMWARE and the link to page 2 when all its coils are such; idempotent"""
    # the FStudio-made window as it was before any patch (orig/), so coils added to the firmware come back
    s = open(os.path.join(TOOLS, 'orig', '%s.wcfg' % WIN_DEVICES), encoding='utf-8-sig').read()
    keep, dropped = [], []
    for e in elements(s):
        m = re.search(r'<ReadBitAddress>.*?<MainAddress>(\d+)</MainAddress>', e, re.S) if 'SwitchChangeInfo' in e[:60] else None
        if m and DEV in e and int(m.group(1)) in COILS_NOT_IN_FIRMWARE:
            dropped.append(int(m.group(1))); continue
        if '<Window>%s</Window>' % WIN_DEVICES2 in e and {100, 101, 102, 103, 104} <= COILS_NOT_IN_FIRMWARE:
            dropped.append('page 2'); continue
        keep.append(e)
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_DEVICES), 'w', encoding='utf-8', newline='').write(s[:a] + ''.join(keep) + s[b:])
    print('Устройства: hidden', dropped)

def patch_connect():
    """ONI K800 link: no merging of bit reads across address gaps (0x105..0x122 read as one request hit 0x117..0x119)"""
    s = open(SRC + '/System/ConnectInfo.cfg', encoding='utf-8-sig').read()
    s, n = re.subn(r'<BitsBrokeInterval>\d+</BitsBrokeInterval>((?:(?!<BitsBrokeInterval>).)*?<DeviceId>%s</DeviceId>)' % DEV,
                   r'<BitsBrokeInterval>0</BitsBrokeInterval>\1', s, count=1, flags=re.S)
    assert n == 1, 'ONI K800 link settings'
    open(OUT + '/HMI/System/ConnectInfo.cfg', 'w', encoding='utf-8', newline='').write(s)

def build_reag_ask():
    w = Win()
    bg(w, 10, 8, 380, 56)
    field(w, 12, 10, 376, 26, UI + U_RQ, 40, 14, plate=False)
    field(w, 12, 36, 376, 26, UI + U_RQ + 40, 40, 14, plate=False)
    button(w, 10, 72, 122, 44, 'Да', cmd(84) + [a_window(WIN_MAIN), a_window(WIN_RASK, 'Close')], 15)
    button(w, 139, 72, 122, 44, 'Нет', [a_window(WIN_MAIN), a_window(WIN_RASK, 'Close')], 15)
    button(w, 268, 72, 122, 44, 'Отмена', [a_window(WIN_RASK, 'Close')], 15)
    return window_xml(WIN_RASK, 80, 'Записать реагенты?', w, 400, 128, popup=True, bg='#FFF6F6FA')

if __name__ == '__main__':
    os.makedirs(OUT + '/HMI/Frame/Basic', exist_ok=True)
    for uid, fn in [(WIN_LIST, build_list), (WIN_ED, build_editor), (WIN_ASK, build_ask), (WIN_STEP, build_step), (WIN_ANALYSIS, build_analysis), (WIN_CHOOSE, build_chooser), (WIN_ABORT, build_abort), (WIN_DEV, build_dev),
                    (WIN_REAG, build_reagents), (WIN_RASK, build_reag_ask),
                    (WIN_SET, build_settings), (WIN_PAR, build_params), (WIN_PAR2, build_params2), (WIN_PASK, build_par_ask),
                    (WIN_OBJ, build_object), (WIN_OASK, build_obj_ask), (WIN_USERS, build_users), (WIN_LOGIN, build_login),
                    (WIN_ALGO, build_algorithms), (WIN_JOURNAL, build_journal)]:
        open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, uid), 'w', encoding='utf-8', newline='').write(fn())
    print('\n'.join(FIT_LOG))
    print('ok')

# ---------------------------------------------------------------- macros
def macro_addr(idx, name, abbr, main, reg, dev=LOCAL, devname='LOCAL: [внутренняя память]', station=False):
    st = '<StationNO>1</StationNO>' if station else ''
    return ('<MacroAddressInfo><AddressIndex>%d</AddressIndex><AddressType>Word</AddressType><BitAddress><Abbreviation>LB0</Abbreviation>'
            '<AddressLabelIsVisible>true</AddressLabelIsVisible><DataTypeIsVisible>true</DataTypeIsVisible><DeviceAndAbbreviation>LOCAL: [внутренняя память]:LB0</DeviceAndAbbreviation>'
            '<DeviceId>%s</DeviceId><Id>%s</Id><RegisterId>254</RegisterId><SpeedIsVisible>true</SpeedIsVisible><SysRegIsEnabled>true</SysRegIsEnabled>'
            '<SysRegIsVisible>true</SysRegIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount>'
            '<WordCountIsVisible>true</WordCountIsVisible><Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></BitAddress>'
            '<Name>%s</Name><ReferenceCount>1</ReferenceCount><WordAddress><Abbreviation>%s</Abbreviation><AddressLabelIsVisible>true</AddressLabelIsVisible>'
            '<AddressType>Word</AddressType><DeviceAndAbbreviation>%s:%s</DeviceAndAbbreviation><DeviceId>%s</DeviceId><Id>%s</Id><MainAddress>%d</MainAddress>'
            '<RegisterId>%d</RegisterId><SpeedIsVisible>true</SpeedIsVisible>%s<SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible>'
            '<UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount><WordCountIsVisible>true</WordCountIsVisible>'
            '<Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></WordAddress></MacroAddressInfo>') % (
        idx, LOCAL, uuid.uuid4(), name, abbr, devname, abbr, dev, uuid.uuid4(), main, reg, st)

def macro_addr_bit(idx, name, abbr, main, reg):
    """bit address of a macro (AddressType Bit; the word part stays a dummy LW0) — 18.11, SRB32"""
    return ('<MacroAddressInfo><AddressIndex>%d</AddressIndex><AddressType>Bit</AddressType><BitAddress><Abbreviation>%s</Abbreviation>'
            '<AddressLabelIsVisible>true</AddressLabelIsVisible><DataTypeIsVisible>true</DataTypeIsVisible><DeviceAndAbbreviation>LOCAL: [внутренняя память]:%s</DeviceAndAbbreviation>'
            '<DeviceId>%s</DeviceId><Id>%s</Id><MainAddress>%d</MainAddress><RegisterId>%d</RegisterId><SpeedIsVisible>true</SpeedIsVisible><SysRegIsEnabled>true</SysRegIsEnabled>'
            '<SysRegIsVisible>true</SysRegIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount>'
            '<WordCountIsVisible>true</WordCountIsVisible><Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></BitAddress>'
            '<Name>%s</Name><ReferenceCount>1</ReferenceCount><WordAddress><Abbreviation>LW0</Abbreviation><AddressLabelIsVisible>true</AddressLabelIsVisible>'
            '<AddressType>Word</AddressType><DeviceAndAbbreviation>LOCAL: [внутренняя память]:LW0</DeviceAndAbbreviation><DeviceId>%s</DeviceId><Id>%s</Id>'
            '<RegisterId>%d</RegisterId><SpeedIsVisible>true</SpeedIsVisible><SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible>'
            '<UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount><WordCountIsVisible>true</WordCountIsVisible>'
            '<Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></WordAddress></MacroAddressInfo>') % (
        idx, abbr, abbr, LOCAL, uuid.uuid4(), main, reg, name, LOCAL, uuid.uuid4(), RID_LW)

def macro_cfg(uid, name, src, addrs):
    code = esc(src.replace('\r\n', '\n')).replace('\n', '&#xD;\n')
    return ('<MacroInfo xmlns="http://schemas.flexem.com/fs/model/1" xmlns:i="http://www.w3.org/2001/XMLSchema-instance">'
            '<AddressCollection>%s</AddressCollection><Description/><Name>%s</Name><NameWithSuffix>%s.c</NameWithSuffix>'
            '<NeedRebuild>true</NeedRebuild><SourceCode>%s</SourceCode><UniqueId>%s</UniqueId><Version>1</Version></MacroInfo>') % (
        ''.join(addrs), name, name, code, uid)

def build_macros():
    sys.path.insert(0, os.path.dirname(__file__))
    import build_macro
    table = {
        'ui': ('LW3000', 3000, RID_LW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'st': ('RW2000', 2000, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'stm': ('RW1990', 1990, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'rn': ('RW1000', 1000, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'rl': ('RW1300', 1300, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'ur': ('RW1450', 1450, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),     # свой список пользователей и ролей
        'unm': ('SRW400', 400, RID_SRW, LOCAL, 'LOCAL: [внутренняя память]', False),    # имя в окнах добавления / удаления / роли
        'urt': ('SRW423', 423, RID_SRW, LOCAL, 'LOCAL: [внутренняя память]', False),    # права нового пользователя, старшее слово: бит 15 = право 32 (Admin)
        'sinf': ('SRW70', 70, RID_SRW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'sadd': ('SRB32', 32, 257, LOCAL, 'LOCAL: [внутренняя память]', False),
        'srst': ('SRB35', 35, 257, LOCAL, 'LOCAL: [внутренняя память]', False),          # бит «восстановить пользователей проекта»
        'urv': ('RW1449', 1449, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),     # версия пользователей проекта, восстановленных на панели          # бит «добавить пользователя» (2-й шаг смены роли)     # код системного сообщения (3 = успешно)     # пункты списков реагентов окон «Ванночка N»
        'rkbuf': ('LW9210', 9210, RID_LW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'rkidx': ('LW9201', 9201, RID_LW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'dev': ('4X50000', 50000, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'reag': ('4X40300', 40300, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'bath': ('4X40200', 40200, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),   # ID реагента в ванночке 1..17
        'par': ('4X40000', 40000, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),    # Настройки / Параметры: offset = register - 40000
        'pos': ('3X30110', 30110, RID_3X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),    # текущие X, Y, Z манипулятора
        'mv': ('4X41001', 41001, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),     # перемещение (абсолют): X, Y, Z, команда 41004
        'verr': ('3X30340', 30340, RID_3X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),    # ошибка проверки: протокол, шаг, поле
        'rk1': ('3X30300', 30300, RID_3X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),     # штатив 1: состояние .. статус START (10 слов)
        'btc': ('4X41121', 41121, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),  
        'rkc': ('4X41091', 41091, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),     # загрузка/выгрузка штатива 41091..41112 (смещения)
        'rk2': ('3X30316', 30316, RID_3X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),     # штатив 2
        'clk': ('SRW0', 0, RID_SRW, LOCAL, 'LOCAL: [внутренняя память]', False),
        'usr': ('SRW434', 434, RID_SRW, LOCAL, 'LOCAL: [внутренняя память]', False),       # имя вошедшего пользователя (8 слов)          # часы панели: год, месяц, день, час, минута
        'lg': ('RW6000', 6000, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),       # журнал: 100 записей по 32 слова
        'sj': ('RW13000', 13000, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),       # сервисный журнал: 100 записей по 32 слова
        'sjh': ('RW12990', 12990, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),     # его заголовок: признак, голова, число, последние ошибки команд
        'lgh': ('RW1992', 1992, RID_RW, LOCAL, 'LOCAL: [внутренняя память]', False),      # журнал: заголовок (признак, голова, число, штативы)
        # ---- controller command registers (Modbus map, 4x41021..41082) ----
        'pv_n': ('4X41021', 41021, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'pv_cmd': ('4X41022', 41022, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'ps_cmd': ('4X41030', 41030, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'pr_cmd': ('4X41040', 41040, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'an1_proto': ('4X41051', 41051, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'an1_cmd': ('4X41052', 41052, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'an2_proto': ('4X41061', 41061, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'an2_cmd': ('4X41062', 41062, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'rs_rack': ('4X41071', 41071, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'rs_cmd': ('4X41072', 41072, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'cn_rack': ('4X41081', 41081, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
        'cn_cmd': ('4X41082', 41082, RID_4X, DEV, 'Device2:[МестныеCOM4:ONI K800]', True),
    }
    order = ['ui', 'st', 'stm', 'rn', 'rl', 'ur', 'unm', 'urt', 'sinf', 'sadd', 'srst', 'urv', 'rkbuf', 'rkidx', 'clk', 'usr', 'lg', 'lgh', 'sj', 'sjh', 'dev', 'reag', 'bath', 'par', 'pos', 'mv', 'rk1', 'rk2', 'verr', 'rkc', 'btc', 'pv_n', 'pv_cmd', 'ps_cmd', 'pr_cmd',
             'an1_proto', 'an1_cmd', 'an2_proto', 'an2_cmd', 'rs_rack', 'rs_cmd', 'cn_rack', 'cn_cmd']
    os.makedirs(OUT + '/HMI/Macro', exist_ok=True)
    for uid, name, dev in [(MACRO, 'pr_main', False), (MACRO_DEV, 'pr_dev', True)]:
        src = build_macro.source(dev)
        used = set(re.findall(r'@(\w+)@', src))
        assert used <= set(table), used
        if not dev:
            assert all(table[k][3] == LOCAL for k in used), 'pr_main must not use controller addresses'
        addrs = []
        for k in [k for k in order if k in used]:
            abbr, main, reg, devid, dn, stn = table[k]
            if reg == 257:      # SRB: bit
                addrs.append(macro_addr_bit(len(addrs) + 1, k, abbr, main, reg))
            else:
                addrs.append(macro_addr(len(addrs) + 1, k, abbr, main, reg, devid, dn, stn))
        open('%s/HMI/Macro/%s.cfg' % (OUT, uid), 'w', encoding='utf-8', newline='').write(macro_cfg(uid, name, src, addrs))
    # patch rk_key / rk_bs: allow rk_idx == 100 (protocol name, buffer only)
    for f in ['a1f0c2d3-0002-4a5b-8c6d-7e8f9a0b1c2d.cfg', 'a1f0c2d3-0003-4a5b-8c6d-7e8f9a0b1c2d.cfg']:
        s = open(SRC + '/Macro/' + f, encoding='utf-8-sig').read()
        if 'idx != 100' in s:          # already patched
            continue
        a = 'if (idx &lt; 1 || idx &gt; 7'
        assert a in s
        s = s.replace(a, 'if (((idx &lt; 1 || idx &gt; 7) &amp;&amp; idx != 100)')
        b = 'SetMem(buf, @rk_names@, (idx - 1) * 16, 32);'
        assert s.count(b) == 1
        s = s.replace(b, 'if (idx &lt;= 7)&#xD;\n        ' + b)
        if '<NeedRebuild>' not in s:
            s = s.replace('<SourceCode>', '<NeedRebuild>true</NeedRebuild><SourceCode>')
        open('%s/HMI/Macro/%s' % (OUT, f), 'w', encoding='utf-8', newline='').write(s)


def patch_main_menu():
    """menu buttons 'Протоколы', 'Анализ', 'Реагенты': run the macro (cmd) before switching window; idempotent"""
    s = open(SRC + '/Frame/Basic/%s.wcfg' % WIN_MAIN, encoding='utf-8-sig').read()
    for wid, code in [(WIN_LIST, 1), (WIN_ANALYSIS, 60), (WIN_REAG, 80), (WIN_JOURNAL, 120)]:
        bare = '<ActionList>%s</ActionList>' % a_window(wid)
        mid = MACRO_DEV if code in DEV_CODES else MACRO
        if bare in s:
            s = s.replace(bare, '<ActionList>%s%s%s</ActionList>' % (a_word(UI, code), a_macro(mid), a_window(wid)), 1)
        else:
            m = [x for x in re.findall(r'<ActionList>(.*?)</ActionList>', s, re.S) if wid in x]
            assert len(m) == 1 and (MACRO in m[0] or MACRO_DEV in m[0]), 'menu button for %s not found' % wid
            s = s.replace(m[0], m[0].replace(MACRO, mid).replace(MACRO_DEV, mid), 1)
    s = main_menu_status(s)
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_MAIN), 'w', encoding='utf-8', newline='').write(s)

GEN_MARK = '<Comment>gen:status</Comment>'     # elements added by the generator (removed and re-added on every build)
# FStudio-made elements of the main menu, found by their text -> new position (X, Y, W, H)
MAIN_LAYOUT = {'Пользователь:': (3, 0, 54, 28), 'Главное меню': (206, 0, 112, 28),
               'Выйти': (322, 2, 58, 25), 'Выключить': (384, 2, 91, 25),
               'Реагенты': (5, 31, 152, 92), 'Ванночки': (162, 31, 152, 92), 'Протоколы': (319, 31, 156, 92),
               'Анализ': (5, 126, 152, 92), 'Журнал': (162, 126, 152, 92), 'Сервисный режим': (319, 126, 156, 92)}

MAIN_USER_LABEL = 'Польз.:'

def elements(s):
    body = s[s.index('<Graphicses>') + 12: s.rindex('</Graphicses>')]
    out, depth, start = [], 0, None
    for m in re.finditer(r'<GraphicsBase i:type="\w+">|</GraphicsBase>', body):
        if m.group(0)[1] == '/':
            depth -= 1
            if depth == 0: out.append(body[start:m.end()])
        else:
            if depth == 0: start = m.start()
            depth += 1
    return out

def main_menu_status(s):
    """main menu: smaller section buttons, user / exit / power-off in the header, status bar (as on B_6) at the bottom"""
    els = [e for e in elements(s) if GEN_MARK not in e]
    found = set()
    for i, e in enumerate(els):
        t = re.search(r'<(?:Text|LabelContent)>([^<&]+)', e)
        key = t.group(1).strip() if t else None
        if key == MAIN_USER_LABEL: key = 'Пользователь:'     # renamed by an earlier build
        if key in MAIN_LAYOUT:
            assert key not in found, key
            found.add(key)
            els[i] = set_pos(e, *MAIN_LAYOUT[key])
            # a trailing line break ("Главное меню&#xD;\n") makes a 2-line label that does not fit the 28 px header
            els[i] = re.sub(r'(<LabelContent>[^<]*?)\s*(?:&#xD;\s*)+</LabelContent>', r'\1</LabelContent>', els[i])
            if key == 'Главное меню':
                els[i] = font_size(els[i], 12)
            if key == 'Пользователь:':    # the full word did not fit the header in the simulator
                els[i] = font_size(els[i].replace('Пользователь:', MAIN_USER_LABEL), 11)
            if key == 'Выйти':      # log out (SRB31) and go to the login window
                els[i] = re.sub(r'<ActionList>.*?</ActionList>', lambda m: '<ActionList>%s%s</ActionList>' % (a_sysbit(31), a_window(WIN_LOGIN)), els[i], count=1, flags=re.S)
    assert found == set(MAIN_LAYOUT), set(MAIN_LAYOUT) - found
    w = Win()
    w.z = max(int(z) for z in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))) + 1
    w.cid = {'text': 300, 'numchar': 300, 'switch': 300, 'rect': 300}     # well away from FStudio's ComponentIds
    status_bar(w, 222, 248)
    chardisp(w, 58, 3, 146, 24, 434, 30, 11, reg=RID_SRW, fill=False, bytes1=True)   # SRW434: current user name
    added = [x.replace('<Comment/>', GEN_MARK, 1) for x in w.items]
    assert all(GEN_MARK in x for x in added)
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a] + ''.join(els + added) + s[b:]

if __name__ == '__main__':
    build_macros()
    patch_main_menu()
    print('macros ok')

# ---------------------------------------------------------------- reagent windows: ID label, back -> refresh B_3

def devnuminput(win, X, Y, w, h, addr, lo, hi, digits=5, size=16):
    """FStudio-made UInt16 input on the controller (window 'Ванночка 5 (Сервис)'), address 4X<addr>"""
    x = tpl('t_numin_dev.xml')
    x = set_pos(x, X, Y, w, h)
    x = re.sub(r'(<MaxLimit><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+(</Constant>)', lambda m: m.group(1) + str(hi) + m.group(2), x)
    x = re.sub(r'(<MinLimit><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">)\d+(</Constant>)', lambda m: m.group(1) + str(lo) + m.group(2), x)
    x = re.sub(r'<IntegerValue>\d+</IntegerValue>', '<IntegerValue>%d</IntegerValue>' % digits, x)
    x = re.sub(r'(<Raw><AddressWidth>Word</AddressWidth><DeviceId>%s</DeviceId><MainAddress>)\d+' % DEV, lambda m: m.group(1) + str(addr), x)
    x = font_size(x, size)
    assert x.count('<MainAddress>%d</MainAddress>' % addr) == 1 and '<DataType>UInt16</DataType>' in x and '<StationNo>1</StationNo>' in x
    win.add(x, 'numchar')

def patch_reagent_windows():
    os.makedirs(OUT + '/HMI/Frame/Basic', exist_ok=True)
    for pos, wid in REAGENT_WINDOWS.items():
        f = SRC + '/Frame/Basic/%s.wcfg' % wid
        s = open(f, encoding='utf-8-sig').read()
        if 'ID реагента' not in s:
            w = Win()
            w.z = max(int(z) for z in re.findall(r'<ZIndex>(\d+)</ZIndex>', s)) + 1
            w.cid = {'text': 100 + 2 * pos, 'numchar': 100 + 2 * pos}     # ComponentIds well away from the existing ones
            static_text(w, 0, 158, 210, 30, 'ID реагента', 16, align='Left')
            static_text(w, 220, 152, 120, 40, str(pos), 18, border=True)
            static_text(w, 0, 198, 470, 24, 'Назначается автоматически (0 — если название пустое).', 11, align='Left')
            k = s.rfind('</Graphicses>')
            s = s[:k] + ''.join(w.items) + s[k:]
        # "Назад" -> B_3: refresh the page (cmd 81, pr_main) before switching
        bare = '<ActionList>%s</ActionList>' % a_window(WIN_REAG)
        if bare in s:
            s = s.replace(bare, '<ActionList>%s%s</ActionList>' % (''.join(cmd(81)), a_window(WIN_REAG)), 1)
        assert s.count(a_word(UI, 81)) == 1, 'back button of reagent window %d' % pos
        s = s.replace('Назначается автоматически (0 — если название пустое).',
                      'ID = номер позиции. В прибор — кнопкой «Установить».')
        open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, wid), 'w', encoding='utf-8', newline='').write(s)
        print('reagent window', pos, 'patched')

# ---------------------------------------------------------------- B_4 «Ванночки» (FStudio-made): clean-up
WIN_BATHS = '4a0ef609-066e-4556-ad67-54f50416fa9d'      # B_4 Ванночки (FStudio-made, now generated)
WIN_MANIP = 'caf64584-0932-46a4-8d31-64774ee6a129'      # B_71 Манипулятор (FStudio-made)
BATH_WINDOWS = ['7967f07a-bbed-4f17-bfc4-7b0ab221189c', 'f86d614f-d20f-4281-8d4c-6d3bb98b37db', '298dc2fc-8bd5-4489-a60e-362264d558b5',
                '88d1f9bb-7bb5-4080-a16d-564c66ff68a6', '3edb9497-faaa-46dd-8afb-e96d5113ad62', '0b7cb409-a6de-4289-bb39-f40dd0730b88',
                'e2f642da-a593-4a29-bec0-7b70870dca81', 'f0650c2d-1327-4c14-baae-1679251da848', '0d08b51b-13e7-4da5-acb0-bf11e31e7043',
                '7157fa7a-0373-4a92-be1d-72e381229a50', '4792e0ea-1989-4211-a65d-e7631d91e3d0', 'ff2dbb2d-a05f-4601-b27c-c08e03bf576a',
                '5ebbca0a-e093-41a2-90e0-e218c309fc25', 'c9731125-1cd5-405a-bdda-95210870a353', 'b9a1b18b-9234-4a46-9589-342b9d6686a5',
                '8fc9a2b6-a2f0-4efe-a00b-d8f7ab8572de', '21e6e240-7de7-4195-b658-227ffda6610c']   # «Ванночка 1..17» (FStudio-made)
L_FREE, L_TAKEN = ('#FFEDEDED', '#FF808080'), ('#FF2050C0', '#FFFFFFFF')

def bath_legend(w, y):
    """colour chips of the bath states"""
    cw = 470 // len(BATH_STATES)
    for i, (fill, t) in enumerate(BATH_STATES):
        bg(w, 5 + i * cw + 1, y, cw - 2, 20, fill=fill, line='#FF909090')
        static_text(w, 5 + i * cw + 1, y, cw - 2, 20, t, 10)

TILE_H = 60              # bath tile: number 22 + ID 19 + busy 19
TILE_HL = 71             # with the liquid sensor (B_4): number 20 + ID 17 + busy 17 + liquid 17
L_DRY, L_WET = ('#FFEDEDED', '#FF808080'), ('#FFCCE6FF', '#FF0050A0')

def bath_tile(w, X, Y, cw, n, actions, num_size=14, liquid=False):
    """bath n: number on the state colour, reagent ID (4x40200+n), strip «свободна / занята» (0x10+n),
    liquid: strip «нет жидк. / жидкость» (1x10040+n, датчик наличия жидкости); all one button"""
    r0, r = (20, 17) if liquid else (22, 19)
    bath_cell(w, X, Y, cw, r0, n, num_size)
    bg(w, X, Y + r0, cw, r, fill='#FFFFFFFF', line='#FFB0B0B0')
    static_text(w, X + 2, Y + r0, 22, r, 'ID', 10, align='Left')
    numdisp(w, X + 24, Y + r0, cw - 26, r, 40200 + n - 1, RID_4X, digits=3, size=11, align='Left')
    lamp(w, X, Y + r0 + r, cw, r, 10 + n - 1, RID_0X, ('свободна', 'занята'), L_FREE, L_TAKEN, size=9)
    if liquid:
        lamp(w, X, Y + r0 + 2 * r, cw, r, 10040 + n - 1, RID_1X, ('нет жидк.', 'жидкость'), L_DRY, L_WET, size=9)
    button(w, X, Y, cw, r0 + (3 if liquid else 2) * r, '', actions, transparent=True)

def name_tile(w, X, Y, cw, lines, fill, actions, size=11):
    """plain tile with 1-2 lines of text, one button"""
    bg(w, X, Y, cw, TILE_H, fill=fill)
    for i, t in enumerate(lines):
        static_text(w, X, Y + (TILE_H - 20 * len(lines)) // 2 + 20 * i, cw, 20, t, size)
    button(w, X, Y, cw, TILE_H, '', actions, transparent=True)

def build_baths():
    """B_4 «Ванночки»: 17 baths with the liquid sensors (tap = window «Ванночка N»), manipulator, colour legend"""
    w = Win()
    static_text(w, 5, 0, 200, 30, 'Ванночки', 16, align='Left')
    button(w, 366, 0, 109, 30, 'Гл. меню', [a_window(WIN_MAIN)], 14)
    cw, gap = 76, 2
    for k in range(NBATH + 1):
        X, Y = 5 + (k % 6) * (cw + gap), 33 + (k // 6) * (TILE_HL + 1)
        if k < NBATH:
            bath_tile(w, X, Y, cw, k + 1, [a_window(BATH_WINDOWS[k])], liquid=True)
        else:                       # «манипулятор занят» 0x40 is not in the firmware (Modbus map) - no lamp
            bg(w, X, Y, cw, TILE_HL, fill='#FFDDE6F5')
            for i, t in enumerate(['Манипу-', 'лятор']):
                static_text(w, X, Y + (TILE_HL - 40) // 2 + 20 * i, cw, 20, t, 12)
            button(w, X, Y, cw, TILE_HL, '', [a_window(WIN_MANIP)], transparent=True)
    bath_legend(w, 33 + 3 * (TILE_HL + 1) + 2)      # no hint line: the tiles are taller
    return window_xml(WIN_BATHS, 4, 'Ванночки', w)

def build_blocks():
    """B_10 «Ванночки и блоки» (service): 17 baths, racks, dryer, washer; tap = object window B_82"""
    w = Win()
    static_text(w, 5, 0, 260, 30, 'Ванночки и блоки', 16, align='Left')
    button(w, 366, 0, 109, 30, 'Назад', [a_window(WIN_SERV)], 14)
    cw, gap = 64, 3
    for k in range(21):
        if k in (15, 16): continue  # retired baths; preserve block indices
        X, Y = 5 + (k % 7) * (cw + gap), 33 + (k // 7) * (TILE_H + 1)
        if k < NBATH:
            bath_tile(w, X, Y, cw, k + 1, obj_actions(k))
        elif k < 19:                # rack: 1x10020 / 1x10021 «на месте»
            bg(w, X, Y, cw, 41, fill='#FFFFF2B8')
            static_text(w, X, Y + 1, cw, 20, 'Штатив', 11)
            static_text(w, X, Y + 20, cw, 20, str(k - 16), 12)
            lamp(w, X, Y + 41, cw, 19, 10020 + k - 17, RID_1X, ('нет', 'на месте'), L_FREE, L_OK, size=9)
            button(w, X, Y, cw, TILE_H, '', obj_actions(k), transparent=True)
        else:
            name_tile(w, X, Y, cw, [['Сушилка'], ['Промыв-', 'ка']][k - 19], ['#FFFFD0C8', '#FFD0D8FF'][k - 19], obj_actions(k), 11)
    bath_legend(w, 218)
    static_text(w, 5, 244, 470, 26, 'Нажмите на объект — координаты и манипулятор', 11, align='Left')
    return window_xml(WIN_BLOCKS, 10, 'Ванночки блоки(Сервис)', w)

def patch_baths():
    """the window held every element three times on top of each other (copy-paste): keep the topmost copy;
    bath 9 'занята' read 0x10 (bath 1) instead of 0x18. Idempotent."""
    s = open(SRC + '/Frame/Basic/%s.wcfg' % WIN_BATHS, encoding='utf-8-sig').read()
    els = elements(s)
    def sig(e):
        e = re.sub(r'<(UniqueId|ZIndex|ComponentId)>[^<]*</\1>', '', e)
        e = re.sub(r'<Id>' + GUID.pattern + r'</Id>', '<Id/>', e)
        return re.sub(r'<Position>.*?</Position>', '', e, count=1, flags=re.S)
    def xy(e):
        m = re.search(r'<Position><Height>[\d.]+</Height>.*?<Width>[\d.]+</Width>(?:<X>([\d.]+)</X>)?(?:<Y>([\d.]+)</Y>)?', e, re.S)
        return float(m.group(1) or 0), float(m.group(2) or 0)
    z = lambda e: int(re.search(r'<ZIndex>(\d+)</ZIndex>', e).group(1))
    keep = []
    for e in els:       # drop e if an identical element lies above it (higher Z) within 6 px
        if not any(sig(o) == sig(e) and z(o) > z(e) and abs(xy(o)[0] - xy(e)[0]) <= 6 and abs(xy(o)[1] - xy(e)[1]) <= 6 for o in els):
            keep.append(e)
    busy = '<AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId><MainAddress>%%d</MainAddress><RegisterId>0</RegisterId>' % DEV
    for i, e in enumerate(keep):    # bath 9 is the 2nd cell of the 2nd row (X 73, Y 141)
        if busy % 10 in e and xy(e) == (73, 141):
            keep[i] = e.replace(busy % 10, busy % 18)
    allx = ''.join(keep)
    for n in range(NBATH):
        assert allx.count(busy % (10 + n)) == 1, 'bath %d busy indicator' % (n + 1)
        assert allx.count('<MainAddress>%d</MainAddress><RegisterId>%d</RegisterId>' % (30200 + n, RID_3X)) == 1, 'bath %d state' % (n + 1)
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_BATHS), 'w', encoding='utf-8', newline='').write(s[:a] + allx + s[b:])
    print('Ванночки: elements %d -> %d' % (len(els), len(keep)))

# ---------------------------------------------------------------- flood banner on every page
FLOOD_MARK = '<Comment>gen:flood</Comment>'
FLOOD_BIT = 10030          # 1x10030 протечка в прибор (1 = вода; полярность как у лампы «Затопление» в STATUS_ROW1)

def flood_banner(X=0, Y=105, w=480, h=56):
    """red bar «ЗАТОПЛЕНИЕ ПРИБОРА!» above all elements of a window; shown only while the flood bit is 1
    (display condition bit logic)"""
    x = set_pos(T_LAMP, X, Y, w, h)
    x = graph(x, GR_RECT)
    x = dev_addr(x, (10033, RID_1X), (FLOOD_BIT, RID_1X, DEV))
    # both states the same (a transparent state 0 left the bar without fill; the display condition hides it):
    # white text on a red plate, no border (the look of e2370a6 the user chose; 14dd6dc had a red border)
    x = subst(x, '<BackgroundFillColor>#FFFF0000</BackgroundFillColor>', ['<BackgroundFillColor>#FFD00000</BackgroundFillColor>'])
    x = subst(x, '<BackgroundFillColor>#FF00FF00</BackgroundFillColor>', ['<BackgroundFillColor>#FFD00000</BackgroundFillColor>'])
    x = subst(x, '<FontColor>#FF000000</FontColor>', ['<FontColor>#FFFFFFFF</FontColor>', '<FontColor>#FFFFFFFF</FontColor>'])
    x = subst(x, '<Text/>', ['<Text>%s</Text>' % esc('ПРОТЕЧКА В ПРИБОРЕ!')] * 2)
    x = font_size(x, 26)
    x = subst(x, '<Settings><ConditionControl/></Settings>', [flood_cond()])
    return x.replace('<Comment/>', FLOOD_MARK, 1)

def flood_cond():
    """display condition: the flood bit is On"""
    addr = ('<Address><CharInputAddressLength/><DataType>UInt16</DataType><Raw><AddressWidth>Bit</AddressWidth><DeviceId>%s</DeviceId>'
            '<MainAddress>%d</MainAddress><RegisterId>%d</RegisterId><StationNo>1</StationNo><NewSubAddressIndexType>Constant</NewSubAddressIndexType>'
            '<Version>4</Version><Length>1</Length></Raw><RecipeAddress/><RecipePath/><Speed>Normal</Speed><UnionKey/><AddressLength>1</AddressLength>'
            '<Version>5</Version><OccupiedWord>1</OccupiedWord></Address>') % (DEV, FLOOD_BIT, RID_1X)
    cond = ('<Settings><ConditionControl><EffectiveCondition><IsLogicControl>true</IsLogicControl><LogicControlCondition>'
            '<LogicConditionItems><LogicConditionItem><BitLogic>%s<BitStatus>On</BitStatus></BitLogic><LogicCondition>Bit</LogicCondition>'
            '</LogicConditionItem></LogicConditionItems></LogicControlCondition>'
            '</EffectiveCondition><EffectiveType>Condition</EffectiveType></ConditionControl></Settings>') % addr
    return cond

FLOOD_MUTE_BUTTON = False  # off: with the button (0c6b3d1) the panel went into a reboot loop (30.10), cause not found
SRB_ALARM_OFF = 15         # SRB15 = 1: the panel stops the alarm buzzer (SysRegs.CFG)

def flood_mute_button(X=140, Y=165, w=200, h=40):
    """«Выключить звук» under the flood bar, shown with it: SRB15 := 1 (the alarm buzzer of the flood alarm stops)"""
    x = set_pos(T_BTN, X, Y, w, h)
    x = x.replace('<Text>Старт</Text>', '<Text>%s</Text>' % esc('Выключить звук'))
    x = font_size(x, fit('Выключить звук', 14, w))
    x = x.replace('<IconKey>Icon.FlexemStudio.WordSetup</IconKey>', '<IconKey>Icon.FlexemStudio.FunKey</IconKey>')
    x = re.sub(r'<ActionList>.*?</ActionList>', '<ActionList>%s</ActionList>' % a_sysbit(SRB_ALARM_OFF), x, flags=re.S)
    x = subst(x, '<Settings><ConditionControl/></Settings>', [flood_cond()])
    return x.replace('<Comment/>', FLOOD_MARK, 1)

def add_flood_banner():
    """every full-size page (not popups, keyboards, system windows): the banner with the highest Z; idempotent"""
    n = 0
    for src in sorted(glob.glob(SRC + '/Frame/Basic/*.wcfg')):
        name = os.path.basename(src)
        out = '%s/HMI/Frame/Basic/%s' % (OUT, name)
        s = open(out if os.path.exists(out) else src, encoding='utf-8-sig').read()
        if '<IsPopup>true</IsPopup>' in s or '<Width>480</Width><WindowBackground>' not in s:
            continue
        a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
        els = [e for e in elements(s) if FLOOD_MARK not in e]
        z = max([int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))] or [0]) + 1
        cid = max([int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))] or [0]) + 1
        new = ''
        for i, x in enumerate((flood_banner(),) + ((flood_mute_button(),) if FLOOD_MUTE_BUTTON else ())):
            x = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + i), x, count=1)
            x = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % (cid + i), x, count=1)
            new += fresh_ids(x)
        open(out, 'w', encoding='utf-8', newline='').write(s[:a] + ''.join(els) + new + s[b:])
        n += 1
    print('flood banner: %d pages' % n)

WIN_LIQUID = '47eb659b-9ccf-42d0-8703-d86952fa98bb'    # «Датчики наличия жидкости» (Сервис -> Датчики), FStudio-made

def patch_liquid_sensors():
    """bath 2 lamp read coil 0x10041 (not in the device -> Communication error) instead of input 1x10041; idempotent"""
    src = '%s/Frame/Basic/%s.wcfg' % (SRC, WIN_LIQUID)
    s = open(src, encoding='utf-8-sig').read()
    s = s.replace('<MainAddress>10041</MainAddress><RegisterId>0</RegisterId>', '<MainAddress>10041</MainAddress><RegisterId>%d</RegisterId>' % RID_1X)
    assert '<MainAddress>10041</MainAddress><RegisterId>%d</RegisterId>' % RID_1X in s
    open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, WIN_LIQUID), 'w', encoding='utf-8', newline='').write(s)

if __name__ == '__main__':
    patch_liquid_sensors()
    patch_reagent_windows()
    patch_service_menu()
    patch_user_windows()
    patch_global_config()
    patch_control_menu()
    patch_devices()
    patch_connect()
    for uid, fn in [(WIN_BATHS, build_baths), (WIN_BLOCKS, build_blocks)]:
        open('%s/HMI/Frame/Basic/%s.wcfg' % (OUT, uid), 'w', encoding='utf-8', newline='').write(fn())
    add_flood_banner()
