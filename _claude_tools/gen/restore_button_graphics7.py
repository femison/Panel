"""Restore the existing standard button graphic for abandoned design references.
Only stages affected windows, preserving all actions, text and geometry.
Install with install.py --source _claude_tools/graphics_fix.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
STANDARD = '6c0b37b8-46de-462f-849b-00c213bbc81b'
MISSING = {'c8a52985-c37a-4faa-bcb3-a59ebcb99c01',
           'c8a52985-c37a-4faa-bcb3-a59ebcb99c02',
           'c8a52985-c37a-4faa-bcb3-a59ebcb99c03'}
count = 0
for path in (ROOT / 'HMI/Frame/Basic').glob('*.wcfg'):
    text = path.read_text(encoding='utf-8-sig')
    changed = text
    for gid in MISSING:
        before = '<Id>' + gid + '</Id><UseGraph>true'
        count += changed.count(before)
        changed = changed.replace(before, '<Id>' + STANDARD + '</Id><UseGraph>true')
    if changed != text:
        out = ROOT / '_claude_tools/graphics_fix' / path.relative_to(ROOT)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(changed, encoding='utf-8')
print('Restored button references:', count)
