"""Create geometry-only 8000-plane capacity; never allocate an 8k image cube."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import time
import json
import bmesh
import bpy
import runpy
from master_cube_common import *
OUT.mkdir(parents=True,exist_ok=True)
started=time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
holding=bpy.context.scene
holding.name='Master Holding'
holding['purpose']='Blank reusable masters; do not populate images here.'
viewer=bpy.data.scenes.new('Viewer')
times={}
template=material_template()
for p,normal in AXES.items():
    t=time.perf_counter()
    mesh=bpy.data.meshes.new('Master_'+p)
    bm=bmesh.new()
    uv=bm.loops.layers.uv.new('SliceUV')
    u,v={'XY':(0,1),'XZ':(0,2),'ZY':(1,2)}[p]
    for i in range(CAPACITY):
        vertices=[]
        for a,b in UVS:
            co=[0.,0.,0.]
            co[normal]=i
            co[u]=a-.5
            co[v]=b-.5
            vertices.append(bm.verts.new(co))
        face=bm.faces.new(vertices)
        face.material_index=i
        for loop,coord in zip(face.loops,UVS):
            loop[uv].uv=coord
    bm.to_mesh(mesh)
    bm.free()
    times[p+'_geometry']=time.perf_counter()-t
    t=time.perf_counter()
    for i in range(CAPACITY):
        mat=template.copy()
        mat.name=f'Master_{p}_{i:05d}'
        mat['slice_index']=i
        mesh.materials.append(mat)
    times[p+'_placeholder_materials']=time.perf_counter()-t
    ob=bpy.data.objects.new('Master_'+p+'_Pos',mesh)
    ob['projection']=p
    ob['negative']=False
    holding.collection.objects.link(ob)
    print('MASTER_BUILT',p,times,flush=True)
bpy.data.materials.remove(template)
bpy.context.window.scene=viewer
setup_view(viewer,(80,270,300))
text=bpy.data.texts.load(str(ROOT/'tools/master_cube_runtime.py'))
text.use_module=True
times['three_total_before_save']=time.perf_counter()-started
assert len(bpy.data.images)==0
check_masters()
t=time.perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Base_8000_three.blend'),compress=True)
times['three_save']=time.perf_counter()-t
t=time.perf_counter()
runtime=runpy.run_path(str(ROOT/'tools/master_cube_runtime.py'))
for source in list(holding.objects):
    ob=source.copy()
    ob.data=source.data.copy()
    ob.name=source.name.replace('_Pos','_Neg')
    ob['negative']=True
    runtime['reverse_slots'](ob.data,True)
    holding.collection.objects.link(ob)
times['add_three_reverse_masters']=time.perf_counter()-t
assert len(bpy.data.images)==0
check_masters()
t=time.perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Base_8000_six.blend'),compress=True)
times['six_save']=time.perf_counter()-t
report=dict(times_seconds=times,capacity_per_axis=CAPACITY,allocated_image_pixels=0,
            three_bytes=(OUT/'Base_8000_three.blend').stat().st_size,
            six_bytes=(OUT/'Base_8000_six.blend').stat().st_size)
(OUT/'master-build.json').write_text(json.dumps(report,indent=2))
print('MASTERS_COMPLETE',json.dumps(report),flush=True)
