"""Isolated native query feedback and focused existing offline regressions."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import launch_profile
from frelled_animation import client
out=client.helper('work_paths').directory(sys.argv[1] if len(sys.argv)>1 else 'r1')
assert not (out/'checks.json').exists(),'Choose a fresh run directory.'
env=launch_profile.environment(out/'profile')
env.pop('FRELLED_ISOLATED',None); env.pop('FRELLED_PROFILE_DIR',None)
binary=client.blender_binary(); python=binary.parent/'5.2/python/bin/python.exe'
env.update(FRELLED_WORK_DIR=str(out),FRELLED_REGRESSION_RUN=str(out),
           FRELLED_IMAGE_REPOSITORY=str(out/'images'),FRELLED_TEST_PYTHON=str(python),
           FRELLED_QUERY_OUT=str(out),FRELLED_QUERY_ROW=str(out/'row.json'),
           PYTHONPATH=os.pathsep.join((str(REPO/'tools'),str(REPO/'FRELLED 6'))))
expected=out/'Jobs/query-import'/('a'*32)/'catalogue-0/manifest.json'
assert len(str(expected))<240,str(expected)
(out/'path-check.json').write_text(json.dumps(dict(path=str(expected),length=len(str(expected)))))
tree=client.helper('process_tree').ProcessTree(12)
try:
    with (out/'native.log').open('w',encoding='utf-8') as log:
        client.bootstrap_config(binary,Path(env['BLENDER_USER_CONFIG']),env,log)
        process=tree.start([str(binary),'--enable-autoexec','--window-geometry','40','40','1500','1000',
            str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),'--python-exit-code','1',
            '--python',str(REPO/'tools/check_query_feedback.py'),'--'],log,hide_window=True,env=env)
        code=process.wait(timeout=100)
    assert code==0,(out/'native.log').read_text()[-6000:]
finally:
    tree.stop(); tree.close()
assert not (out/'error.txt').exists(),(out/'error.txt').read_text()
print('Native assertions: '+str(len(json.loads((out/'checks.json').read_text()))),flush=True)
if '--native-only' in sys.argv:
    print('OUTPUT: '+str(out)); raise SystemExit(0)
results={}
for name in ('query_links','query_import','query_network_lifecycle'):
    complete=out/(name+'.json')
    command=[str(binary),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
             '--python',str(REPO/'tools/regression_execute.py'),'--',
             str(REPO/('FRELLED 6/tools/check_'+name+'.py')),str(complete),name]
    with (out/(name+'.log')).open('w',encoding='utf-8') as log:
        result=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120,
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert result.returncode==0,(out/(name+'.log')).read_text()[-5000:]
    results[name]=json.loads(complete.read_text())
    print('PASSED: '+name,flush=True)
(out/'regressions.json').write_text(json.dumps(results,indent=2))
print('OUTPUT: '+str(out))
