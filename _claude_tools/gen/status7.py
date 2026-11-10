"""7" panel (800x480, the windows reworked by hand in FStudio): status bar of the main menu on every page.

- every full-size page B_* gets the two status rows of the main menu (its elements marked gen:status, y 392..480);
  the page content is squeezed vertically into y 0..390 once (Y, Height, MinHeight x K, font sizes x KF);
- «ЗАТОПЛЕНИЕ ПРИБОРА!» (1x10030) and «НАЖАТА КНОПКА АВАРИИ!» (1x10061) are no longer bars in the middle of the
  page: a red strip over the status rows (flood above the emergency one) = a red picture + a white static text, both
  with the FStudio visibility condition «bit On» (VisibilityType Condition, as the system windows 56aeda9c / 2a95a05f).
  An indicator is not used: without a condition it is always drawn, and the display condition (ConditionControl) only
  greys it out (the grey block over the status rows on the panel, 03.11).
The source is the project itself (HMI/); the result goes to out/ (cleared first), install.py copies it.
build.py must NOT be run: it still makes 480x272 windows. Idempotent: a page with gen:status is not squeezed again."""
import os, re, sys, glob, shutil, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out')
MAIN = 'ad16075d-af58-45b3-8b28-deba24a30061'
STATUS_MARK, FLOOD_MARK = '<Comment>gen:status</Comment>', '<Comment>gen:flood</Comment>'
TOP = 390                     # page content goes into y 0..TOP
K, KF = TOP / 480, 0.85       # vertical scale, font scale
STRIP = (0, 392, 800, 88)     # the alarm strip covers both status rows
SYSTEM = {'User privilege', 'Import Recipe', 'Export Recipe', 'Export Project'}   # FStudio pages: alarm strip only

def elements(s):
    a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
    return s[:a], [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p], s[b:]

def num(v):
    return ('%d' % v) if abs(v - round(v)) < 1e-9 else repr(round(v, 6))

def scale(p):
    """squeeze one element into the top part of the page"""
    p = re.sub(r'<(Y|Height|MinHeight)>([\d.]+)</\1>', lambda m: '<%s>%s</%s>' % (m.group(1), num(float(m.group(2)) * K), m.group(1)), p)
    return re.sub(r'<FontSize>(\d+)</FontSize>', lambda m: '<FontSize>%d</FontSize>' % max(8, round(int(m.group(1)) * KF)), p)

def fresh(p, z, cid):
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)   # graphic refs stay
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % z, p, count=1)
    return re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % cid, p, count=1)

PIC_SRC = '04ed0362-b3f6-4dc6-bfa2-38f1e2205d2b'     # «User privilege»: a StaticPictureInfo of FStudio
VIS_SRC = '56aeda9c-79ca-4d1d-993a-49684b69f3ec'     # system window: a static text with a visibility condition
DEV = '65122c5a-7855-4da2-acc8-82a32b927da7'          # ONI K800

LOCAL = 'a182eddc-9da2-47b2-8801-49fc23afb14e'        # panel memory
SRW_SECONDS = 5                                       # SRW5 = clock seconds; bit 0 flips every second

def odd_second():
    """second condition «AND bit 0 of SRW5 = 1» (GraphicsVisibilityConditionInfoDto: ConditionModel Word + BitOffset,
    LogicType AND; members in DataContract order: alphabetical, Version last). Not seen in a project before."""
    empty = lambda tag: ('<%s><Abbreviation/><AddressLabelIsVisible>true</AddressLabelIsVisible><AddressType>%s</AddressType>'
                         '<DataTypeIsVisible>true</DataTypeIsVisible><DeviceAndAbbreviation/><Id>%s</Id><SpeedIsVisible>true</SpeedIsVisible>'
                         '<SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible><UseAddressReferenceIsVisible>true</UseAddressReferenceIsVisible>'
                         '<UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCountIsVisible>true</WordCountIsVisible><Version>4</Version>'
                         '<TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></%s>') % (tag, 'Bit' if tag[0] == 'B' else 'Word', uuid.uuid4(), tag)
    word = ('<WordAddressInfo><Abbreviation>SRW%d</Abbreviation><AddressLabelIsVisible>true</AddressLabelIsVisible><AddressType>Word</AddressType>'
            '<DataTypeIsVisible>true</DataTypeIsVisible><DeviceAndAbbreviation>LOCAL:[本地寄存器]:SRW%d</DeviceAndAbbreviation><DeviceId>%s</DeviceId>'
            '<Id>%s</Id><MainAddress>%d</MainAddress><RegisterId>65792</RegisterId><SpeedIsVisible>true</SpeedIsVisible><SysRegIsEnabled>true</SysRegIsEnabled>'
            '<SysRegIsVisible>true</SysRegIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount>'
            '<WordCountIsVisible>true</WordCountIsVisible><Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType>'
            '</WordAddressInfo>') % (SRW_SECONDS, SRW_SECONDS, LOCAL, uuid.uuid4(), SRW_SECONDS)
    return (empty('BitAddressInfo') + '<BitOffset>0</BitOffset><ConditionModel>Word</ConditionModel>%s'
            '<IsConditionOn>true</IsConditionOn><LogicType>AND</LogicType><StateConditionTypeDto>Bit</StateConditionTypeDto>' + word + '<Version>3</Version>')

