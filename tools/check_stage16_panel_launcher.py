"""Final native panel and live Cancel screenshot with isolated preferences."""
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo/'FRELLED 6'))
from frelled_animation import client
out=client.helper('work_paths').job('stage16-panel')
(out/'config').mkdir();(out/'temp').mkdir()
env=dict(os.environ,BLENDER_USER_CONFIG=str(out/'config'),TEMP=str(out/'temp'),TMP=str(out/'temp'))
tree=client.helper('process_tree').ProcessTree(24)
try:
    with (out/'panel.log').open('w',encoding='utf-8') as log:
        client.bootstrap_config(client.blender_binary(),out/'config',env,log)
        process=tree.start([str(client.blender_binary()),'--factory-startup','--enable-autoexec','--python-exit-code','1',
            '--python',str(repo/'tools/review_stage16_panel.py'),'--',str(Path(sys.argv[1]).resolve()),str(out)],
            log,hide_window=True,env=env)
        process.wait(timeout=90)
    assert (out/'native-run-cancel.json').is_file(),(out/'panel-error.txt').read_text() if (out/'panel-error.txt').exists() else str(out)
    print('OUTPUT: '+str(out))
finally:tree.stop();tree.close()
