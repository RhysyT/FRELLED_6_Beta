"""Actual M33 independent jobs, sparse positions, mode sharing and persistence."""
from pathlib import Path
import json
import sys
import time
import uuid
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/advanced'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,modes,jobs,sampling
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True; scene['frelled_code_root']=str(ROOT)
for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
p=scene.frelled
p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
p.data_min=.001; p.data_max=1.; p.log_scale=True; p.sparse_factor=1
jobs.CACHE_ROOT=OUT/('m33-cache-'+uuid.uuid4().hex[:8])
report={'cache_root':str(jobs.CACHE_ROOT)}

def choices(export,imp):
    for kind,selected in (('export',export),('import',imp)):
        for axis in sampling.AXIS: setattr(p,kind+'_'+axis.lower(),axis in selected)

def finish():
    deadline=time.monotonic()+100
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline,'Operation timed out'
        jobs.poll_job(); modes.poll(); time.sleep(.005)
    assert not any(s in p.status for s in ('Error:', 'Unable')),p.status

def counts():
    result = {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','collections','node_groups')}
    result['scalar_images'] = len([im for im in bpy.data.images if not im.get('frelled_palette')])
    return result

def verify_2d(projection,frame):
    modes.project(scene,projection); scene.frame_set(frame)
    manifest=modes.manifest(scene); original=manifest['indices'][projection][frame-1]
    coll=next(c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']
              and c.get('frelled_mode')=='2D' and c.get('projection')==projection)
    ob=coll.objects[0]
    expected=.01*(original-(manifest['shape'][sampling.AXIS[projection]]-1)/2)
    assert abs(ob.location[geometry.AXES[projection]]-expected)<1e-6
    tex=next(n for n in ob.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
    assert Path(tex.image.filepath).name==f'{projection}_{original:05d}.png'
    assert scene.frame_end==len(manifest['indices'][projection])

choices(['XY','XZ'],['XY','XZ','ZY'])
jobs.start_job(scene,'export'); finish()
assert modes.ready(scene,'3D')
assert {k:len(v) for k,v in modes.manifest(scene)['projections'].items()}=={'XY':80,'XZ':90}
assert 'Skipped unavailable projections: ZY' in p.status
assert geometry.choose_projection((1,0,0),'XY',['XY'])=='XY'
report['partial_load']=p.status
# No mesh/image rebuild or scalar writes for live display adjustments.
resources=counts()
mtimes={path:Path(path).stat().st_mtime_ns for paths in modes.manifest(scene)['projections'].values() for path in paths}
p['live_low']=.01; p['live_high']=.6; geometry.set_appearance(scene)
p.independent_colours=True
assert p['colour_low']==p['live_low'] and p.colour_log==p.log_scale
p['colour_low']=.02; p['colour_high']=.3; p.colour_log=False; p.scheme='viridis'; geometry.set_appearance(scene)
p.independent_colours=False; p.independent_colours=True
assert p['colour_low']==.02 and p.colour_log is False
assert resources==counts()
assert all(Path(path).stat().st_mtime_ns==stamp for path,stamp in mtimes.items())
three=modes.snapshot(scene)
modes.request_mode(scene,'2D'); finish()
assert modes.ready(scene,'2D')
for projection in ('XY','XZ'):
    n=len(modes.manifest(scene)['indices'][projection])
    for frame in (1,(n+1)//2,n): verify_2d(projection,frame)
p.brightness=.15; p.colour_log=True
modes.request_mode(scene,'3D'); finish()
assert modes.snapshot(scene)==three
modes.request_mode(scene,'2D'); finish()
assert p.brightness>0.14 and p.colour_log
# Export-only and companions preserve the current viewer.
choices(['ZY'],[]); p.export_colours=True
before=(scene['frelled_dataset'],modes.snapshot(scene),counts(),scene.frame_current)
jobs.start_job(scene,'export'); finish()
assert before==(scene['frelled_dataset'],modes.snapshot(scene),counts(),scene.frame_current)
assert list(jobs.CACHE_ROOT.glob('*__colour__*/colours/ZY_00000.png'))
report['export_only']=p.status
# Reuse factor-1 images for factor-2 import without any worker.
choices([],['XY','XZ','ZY']); p.sparse_factor=2
launch=jobs.launch
jobs.launch=lambda *args,**kwargs: (_ for _ in ()).throw(AssertionError('Import-only launched a worker'))
jobs.start_job(scene,'export'); finish()
assert {k:len(v) for k,v in modes.manifest(scene)['indices'].items()}=={'XY':40,'XZ':45,'ZY':50}
for projection in ('XY','XZ','ZY'):
    for frame in (1,len(modes.manifest(scene)['indices'][projection])): verify_2d(projection,frame)
# Cancellation during a staged cache import cleans only the new resources.
resources=counts(); token=scene['frelled_dataset']
jobs.start_job(scene,'export'); jobs.poll_job(); jobs.cancel_job()
assert counts()==resources and scene['frelled_dataset']==token
# Missing cache keeps the viewer; empty selection rejects the operation.
p.data_max=2.; jobs.start_job(scene,'export'); finish()
assert scene['frelled_dataset']==token and 'No requested images' in p.status
p.data_max=1.; choices([],[])
try: jobs.start_job(scene,'export')
except ValueError: pass
else: raise AssertionError('Empty projection selection accepted')
choices([],['XY','XZ','ZY']); jobs.launch=launch
# A failed lazy mode build preserves the existing mode and all shared images.
resources=counts(); original=geometry.dataset_image
calls=[0]
def broken(*args,**kwargs):
    calls[0]+=1
    if calls[0]>1: raise OSError('Injected image failure')
    return original(*args,**kwargs)
geometry.dataset_image=broken
modes.request_mode(scene,'3D'); modes.poll()
geometry.dataset_image=original
assert modes.active_build is None and counts()==resources and modes.current(scene)=='2D'
modes.request_mode(scene,'3D'); finish()
# Actual source coordinates and reversal stay stable for a sparse mesh.
manifest=modes.manifest(scene)
for coll in scene.collection.children:
    if coll.get('frelled_owner')!=scene['frelled_dataset'] or coll.get('frelled_mode')!='3D': continue
    axis=coll['projection']; mesh=coll.objects[0].data
    actual=[mesh.vertices[poly.vertices[0]].co[geometry.AXES[axis]] for poly in mesh.polygons]
    expected=[.01*(i-(manifest['shape'][sampling.AXIS[axis]]-1)/2) for i in manifest['indices'][axis]]
    assert all(abs(a-b)<1e-6 for a,b in zip(actual,expected))
    indices=[poly.material_index for poly in mesh.polygons]
    geometry.reverse_slots(mesh,True); geometry.reverse_slots(mesh,False)
    assert [poly.material_index for poly in mesh.polygons]==indices
modes.request_mode(scene,'2D'); finish()
p.independent_colours=True; p.colour_log=False; p['colour_low']=.03; p['colour_high']=.4
geometry.set_appearance(scene)
modes.stash(scene); before=modes.snapshot(scene)
path=OUT/'M33-advanced.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path))
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
scene=bpy.context.scene; p=scene.frelled
assert before==modes.snapshot(scene),(before,modes.snapshot(scene))
assert modes.ready(scene,'2D') and modes.ready(scene,'3D')
assert len(modes.manifest(scene)['indices']['ZY'])==50
report.update(live_no_rebuild=True,coordinates_and_modes=True,cancel_and_failure=True,save_reopen=True)
# Reopen an untouched earlier saved viewer, checking its compatibility upgrade.
legacy=ROOT/'work/viewer-checks/two-d/M33-2D-only.blend'
if legacy.exists():
    bpy.ops.wm.open_mainfile(filepath=str(legacy),use_scripts=False)
    scene=bpy.context.scene; p=scene.frelled
    assert modes.ready(scene,'2D') and p.log_scale==modes.manifest(scene)['settings']['log']
    assert not p.independent_colours
    assert all(g.get('frelled_appearance_version')==3 for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'])
    report['legacy_reopen']=True
viewer.unregister()
(OUT/'blender.json').write_text(json.dumps(report,indent=2))
print('ADVANCED_BLENDER_PASSED',flush=True)
