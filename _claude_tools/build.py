"""Build the protocol pages: generate windows + macros into _claude_tools/out, register new windows
in a copy of fs2.s3db, run the structural check. Nothing in the project is changed - use install.py."""
import os, sys, shutil, sqlite3, subprocess
sys.stdout.reconfigure(encoding='utf-8')
TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
OUT = os.path.join(TOOLS, 'out')
PY = sys.executable

# windows created by the generator that must exist in HMI/System/fs2.s3db (WindowsInfo)
NEW_WINDOWS = [
    ('7e2b9c41-5a1d-4f3e-9b74-0c1d2e3f4a74', 74, 'Редактор протокола'),
    ('7e2b9c41-5a1d-4f3e-9b75-0c1d2e3f4a75', 75, 'Сохранить протокол?'),
    ('7e2b9c41-5a1d-4f3e-9b76-0c1d2e3f4a76', 76, 'Шаг протокола'),
    ('7e2b9c41-5a1d-4f3e-9b77-0c1d2e3f4a77', 77, 'Выбор протокола'),
    ('7e2b9c41-5a1d-4f3e-9b78-0c1d2e3f4a78', 78, 'Прервать выполнение?'),
    ('7e2b9c41-5a1d-4f3e-9b79-0c1d2e3f4a79', 79, 'Протоколы в приборе'),
    ('7e2b9c41-5a1d-4f3e-9b80-0c1d2e3f4a80', 80, 'Записать реагенты?'),
    ('7e2b9c41-5a1d-4f3e-9b81-0c1d2e3f4a81', 81, 'Сохранить изменения?'),
    ('7e2b9c41-5a1d-4f3e-9b82-0c1d2e3f4a82', 82, 'Объект (Сервис)'),
    ('7e2b9c41-5a1d-4f3e-9b83-0c1d2e3f4a83', 83, 'Сохранить координаты?'),
    ('7e2b9c41-5a1d-4f3e-9b84-0c1d2e3f4a84', 84, 'Вход'),
]

def run(*args):
    r = subprocess.run([PY] + list(args), cwd=TOOLS, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if r.returncode: sys.exit('FAILED: %s' % ' '.join(args))

def register_windows():
    src = os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db')
    dst = os.path.join(OUT, 'fs2.s3db')
    shutil.copy2(src, dst)
    db = sqlite3.connect(dst)
    added = []
    for wid, order, name in NEW_WINDOWS:
        if db.execute('select 1 from WindowsInfo where WindowId=?', (wid,)).fetchone():
            continue
        busy = db.execute('select WindowId from WindowsInfo where OrderId=?', (order,)).fetchone()
        if busy: sys.exit('window number B_%d is taken by %s - change NEW_WINDOWS' % (order, busy[0]))
        db.execute('insert into WindowsInfo(WindowId,Name,FullName,WindowType,OrderId) values(?,?,?,?,?)',
                   (wid, 'B_%d' % order, 'B_%d:%s(%d)' % (order, name, order), 'Basic', order))
        if not db.execute('select 1 from BuildCacheWindowInfo where WindowId=?', (wid,)).fetchone():
            db.execute('insert into BuildCacheWindowInfo(WindowId,HasDataSample,HasPicture,HasTextLib,HasAddressLabel,HasAudio,'
                       'HasWatchAddress,HasTagDevice,HasStructTagDevice,HasMacro,HasFomular,HasStringTable,HasFontStyle) '
                       'values(?,0,1,0,0,0,0,0,0,1,0,0,0)', (wid,))
        added.append('B_%d' % order)
    db.commit(); db.close()
    if not added: os.remove(dst)          # nothing to change - install.py will not touch fs2.s3db
    print('fs2.s3db:', 'new windows ' + ', '.join(added) if added else 'all windows already registered')

if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    run(os.path.join('gen', 'build_ui.py'))
    register_windows()
    db = os.path.join(OUT, 'fs2.s3db')
    if not os.path.exists(db): db = os.path.join(ROOT, 'HMI', 'System', 'fs2.s3db')
    run(os.path.join('gen', 'check.py'), db)
    import importlib.util
    if shutil.which('gcc') or importlib.util.find_spec('ziglang'):
        run(os.path.join('test', 'run_tests.py'))
    else:
        print('gcc / ziglang not found - macro logic tests skipped (test/run_tests.py; pip install ziglang)')
    print('\nDone. Files are in _claude_tools/out. Close FStudio WITHOUT saving, then run: python install.py')
