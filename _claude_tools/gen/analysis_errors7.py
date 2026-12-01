from pathlib import Path
import re,sys
sys.path.insert(0,str(Path('_claude_tools/gen').resolve()))
from bathgrid7 import tag
root=Path.cwd(); rel=Path('HMI/Frame/Basic/fde68d36-47cf-4442-a085-f99dde74368a.wcfg');s=(root/rel).read_text(encoding='utf-8-sig')
def item(addr,op,val):
 return '<LogicConditionItem><LogicCondition>Word</LogicCondition><WordLogic><Address><AddressType>Word</AddressType><CharInputAddressLength/><DataType>UInt16</DataType><Raw><AddressWidth>Word</AddressWidth><DeviceId>a182eddc-9da2-47b2-8801-49fc23afb14e</DeviceId><MainAddress>'+str(addr)+'</MainAddress><RegisterId>65791</RegisterId><NewSubAddressIndexType>Constant</NewSubAddressIndexType><Version>4</Version><Length>1</Length></Raw><RecipeAddress/><RecipePath/><UnionKey/><AddressLength>1</AddressLength><Version>5</Version><OccupiedWord>1</OccupiedWord></Address><WordCondition><ComparatorA>'+op+'</ComparatorA><ComparatorB>Equal</ComparatorB><VariableA><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">'+str(val)+'</Constant></VariableA></WordCondition></WordLogic></LogicConditionItem>'
n=0
def fix(m):
 global n
 e=m[0]
 if '<Text>Продолжить</Text>' not in e:return e
 r=n;n+=1
 cond='<Settings><ConditionControl><EffectiveCondition><IsLogicControl>true</IsLogicControl><LogicControlCondition><LogicConditionItems>'+item(6700+r*10,'Equal',3)+item(6706+r*10,'NotEqual',31)+'</LogicConditionItems></LogicControlCondition></EffectiveCondition><EffectiveType>Condition</EffectiveType></ConditionControl></Settings>'
 return re.sub(r'<Settings>.*?</Settings>',lambda m:cond,e,count=1,flags=re.S)
s=re.sub(r'<GraphicsBase\b.*?</GraphicsBase>',fix,s,flags=re.S);assert n==2
out=root/'_claude_tools/analysis_errors'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s,encoding='utf-8')
