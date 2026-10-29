import re, glob, difflib, collections, xml.dom.minidom, sqlite3, sys
import os as _os
TOOLS = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))   # .../_claude_tools
ROOT = _os.path.dirname(TOOLS)                                            # FStudio project folder (test)
OUT=_os.path.join(TOOLS,'out','HMI')
SRC=_os.path.join(ROOT,'HMI')
TPL={'StaticTextInfo':'t_text.xml','RectangleInfo':'t_rect.xml','NumericCharInfo/CharDisplay':'t_chardisp.xml',
     'NumericCharInfo/NumericInput':'t_numin_local.xml','NumericCharInfo/NumericInput/dev':'t_numin_dev.xml','SwitchInfo':'t_switch.xml',
     'NumericCharInfo/Display/dev':'t_num_dev.xml','SwitchInfo/lamp':'t_lamp_dev.xml',
     'NumericCharInfo/NumericInput/lb':'t_numin_lb.xml','SwitchInfo/word6':'t_bathstate.xml','SwitchInfo/word1':'t_devstatus.xml','UserRightsBrowserInfo':'t_userlist.xml','NumericCharInfo/CharInput':'t_username.xml','NumericCharInfo/CharInput/pwd':'t_pwd.xml'}
def tags(x):
    x=re.sub(r'<ActionList>.*?</ActionList>','<ActionList/>',x,flags=re.S)   # actions checked separately
    x=re.sub(r'<(X|Y)>[\d.]+</(X|Y)>','',x)                                # 0 coordinates are omitted by FStudio
    x=re.sub(r'<Text>[^<]*</Text>','<Text/>',x)
    x=re.sub(r'<Comment>[^<]*</Comment>','<Comment/>',x)                     # gen:status mark of build_ui
    x=x.replace('<StationNo>1</StationNo>','')                               # panel (LOCAL) bits have no station
    x=re.sub(r'<DecimalValue>\d+</DecimalValue>','',x)                      # decimals of a value field (mm x 0.1 -> mm)
    x=x.replace('<Encoding><IsUnicode>true</IsUnicode></Encoding>','<Encoding/>')   # chardisp bytes1 (system strings)
    x=re.sub(r'<Settings><ConditionControl><EffectiveCondition><IsLogicControl>true</IsLogicControl><LogicControlCondition>.*?</ConditionControl></Settings>','<Settings><ConditionControl/></Settings>',x)   # display condition (login)
    x=re.sub(r'<Settings><ConditionControl><EffectiveCondition><IsUserPermission>true</IsUserPermission><UserPermissionCondition><PermissionId>\d+</PermissionId></UserPermissionCondition></EffectiveCondition><EffectiveType>Condition</EffectiveType></ConditionControl></Settings>','<Settings><ConditionControl/></Settings>',x)   # display only with a user permission
    x=re.sub(r'<Radius>(<Radius>\d+</Radius><UseRadius>\w+</UseRadius>)?</Radius>|<Radius/>','<Radius/>',x)
    return re.findall(r'<(/?[A-Za-z]+)(?=[\s/>])',x)
def kind(p):
    t=re.match(r'<GraphicsBase i:type="(\w+)"',p).group(1)
    if t=='NumericCharInfo':
        m=re.search(r'<OperationAttrib>(\w+)',p)
        t+='/'+(m.group(1) if m else 'Display')        # no OperationAttrib = value display (window "Сведения")
        if t.endswith('/CharInput') and '<IsPassWord>true' in p: t+='/pwd'
        if t.endswith(('/NumericInput','/Display')):
            t+='/dev' if '65122c5a' in re.search(r'<ReadAddress>.*?</ReadAddress>',p,re.S).group(0) else ('/local' if t.endswith('/Display') else '')
            if '<BitLogic>' in p: t+='/lb'      # input enabled by an LB bit
    if t=='SwitchInfo' and '<IsIndicator>true</IsIndicator>' in p:
        t+='/lamp' if '<AddressWidth>Bit</AddressWidth>' in p else '/word%d' % p.count('<GraphStateInfo>')
        if t.endswith('word6') and '65122c5a' not in p: t+='/local'     # plate coloured by an LW word
    return t
