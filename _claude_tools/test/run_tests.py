"""Compile the macro logic (pr_main + pr_dev) with gcc against a fake memory (macro.h) and run the
scenarios h7 (reagent IDs), h8 (controller commands, analysis), h9 (+ text width lint), h10 (I/O calls)."""
import os, re, sys, subprocess
sys.stdout.reconfigure(encoding='utf-8')
T = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(T), 'gen'))
import build_macro
# address token -> fake memory bank used by the harnesses
m = {'ui': 0, 'dev': 1, 'st': 2, 'rn': 3, 'stm': 4, 'rkbuf': 5, 'rkidx': 6, 'reag': 20, 'bath': 21, 'par': 22, 'pos': 23, 'mv': 19, 'clk': 24, 'lg': 25, 'lgh': 26, 'rk1': 27, 'rk2': 28, 'verr': 29, 'rkc': 30, 'usr': 31, 'sj': 32, 'sjh': 33, 'rl': 34, 'ur': 35, 'unm': 36, 'urt': 37, 'sinf': 38, 'sadd': 39, 'srst': 39, 'urv': 40, 'btc': 41}
for i, k in enumerate(['pv_n', 'pv_cmd', 'ps_cmd', 'pr_cmd', 'an1_proto', 'an1_cmd', 'an2_proto', 'an2_cmd',
                       'rs_rack', 'rs_cmd', 'cn_rack', 'cn_cmd']): m[k] = 7 + i
for dev, name in [(False, 'loc'), (True, 'dev')]:
    s = build_macro.source(dev)
    s = re.sub(r'@(\w+)@', lambda x: str(m[x.group(1)]), s).replace('int MacroMain()', 'int MacroMain_%s()' % name)
    open(os.path.join(T, 'pr_%s.c' % name), 'w', encoding='utf-8').write(s)
exe = '.exe' if os.name == 'nt' else ''
import shutil
CC = ['gcc'] if shutil.which('gcc') else [sys.executable, '-m', 'ziglang', 'cc']   # pip install ziglang
for h in ['h7', 'h8', 'h9', 'h10', 'h11']:
    out = os.path.join(T, 'z_' + h + exe)
    os.makedirs(os.path.join(T, 'usb_test'), exist_ok=True)
    r = subprocess.run(CC + ['-w', '-I', T, '-DUSB_DIR1="usb_test"', '-DUSB_DIR2="usb_none"', '-DUSB_NO_SYNC', '-o', out] + [os.path.join(T, f) for f in [h + '.c', 'two.c', 'pr_loc.c', 'pr_dev.c']])
    if r.returncode: sys.exit('compile failed: ' + h)
    if h == 'h11':
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as work:
            folder = Path(work) / 'usb_test' / 'Protocols'
            folder.mkdir(parents=True)
            sample = (Path(T).parents[1] / 'Docs/Protocols/Окраска_1.csv').read_text(encoding='utf-8-sig')
            (folder / 'A.csv').write_bytes(b'\xef\xbb\xbf' + sample.replace('\n', '\r\n').encode())
            (folder / 'B.csv').write_text(sample.replace(';3;;60;', ';256;;60;'), encoding='utf-8')
            res = subprocess.run([out], cwd=work, capture_output=True)
    else:
        res = subprocess.run([out], cwd=T, capture_output=True)
    open(os.path.join(T, 'out_%s.txt' % h), 'wb').write(res.stdout)
    if res.returncode:
        sys.exit('%s failed (%d): %s' % (h, res.returncode, res.stderr.decode(errors='replace')))
    print('%s: ok, output in test/out_%s.txt' % (h, h))
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(T), 'gen', 'lint_text.py')], capture_output=True, text=True, encoding='utf-8')
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr)
