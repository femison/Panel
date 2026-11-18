"""7" panel (18.11, user: «user presses Service mode -> the light still goes on»): the main menu button switched the light
(coil 0x103 On) before the macro checked the access (svaccess7). Now:
- main menu «Сервисный режим»: only cmd 144 + pr_main (no light);
- «Сервисный режим» B_8: window action on opening (HMIWindowAction without ActionType = on opening, BitStage true = On, as
  «LB9000 ON» / «Shift выкл. при открытии» in the project) writes coil 0x103 = On — the window opens only for admins.
  The light goes off as before by «Выход» of B_8.
Source is the project (HMI/); result in out/ (not cleared), then install.py."""
import os, re, sys, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SRC = os.path.join(ROOT, 'HMI', 'Frame', 'Basic')
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MENU = 'ad16075d-af58-45b3-8b28-deba24a30061'
SERV = 'd88cedee-c5dd-43d3-bdf8-443555d8c35e'
DEV = '65122c5a-7855-4da2-acc8-82a32b927da7'
os.makedirs(OUT, exist_ok=True)

# ---- main menu: drop the light action of «Сервисный режим»
s = open(os.path.join(SRC, MENU + '.wcfg'), encoding='utf-8-sig').read()
parts = re.split(r'(?=<GraphicsBase i:type=)', s)
k = 0
for i, p in enumerate(parts):
    if 'SwitchInfo' in p[:60] and '<Text>Сервисный режим</Text>' in p:
        a0, a1 = p.index('<ActionList>') + 12, p.index('</ActionList>')
        acts = re.split(r'(?=<SwitchActionBase )', p[a0:a1])
        keep = [a for a in acts if not ('BitSwitchAction' in a[:60] and '<MainAddress>103</MainAddress>' in a)]
        assert any('XMLSchema">144<' in a for a in keep), 'run svaccess7 first'
        parts[i] = p[:a0] + ''.join(keep) + p[a1:]
        k += len(acts) - len(keep)
open(os.path.join(OUT, MENU + '.wcfg'), 'w', encoding='utf-8', newline='').write(''.join(parts))
print('main menu: light actions removed:', k)

# ---- service mode: coil 0x103 On when the window opens
s = open(os.path.join(SRC, SERV + '.wcfg'), encoding='utf-8-sig').read()
i = s.rindex('</Graphicses>')
tail = s[i:]
if 'Подсветка вкл. при открытии' in tail:
    print('service mode: window action already there')
else:
    vis = ('<AddressLabelIsVisible>true</AddressLabelIsVisible><DataTypeIsVisible>true</DataTypeIsVisible>')
    common = ('<SpeedIsVisible>true</SpeedIsVisible>%s<SysRegIsEnabled>true</SysRegIsEnabled><SysRegIsVisible>true</SysRegIsVisible>'
              '<UseAddressReferenceIsVisible>true</UseAddressReferenceIsVisible><UseStationReferenceIsVisible>true</UseStationReferenceIsVisible>'
              '<WordCount>1</WordCount><WordCountIsVisible>true</WordCountIsVisible><Version>4</Version><TagName/>'
              '<NewSubAddressIndexType>Constant</NewSubAddressIndexType>')
    act = ('<HMIWindowAction><BitAddress><Abbreviation>0X103</Abbreviation>' + vis +
           '<DeviceAndAbbreviation>Device2:[МестныеCOM4:ONI K800]:0X103</DeviceAndAbbreviation><DeviceId>%s</DeviceId><Id>%s</Id>'
           '<MainAddress>103</MainAddress><RegisterId>0</RegisterId>' % (DEV, uuid.uuid4()) + common % '<StationNO>1</StationNO>' +
           '</BitAddress><BitStage>true</BitStage><Description>Подсветка вкл. при открытии</Description><Index>1</Index>'
           '<WordAddress><Abbreviation/>' + vis.replace('<DataTypeIsVisible>true</DataTypeIsVisible>', '<AddressType>Word</AddressType><DataTypeIsVisible>true</DataTypeIsVisible>') +
           '<DeviceAndAbbreviation/><Id>%s</Id>' % uuid.uuid4() + common.replace('<WordCount>1</WordCount>', '') % '' +
           '</WordAddress><Version>1</Version></HMIWindowAction>')
    if '<Actions/>' in tail:
        tail = tail.replace('<Actions/>', '<Actions>' + act + '</Actions>', 1)
    else:
        n = len(re.findall(r'<HMIWindowAction>', tail))
        tail = tail.replace('</Actions>', act.replace('<Index>1</Index>', '<Index>%d</Index>' % (n + 1)) + '</Actions>', 1)
    s = s[:i] + tail
    print('service mode: coil 0x103 On when opened')
open(os.path.join(OUT, SERV + '.wcfg'), 'w', encoding='utf-8', newline='').write(s)
