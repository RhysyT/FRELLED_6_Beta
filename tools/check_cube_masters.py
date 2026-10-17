"""Read-only file audit and bidirectional Eevee compositing check for one projection."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import json
import argparse
import runpy
import time
import numpy as np
from PIL import Image
from mathutils import Vector
from master_cube_common import DATASETS,OUT,AXES,check_masters
parser=argparse.ArgumentParser()
parser.add_argument('--projection',choices=AXES,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
dest=Path(bpy.data.filepath).parent
review=dest/'review'
review.mkdir(exist_ok=True)
scene=bpy.context.scene
dataset=scene['dataset']
mode=scene['switch_mode']
nz,ny,nx=DATASETS[dataset]['shape']
counts={'XY':nz,'XZ':ny,'ZY':nx}
shapes={'XY':(ny,nx),'XZ':(nz,nx),'ZY':(nz,ny)}
holding=bpy.data.scenes['Master Holding']
masters=check_masters()
master_meshes={o.data for o in holding.objects}
master_materials={m for o in holding.objects for m in o.data.materials}
assert len(scene.objects)==(6 if mode=='six_static' else 3)
assert len(bpy.data.images)==nx+ny+nz
assert all(i.packed_file and not i.use_half_precision and i.colorspace_settings.name=='Non-Color' for i in bpy.data.images)
for ob in scene.objects:
    p=ob['projection']
    assert ob.data not in master_meshes
    assert len(ob.data.polygons)==counts[p]
    assert len(ob.data.materials)==counts[p]
    for f in ob.data.polygons:
        mat=ob.data.materials[f.material_index]
        assert mat not in master_materials
        i=mat['slice_index']
        assert mat.node_tree.nodes['Slice Image'].image.name==f'{dataset}_{p}_{i:05d}'
        assert abs(mat.node_tree.nodes['Maximum Slice Opacity'].inputs[1].default_value-.1)<1e-6
        for v in f.vertices:
            assert abs(ob.data.vertices[v].co[AXES[p]]-(i-(counts[p]-1)/2)*.01)<1e-5
    if mode=='six_static' and ob['negative']:
        other=next(o for o in scene.objects if o['projection']==p and not o['negative'])
        assert ob.data!=other.data
        assert list(ob.data.materials)==list(reversed(other.data.materials[:]))
runtime=runpy.run_path(str(Path(__file__).parent/'master_cube_runtime.py'))
camera_data=bpy.data.cameras.new('Temporary verification camera')
camera=bpy.data.objects.new(camera_data.name,camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera_data.type='ORTHO'
scene.eevee.taa_render_samples=1
scene.render.filter_size=.01
results=[]
p=args.projection
axis=AXES[p]
height,width=shapes[p]
# Independent planes are a correctness reference, temporary and never saved.
reference=bpy.data.collections.new('Temporary independent reference')
scene.collection.children.link(reference)
source=next(o for o in scene.objects if o.type=='MESH' and o['projection']==p and not o['negative'])
for face in source.data.polygons:
    mesh=bpy.data.meshes.new('Reference slice')
    coords=[source.data.vertices[v].co.copy() for v in face.vertices]
    center=sum(coords,Vector((0,0,0)))/4
    mesh.from_pydata([co-center for co in coords],[],[(0,1,2,3)])
    mesh.materials.append(source.data.materials[face.material_index])
    uv=mesh.uv_layers.new()
    for new_loop,old_loop in zip(mesh.polygons[0].loop_indices,face.loop_indices):
        uv.data[new_loop].uv=source.data.uv_layers.active.data[old_loop].uv
    ob=bpy.data.objects.new(mesh.name,mesh)
    ob.location=center
    reference.objects.link(ob)
reference.hide_render=reference.hide_viewport=True
for sign in (1,-1):
    direction=Vector((0,0,0))
    direction[axis]=sign*20
    reference.hide_render=True
    runtime['apply'](scene,p,sign<0)
    camera.location=direction
    camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    camera_data.ortho_scale=max(width,height)*.01
    scene.render.resolution_x,scene.render.resolution_y=width,height
    filename=review/f'{p}_{sign}.png'
    scene.render.filepath=str(filename)
    started=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    duration=time.perf_counter()-started
    actual=np.asarray(Image.open(filename)).astype(np.float64)[:,:,:3]/255
    expected=np.zeros((height,width))
    for i in (range(counts[p]) if sign>0 else reversed(range(counts[p]))):
        s=np.flipud(np.asarray(Image.open(OUT/'images'/dataset/f'{p}_{i:05d}.png'))).astype(np.float64)/65535
        alpha=.1*s
        expected=s*alpha+expected*(1-alpha)
    right=camera.rotation_euler.to_quaternion() @ Vector((1,0,0))
    up=camera.rotation_euler.to_quaternion() @ Vector((0,1,0))
    u,v={'XY':(0,1),'XZ':(0,2),'ZY':(1,2)}[p]
    if right[u]<0: expected=np.fliplr(expected)
    if up[v]>0: expected=np.flipud(expected)
    expected=np.where(expected<=.0031308,12.92*expected,1.055*expected**(1/2.4)-.055)
    error=np.abs(actual[:,:,0]-expected)
    for coll in scene.collection.children:
        if coll.name.startswith('Cube_'): coll.hide_render=True
    reference.hide_render=False
    baseline_path=review/f'{p}_{sign}_independent_reference.png'
    scene.render.filepath=str(baseline_path)
    bpy.ops.render.render(write_still=True)
    baseline=np.asarray(Image.open(baseline_path)).astype(np.float64)[:,:,:3]/255
    difference=np.abs(actual-baseline)
    baseline_error=np.abs(baseline[:,:,0]-expected)
    results.append(dict(sign=sign,render_seconds=duration,mean_srgb_error=float(error.mean()),
                        max_srgb_error=float(error.max()),ideal_tolerance_passed=bool(error.mean()<.002 and error.max()<.01),
                        independent_mean_srgb_error=float(baseline_error.mean()),independent_max_srgb_error=float(baseline_error.max()),
                        versus_independent_mean=float(difference.mean()),versus_independent_max=float(difference.max()),
                        passed=bool(difference.max()<=1/255+1e-8)))
    print('DIRECTION_CHECK',json.dumps(results[-1]),flush=True)
report=dict(dataset=dataset,mode=mode,projection=p,masters=masters,audit_passed=True,
            directions=results,passed=all(r['passed'] for r in results))
(dest/f'check-{p}.json').write_text(json.dumps(report,indent=2))
assert report['passed'],report
print('MASTER_CHECK_COMPLETE',json.dumps(report),flush=True)
