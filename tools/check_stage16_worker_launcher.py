"""Launch a hidden GPU worker with process-tree ownership and isolated preferences."""
import importlib.util
import json
import os
from pathlib import Path
import sys

repo = Path(__file__).resolve().parents[1]
for name in ('work_paths', 'process_tree'):
    spec = importlib.util.spec_from_file_location(name, repo/'FRELLED 6/viewer'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    globals()[name] = module
out = work_paths.job('stage16-probe')
config = out/'config'
config.mkdir()
env = dict(os.environ, BLENDER_USER_CONFIG=str(config), PYTHONDONTWRITEBYTECODE='1')
binary = Path(os.environ.get('FRELLED_BLENDER', repo.parent/'blender-5.2.1-windows-x64/blender.exe'))
tree = process_tree.ProcessTree(8)
try:
    with (out/'worker.log').open('w') as log:
        p = tree.start([str(binary), '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                        '--python', str(repo/'tools/check_stage16_worker_probe.py'), '--', str(out)],
                       log, hide_window=True, env=env)
        p.wait(timeout=90)
    print(json.dumps(dict(directory=str(out), exit_code=p.returncode,
                         result=json.loads((out/'probe.json').read_text())), indent=2))
finally:
    tree.stop()
    tree.close()
