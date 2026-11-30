"""Isolated native/Qt check for the first spectral user-feedback fixes."""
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

out = client.helper('work_paths').directory(sys.argv[1] if len(sys.argv)>1 else 'r1')
assert not (out/'checks.json').exists(), 'Choose a fresh FRELLED_WORK_DIR for each run.'
env = launch_profile.environment(out/'profile')
env.pop('FRELLED_ISOLATED', None)
env.pop('FRELLED_PROFILE_DIR', None)
env.update(FRELLED_WORK_DIR=str(out), FRELLED_IMAGE_REPOSITORY=str(out/'images'),
           FRELLED_FEEDBACK_OUT=str(out), MPLBACKEND='Agg')
expected = out/'project/Mbspect/Target_001/Diagnostics/20261130-235959-12345678/analysis/Target_001_provenance.json'
assert len(str(expected)) < 240, str(expected)
(out/'path-check.json').write_text(json.dumps(dict(longest_expected=len(str(expected)), path=str(expected))))
binary = client.blender_binary()
tree = client.helper('process_tree').ProcessTree(12)
try:
    with (out/'blender.log').open('w', encoding='utf-8') as log:
        client.bootstrap_config(binary, Path(env['BLENDER_USER_CONFIG']), env, log)
        process = tree.start([str(binary), '--enable-autoexec', '--window-geometry', '40', '40', '1500', '1000',
            str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), '--python-exit-code', '1',
            '--python', str(REPO/'tools/check_spectrum_feedback.py'), '--'], env=env, log=log, hide_window=True)
        code = process.wait(timeout=120)
    assert code == 0, (out/'blender.log').read_text()[-6000:]
finally:
    tree.stop(); tree.close()
assert not (out/'error.txt').exists(), (out/'error.txt').read_text()
checks = json.loads((out/'checks.json').read_text())
print(json.dumps(dict(passed=len(checks), directory=str(out))))
