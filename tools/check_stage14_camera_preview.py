"""Camera-preview mask lifecycle, transforms, materials and saved-project checks."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, figure_preview as preview, figure_export as export, regions, view_clipping, saving
OUT = work_paths.directory('Camera preview checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'),use_scripts=False)
scene = bpy.context.scene
target = scene.objects['Figure_001']
cam = export.camera_for(scene,target)
scene.camera = cam
scene['frelled_dataset'] = 'preview-check'
space = SimpleNamespace(region_3d=SimpleNamespace(view_perspective='CAMERA'),
                        shading=SimpleNamespace(type='MATERIAL'),use_local_camera=False,camera=cam)
mesh = bpy.data.meshes.new('Preview slice')
ob = bpy.data.objects.new('Preview slice',mesh)
scene.collection.objects.link(ob)
ob['frelled_owner'] = 'preview-check'
mat = bpy.data.materials.new('Preview slice');mat.use_nodes=True
mat['frelled_owner'] = 'preview-check';mat['slice_index']=0
mesh.materials.append(mat)
bpy.context.view_layer.update()
checks=[]
def check(label,value):
    assert value,label
    checks.append(label)
    print('PASS: '+label,flush=True)
def sync():
    bpy.context.view_layer.update()
    preview.sync(scene,space,bpy.context.view_layer,bpy.context.evaluated_depsgraph_get())
def node_count():return len(mat.node_tree.nodes)
def parameters(group):return bpy.data.images[group['frelled_clip_parameters']].pixels[:]
initial=node_count()
sync()
check('Camera view attaches exactly one FITS-only preview mask',len(preview.groups(scene))==1 and node_count()==initial+1)
group=preview.groups(scene)[0]
pointer=group.as_pointer()
for i in range(5):sync()
check('Stationary preview reuses its shader without accumulating nodes',preview.groups(scene)[0].as_pointer()==pointer and node_count()==initial+1)
old=parameters(group)[3]
target.location.x+=3
sync()
check('Moving the region updates the existing clipping box',preview.groups(scene)[0].as_pointer()==pointer and parameters(group)[3]!=old)
target.rotation_euler.y=.4
target.scale=(1.5,.8,1.2)
sync()
check('Rotated and scaled regions update the clipping plane directions',abs(parameters(group)[2])>.01)
cam.data.frelled_image.clip_fits=False
sync()
check('Turning Clip FITS off restores the original material',not preview.groups(scene) and node_count()==initial)
cam.data.frelled_image.clip_fits=True
sync()
space.region_3d.view_perspective='ORTHO'
sync()
check('Leaving camera view removes clipping',not preview.groups(scene) and node_count()==initial)
space.region_3d.view_perspective='CAMERA'
sync()
ob.hide_set(True)
sync()
check('Hiding FITS removes its preview resources',not preview.groups(scene) and node_count()==initial)
ob.hide_set(False)
sync()
other=regions.create(bpy.context,'Preview_001','CUBOID',(200,30,50),np.diag([10,10,10]))
other_cam=export.create(bpy.context,other)
space.use_local_camera=True;space.camera=other_cam
sync()
check('Switching to another managed camera uses its region',abs(parameters(preview.groups(scene)[0])[3]-old)>20)
space.camera=cam
sync()
alt_group,_=view_clipping.resources(scene)
view_clipping.attach(mat,alt_group)
preview.clear(scene)
check('Removing preview clipping preserves an existing Alt+B mask',node_count()==initial+1 and any(n.type=='GROUP' and n.node_tree==alt_group for n in mat.node_tree.nodes))
view_clipping.clear()
sync()
with preview.suspended(scene):
    check('Export suspension removes preview clipping',node_count()==initial and not preview.groups(scene))
# Background Blender has no visible camera area, so resume is tested by sync.
sync()
check('Preview can resume after a suspended capture',node_count()==initial+1)
regions.remove(target)
space.camera=None
sync()
check('Deleting the camera owner removes preview clipping',not preview.groups(scene) and node_count()==initial)
space.camera=other_cam
sync()
check('A remaining camera can create its own preview mask',bool(preview.groups(scene)))
# Keep a live preview mask, but remove the diagnostic dataset token before saving
# so normal dataset save hooks do not expect a loader manifest for this tiny mesh.
del scene['frelled_dataset']
path=OUT/'Project/camera-preview.blend'
other_camera_name=other_cam.name
assert saving.save_project(str(path),show_save_modified_images_dialog=False)=={'FINISHED'}
check('Project save removes temporary preview shader resources',not preview.groups() and node_count()==initial and not any(im.get('frelled_clip_parameters') for im in bpy.data.images))
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
scene=bpy.context.scene
check('Reopened project has no baked preview mask and retains Clip FITS',not preview.groups() and not any(im.get('frelled_clip_parameters') for im in bpy.data.images) and scene.objects[other_camera_name].data.frelled_image.clip_fits)
viewer.unregister();viewer.register()
check('Preview save hook unregisters and registers cleanly',bpy.app.handlers.save_pre.count(preview.before_save)==1)
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