ref={k:tags(open(_os.path.join(TOOLS,'templates',v),encoding='utf-8').read()) for k,v in TPL.items()}
# LW value display = the device one without <StationNo>
ref['SwitchInfo/word6/local']=tags(open(_os.path.join(TOOLS,'templates','t_bathstate.xml'),encoding='utf-8').read().replace('<StationNo>1</StationNo>',''))
ref['NumericCharInfo/Display/local']=tags(open(_os.path.join(TOOLS,'templates','t_num_dev.xml'),encoding='utf-8').read().replace('<StationNo>1</StationNo>',''))
# action skeletons seen in FStudio-made / working windows
okact=set()
for f in glob.glob(SRC+'/Frame/Basic/*.wcfg'):
    if '7e2b9c41' in f or '1a463a6a' in f: continue
    for a in re.findall(r'<SwitchActionBase i:type="\w+">.*?</SwitchActionBase>',open(f,encoding='utf-8-sig').read(),re.S):
        okact.add(tuple(re.findall(r'<(/?[A-Za-z]+)(?=[\s/>])',a)))
bad=0
for f in sorted(glob.glob(OUT+'/Frame/Basic/*.wcfg')):
    s=open(f,encoding='utf-8').read(); xml.dom.minidom.parseString(s.encode())
    m=re.search(r'<Name>([^<]*)</Name><TimerList',s); name=m.group(1) if m else f[-20:]
    parts=[p[:p.rfind('</GraphicsBase>')+15] for p in re.split(r'(?=<GraphicsBase i:type=)',s[s.find('<Graphicses>')+12:s.rfind('</Graphicses>')]) if p]
    cnt=collections.Counter(); probs=[]
    # FStudio-made windows that are only patched (actions / addresses / texts): no template diff
    # FStudio-made pages that only got the flood banner: check the banner only
    _src=_os.path.join(SRC,'Frame','Basic',_os.path.basename(f))
    _strip=lambda t: re.sub(r'<GraphicsBase i:type="SwitchInfo">(?:(?!</GraphicsBase>).)*?gen:flood.*?</GraphicsBase>','',t,flags=re.S)
    only_banner=_os.path.exists(_src) and _strip(s)==_strip(open(_src,encoding='utf-8-sig').read().lstrip('﻿'))
    if only_banner: parts=[p for p in parts if 'gen:flood' in p]
    orig=any(u in f for u in ('4a0ef609','d88cedee','b731d32a','5030937d','d80f1f3c','9c4fe661','83e44586','8484df36','234aad10','1e5e91ac'))   # B_4 «Ванночки», B_8 «Сервисный режим»: FStudio elements as they were (only actions/addresses patched)
    for p in parts:
        if orig: cnt[kind(p)]+=1; continue
        k=kind(p); cnt[k]+=1
        if k not in ref: probs.append('unknown kind '+k); continue
        d=[l for l in difflib.ndiff(ref[k],tags(p)) if l[:1] in '+-']
        if d: probs.append('%s #%d: %s' % (k,cnt[k],' '.join(d[:12])))
        if k=='SwitchInfo':      # indicators (lamp / word state) have no actions, like in FStudio-made windows
            acts=re.findall(r'<SwitchActionBase i:type="\w+">.*?</SwitchActionBase>',p,re.S)
            if not acts: probs.append('switch #%d without actions' % cnt[k])
            for a in acts:
                if tuple(re.findall(r'<(/?[A-Za-z]+)(?=[\s/>])',a)) not in okact: probs.append('switch #%d: action format not seen in project: %s' % (cnt[k],a[:120]))
        if k.startswith('NumericChar'):
            m=re.search(r'<ReadAddress>.*?<MainAddress>(\d+)</MainAddress><RegisterId>(\d+)',p,re.S)
            iv=re.search(r'<IntegerValue>(\d+)',p).group(1)
            if 'NumericInput' in k and int(iv)<4: probs.append('input digits %s < 4' % iv)
        ids=re.findall(r'<Id>([0-9a-f-]{36})</Id><UseGraph>',p)
    uids=re.findall(r'<UniqueId>([^<]+)',s); dup=[u for u,c in collections.Counter(uids).items() if c>1]
    if dup: probs.append('duplicate UniqueId %s' % dup)
    print('%-28s %s  %s' % (name, dict(cnt), 'OK' if not probs else ''))
    for x in probs: print('    !!', x); bad+=1
