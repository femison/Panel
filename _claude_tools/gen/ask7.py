"""7" panel: exit dialogs B_75 (protocol), B_80 (reagents), B_81 (settings / parameters), B_83 (coordinates) (13.11).

The user pressed «Нет» on «Изменений нет. Выйти в главное меню?» and the panel left the page: «Нет» there means «exit
without saving». Now the macro puts 1 / 0 into LW7944 (U_QCH, pr_main.c.in) when it builds the dialog text:
- changes (bit 0 = 1): «Да» / «Нет» («Отмена» removed 13.11 at the user's request);
- no changes (bit 0 = 0): «Выйти» (actions of «Нет») and «Остаться» (actions of «Отмена»).
Visibility condition FStudio «word LW7944, bit 0 = On / Off» (ConditionModel Word + BitOffset, as the alternating
alarm strips gen:flood). New buttons marked gen:ask, the old three get the condition. Running it again gives the same.
Source is the project (HMI/); result in out/ (cleared first), then build_macros + install.py."""
import os, re, sys, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
POPUPS = ['7e2b9c41-5a1d-4f3e-9b%d-0c1d2e3f4a%d' % (n, n) for n in (75, 80, 81, 83)]
LOCAL = 'a182eddc-9da2-47b2-8801-49fc23afb14e'
LW = 3000 + 4944                                       # U_QCH
MARK = '<Comment>gen:ask</Comment>'

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def addr_empty(tag, kind):
    return ('<%s><Abbreviation/><AddressLabelIsVisible>true</AddressLabelIsVisible><AddressType>%s</AddressType>'
            '<DataTypeIsVisible>true</DataTypeIsVisible><DeviceAndAbbreviation/><Id>%s</Id><SpeedIsVisible>true</SpeedIsVisible>'
            '<SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible><UseAddressReferenceIsVisible>true'
            '</UseAddressReferenceIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCountIsVisible>true'
            '</WordCountIsVisible><Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></%s>') % (
        tag, kind, uuid.uuid4(), tag)

def value(tag):
    return ('<%s><Constant>1</Constant><Enable>true</Enable><Type>Constant</Type>%s</%s>' %
            (tag, addr_empty('Variable', 'Word'), tag))

def visibility(on):
    """visible while bit 0 of LW7944 is On (on=True) / Off (on=False)"""
    cond = ('<GraphicsVisibilityConditionInfo>%s<BitOffset>0</BitOffset><ConditionModel>Word</ConditionModel>'
            '<ConditionValue>%s%s<ComparatorA>Greater</ComparatorA></ConditionValue><IsConditionOn>%s</IsConditionOn>'
            '<StateConditionTypeDto>Bit</StateConditionTypeDto><WordAddressInfo><Abbreviation>LW%d</Abbreviation>'
            '<AddressLabelIsVisible>true</AddressLabelIsVisible><AddressType>Word</AddressType><DataTypeIsVisible>true</DataTypeIsVisible>'
            '<DeviceAndAbbreviation>LOCAL: [внутренняя память]:LW%d</DeviceAndAbbreviation><DeviceId>%s</DeviceId><Id>%s</Id>'
            '<MainAddress>%d</MainAddress><RegisterId>65791</RegisterId><SpeedIsVisible>true</SpeedIsVisible><SysRegIsEnabled>true'
            '</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible>'
            '<WordCount>1</WordCount><WordCountIsVisible>true</WordCountIsVisible><Version>4</Version><TagName/>'
            '<NewSubAddressIndexType>Constant</NewSubAddressIndexType></WordAddressInfo><Version>3</Version>'
            '</GraphicsVisibilityConditionInfo>') % (addr_empty('BitAddressInfo', 'Bit'), value('AValue'), value('BValue'),
                                                     'true' if on else 'false', LW, LW, LOCAL, uuid.uuid4(), LW)
    return ('<VisibilityInfo><ConditionCollection>%s</ConditionCollection><Enabled>true</Enabled>'
            '<IsControlLogic>true</IsControlLogic></VisibilityInfo>' % cond)

def set_vis(p, on):
    p, n = re.subn(r'<VisibilityInfo>.*?</VisibilityInfo>|<VisibilityInfo/>', lambda m: visibility(on), p, count=1, flags=re.S)
    assert n == 1
    return p

SLOTS, BW, BFONT = (17, 180, 343, 506), 150, 22       # 4 button columns of the 666 px popup

def place(p, X):
    p = re.sub(r'(<Position><Height>[^<]*</Height>.*?<Width>)[^<]*(</Width><X>)[^<]*(</X>)', r'\g<1>%s\g<2>%s\3' % (BW, X), p, count=1)
    return re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % BFONT, p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)
    return re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)

shutil.rmtree(os.path.dirname(os.path.dirname(OUT)), ignore_errors=True)
os.makedirs(OUT)
for uid in POPUPS:
    head, els, tail = elements(open(os.path.join(SRC, uid + '.wcfg'), encoding='utf-8-sig').read())
    # «Отмена» was removed on 13.11 (user); on a second run the «Остаться» made from it is the template
    stay_src = [p for p in els if '<Text>Остаться</Text>' in p]
    els = [p for p in els if MARK not in p]
    btn = {t: i for i, p in enumerate(els) for t in ('Да', 'Нет', 'Отмена') if '<Text>%s</Text>' % t in p}
    assert 'Да' in btn and 'Нет' in btn, (uid, btn)
    if 'Отмена' in btn:
        stay_src = [els[btn['Отмена']].replace('<Text>Отмена</Text>', '<Text>Остаться</Text>')]
    assert stay_src
    # the panel still presses a hidden button under a visible one (13.11: «Остаться» acted as the hidden «Нет»),
    # so the 4 buttons never overlap: «Да» / «Нет» in the middle, «Выйти» / «Остаться» at the sides
    for t, X in (('Да', SLOTS[1]), ('Нет', SLOTS[2])):
        els[btn[t]] = place(set_vis(els[btn[t]], True), X)
    exit_ = place(set_vis(els[btn['Нет']].replace('<Text>Нет</Text>', '<Text>Выйти</Text>'), False), SLOTS[0])
    stay = place(set_vis(stay_src[0], False), SLOTS[3])
    if 'Отмена' in btn:
        del els[btn['Отмена']]
    z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))) + 1
    cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
    els += [fresh(exit_, z, cid), fresh(stay, z + 1, cid + 1)]
    open(os.path.join(OUT, uid + '.wcfg'), 'w', encoding='utf-8', newline='').write(head + ''.join(els) + tail)
    print('%s: Да/Нет when LW%d.0 = 1, Выйти/Остаться when 0' % (uid[-4:], LW))
