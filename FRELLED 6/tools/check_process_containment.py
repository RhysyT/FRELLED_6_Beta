"""Exercise cap enforcement, timeout and owner exit using disposable helpers."""
from regression_paths import work as check_work
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import json
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('viewer-checks/colour-2d/containment')
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'viewer'))
from process_tree import ProcessTree
report={}

def execute(name, code, limit=1):
    path=OUT/(name+'.py'); path.write_text(code)
    with (OUT/(name+'.log')).open('w') as log:
        tree=ProcessTree(limit)
        try:
            process=tree.start([sys.executable,str(path)],log)
            process.wait(timeout=15)
            assert process.returncode==0,(OUT/(name+'.log')).read_text()
            tree.stop(); assert tree.counts()[0]==0
        finally:
            tree.close()

execute('cap', '''import subprocess,sys
assert sys.stdin.readline() == 'FRELLED_START\\n'
try:
    child=subprocess.Popen([sys.executable,'-c','pass'],creationflags=subprocess.CREATE_NO_WINDOW)
except OSError as exc:
    print('CAP_ENFORCED',exc,flush=True)
else:
    child.wait()
    raise AssertionError('Job limit did not prevent an extra Python process')
''')
report['cap_enforced']=True

# A delayed export task checks timeout handling without waiting the production
# 120 seconds. It is a separate importable test helper, not a production hook.
request=OUT/'request.json'; result=OUT/'result.json'
request.write_text(json.dumps(dict(version=1,operation='export',workers=2,
    source=str(check_work('viewer-checks/colour-2d/parallel/M33-crop.fits')),
    directory=str(OUT),settings=dict(low=.001,high=1.,log=True))))
script=OUT/'timeout.py'
script.write_text('''import sys,time
sys.path.insert(0, '''+repr(str(ROOT/'viewer'))+''')
import External_RenderImages as renderer
def slow(i,proj,directory):
    time.sleep(1)
    return renderer.export(i,proj,directory)
if __name__=='__main__':
    renderer.BATCH_TIMEOUT=.01
    renderer.export=slow
    raise SystemExit(renderer.main())
''')
with (OUT/'timeout.log').open('w') as log:
    tree=ProcessTree(3)
    try:
        process=tree.start([sys.executable,str(script),'--request',str(request),'--result',str(result)],log)
        process.wait(timeout=15)
        assert process.returncode==1
        outcome=json.loads(result.read_text())
        assert not outcome['success'] and 'exceeded' in outcome['error']
        tree.stop(); assert tree.counts()[0]==0
        assert not (OUT/'scalar-working.npy').exists()
    finally:
        tree.close()
report['batch_timeout_cleanup']=True

# Kill an owner after its guarded child starts: kernel job ownership must also
# stop that child, without relying on any Python finally/atexit callback.
child=OUT/'waiting-child.py'
child.write_text("import sys,time\nassert sys.stdin.readline() == 'FRELLED_START\\n'\ntime.sleep(30)\n")
owner=OUT/'owner.py'; pidfile=OUT/'child-pid.txt'; pidfile.unlink(missing_ok=True)
owner.write_text('''import sys,time
from pathlib import Path
sys.path.insert(0, '''+repr(str(ROOT/'viewer'))+''')
from process_tree import ProcessTree
tree=ProcessTree(1)
process=tree.start([sys.executable, '''+repr(str(child))+'''],None)
Path('''+repr(str(pidfile))+''').write_text(str(process.pid))
time.sleep(30)
''')
with (OUT/'owner.log').open('w') as log:
    process=subprocess.Popen([sys.executable,str(owner)],stdout=log,stderr=log,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    api=C.WinDLL('kernel32',use_last_error=True)
    api.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; api.OpenProcess.restype=W.HANDLE
    api.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD]; api.WaitForSingleObject.restype=W.DWORD
    api.CloseHandle.argtypes=[W.HANDLE]
    handle=None
    try:
        deadline=time.monotonic()+10
        while not pidfile.exists():
            assert time.monotonic()<deadline
            time.sleep(.02)
        handle=api.OpenProcess(0x100000,False,int(pidfile.read_text()))
        assert handle
        process.kill(); process.wait(timeout=3)
        assert api.WaitForSingleObject(handle,3000)==0
    finally:
        if process.poll() is None:
            process.kill(); process.wait(timeout=3)
        if handle: api.CloseHandle(handle)
report['owner_death_kills_child']=True
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('CONTAINMENT_CHECKS_PASSED',report)
