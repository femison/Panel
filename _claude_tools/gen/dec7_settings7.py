"""December 7 additions: paginate new settings with the existing edit/save mechanism."""
from pathlib import Path
import re,sqlite3,shutil
import servicefields7 as f
ROOT=f.ROOT;OUT=ROOT/'_claude_tools/dec7_out';FRAME=f.FRAME
ROWS=[('Скорость отряхивания, мм/с',40097,0,100),('Смещение отряхивания, мм',40098,1,65535),('Время отряхивания, с',40099,0,65535),('Ускорение отряхивания, мм/с²',40114,0,1000),('Выдержка H1 после уровня, мс',40115,0,65535),('Выдержка на дне откачки, с (RAM)',40116,0,65535),('Позиция слива X, мм',40117,1,65535),('Позиция слива Y, мм',40118,1,65535),('T1 проверки трубки, с',40119,0,65535),('T2 пустой трубки, с',40120,0,65535),('Позиция слива Z, мм',40121,1,65535)]
f.SETTINGS.extend([('78509450-e88c-4fce-8c26-000000000091',91,12,18),('78509450-e88c-4fce-8c26-000000000092',92,18,23)])
existing={uid:f.split(uid) for uid,*_ in f.SETTINGS if (ROOT/FRAME/(uid+'.wcfg')).exists()}
rows={}
for src in existing.values():rows.update(f.page_rows(src[1]))
label,field=rows[0];oldaddr=f.value_address(field)
for i,(caption,reg,dec,maximum) in enumerate(ROWS,12):
 lb=f.rename(label,'LabelContent',caption)
 fld=field.replace('LW'+str(oldaddr),'LW'+str(5800+i)).replace('<MainAddress>'+str(oldaddr)+'</MainAddress>','<MainAddress>'+str(5800+i)+'</MainAddress>')
 fld=re.sub(r'<MaxLimit>.*?</MaxLimit>',lambda m:'<MaxLimit><Constant i:type="a:unsignedShort" xmlns:a="http://www.w3.org/2001/XMLSchema">'+str(maximum)+'</Constant></MaxLimit>',fld,flags=re.S)
 fld=re.sub(r'<DecimalValue>\d+</DecimalValue>','',fld)
 fld=fld.replace('<IntegerValue>5</IntegerValue>',f'<DecimalValue>{dec}</DecimalValue><IntegerValue>{5-dec}</IntegerValue>')
 rows[i]=(lb,fld)
nav=next(w for w in existing[f.SET][1] if f.text_button(w)=='Стр. 2 →')
names={}
for i,spec in enumerate(f.SETTINGS):
 uid=spec[0];xml,names[uid]=f.build_page(existing.get(uid,existing[f.SET]),spec,f.SETTINGS,i,rows,nav)
 out=OUT/FRAME/(uid+'.wcfg');out.parent.mkdir(parents=True,exist_ok=True);out.write_text(xml,encoding='utf-8')
dbpath=OUT/'HMI/System/fs2.s3db';dbpath.parent.mkdir(parents=True,exist_ok=True)
with sqlite3.connect(ROOT/'HMI/System/fs2.s3db') as src,sqlite3.connect(dbpath) as db:
 src.backup(db)
 with db:f.register(db,f.SETTINGS,names)
print('Settings: four pages, 23 fields; new rows 40097..40099, 40114..40121.')
