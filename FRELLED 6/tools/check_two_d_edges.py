"""M33-derived single-voxel boundary, missing-image recovery and handlers."""
from pathlib import Path
import json
import sys
import bpy
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/two-d'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import modes,geometry
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-2D-viewer.blend'),use_scripts=False)
scene=bpy.context.scene
manifest=modes.manifest(scene)
path=manifest['projections']['XY'][1]
manifest['projections']['XY'][1]=str(OUT/'deliberately-absent.png')
scene.frame_set(2)
assert scene.get('frelled_slice_error') and 'Unable to show slice' in scene.frelled.status
assert all(c.hide_viewport and c.hide_render for c in scene.collection.children if c.get('frelled_owner'))
manifest['projections']['XY'][1]=path
scene.frame_set(2)
assert not scene.get('frelled_slice_error')
assert sum(not c.hide_viewport for c in scene.collection.children if c.get('frelled_owner'))==1
modes.render_init(scene)
modes.project(scene,'XZ')
assert scene['frelled_projection']=='XY'
scene.frame_set(3)
assert modes.frames(scene)['XY']==3
modes.render_end(scene)
modes.project(scene,'XZ')
assert scene['frelled_projection']=='XZ'

# Derive a one-pixel scalar fixture directly from M33's existing export.
# This lives in test output, never in the real export cache.
with Image.open(manifest['projections']['XY'][39]) as png:
    pixel=png.crop((149,134,150,135))
paths={}
for projection in ('XY','XZ','ZY'):
    p=OUT/(projection+'-M33-one-voxel.png')
    pixel.save(p)
    paths[projection]=[str(p)]
single=dict(manifest,shape=[1,1,1],projections=paths)
small=bpy.data.scenes.new('M33 one voxel')
small['frelled_viewer']=True
small['frelled_mode']='2D'
token='m33-single-voxel-check'
for _ in geometry.build_cube(small,single,token,mode='2D'):pass
small['frelled_dataset']=token;small['frelled_manifest']=json.dumps(single)
modes.loaded(small)
for projection in paths:
    modes.project(small,projection)
    for frame in (-10,1,50):
        small.frame_set(frame)
        assert small.frame_current==small.frame_start==small.frame_end==1
        plane=next(c.objects[0] for c in small.collection.children if c.get('projection')==projection)
        assert plane['frelled_frame']==1 and tuple(plane.location)==(0,0,0)

# Repeated registration and unload/reload must not accumulate callbacks.
viewer.register()
for name,callback in modes.HANDLERS:
    assert list(getattr(bpy.app.handlers,name)).count(callback)==1
viewer.unregister()
for name,callback in modes.HANDLERS:
    assert callback not in getattr(bpy.app.handlers,name)
viewer.register()
for name,callback in modes.HANDLERS:
    assert list(getattr(bpy.app.handlers,name)).count(callback)==1
geometry.dispose_dataset(token)
assert token not in modes._manifests
report=dict(missing_slice_hidden_and_recovered=True,render_projection_frozen=True,
            single_voxel_axis_bounds=True,handler_registration_cleanup=True)
(OUT/'edge-checks.json').write_text(json.dumps(report,indent=2))
print('TWO_D_EDGE_CHECKS_PASSED',flush=True)
