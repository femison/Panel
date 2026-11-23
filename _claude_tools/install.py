"""Copy _claude_tools/out into the project (HMI/...). Every overwritten file is backed up first into
_backup_before_protocols/<date-time>/. FStudio must be closed (otherwise it overwrites the files on save)."""
import argparse, os, sys, shutil, time
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', default=os.path.join(TOOLS, 'out'))
parser.add_argument('--force', action='store_true')
args = parser.parse_args()
OUT = os.path.abspath(args.source)
if not os.path.isdir(os.path.join(OUT, 'HMI')): sys.exit('run build.py first')
if os.name == 'nt':     # the editor (FStudio / "ONI Visual Studio") must be closed, otherwise it overwrites the files
    import subprocess
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        'Get-Process | Where-Object { $_.MainWindowTitle -match "fsprj|Visual Studio|FStudio|Flexem" '
                        '-or $_.ProcessName -match "^(fstudio|flexem|fsstudio|oni)" } | ForEach-Object { $_.ProcessName }'],
                       capture_output=True, text=True)
    if r.stdout.strip() and not args.force:
        sys.exit('editor is running (%s): close it WITHOUT saving, then run install.py again' % r.stdout.split())
bak = os.path.join(ROOT, '_backup_before_protocols', time.strftime('%Y%m%d-%H%M%S'))
pairs = []
for d, _, files in os.walk(os.path.join(OUT, 'HMI')):
    for f in files:
        src = os.path.join(d, f)
        pairs.append((src, os.path.join(ROOT, os.path.relpath(src, OUT))))
if os.path.exists(os.path.join(OUT, 'fs2.s3db')) and os.path.getsize(os.path.join(OUT, 'fs2.s3db')) > 0:   # an empty file = created by sqlite by mistake
    pairs.append((os.path.join(OUT, 'fs2.s3db'), os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db')))
for src, dst in pairs:
    if os.path.exists(dst):
        b = os.path.join(bak, os.path.relpath(dst, ROOT))
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.copy2(dst, b)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print('installed', os.path.relpath(dst, ROOT))
print('backup:', os.path.relpath(bak, ROOT) if os.path.isdir(bak) else 'none')
print('Open test.fsprj in FStudio and compile.')
