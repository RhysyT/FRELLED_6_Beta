"""Blender transaction/cache checks on M33; no viewport or FPS benchmark."""
from pathlib import Path
import json
import re
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/colour-2d'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,jobs,cache
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True
scene['frelled_code_root']=str(ROOT)
props=scene.frelled
props.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
props.data_min=.001; props.data_max=1.; props.log_scale=True
props.scheme='viridis'

def finish():
    deadline=time.monotonic()+60
    while jobs.active:
        assert time.monotonic()<deadline,props.status
        jobs.poll_job(); time.sleep(.01)
    assert not props.status.startswith('Error'),props.status

original_find=cache.find
try:
    # Force this test's initial export on reruns; the next load tests real reuse.
    cache.find=lambda *args: None
    jobs.start_job(scene,'export')
finally:
    cache.find=original_find
assert jobs.active['process'] is not None
finish()
token=scene['frelled_dataset']
manifest=json.loads(scene['frelled_manifest'])
assert len([o for o in scene.objects if o.get('frelled_owner')==token])==3
assert len([im for im in bpy.data.images if im.get('frelled_owner')==token and not im.get('frelled_palette')])==650
assert not (Path(manifest['projections']['XY'][0]).parent/'scalar-working.npy').exists()
pngs=[Path(p) for paths in manifest['projections'].values() for p in paths]
before=[p.stat().st_mtime_ns for p in pngs]
props.scheme='hot'; props.brightness=.1
jobs.start_job(scene,'export')
assert jobs.active['process'] is None
finish()
assert before==[p.stat().st_mtime_ns for p in pngs]
token=scene['frelled_dataset']
# New range forces a worker; cancel after children exist, retaining current cube.
props.data_min=.002
jobs.start_job(scene,'export')
job=jobs.active
deadline=time.monotonic()+15
while 'Worker PIDs:' not in (job['directory']/'worker.log').read_text(errors='replace'):
    assert time.monotonic()<deadline
    time.sleep(.01)
jobs.cancel_job()
assert scene['frelled_dataset']==token and not jobs.active
assert job['process'].poll() is not None
assert not (job['directory']/'scalar-working.npy').exists()
props.data_min=.001
# Reject a malformed new export without replacing the old data.
props.data_min=2.; props.data_max=1.
jobs.start_job(scene,'export')
while jobs.active:
    jobs.poll_job(); time.sleep(.01)
assert props.status.startswith('Error') and scene['frelled_dataset']==token
props.data_min=.001
# Palette/control persistence and automatic upgrade of an actual pre-change M33 viewer.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/live-controls/M33-live.blend'),use_scripts=False)
scene=bpy.context.scene; props=scene.frelled
geometry.set_appearance(scene)
token=scene['frelled_dataset']
assert all(g.get('frelled_appearance_version')==2 for g in bpy.data.node_groups if g.get('frelled_owner')==token)
props.scheme='plasma'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-colours.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-colours.blend'),use_scripts=False)
scene=bpy.context.scene; props=scene.frelled
assert props.scheme=='plasma'
geometry.set_appearance(scene)
report=dict(m33_import_slices=650,cache_after_palette_change=True,cancel_preserves_cube=True,
            failure_preserves_cube=True,old_m33_upgrade=True,save_reopen=True)
(OUT/'lifecycle.json').write_text(json.dumps(report,indent=2))
print('EXPORT_LIFECYCLE_PASSED',flush=True)
