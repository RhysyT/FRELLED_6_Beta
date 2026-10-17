"""Structural, lifecycle and failure checks of the actual viewer modules."""
from pathlib import Path
import json
import sys
import time
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry, jobs
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True
OUT=ROOT/'work/viewer-checks'
manifest=json.loads((OUT/'science/result.json').read_text())

def construct(token):
    for _ in geometry.build_cube(scene,manifest,token): pass
    scene['frelled_dataset']=token
    scene['frelled_manifest']=json.dumps(manifest)
    return [o for o in scene.objects if o.get('frelled_owner')==token]

objects=construct('check-first')
assert len(objects)==3
assert sorted(len(o.data.polygons) for o in objects)==[2,3,4]
for projection in ('XY','XZ','ZY'):
    for reverse in (False,True,False):
        geometry.apply_projection(scene,projection,reverse)
        visible=[c for c in scene.collection.children if c.get('frelled_owner')=='check-first' and not c.hide_viewport]
        assert len(visible)==1 and visible[0]['projection']==projection
        mesh=visible[0].objects[0].data
        for i,face in enumerate(mesh.polygons):
            assert mesh.materials[face.material_index]['slice_index']==i
            assert abs(mesh.vertices[face.vertices[0]].co[geometry.AXES[projection]] - (i-(len(mesh.polygons)-1)/2)*.01)<1e-6
for value in (0,.1,1):
    scene.frelled.opacity=value
    group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')=='check-first')
    assert abs(group.nodes['Opacity'].inputs[1].default_value-value)<1e-6
scene.frelled.clip_alpha=.05
scene.frelled.base_colour=(.2,.4,.8)
assert abs(group.nodes['Clip Alpha'].inputs[1].default_value-.05)<1e-6
assert group.nodes['Base colour'].inputs[1].default_value[2]>.79
for image in bpy.data.images:
    if image.get('frelled_owner')=='check-first':
        assert image.colorspace_settings.name=='Non-Color' and not image.use_half_precision
bad=dict(manifest,projections=dict(manifest['projections']))
bad['projections']['XZ']=['missing.png']*3
try:
    for _ in geometry.build_cube(scene,bad,'check-failed'): pass
except RuntimeError: pass
else: raise AssertionError('Expected missing-image failure')
assert scene['frelled_dataset']=='check-first' and all(o.name in bpy.data.objects for o in objects)
assert not any(o.get('frelled_owner')=='check-failed' for o in bpy.data.objects)
construct('check-second')
geometry.dispose_dataset('check-first')
assert not any(o.get('frelled_owner')=='check-first' for o in bpy.data.objects)
# Exercise external job success, invalid transfer failure and process cancellation.
scene.frelled.filepath=str(OUT/'science/asymmetric.fits')
jobs.start_job(scene,'levels')
deadline=time.monotonic()+30
while jobs.active and time.monotonic()<deadline:
    jobs.poll_job(); time.sleep(.05)
assert jobs.active is None and abs(scene.frelled.data_min-11.5)<1e-5
scene.frelled.data_min=5;scene.frelled.data_max=1
jobs.start_job(scene,'export')
while jobs.active and time.monotonic()<deadline:
    jobs.poll_job(); time.sleep(.05)
assert jobs.active is None and scene.frelled.status.startswith('Error:')
assert scene['frelled_dataset']=='check-second'
jobs.start_job(scene,'export')
process=jobs.active['process']
jobs.cancel_job()
assert process.poll() is not None and jobs.active is None
viewer.register()
assert bpy.app.handlers.load_pre.count(viewer.runtime.before_load)==1
viewer.unregister(); viewer.register()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'small-viewer.blend'))
(OUT/'blender-checks.json').write_text(json.dumps(dict(success=True,checks=['three meshes','exact counts',
    'six directions and reversal round trips','appearance node updates','Non-Color/precision',
    'failed construction rollback','owned resource cleanup','external levels','export failure preserves data',
    'cancellation terminates worker','registration lifecycle','save']),indent=2))
print('VIEWER_BLENDER_OK')
