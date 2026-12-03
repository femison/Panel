"""Stage current FR7 windows with 15 baths. Preserve legacy rack/block object indices."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[2]
PAGES=['4a0ef609-066e-4556-ad67-54f50416fa9d','b731d32a-ae32-43f0-8a29-3e23d8d5171d','fde68d36-47cf-4442-a085-f99dde74368a']
def geom(e):
 m=re.search(r'<Position>.*?</Position>',e,re.S)
 if not m:return None
 d=dict(re.findall(r'<(X|Y|Width|Height)>([^<]+)',m[0]));return tuple(float(d.get(k,0)) for k in ('X','Y','Width','Height'))
for uid in PAGES:
 rel=Path('HMI/Frame/Basic')/(uid+'.wcfg');s=(ROOT/rel).read_text(encoding='utf-8-sig');es=re.findall(r'<GraphicsBase\b.*?</GraphicsBase>',s,re.S)
 anchors=[geom(e) for e in es if re.search(r'<Text>(16|17)</Text>',e)]
 def remove(e):
  g=geom(e)
  if not g:return False
  x,y,w,h=g
  return any(ax-.1<=x<ax+aw and ay-.1<=y<min(ay+82,390) and w<=aw+1 for ax,ay,aw,ah in anchors)
 dropped=[e for e in es if remove(e)]
 for e in dropped:s=s.replace(e,'',1)
 out=ROOT/'_claude_tools/baths15_out'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s,encoding='utf-8');print(uid[:8],len(dropped),'removed')
# Liquid sensor tiles 16/17.
for p in (ROOT/'HMI/Frame/Basic').glob('*.wcfg'):
 s=p.read_text(encoding='utf-8-sig')
 if 'gen:liquid' not in s:continue
 result=re.sub(r'<GraphicsBase\b.*?</GraphicsBase>',lambda m:'' if 'gen:liquid' in m[0] and re.search(r'<MainAddress>1005[56]</MainAddress>',m[0]) else m[0],s,flags=re.S)
 if result!=s:
  out=ROOT/'_claude_tools/baths15_out'/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(result,encoding='utf-8');print('liquid: removed 16/17')
