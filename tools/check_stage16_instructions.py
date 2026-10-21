"""Launch the instruction panel review with isolated Blender preferences."""
import json
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from frelled_animation import client
out = client.helper('work_paths').job('stage16-instructions-panel')
(out/'config').mkdir()
(out/'temp').mkdir()
print('OUTPUT: '+str(out),flush=True)
env = dict(os.environ,BLENDER_USER_CONFIG=str(out/'config'),TEMP=str(out/'temp'),TMP=str(out/'temp'),PYTHONDONTWRITEBYTECODE='1')
with (out/'review.log').open('w',encoding='utf-8') as log:
    client.bootstrap_config(client.blender_binary(),out/'config',env,log)
    tree = client.helper('process_tree').ProcessTree(16)
    try:
        process = tree.start([str(client.blender_binary()),'--factory-startup','--enable-autoexec','--python-exit-code','1',
            '--python',str(REPO/'tools/review_stage16_instructions.py'),'--',str(Path(sys.argv[1]).resolve()),str(out)],log,hide_window=True,env=env)
        process.wait(timeout=120)
    finally: tree.stop();tree.close()
result = json.loads((out/'results.json').read_text())
if not result['success']:
    print((out/'review.log').read_text(encoding='utf-8',errors='replace')[-3500:])
    raise AssertionError(result['error'])
print('PASS: '+str(len(result['checks']))+' native instruction checks',flush=True)
