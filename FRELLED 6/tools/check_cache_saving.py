"""Small external export, save lifecycle, copy isolation and prototype packing audit."""
from pathlib import Path
import json
import shutil
import sys
import time
from types import SimpleNamespace
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks'
sys.path.insert(0, str(ROOT))
import viewer
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
scene.frelled.filepath = str(OUT / 'science/asymmetric.fits')
scene.frelled.data_min = 0
scene.frelled.data_max = 100
viewer.jobs.start_job(scene, 'export')
directory = viewer.jobs.active['directory']
deadline = time.monotonic() + 60
while viewer.jobs.active and time.monotonic() < deadline:
    viewer.jobs.poll_job()
    time.sleep(.01)
assert scene.get('frelled_dataset'), scene.frelled.status
assert directory.name.startswith('asymmetric__export__')
assert '\n  "version"' in (directory / 'request.json').read_text()
assert viewer.saving.suggested_path(scene).endswith('FRELLED_v6.0.0_asymmetric.blend')
assert not scene.get('frelled_saved_dataset')
# Exercise Blender's actual File menu draw with a recording layout.
calls = []
class Layout:
    def operator(self, name, **kwargs):
        p = SimpleNamespace()
        calls.append((name, kwargs, p))
        return p
    def __getattr__(self, name):
        return lambda *args, **kwargs: Layout()
viewer.saving.draw_file(SimpleNamespace(layout=Layout()), bpy.context)
assert len([c for c in calls if c[0] == 'frelled.save']) == 4
assert not any(c[0] in {'wm.save_mainfile', 'wm.save_as_mainfile'} for c in calls)
saved = OUT / 'FRELLED_v6.0.0_asymmetric.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(saved))
bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
assert bpy.context.scene['frelled_saved_dataset'] == bpy.context.scene['frelled_dataset']
# A fresh copied master must replace an already imported original viewer package.
copy = OUT / 'independent-copy'
copy.mkdir(exist_ok=True)
shutil.copytree(ROOT / 'viewer', copy / 'viewer', dirs_exist_ok=True)
shutil.copy2(ROOT / 'FRELLED_v6.0.0_dev.blend', copy / 'FRELLED_v6.0.0_dev.blend')
bpy.ops.wm.open_mainfile(filepath=str(copy / 'FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
import viewer as copied
assert copied.jobs.ROOT == copy
assert copied is not viewer
bpy.context.scene.frelled.filepath = str(OUT / 'science/asymmetric.fits')
copied.jobs.start_job(bpy.context.scene, 'levels')
assert copied.jobs.active['directory'].is_relative_to(copy)
deadline = time.monotonic() + 60
while copied.jobs.active and time.monotonic() < deadline:
    copied.jobs.poll_job()
    time.sleep(.01)
assert bpy.context.scene.frelled.status.startswith('Data levels set'), bpy.context.scene.frelled.status
copied.unregister()
audit = []
for path in sorted((ROOT.parent / 'feasibility').rglob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    images = [im for im in bpy.data.images if im.source == 'FILE' and im.filepath]
    unpacked = [im.filepath for im in images if not im.packed_file]
    audit.append(dict(blend=str(path.relative_to(ROOT.parent)), images=len(images), unpacked=unpacked))
report = dict(cache_directory=str(directory), export=True, menu_routes=4, save_reopen=True,
              independent_copy=True, independent_worker=True, prototype_images=audit)
(OUT / 'cache-saving-checks.json').write_text(json.dumps(report, indent=2) + '\n')
print('CACHE_SAVING_CHECKS', json.dumps(report), flush=True)
