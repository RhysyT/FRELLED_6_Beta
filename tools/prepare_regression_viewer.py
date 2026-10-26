"""Build a fresh single-volume 2D/3D fixture for retained geometry/height tests."""
import json
from pathlib import Path
import sys
import time

import bpy
from regression_paths import input_fits, work, save_project

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import jobs, modes

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
p = scene.frelled
p.filepath = str(input_fits('M33.fits'))
p.data_min = .001
p.data_max = 1.
p.sparse_factor = 2
for axis in ('xy', 'xz', 'zy'):
    setattr(p, 'export_'+axis, True)
    setattr(p, 'import_'+axis, True)


def finish():
    deadline = time.monotonic()+120
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, p.status
        jobs.poll_job()
        modes.poll()
        time.sleep(.01)


jobs.start_job(scene, 'export')
finish()
assert modes.ready(scene, '3D'), p.status
modes.request_mode(scene, '2D')
finish()
assert modes.ready(scene, '2D'), p.status
OUT = work('fixtures/single')
OUT.mkdir(parents=True, exist_ok=True)
assert save_project(filepath=str(OUT/'viewer.blend')) == {'FINISHED'}
(OUT/'checks.json').write_text(json.dumps({'success': True, 'checks': ['real M33 sparse export', 'both modes', 'project-owned saved fixture']}))
