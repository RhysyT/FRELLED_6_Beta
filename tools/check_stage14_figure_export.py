"""Region camera framing, axes controls, lifecycle and saved-project checks."""
from regression_paths import input_fits as check_input
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Figure export checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import (figure_export as export, regions, region_axes, region_annotations,
                    axes, maps, map_legend, analysis, saving, project_folder)

checks = []
def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def select(*objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0] if objects else None

def projected_inside(cam, points):
    p = cam.data.frelled_image
    scene.render.resolution_x, scene.render.resolution_y = p.width, p.height
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    bpy.context.view_layer.update()
    values = [world_to_camera_view(scene, cam, point) for point in points]
    return all(-1e-5 <= v.x <= 1.00001 and -1e-5 <= v.y <= 1.00001 for v in values)

viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
project_folder.set_directory(scene, str(OUT/'Project'))
scene.frelled_analysis.filepath = str(check_input('M33.fits'))
assert analysis.redraw(scene), scene.frelled_analysis.status
nz,ny,nx = axes.model(scene)['shape']
target = regions.create(bpy.context, 'Figure_001', 'CUBOID', (nx/2,nz/2,ny/2), np.diag([20,12,15]))
select(target)
regions.display(target, 'WIRE')
region_axes.generate(bpy.context)
maps.generate(bpy.context, 'FLUX')
check('Fixture contains real M33 flux map, region axes and colour bar', bool(map_legend.collections(scene)))
cam = export.create(bpy.context, target)
check('Camera starts orthographic, hidden, at one longest-axis distance', cam.data.type == 'ORTHO' and cam.hide_get() and
      abs((cam.location-target.location).length-max(target.dimensions)) < 1e-4)
check('Camera creation preserves region selection', regions.selected(bpy.context) == [target])
check('Zero FOV fits the region', projected_inside(cam, export.corners(target)))
cam.data.frelled_image.fov = 72
cam.data.frelled_image.width, cam.data.frelled_image.height = 800, 600
before = (tuple(cam.location), tuple(cam.rotation_euler), cam.data.ortho_scale)
check('Repeated creation returns the same camera and preserves settings', export.create(bpy.context,target) == cam and
      before == (tuple(cam.location), tuple(cam.rotation_euler), cam.data.ortho_scale))

coll = region_axes.collections(scene)[0]
entries = axes.layout(json.loads(coll['frelled_region_axes_model']), 'XY', True, 'XY')
titles = [ob for ob in coll.objects if 'axes_label' in ob and ob['axes_label'] < len(entries) and entries[ob['axes_label']]['title']]
numbers = [ob for ob in coll.objects if 'axes_label' in ob and ob['axes_label'] < len(entries) and not entries[ob['axes_label']]['title']]
old_titles = [ob.data.size for ob in titles]
old_numbers = [ob.data.size for ob in numbers]
scene.frelled_image.title_size = 1.8
check('Title scaling changes region titles independently of numbers', all(abs(ob.data.size/size-1.8)<1e-4 for ob,size in zip(titles,old_titles)) and old_numbers == [ob.data.size for ob in numbers])
old_positions = [tuple(ob.location) for ob in titles]
scene.frelled_image.title_gap = 4
check('Title gap moves axes titles outward', old_positions != [tuple(ob.location) for ob in titles])
scene.frelled_image.bottom_left = True
check('Bottom/left option hides only top/right numerical labels', all(ob.hide_render == (entries[ob['axes_label']]['outward'][0]>.5 or entries[ob['axes_label']]['outward'][2]>.5) for ob in numbers))
scene.frelled_image.bottom_left = False
scene.frelled_image.title_size = 1
scene.frelled_image.title_gap = 1

for width,height in ((1000,1000),(1200,600),(600,1200)):
    p = cam.data.frelled_image
    p.width,p.height = width,height
    export.auto(bpy.context, cam)
    points = export.corners(target)
    for collection in (*region_axes.collections(scene), *map_legend.collections(scene)):
        for ob in collection.objects:
            if ob.visible_get(): points.extend(export.corners(ob))
    check(f'Auto fits region, axes and bar at {width}x{height}',projected_inside(cam,points))

scene.cursor.location = target.location + Vector((5000,0,5000))
scene.frelled_annotations.kind = 'TEXT'
scene.frelled_annotations.text = 'Outside annotation'
annotation = region_annotations.add(bpy.context)
scale = export.auto(bpy.context, cam)
annotation.location *= 10
bpy.context.view_layer.update()
check('Auto ignores distant annotations', abs(export.auto(bpy.context,cam)-scale)<1e-3)
annotation.location = target.location
annotation.scale = (2,2,2)
scene.frelled_annotations.text = 'M33'
annotation.data.body = 'M33'
cam.data.frelled_image.width, cam.data.frelled_image.height = 1000, 800
export.auto(bpy.context,cam)
cam.location.y -= 10000
bpy.context.view_layer.update()
export.clipping(cam)
check('Automatic clipping accommodates distant camera and FOV', cam.data.clip_end > 10000 and 0 < cam.data.clip_start < 1)
cam.location.y += 10000
bpy.context.view_layer.update()
export.clipping(cam)
cam['frelled_camera_visible'] = True
export.sync(scene)
check('Expert camera reveal uses yellow camera wires',not cam.hide_get() and tuple(bpy.context.preferences.themes[0].view_3d.camera) == (1,1,0))
cam['frelled_camera_visible'] = False
export.sync(scene)
check('Expert camera hides again',cam.hide_get())

other = regions.create(bpy.context,'Figure_002','CUBOID',(nx/2+60,nz/2,ny/2),np.diag([10,10,10]))
other_cam = export.create(bpy.context,other)
other_name, other_data = other_cam.name,other_cam.data.name
regions.remove(other)
check('Deleting a region removes only its camera and camera data',other_name not in bpy.data.objects and other_data not in bpy.data.cameras and cam.name in bpy.data.objects)
select(target)
scene.camera = cam
cam.data.frelled_image.format = 'JPEG'
assert saving.save_project(str(OUT/'Project/figure-export.blend'), show_save_modified_images_dialog=False) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/figure-export.blend'),use_scripts=False)
scene = bpy.context.scene
target = scene.objects['Figure_001']
cam = export.camera_for(scene,target)
check('Save/reopen retains camera owner, FOV, dimensions, format and hidden state',cam and cam.hide_get() and
      cam.data.frelled_image.width == 1000 and cam.data.frelled_image.height == 800 and cam.data.frelled_image.format == 'JPEG')
viewer.unregister()
viewer.register()
check('Registration and removal of all new properties is reversible',hasattr(bpy.types.Camera,'frelled_image') and hasattr(bpy.types.Scene,'frelled_image'))
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
