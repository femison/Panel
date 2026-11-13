"""7" panel (13.11, user: «Сушилка — движение по Z»): «Объект (Сервис)» B_82 (opened from «Ванночки и блоки» for every
object, the dryer too) gets «Z +» / «Z −» left of the X / Y arrows: copies of «Y +» with cmd 141 / 142 (C_OB_ZP / C_OB_ZM,
pr_dev): absolute move 4x41001..41003 to the current X, Y and Z ± «Шаг» (Z from 3x30112, not below 0).
Elements gen:objz. Source is the project (HMI/); result in out/ (not cleared: run after build_macros), then install.py."""
import os, re, sys, uuid
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
UID = '7e2b9c41-5a1d-4f3e-9b82-0c1d2e3f4a82'
OUT = os.path.join(TOOLS, 'out', 'HMI', 'Frame', 'Basic')
MARK = '<Comment>gen:objz</Comment>'
s = open(os.path.join(ROOT, 'HMI', 'Frame', 'Basic', UID + '.wcfg'), encoding='utf-8-sig').read()
a, b = s.index('<Graphicses>') + 12, s.rindex('</Graphicses>')
els = [p for p in re.split(r'(?=<GraphicsBase i:type=)', s[a:b]) if p and MARK not in p]
YP = [p for p in els if '<Text>Y +</Text>' in p and 'XMLSchema">104<' in p][0]
z = max(int(v) for v in re.findall(r'<ZIndex>(\d+)</ZIndex>', ''.join(p for p in els if 'gen:flood' not in p))) + 1
cid = max(int(v) for v in re.findall(r'<ComponentId>(\d+)</ComponentId>', ''.join(els))) + 1
new = []
for i, (text, code, y) in enumerate((('Z +', 141, 212), ('Z −', 142, 278))):
    p = YP.replace('<Text>Y +</Text>', '<Text>%s</Text>' % text).replace('XMLSchema">104<', 'XMLSchema">%d<' % code, 1)
    p = re.sub(r'(<Position><Height>[^<]*</Height>.*?<X>)[^<]*(</X><Y>)[^<]*(</Y>)', r'\g<1>40\g<2>%d\3' % y, p, count=1, flags=re.S)
    p = re.sub(r'<UniqueId>[^<]*</UniqueId>', lambda m: '<UniqueId>%s</UniqueId>' % uuid.uuid4(), p)
    p = re.sub(r'<Id>([0-9a-f-]{36})</Id>(?!<UseGraph>)', lambda m: '<Id>%s</Id>' % uuid.uuid4(), p)
    p = re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + i), p, count=1)
    p = re.sub(r'<ComponentId>\d+</ComponentId>', '<ComponentId>%d</ComponentId>' % (cid + i), p, count=1)
    p = re.sub(r'<Comment>[^<]*</Comment>|<Comment/>', MARK, p, count=1)
    assert MARK in p and 'XMLSchema">%d<' % code in p
    new.append(p)
flood = [p for p in els if 'gen:flood' in p]
flood = [re.sub(r'<ZIndex>\d+</ZIndex>', '<ZIndex>%d</ZIndex>' % (z + 2 + i), p, count=1) for i, p in enumerate(flood)]
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, UID + '.wcfg'), 'w', encoding='utf-8', newline='').write(
    s[:a] + ''.join([p for p in els if 'gen:flood' not in p] + new + flood) + s[b:])
print('Объект: «Z +» / «Z −»')
