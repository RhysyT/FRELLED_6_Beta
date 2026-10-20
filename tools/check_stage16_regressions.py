"""Run retained Stage 14/15 checks in a new disposable root and isolated preferences."""
import json
import os
from pathlib import Path
import sys
import subprocess

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from frelled_animation import client,recipe
out=client.helper('work_paths').job('stage16-regressions')
os.environ['FRELLED_WORK_DIR']=str(out)
(out/'config').mkdir();(out/'temp').mkdir()
env=dict(os.environ,BLENDER_USER_CONFIG=str(out/'config'),TEMP=str(out/'temp'),TMP=str(out/'temp'),PYTHONDONTWRITEBYTECODE='1')
print('OUTPUT: '+str(out),flush=True)
binary=client.blender_binary()
checks=[]
for script,background,result in (
    ('check_stage14_figure_export.py',True,'Figure export checks/checks.json'),
    ('check_stage15_camera_animation.py',True,'Camera animation checks/checks.json'),
    ('review_stage14_figure_export.py',False,'Figure export checks/gui-checks.json'),
    ('review_stage15_camera_animation.py',False,'Camera animation GPU checks/gui-checks.json')):
    with (out/(script+'.log')).open('w',encoding='utf-8') as log:
        if not (out/'config/userpref.blend').exists():client.bootstrap_config(binary,out/'config',env,log)
        tree=client.helper('process_tree').ProcessTree(16)
        try:
            command=[str(binary),'--factory-startup','--enable-autoexec','--python-exit-code','1']
            if background:command+=['--background']
            command+=['--python',str(REPO/'tools'/script)]
            p=tree.start(command,log,hide_window=True,env=env)
            p.wait(timeout=180)
        finally:tree.stop();tree.close()
    path=out/result
    if not path.is_file():
        print((out/(script+'.log')).read_text(encoding='utf-8',errors='replace')[-5000:])
        raise AssertionError('No result for '+script)
    result_data=json.loads(path.read_text(encoding='utf-8'))
    if not result_data.get('success'):
        raise AssertionError(result_data)
    checks.append(dict(script=script,result=str(path),count=result_data.get('count',len(result_data.get('checks',[])))))
    print('PASS: '+script,flush=True)
recipe.write_json(out/'results.json',dict(success=True,checks=checks))
