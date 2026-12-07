"""Restore the retired bath widgets without replacing later changes to the pages."""
from pathlib import Path
import subprocess,re
ROOT=Path(__file__).resolve().parents[2]
for uid in ['4a0ef609-066e-4556-ad67-54f50416fa9d','b731d32a-ae32-43f0-8a29-3e23d8d5171d','fde68d36-47cf-4442-a085-f99dde74368a','47eb659b-9ccf-42d0-8703-d86952fa98bb']:
 rel=Path('HMI/Frame/Basic')/(uid+'.wcfg');s=(ROOT/rel).read_text(encoding='utf-8-sig')
 old=subprocess.check_output(['git','show','6b9fb58:'+rel.as_posix()],cwd=ROOT).decode('utf-8-sig')
 ids=set(re.findall(r'<UniqueId>(.*?)</UniqueId>',s))
 add=[e for e in re.findall(r'<GraphicsBase\b.*?</GraphicsBase>',old,re.S) if re.search(r'<UniqueId>(.*?)</UniqueId>',e)[1] not in ids]
 out=ROOT/'_claude_tools/dec7_out'/rel;out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(s.replace('</Graphicses>',''.join(add)+'</Graphicses>',1),encoding='utf-8')
 print(uid[:8],len(add),'restored')
