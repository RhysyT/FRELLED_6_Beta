"""Single-projection/single-slice boundaries and final activation rollback."""
from pathlib import Path
import json
import sys
import time
import bpy
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/advanced'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,modes,geometry,sampling
viewer.register(); scene=bpy.context.scene; scene['frelled_viewer']=True; scene['frelled_code_root']=str(ROOT)
p=scene.frelled; p.filepath=str(OUT/'tiny.fits'); p.data_min=-.1; p.data_max=1.; p.log_scale=False; p.sparse_factor=100
# Use the exact floats stored by Blender when generating this test's new cache.
jobs.CACHE_ROOT=OUT/'edge-cache'

def choices(export,imp):
    for kind,axes in (('export',export),('import',imp)):
        for axis in sampling.AXIS: setattr(p,kind+'_'+axis.lower(),axis in axes)
def finish(allow_error=False):
    deadline=time.monotonic()+60
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline
        jobs.poll_job(); modes.poll(); time.sleep(.005)
    if not allow_error: assert not p.status.startswith('Error'),p.status

def resources(): return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','collections','node_groups')}

choices(['XZ'],['XZ']); jobs.start_job(scene,'export'); finish()
assert modes.ready(scene,'3D') and modes.manifest(scene)['indices']=={'XZ':[0]}
modes.request_mode(scene,'2D'); finish()
assert modes.ready(scene,'2D') and scene.frame_start==scene.frame_end==scene.frame_current==1
ob=next(o for o in scene.objects if o.get('frelled_mode')=='2D')
assert abs(ob.location.y-.01*(0-(8-1)/2))<1e-6
choices([],['XZ']); before=resources(); token=scene['frelled_dataset']
# Save during cached construction removes the staged resources before serialization.
jobs.start_job(scene,'export'); jobs.poll_job()
assert jobs.active and resources()!=before
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'save-during-import.blend'))
assert jobs.active is None and resources()==before and scene['frelled_dataset']==token
# Final activation can fail after changing scene metadata: rollback must restore it.
state=scene['frelled_manifest']; appearance=modes.snapshot(scene); frame=scene.frame_current
original=modes.loaded
def broken(scene):
    original(scene)
    raise RuntimeError('Injected activation failure')
modes.loaded=broken
jobs.start_job(scene,'export'); finish(allow_error=True)
modes.loaded=original
assert p.status.startswith('Error: Injected activation failure')
assert scene['frelled_dataset']==token and scene['frelled_manifest']==state
assert modes.snapshot(scene)==appearance and scene.frame_current==frame and resources()==before
# Actual contained worker cancellation, after the pool was started.
p.data_max=1.3; p.sparse_factor=0; choices(['XY','XZ','ZY'],[])
jobs.start_job(scene,'export'); job=jobs.active
assert job['process'] is not None
limit=time.monotonic()+20
while 'Worker PIDs:' not in (job['directory']/'worker.log').read_text(errors='replace'):
    assert time.monotonic()<limit
    time.sleep(.002)
recorded_counts=[]; close=job['tree'].close; tree=job['tree']
def checked_close():
    recorded_counts.append(tree.counts()[0])
    close()
tree.close=checked_close
jobs.cancel_job()
assert recorded_counts==[0] and job['process'].poll() is not None
assert not (job['directory']/'scalar-working.npy').exists()
assert scene['frelled_dataset']==token and resources()==before
# A malformed worker result must not replace the old dataset.
p.data_max=1.4; choices(['XY'],['XY'])
jobs.start_job(scene,'export'); job=jobs.active
job['process'].wait(timeout=30)
result=json.loads(job['result'].read_text()); result['indices']['XY'][0]=99999
job['result'].write_text(json.dumps(result))
jobs.poll_job()
assert jobs.active is None and p.status.startswith('Error:') and scene['frelled_dataset']==token
report=dict(one_projection=True,one_retained_slice=True,save_cancels_import=True,activation_rollback=True,
            worker_cancel_zero_children=True,malformed_export_preserves_view=True)
(OUT/'edges.json').write_text(json.dumps(report,indent=2))
viewer.unregister()
print('ADVANCED_EDGES_PASSED',flush=True)