def visible_if(bit, blink=False):
    """VisibilityInfo + VisibilityType: shown while 1x<bit> is On (the system windows use the same with SRB213);
    blink: and only in odd seconds of the panel clock"""
    s = open(os.path.join(SRC, VIS_SRC + '.wcfg'), encoding='utf-8-sig').read()
    v = re.search(r'<VisibilityInfo><ConditionCollection><GraphicsVisibilityConditionInfo>.*?<VisibilityType>Condition</VisibilityType>', s, re.S).group(0)
    addr = ('<BitAddressInfo><Abbreviation>1X%d</Abbreviation><AddressLabelIsVisible>true</AddressLabelIsVisible><DataTypeIsVisible>true</DataTypeIsVisible>'
            '<DeviceAndAbbreviation>Device2:[МестныеCOM4:ONI K800]:1X%d</DeviceAndAbbreviation><DeviceId>%s</DeviceId><Id>%s</Id>'
            '<MainAddress>%d</MainAddress><RegisterId>1</RegisterId><SpeedIsVisible>true</SpeedIsVisible><StationNO>1</StationNO>'
            '<SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible><UseAddressReferenceIsVisible>true</UseAddressReferenceIsVisible>'
            '<UseStationReferenceIsVisible>true</UseStationReferenceIsVisible><WordCount>1</WordCount><WordCountIsVisible>true</WordCountIsVisible>'
            '<Version>4</Version><TagName/><NewSubAddressIndexType>Constant</NewSubAddressIndexType></BitAddressInfo>') % (bit, bit, DEV, uuid.uuid4(), bit)
    v = re.sub(r'<BitAddressInfo>.*?</BitAddressInfo>', lambda m: addr, v, count=1, flags=re.S)
    if blink:
        cv = re.search(r'<ConditionValue>.*?</ConditionValue>', v, re.S).group(0)
        v = v.replace('</GraphicsVisibilityConditionInfo></ConditionCollection>',
                      '</GraphicsVisibilityConditionInfo><GraphicsVisibilityConditionInfo>%s</GraphicsVisibilityConditionInfo></ConditionCollection>' % (odd_second() % cv), 1)
    return v

def red_png(w, h):
    import base64, io
    from PIL import Image
    b = io.BytesIO(); Image.new('RGB', (w, h), (208, 0, 0)).save(b, 'PNG')
    return base64.b64encode(b.getvalue()).decode()

def strip_pos(p):
    X, Y, w, h = STRIP
    return re.sub(r'<Position><Height>.*?</Position>', '<Position><Height>%d</Height><MaxHeight>INF</MaxHeight><MaxWidth>INF</MaxWidth>'
                  '<MinHeight>10</MinHeight><MinWidth>10</MinWidth><Width>%d</Width><Y>%d</Y></Position>' % (h, w, Y), p, count=1)