# windows referenced by actions exist
_db=_os.path.join(TOOLS,'out','fs2.s3db') if len(sys.argv)<2 else sys.argv[1]
if not _os.path.exists(_db): _db=_os.path.join(SRC,'System','fs2.s3db')     # build.py removes out/fs2.s3db when no window was added
db=sqlite3.connect('file:%s?mode=ro' % _db.replace(chr(92),'/'), uri=True)   # read only: never create an empty database file
wins={r[0] for r in db.execute('select WindowId from WindowsInfo')}
for f in glob.glob(OUT+'/Frame/Basic/*.wcfg'):
    src=_os.path.join(SRC,'Frame','Basic',_os.path.basename(f)); srcs=open(src,encoding='utf-8-sig').read() if _os.path.exists(src) else ''
    for w in set(re.findall(r'<Window>([^<]+)</Window>',open(f,encoding='utf-8').read())):
        if w not in wins and '<Window>%s</Window>'%w not in srcs:   # references FStudio had already are kept
            print('    !! window not registered', w); bad+=1
    for m in set(re.findall(r'<Macro>([^<]+)</Macro>',open(f,encoding='utf-8').read())):
        if not glob.glob(OUT+'/Macro/%s.cfg'%m) and not glob.glob(SRC+'/Macro/%s.cfg'%m): print('    !! macro missing',m); bad+=1
print('PROBLEMS:', bad)

# ---- macro: address table entries vs. working macros ----
import html
def mtags(x): return re.findall(r'<(/?[A-Za-z]+)(?=[\s/>])',x)
ref_local=[mtags(x) for x in re.findall(r'<MacroAddressInfo>.*?</MacroAddressInfo>',open(SRC+'/Macro/a1f0c2d3-0002-4a5b-8c6d-7e8f9a0b1c2d.cfg',encoding='utf-8-sig').read(),re.S)][0]
ref_dev=[mtags(x) for x in re.findall(r'<MacroAddressInfo>.*?</MacroAddressInfo>',open(SRC+'/Macro/c8dac351-8efe-4918-ba97-aa1e45f8ed35.cfg',encoding='utf-8-sig').read(),re.S)][0]
for f in glob.glob(OUT+'/Macro/b7c1*.cfg'):
    s=open(f,encoding='utf-8').read(); xml.dom.minidom.parseString(s.encode())
    src=html.unescape(re.search(r'<SourceCode>(.*?)</SourceCode>',s,re.S).group(1))
    names=re.findall(r'<Name>(\w+)</Name><ReferenceCount>',s)
    used=set(re.findall(r'@(\w+)@',src)); 
    if used!=set(names): print('    !! macro vars mismatch', used ^ set(names)); bad+=1
    head=src[:src.index('int MacroMain()')]
    if '@' in head: print('    !! @var@ outside MacroMain'); bad+=1
    for e in re.findall(r'<MacroAddressInfo>.*?</MacroAddressInfo>',s,re.S):
        t=mtags(e); r=ref_dev if 'StationNO' in e else ref_local
        if t!=r: print('    !! macro address entry differs', re.search(r'<Name>(\w+)',e).group(1)); bad+=1
    idx=[int(x) for x in re.findall(r'<AddressIndex>(\d+)',s)]
    if idx!=list(range(1,len(idx)+1)): print('    !! AddressIndex order', idx); bad+=1
    print('macro', f.split('/')[-1], 'vars', len(names), 'src lines', src.count('\n'))
print('TOTAL PROBLEMS:', bad)
