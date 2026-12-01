from pathlib import Path
import re, uuid, xml.etree.ElementTree as ET
from bathgrid7 import ROOT, WINDOWS, place, tag
MARK='gen:bath-tiles'
TILE_GRAPH='7a13c6b0-b8bf-4f66-9c21-f47cb308a101'

# Dedicated rectangle: configurable fill and 3 px border in each selection state.
# Keep the common background graphic unchanged for all other screens.
graphic=(ROOT/'HMI/Lib/Graphics/background.fsvg').read_text(encoding='utf-8-sig')
graphic=graphic.replace('b8ec661f-fe1e-413e-bdc9-0b01d9933b20',TILE_GRAPH)
graphic=re.sub(r'<BorderStyle>.*?</BorderStyle>',
 '<BorderStyle><IsLineUsed>true</IsLineUsed><LineCanChanged>true</LineCanChanged>'
 '<LineColor>#FF092D63</LineColor><LineWidth>3</LineWidth></BorderStyle>',graphic,flags=re.S)
graphic=graphic.replace('<Name>background</Name>','<Name>ReagentTile</Name>')
# A word indicator needs a real library graphic for each value and fallback.
# A single-state graphic disappears when the selected item changes from zero.
graphic_state=re.search(r'<GraphStatusInfo>.*?</GraphStatusInfo>',graphic,re.S)[0]
graphic_states=[]
for graph_index in range(9):
 g=graphic_state
 g=re.sub(r'<UniqueId>[^<]+</UniqueId>',lambda m:'<UniqueId>'+str(uuid.uuid4())+'</UniqueId>',g)
 graphic_states.append(g)
graphic=re.sub(r'<GraphStatuses>.*?</GraphStatuses>',lambda m:'<GraphStatuses>'+''.join(graphic_states)+'</GraphStatuses>',graphic,flags=re.S)
gpout=ROOT/'_claude_tools/bathtiles_out/HMI/Lib/Graphics/ReagentTile.fsvg'
gpout.parent.mkdir(parents=True,exist_ok=True)
gpout.write_text(graphic,encoding='utf-8')
def elements(s): return re.findall(r'<GraphicsBase\b.*?</GraphicsBase>',s,re.S)
def block(s,t): return re.search('<'+t+r'>.*?</'+t+'>',s,re.S)[0]
def replace(s,t,v): return re.sub('<'+t+r'>.*?</'+t+'>',lambda m:v,s,count=1,flags=re.S)
def fresh(e,uid,k):
 e=tag(e,'UniqueId',str(uuid.uuid5(uuid.NAMESPACE_URL,uid+':tiles:'+str(k))))
 e=tag(e,'ZIndex',100+k); e=tag(e,'ComponentId',100+k)
 return re.sub(r'<Comment/>|<Comment>.*?</Comment>','<Comment>'+MARK+'</Comment>',e,count=1)
def address(n,reg=65791):
 return '<Address><AddressType>Word</AddressType><DataType>UInt16</DataType><Raw><AddressWidth>Word</AddressWidth><DeviceId>a182eddc-9da2-47b2-8801-49fc23afb14e</DeviceId><MainAddress>'+str(n)+'</MainAddress><RegisterId>'+str(reg)+'</RegisterId><NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length></Raw><AddressLength>1</AddressLength><Version>5</Version><OccupiedWord>1</OccupiedWord></Address>'
def condition(i):
 return '<ConditionControl><EffectiveCondition><IsLogicControl>true</IsLogicControl><LogicControlCondition><LogicConditionItems><LogicConditionItem><LogicCondition>Word</LogicCondition><WordLogic>'+address(7984)+'<WordCondition><ComparatorA>Greater</ComparatorA><ComparatorB>Equal</ComparatorB><VariableA><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">'+str(i)+'</Constant></VariableA></WordCondition></WordLogic></LogicConditionItem></LogicConditionItems></LogicControlCondition></EffectiveCondition><EffectiveType>Condition</EffectiveType></ConditionControl>'
