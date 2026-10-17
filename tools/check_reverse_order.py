"""Controlled alpha-stack test of duplication, normals and draw order."""
import bpy
import bmesh
import runpy
import json
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root/'feasibility/ngc2903_imports/reverse_order'
out.mkdir(parents=True,exist_ok=True)
helpers=runpy.run_path(str(root/'tools/ngc2903_runtime.py'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=1
scene.render.resolution_x=scene.render.resolution_y=32
scene.render.resolution_percentage=100
scene.render.filter_size=.01
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
world=bpy.data.worlds.new('Black')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
scene.world=world
values=[.2,.5,.8]
for i,s in enumerate(values):
    mat=bpy.data.materials.new(str(i))
    mat.use_nodes=True
    mat.surface_render_method='BLENDED'
    mat.use_transparency_overlap=True
    mat.use_backface_culling=False
    nodes=mat.node_tree.nodes
    nodes.clear()
    e=nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value=(s,s,s,1)
    tr=nodes.new('ShaderNodeBsdfTransparent')
    mix=nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=s
    output=nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(tr.outputs[0],mix.inputs[1])
    mat.node_tree.links.new(e.outputs[0],mix.inputs[2])
    mat.node_tree.links.new(mix.outputs[0],output.inputs['Surface'])
    mesh=bpy.data.meshes.new(str(i))
    mesh.from_pydata([(-1,-1,i-1),(1,-1,i-1),(1,1,i-1),(-1,1,i-1)],[],[(0,1,2,3)])
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(str(i),mesh)
    scene.collection.objects.link(ob)
    ob.select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects['0']
bpy.ops.object.join()
base=bpy.context.object
base.name='Base'
base.hide_render=True
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=1.8
results=[]
for mode in ('unchanged','duplicate','duplicate_flip_normals','reverse_faces','reverse_material_slots'):
    bpy.ops.object.select_all(action='DESELECT')
    base.select_set(True)
    bpy.context.view_layer.objects.active=base
    if mode!='unchanged':
        bpy.ops.object.duplicate(linked=False)
    ob=bpy.context.object
    ob.hide_render=False
    if mode=='duplicate_flip_normals':
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data)
        bm.free()
    elif mode=='reverse_faces':
        old=ob.data
        mesh=bpy.data.meshes.new('Reversed faces')
        mesh.from_pydata([v.co[:] for v in old.vertices],[],[p.vertices[:] for p in reversed(list(old.polygons))])
        for mat in old.materials:
            mesh.materials.append(mat)
        for face,previous in zip(mesh.polygons,reversed(list(old.polygons))):
            face.material_index=previous.material_index
        ob.data=mesh
    elif mode=='reverse_material_slots':
        helpers['set_material_order'](ob.data,True)
    for sign in (1,-1):
        cam.location=(0,0,sign*6)
        cam.rotation_euler=(0,0,0) if sign==1 else (0,np.pi,0)
        scene.render.filepath=str(out/f'{mode}_{sign}.png')
        bpy.ops.render.render(write_still=True)
        actual=float(np.asarray(Image.open(scene.render.filepath))[16,16,0])/255
        expected=0
        for s in (values if sign==1 else values[::-1]):
            expected=s*s+expected*(1-s)
        expected=1.055*expected**(1/2.4)-.055
        results.append(dict(mode=mode,sign=sign,actual=actual,expected=expected,error=abs(actual-expected),passed=abs(actual-expected)<.01))
    if ob==base:
        base.hide_render=True
    else:
        bpy.data.objects.remove(ob,do_unlink=True)
(out/'results.json').write_text(json.dumps(results,indent=2))
print('REVERSE_ORDER_RESULTS',json.dumps(results),flush=True)
