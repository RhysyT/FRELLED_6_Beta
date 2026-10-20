"""Projection clipping attachments remain unchanged across repeated stack switches."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths,regions,figure_preview as preview,geometry
OUT=work_paths.directory('Region clip projection cache')
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==work_paths.root()/'config'
bpy.context.preferences.use_preferences_save=False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=False)
scene=bpy.context.scene
scene['frelled_dataset']='projection-cache-check'
scene['frelled_mode']='3D'
owner=regions.create(bpy.context,'Cache_001','CUBOID',(8,8,8),np.diag([8,8,8]))
for item in bpy.context.selected_objects:item.select_set(False)
owner.select_set(True);bpy.context.view_layer.objects.active=owner
scene.frelled.region_clip=True
space=SimpleNamespace(region_3d=SimpleNamespace(view_perspective='ORTHO'),shading=SimpleNamespace(type='MATERIAL'))
stacks={}
for projection in ('XY','XZ','ZY'):
    coll=bpy.data.collections.new(projection);scene.collection.children.link(coll)
    coll['frelled_owner']='projection-cache-check';coll['frelled_mode']='3D';coll['projection']=projection
    mesh=bpy.data.meshes.new(projection);ob=bpy.data.objects.new(projection,mesh);coll.objects.link(ob)
    ob['frelled_owner']='projection-cache-check'
    for index in range(4):
        mat=bpy.data.materials.new(projection+' '+str(index));mat.use_nodes=True
        mat['frelled_owner']='projection-cache-check';mat['slice_index']=index
        mesh.materials.append(mat)
    stacks[projection]=ob
bpy.context.view_layer.update()
def switch(projection):
    geometry.apply_projection(scene,projection,False)
    bpy.context.view_layer.update()
    preview.sync(scene,space,bpy.context.view_layer,bpy.context.evaluated_depsgraph_get())
def graph(mat):
    return (tuple(n.as_pointer() for n in mat.node_tree.nodes),
            tuple((l.from_socket.as_pointer(),l.to_socket.as_pointer()) for l in mat.node_tree.links))
checks=[]
def check(label,value):
    assert value,label
    checks.append(label);print('PASS: '+label,flush=True)

snapshots={}
for projection in stacks:
    switch(projection)
    snapshots[projection]=[graph(mat) for mat in stacks[projection].data.materials]
check('First visits attach clipping to all three projection stacks',all(len(mat.node_tree.nodes)==3 for ob in stacks.values() for mat in ob.data.materials))
for i in range(4):
    for projection in stacks:switch(projection)
check('Revisiting projections preserves every material node and link',all(snapshots[p]==[graph(mat) for mat in ob.data.materials] for p,ob in stacks.items()))
group=preview.groups(scene)[0]
owner.location.x+=2
switch('XY')
check('Moving the region reuses the shared clipping group on every stack',preview.groups(scene)[0]==group and group.users==12)
scene.frelled.region_clip=False
switch('XY')
check('Turning clipping off cleans masks from visible and hidden stacks',not preview.groups(scene) and all(len(mat.node_tree.nodes)==2 for ob in stacks.values() for mat in ob.data.materials))
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
