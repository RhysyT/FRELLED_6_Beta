"""Non-camera region clipping selection, camera precedence and saved settings."""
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
from viewer import work_paths,figure_preview as preview,figure_export as export,regions,saving
OUT=work_paths.directory('Region clip checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==work_paths.root()/'config'
bpy.context.preferences.use_preferences_save=False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'),use_scripts=False)
scene=bpy.context.scene
target=scene.objects['Figure_001']
cam=export.camera_for(scene,target)
other=regions.create(bpy.context,'Clip_001','CUBOID',(200,30,50),np.diag([10,10,10]))
scene['frelled_dataset']='region-clip-check'
mesh=bpy.data.meshes.new('Region clip fixture')
ob=bpy.data.objects.new('Region clip fixture',mesh)
scene.collection.objects.link(ob);ob['frelled_owner']='region-clip-check'
mat=bpy.data.materials.new('Region clip fixture');mat.use_nodes=True
mat['frelled_owner']='region-clip-check';mat['slice_index']=0
mesh.materials.append(mat)
space=SimpleNamespace(region_3d=SimpleNamespace(view_perspective='ORTHO'),
                      shading=SimpleNamespace(type='MATERIAL'),use_local_camera=False,camera=cam)
scene.camera=cam
checks=[]
def check(label,value):
    assert value,label
    checks.append(label);print('PASS: '+label,flush=True)
def select(*objects):
    for item in bpy.context.selected_objects:item.select_set(False)
    for item in objects:item.select_set(True)
    bpy.context.view_layer.objects.active=objects[0] if objects else None
def sync():
    bpy.context.view_layer.update()
    preview.sync(scene,space,bpy.context.view_layer,bpy.context.evaluated_depsgraph_get())
def owner():return preview.target(scene,space,bpy.context.view_layer)

select(target)
check('Ordinary-view clipping defaults off',not scene.frelled.region_clip)
sync()
check('A selected region alone does not activate clipping',not preview.groups(scene))
scene.frelled.region_clip=True
sync()
check('Region clip uses the single selected active region',owner()==target and len(preview.groups(scene))==1)
group=preview.groups(scene)[0]
old=group.nodes['Minimum 0'].inputs[1].default_value
target.location.x+=2
sync()
check('Region edits update ordinary-view clipping',group.nodes['Minimum 0'].inputs[1].default_value!=old)
select(other)
sync()
check('Changing the active region changes the clipping target',owner()==other and preview.groups(scene)[0]==group)
select(target,other)
sync()
check('Selecting multiple regions releases clipping',owner() is None and not preview.groups(scene))
select()
sync()
check('Deselecting all regions releases clipping',not preview.groups(scene))
select(ob,target)
sync()
check('An active non-region object does not clip a selected region',not preview.groups(scene))
select(other)
space.region_3d.view_perspective='PERSP'
sync()
check('Region clip also works in ordinary perspective view',owner()==other and bool(preview.groups(scene)))
space.region_3d.view_perspective='CAMERA'
cam.data.frelled_image.clip_fits=False
sync()
check('Camera Clip FITS off overrides ordinary Region clip',owner() is None and not preview.groups(scene))
cam.data.frelled_image.clip_fits=True
sync()
check('Camera clipping uses its owner despite another active region',owner()==target and bool(preview.groups(scene)))
space.region_3d.view_perspective='ORTHO'
sync()
check('Leaving the camera resumes ordinary active-region clipping',owner()==other)
scene.frelled.region_clip=False
sync()
check('Disabling Region clip removes its temporary shader',not preview.groups(scene) and len(mat.node_tree.nodes)==2)
scene.frelled.region_clip=True
select(target)
sync()
# This material-only fixture has no dataset manifest. Remove its diagnostic token
# before saving, leaving the mask in place for the save-pre cleanup check.
del scene['frelled_dataset']
path=OUT/'Project/region-clip.blend'
assert saving.save_project(str(path),show_save_modified_images_dialog=False)=={'FINISHED'}
check('Saving removes the temporary ordinary-view mask',not preview.groups())
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
check('Project reopen retains Region clip independently of camera settings',bpy.context.scene.frelled.region_clip and export.camera_for(bpy.context.scene,bpy.context.scene.objects['Figure_001']).data.frelled_image.clip_fits)
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