for b,uid in enumerate(WINDOWS):
 rel=Path('HMI/Frame/Basic')/(uid+'.wcfg'); s=(ROOT/rel).read_text(encoding='utf-8-sig'); es=elements(s)
 state=next(e for e in es if 'Ванночка пустая' in e)
 label=next(e for e in es if '<MainAddress>8350</MainAddress>' in e)
 wash=next(e for e in elements((ROOT / ('HMI/Frame/Basic/'+WINDOWS[0]+'.wcfg')).read_text(encoding='utf-8-sig')) if '<Text>Промыть</Text>' in e)
 action=re.search(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>',wash,re.S)[0]
 new=[]
 for e in es:
  if 'SingleSelectorInfo' in e[:70] or MARK in e or '<LabelContent>Состояние ванночки</LabelContent>' in e: continue
  if '<LabelContent>Реагент</LabelContent>' in e:
   e=place(e,16,48,548,42); e=tag(e,'FontSize',22)
  elif 'Ванночка пустая' in e: e=place(e,16,378,768,48); e=tag(e,'FontSize',22)
  elif '<MainAddress>8350</MainAddress>' in e: e=place(e,16,338,768,34)
  new.append(e)
 for i in range(8):
  x=16+(i%2)*278; y=96+(i//2)*58
  e=state
  e=tag(e,'IsIndicator','false')
  e=replace(e,'Address',address(7950+b))
  sts=block(e,'Statuses'); proto=re.search(r'<WordStatus>.*?</WordStatus>',sts,re.S)[0]
  e=e.replace(sts,'<Statuses>'+''.join(re.sub(r'(XMLSchema">)\d+',lambda m:m[1]+str(j),proto) for j in range(8))+'</Statuses>',1)
  gp=block(e,'GraphProperty'); gs=block(gp,'GraphStateInfo')
  gp=gp.replace('b8ec661f-fe1e-413e-bdc9-0b01d9933b20',TILE_GRAPH)
  graphics=[]
  for j in range(9):
   color='#FF00B8DD' if j==i else '#FFE5E6ED'
   g=tag(gs,'BackgroundFillColor',color)
   g=tag(g,'ForegroundFillColor',color)
   g=tag(g,'BorderColor','#FF092D63' if j==i else color)
   g=re.sub(r'<CanChangeBorder>.*?</CanChangeBorder>|<CanChangeFill>.*?</CanChangeFill>','',g)
   g=g.replace('<Fill>','<CanChangeBorder>true</CanChangeBorder><CanChangeFill>true</CanChangeFill><Fill>',1)
   g=g.replace('<ShadowColor>',f'<Index>{j}</Index><ShadowColor>',1)
   graphics.append(g)
  gp=replace(gp,'GraphStateInfos','<GraphStateInfos>'+''.join(graphics)+'</GraphStateInfos>')
  e=replace(e,'GraphProperty',gp)
  tg=block(e,'Tag'); tp=re.search(r'<TagStatus>.*?</TagStatus>',tg,re.S)[0]
  tp=re.sub(r'<Text>.*?</Text>','<Text/>',tp,flags=re.S)
  tags=''.join(tp.replace('<TagStatus>',f'<TagStatus><Id>{j}</Id>') for j in range(9))
  e=replace(e,'Tag',replace(tg,'Statuses','<Statuses>'+tags+'</Statuses>'))
  a=tag(action,'MainAddress',7950+b).replace('a:double','a:unsignedShort')
  a=re.sub(r'(XMLSchema">)[^<]+',lambda m:m[1]+str(i),a)
  e=e.replace('<SwitchSettings/>','<SwitchSettings><ActionList>'+a+'</ActionList><UseSwitch>true</UseSwitch></SwitchSettings>')
  e=e.replace('<Settings><ConditionControl/></Settings>','<Settings>'+condition(i)+'</Settings>')
  new.append(fresh(place(e,x,y,268,50),uid,i*2))
  t=label; t=tag(t,'MainAddress',1300+i*16); t=tag(t,'RegisterId',65789)
  for key in ('CharCount','AddressLength','OccupiedWord'): t=tag(t,key,16)
  reagents=(ROOT/'HMI/Frame/Basic/81b9bb22-d1f8-4f66-b705-be3d83110809.wcfg')
  donor=next(p for p in (ROOT/'HMI/Frame/Basic').glob('*.wcfg') if '<Name>Реагенты</Name>' in p.read_text(encoding='utf-8-sig'))
  de=next(e for e in elements(donor.read_text(encoding='utf-8-sig')) if 'NumericCharInfo' in e[:60])
  t=replace(t,'FontData',block(de,'FontData'))
  t=tag(t,'FontSize',17)
  t=tag(t,'UseScrollBar','false'); t=tag(t,'UseSlidingScreen','false')
  t=replace(t,'GraphicsesProperty','<GraphicsesProperty><GraphStateInfos/><Version>2</Version></GraphicsesProperty>')
  new.append(fresh(place(t,x+8,y+3,252,44),uid,i*2+1))
 result=s[:s.index('<Graphicses>')+12]+''.join(new)+s[s.rindex('</Graphicses>'):]
 ET.fromstring(result)
 assert 'SingleSelectorInfo' not in result
 assert result.count('<Comment>'+MARK+'</Comment>')==16
 out=ROOT/'_claude_tools/bathtiles_out'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(result,encoding='utf-8')
print('17 windows: 8 separate tiles each, no dropdown, preserved selection addresses')
