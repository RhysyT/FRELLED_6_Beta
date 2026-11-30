"""Run focused existing checks while the repository-wide inventory audit is stale."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import launch_profile
from frelled_animation import client

out = client.helper('work_paths').directory(sys.argv[1] if len(sys.argv)>1 else 'rg')
env = launch_profile.environment(out/'profile')
env.pop('FRELLED_ISOLATED',None); env.pop('FRELLED_PROFILE_DIR',None)
binary=client.blender_binary(); python=binary.parent/'5.2/python/bin/python.exe'
env.update(FRELLED_WORK_DIR=str(out),FRELLED_REGRESSION_RUN=str(out),
           FRELLED_TEST_PYTHON=str(python),FRELLED_IMAGE_REPOSITORY=str(out/'images'),
           PYTHONPATH=os.pathsep.join((str(REPO/'tools'),str(REPO/'FRELLED 6'))),QT_QPA_PLATFORM='offscreen')
results={}
for name,runtime in [('spectrum_controls','python'),('spectrum_refinements','python'),('spectrum_integration','blender')]:
    script=REPO/('FRELLED 6/tools/check_'+name+'.py')
    command=([str(python),'-B'] if runtime=='python' else
             [str(binary),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python'])
    complete=out/(name+'.json')
    command += [str(REPO/'tools/regression_execute.py')]
    if runtime=='blender': command+=['--']
    command += [str(script),str(complete),name]
    with (out/(name+'.log')).open('w',encoding='utf-8') as log:
        result=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240,
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert result.returncode==0,(out/(name+'.log')).read_text()[-5000:]
    results[name]=json.loads(complete.read_text())
    print('PASSED: '+name,flush=True)
(out/'results.json').write_text(json.dumps(results,indent=2))
print('RESULT: '+str(out/'results.json'))