def alarm_strip(bit, text, label, size=36, blink=False):
    """red picture + white text over the status rows, both visible only while 1x<bit> is On"""
    s = open(os.path.join(SRC, PIC_SRC + '.wcfg'), encoding='utf-8-sig').read()
    pic = [p for p in elements(s)[1] if p.startswith('<GraphicsBase i:type="StaticPictureInfo"')][0]
    pic = pic[:pic.index('</GraphicsBase>') + 15]
    pic = re.sub(r'<DisplaySetting>.*?</DisplaySetting>', lambda m: '<DisplaySetting>%s</DisplaySetting>' % visible_if(bit, blink), pic, count=1, flags=re.S)
    pic = re.sub(r'<ImageData>[^<]*</ImageData>', '<ImageData>%s</ImageData>' % red_png(STRIP[2], STRIP[3]), pic)
    pic = strip_pos(pic).replace('<Comment/>', FLOOD_MARK, 1)
    t = label[:label.index('</GraphicsBase>') + 15] if '</GraphicsBase>' in label else label
    t = re.sub(r'<DisplaySettingInfo>.*?</DisplaySettingInfo>', lambda m: '<DisplaySettingInfo>%s</DisplaySettingInfo>' % visible_if(bit, blink), t, count=1, flags=re.S)
    t = re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', FLOOD_MARK, t, count=1)
    t = re.sub(r'<LabelContent>[^<]*</LabelContent>', '<LabelContent>%s</LabelContent>' % text, t)
    t = re.sub(r'<FontColor>[^<]*</FontColor>', '<FontColor>#FFFFFFFF</FontColor>', t)
    t = re.sub(r'<FontSize>\d+</FontSize>', '<FontSize>%d</FontSize>' % size, t)
    t = re.sub(r'<Alignment>\w+</Alignment>', '<Alignment>Center</Alignment>', t)
    t = re.sub(r'<LeftRightPosition>\w+</LeftRightPosition>', '<LeftRightPosition>Center</LeftRightPosition>', t)
    return [pic, strip_pos(t)]

main = open(os.path.join(SRC, MAIN + '.wcfg'), encoding='utf-8-sig').read()
_, mels, _ = elements(main)
STATUS = [p for p in mels if STATUS_MARK in p and float((re.search(r'<Y>([\d.]+)</Y>', p) or [0, '0'])[1]) >= 380]   # bottom rows only (the header user name is gen:status too)
assert STATUS, 'no gen:status elements in the main menu' 
# emergency (lower), flood above it, and the emergency once more on top only in odd seconds: alone each strip is shown
# all the time, both together take turns every second. The static text «Сушка» of the status rows is the text template.
_label = [p for p in STATUS if '<LabelContent>Сушка</LabelContent>' in p][0]
_EMERG = ('НАЖАТА КНОПКА АВАРИЙНОЙ ОСТАНОВКИ!', _label, 28)
STRIPS = alarm_strip(10061, *_EMERG) + alarm_strip(10030, 'ЗАТОПЛЕНИЕ ПРИБОРА!', _label) + alarm_strip(10061, *_EMERG, blink=True)

def has_own_status(els):      # «Анализ»: its own status rows (Сушка + 3x30101) at the bottom
    return any('<LabelContent>Сушка</LabelContent>' in p and float((re.search(r'<Y>([\d.]+)</Y>', p) or [0, '0'])[1]) >= 380 for p in els)

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'HMI', 'Frame', 'Basic'))
done = {}
for f in sorted(glob.glob(os.path.join(SRC, '*.wcfg'))):
    s = open(f, encoding='utf-8-sig').read()
    if '<IsPopup>true</IsPopup>' in s or '<Width>800</Width><WindowBackground>' not in s:
        continue
    m = re.search(r'<Name>([^<]*)</Name><TimerList', s)
    name = m.group(1) if m else os.path.basename(f)
    head, els, tail = elements(s)
    els = [p for p in els if FLOOD_MARK not in p]
    if MAIN in f:
        kind = 'main menu: strips'
    elif name in SYSTEM or has_own_status(els):
        kind = 'strips'
    else:
        if not any(STATUS_MARK in p for p in els):
            els = [scale(p) for p in els]
            kind = 'squeezed + status'
        else:
            els = [p for p in els if STATUS_MARK not in p]
            kind = 'status renewed'
        els += STATUS
    z = max([int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(els))] or [0]) + 1
    cid = max([int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))] or [0]) + 1
    out, n = [], 0
    for p in els:                     # copies of the main menu status elements get their own ids / Z
        if STATUS_MARK in p and MAIN not in f:
            out.append(fresh(p, z + n, cid + n)); n += 1
        else:
            out.append(p)
    for p in STRIPS:
        out.append(fresh(p, z + n, cid + n)); n += 1
    open(os.path.join(OUT, 'HMI', 'Frame', 'Basic', os.path.basename(f)), 'w', encoding='utf-8', newline='').write(head + ''.join(out) + tail)
    done[kind] = done.get(kind, 0) + 1
    print('%-34s %s' % (name[:34], kind))
print(done)
print('Close FStudio WITHOUT saving, then run: python install.py')
