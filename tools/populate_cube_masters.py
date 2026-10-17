"""Copy/trim blank masters, isolate used materials, and assign real slice images."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse
import json
import time
import bmesh
import bpy
import runpy
from master_cube_common import *
parser=argparse.ArgumentParser()
parser.add_argument('--dataset',choices=DATASETS,required=True)
parser.add_argument('--mode',choices=['three_dynamic','six_static'],required=True)
parser.add_argument('--repeat',type=int,default=1)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
dest=OUT/(args.dataset+'_'+args.mode)
dest.mkdir(parents=True,exist_ok=True)
times={}
started=time.perf_counter()
t=time.perf_counter()
base=OUT/('Base_8000_six.blend' if args.mode=='six_static' else 'Base_8000_three.blend')
bpy.ops.wm.open_mainfile(filepath=str(base),use_scripts=False)
times['base_open']=time.perf_counter()-t
check_masters()
viewer=bpy.data.scenes['Viewer']
bpy.context.window.scene=viewer
shape=DATASETS[args.dataset]['shape']
nz,ny,nx=shape
counts={'XY':nz,'XZ':ny,'ZY':nx}
assert max(shape)<=CAPACITY
assert not viewer.objects and not bpy.data.images
viewer['master_cube_test']=True
viewer['dataset']=args.dataset
viewer['shape_zyx']=list(shape)
viewer['switch_mode']=args.mode
viewer['current_projection']='XY'
viewer['maximum_opacity']=.1
viewer['slice_step']=1
used_materials={}
for master in list(bpy.data.scenes['Master Holding'].objects):
    p=master['projection']
    negative=master['negative']
    count=counts[p]
    t=time.perf_counter()
    ob=master.copy()
    ob.data=master.data.copy()
    ob.name='View_'+p+('_Neg' if negative else '_Pos')
    coll=bpy.data.collections.new('Cube_'+p+('_Neg' if negative else '_Pos'))
    viewer.collection.children.link(coll)
    coll.objects.link(ob)
    times['copy_objects_and_meshes']=times.get('copy_objects_and_meshes',0)+time.perf_counter()-t
    t=time.perf_counter()
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co[AXES[p]]>=count],context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    coords=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get('co',coords)
    coords=coords.reshape((-1,3))
    for axis,dimension in enumerate((nx,ny,nz)):
        if axis==AXES[p]:
            coords[:,axis]=(coords[:,axis]-(count-1)/2)*.01
        else:
            coords[:,axis]*=dimension*.01
    ob.data.vertices.foreach_set('co',coords.ravel())
    # Save each face's original slice identity before clearing unused slots.
    indices=[ob.data.materials[f.material_index]['slice_index'] for f in ob.data.polygons]
    assert sorted(indices)==list(range(count))
    times['trim_and_resize']=times.get('trim_and_resize',0)+time.perf_counter()-t
    t=time.perf_counter()
    master_by_slice={mat['slice_index']:mat for mat in master.data.materials}
    for i in range(count):
        key=(p,i)
        if key not in used_materials:
            mat=master_by_slice[i].copy()
            mat.name=f'{args.dataset}_{p}_{i:05d}'
            used_materials[key]=mat
    ob.data.materials.clear()
    sequence=list(reversed(range(count))) if negative else list(range(count))
    for i in sequence:
        ob.data.materials.append(used_materials[(p,i)])
    remap={original:slot for slot,original in enumerate(sequence)}
    ob.data.polygons.foreach_set('material_index',np.array([remap[i] for i in indices],dtype=np.int32))
    ob.data['reverse_order']=negative
    ob.data.update()
    times['isolate_materials_and_trim_slots']=times.get('isolate_materials_and_trim_slots',0)+time.perf_counter()-t
    assert len(ob.data.polygons)==count and len(ob.data.vertices)==count*4
    coll.hide_viewport=coll.hide_render=coll.name!='Cube_XY_Pos'

t=time.perf_counter()
image_steps={key:0.0 for key in ('open_configure','decode','pack','free','bind')}
for (p,i),mat in used_materials.items():
    step=time.perf_counter()
    path=OUT/'images'/args.dataset/f'{p}_{i:05d}.png'
    image=bpy.data.images.load(str(path),check_existing=False)
    image.name=f'{args.dataset}_{p}_{i:05d}'
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='NONE'
    image.use_half_precision=False
    image_steps['open_configure']+=time.perf_counter()-step
    step=time.perf_counter()
    _=image.pixels[0]
    image_steps['decode']+=time.perf_counter()-step
    step=time.perf_counter()
    image.pack()
    image.filepath='//../images/'+args.dataset+'/'+path.name
    image_steps['pack']+=time.perf_counter()-step
    step=time.perf_counter()
    image.buffers_free()
    image_steps['free']+=time.perf_counter()-step
    step=time.perf_counter()
    mat.node_tree.nodes['Slice Image'].image=image
    image_steps['bind']+=time.perf_counter()-step
times['image_load_decode_pack_and_bind']=time.perf_counter()-t
assert len(bpy.data.images)==sum(shape)
assert len(used_materials)==sum(shape)
master_report=check_masters()
setup_view(viewer,shape)
readme=bpy.data.texts.new('READ_ME_FIRST.txt')
readme.write(f'{args.dataset}: {args.mode}\nMaximum opacity 0.1; all slices loaded.\nOpen using Open_Viewer.cmd. F3: Cube Start/Stop Switching.\nMaster Holding contains untouched blank masters. Viewer contains isolated, trimmed copies.\nSee ../README.md for results and limitations.\n')
bpy.context.view_layer.update()
times['total_cached_load_before_save']=time.perf_counter()-started
t=time.perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Viewer.blend'),compress=True)
times['save_viewer']=time.perf_counter()-t
report=dict(dataset=args.dataset,mode=args.mode,repeat=args.repeat,times_seconds=times,
            image_steps_seconds=image_steps,
            holding=master_report,view_objects=len(viewer.objects),view_faces=sum(len(o.data.polygons) for o in viewer.objects),
            unique_view_materials=len(used_materials),images=len(bpy.data.images),
            bytes=(dest/'Viewer.blend').stat().st_size,
            notes='PNG generation is measured separately. Base-open time is included; blank masters remain in the saved file. Reverse pairs share populated materials/images, but not mesh material-slot arrays.')
(dest/f'load-{args.repeat}.json').write_text(json.dumps(report,indent=2))
print('POPULATE_COMPLETE',json.dumps(report),flush=True)
