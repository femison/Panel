"""Confirmed controller reinitialization command 4X41150 (65535)."""
from pathlib import Path
import re,sqlite3,uuid
import servicefields7 as f
R=f.ROOT;OUT=R/'_claude_tools/dec7_out';REL=f.FRAME
MAIN='ad16075d-af58-45b3-8b28-deba24a30061';UID='78509450-e88c-4fce-8c26-000000000093'
head,els,tail=f.split(MAIN)
base=next(e for e in els if '<Text>Сервисный режим</Text>' in e)
nav=next(e for e in els if '<Text>Журнал</Text>' in e)
act=re.search(r'<SwitchActionBase i:type="WindowOperSwitchAction">.*?</SwitchActionBase>',nav,re.S)[0]
act=re.sub(r'<Window>.*?</Window>',f'<Window>{UID}</Window>',act)
def button(text,x,y,w,actions,role):
 e=re.sub(r'<ActionList>.*?</ActionList>',lambda m:'<ActionList>'+actions+'</ActionList>',base,flags=re.S)
 e=re.sub(r'<Text>[^<]*</Text>',lambda m:'<Text>'+text+'</Text>',e)
 e=re.sub(r'<ConditionControl>.*?</ConditionControl>','<ConditionControl/>',e,flags=re.S)
 e=f.fresh(f.font(f.place(e,x,y,w,44),18),UID,role)
 return e
openbtn=button('Инициализация',8,348,230,act,'open')
openbtn=f.font(f.place(openbtn,8,394,172,36),14)
import build_ui
openbtn=build_ui.only_with_permission(openbtn,32)
openbtn=re.sub(r'<Comment/>|<Comment>[^<]*</Comment>','<Comment>gen:reinit</Comment>',openbtn,count=1)
els=[e for e in els if 'gen:reinit' not in e];els.append(openbtn)
out=OUT/REL/(MAIN+'.wcfg');out.parent.mkdir(parents=True,exist_ok=True);out.write_text(head+''.join(els)+tail,encoding='utf-8')
sh,sw,st=f.split(f.SET)
label=next(e for e in sw if '<LabelContent>' in e)
def labelat(txt,y):
 e=f.fresh(f.font(f.place(f.rename(label,'LabelContent',txt),24,y,752,62),22),UID,txt)
 return re.sub(r'<FontColor>[^<]+</FontColor>','<FontColor>#FF092D63</FontColor>',e)
word=re.search(r'<SwitchActionBase i:type="WordSwitchAction">.*?</SwitchActionBase>',base,re.S)[0]
word=word.replace('a182eddc-9da2-47b2-8801-49fc23afb14e','65122c5a-7855-4da2-acc8-82a32b927da7')
word=re.sub(r'<MainAddress>\d+</MainAddress>','<MainAddress>41150</MainAddress>',word)
word=re.sub(r'<RegisterId>\d+</RegisterId>','<RegisterId>65540</RegisterId>',word)
word=word.replace('<NewSubAddressIndexType>','<StationNo>1</StationNo><NewSubAddressIndexType>',1)
word=word.replace('a:double','a:unsignedShort')
def value(v):return re.sub(r'(XMLSchema">)[^<]+',lambda m:m[1]+str(v),word)
back=re.sub(r'<Window>.*?</Window>',f'<Window>{MAIN}</Window>',act)
widgets=[labelat('Повторная инициализация манипулятора',32),labelat('Оба протокола будут отменены.',112),labelat('Манипулятор начнёт поиск нуля по концевикам.',184),button('Запустить',80,290,280,value(0)+value(65535)+back,'run'),button('Отмена',440,290,280,back,'cancel')]
# Adopt a clean full-size page shell, without settings timers or open actions.
shell=(R/REL/(MAIN+'.wcfg')).read_text(encoding='utf-8-sig');h=shell[:shell.index('<Graphicses>')+12];t=shell[shell.rindex('</Graphicses>'):]
h=f.rename(h,'UniqueId',UID);t=f.rename(f.rename(t,'Id','93'),'Name','Инициализация')
t=re.sub(r'<Actions>.*?</Actions>','<Actions/>',t,flags=re.S);t=re.sub(r'<TimerList>.*?</TimerList>','<TimerList><Timers/></TimerList>',t,flags=re.S)
widgets=[f.set_number(f.set_number(e,'ComponentId',i),'ZIndex',i) for i,e in enumerate(widgets,1)]
(OUT/REL/(UID+'.wcfg')).write_text(h+''.join(widgets)+t,encoding='utf-8')
with sqlite3.connect(OUT/'HMI/System/fs2.s3db') as db:
 with db:f.register(db,[(MAIN,1,0,0),(UID,93,0,0)],{MAIN:'Главное меню',UID:'Инициализация'})
print('Main menu -> confirmation -> 4X41150 reset/start; command cancels both protocols.')
