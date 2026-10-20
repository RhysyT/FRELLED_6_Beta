"""Camera mathematics, frame semantics, mode framing and project persistence."""
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import camera_animation as animation, figure_export as figures, work_paths
from viewer import saving, project_folder, region_axes, map_legend

OUT = work_paths.directory('Camera animation checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'),
                         use_scripts=False)
scene = bpy.context.scene
target = scene.objects['Figure_001']
cam = figures.camera_for(scene, target)
figures.sync(scene)
p, image = cam.data.frelled_animation, cam.data.frelled_image
checks = []


def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)


def close(left, right, tolerance=1e-4):
    return (Vector(left)-Vector(right)).length < tolerance


check('Existing camera adopts orbit controls without moving', close(animation.target_position(cam),
      cam.location+(cam.matrix_world.to_quaternion() @ Vector((0, 0, -p.distance)))))
p.altitude, p.azimuth, p.distance = 30, 90, 80
bpy.context.view_layer.update()
expected = animation.target_position(cam)+Vector((80*math.cos(math.pi/6), 0, 40))
check('Altitude, azimuth and distance give the expected world position', close(cam.location, expected))
direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
check('Orbit camera points at its target', direction.dot((animation.target_position(cam)-cam.location).normalized()) > .99999)
p.target_x += 4
p.target_y -= 3
p.target_z += 2
bpy.context.view_layer.update()
check('Target controls change the aim while retaining orbital distance', abs((cam.location-animation.target_position(cam)).length-80) < 1e-4)
old = cam.location.copy()
target.location.x += 7
bpy.context.view_layer.update()
animation.sync(scene)
bpy.context.view_layer.update()
check('Camera target follows region movement', close(cam.location, old+Vector((7, 0, 0))))

image.fov = 91
p.projection = 'PERSP'
check('First perspective mode uses 50 degrees', abs(math.degrees(cam.data.angle)-50) < 1e-4)
image.perspective_fov = 63
p.projection = 'ORTHO'
check('Orthographic FOV survives switching modes', abs(cam.data.ortho_scale-91) < 1e-5)
p.projection = 'PERSP'
check('Perspective FOV survives switching modes', abs(math.degrees(cam.data.angle)-63) < 1e-4)
for mode in ('ORTHO', 'PERSP'):
    p.projection = mode
    for width, height in ((1000, 1000), (1200, 600), (600, 1200)):
        image.width, image.height = width, height
        figures.auto(bpy.context, cam)
        figures.dimensions(scene, cam)
        bpy.context.view_layer.update()
        points = figures.corners(target)
        for coll in (*region_axes.collections(scene), *map_legend.collections(scene)):
            if coll.get('frelled_mapping_region') == target:
                points.extend(v for ob in coll.objects if ob.visible_get() for v in figures.corners(ob))
        coords = [world_to_camera_view(scene, cam, v) for v in points]
        check(f'{mode} Auto fits region and labels at {width}x{height}',
              all(v.z > 0 and -.0001 <= v.x <= 1.0001 and -.0001 <= v.y <= 1.0001 for v in coords))

p.altitude, p.azimuth, p.distance = 20, 15, 90
scene.frame_set(1)
first = cam.location.copy()
p.turn_frames = 120
check('Rotation locks native location, rotation and scale', all(cam.lock_location) and all(cam.lock_rotation) and all(cam.lock_scale))
scene.frame_set(31)
check('Quarter turn at frame 31 updates displayed azimuth', abs(p.azimuth-105) < 1e-4)
check('Frame handler moves camera without the runtime timer', not close(cam.location, first))
scene.frame_set(121)
check('A complete turn returns to frame 1 position', close(cam.location, first))
scene.frame_set(61)
check('Non-one recording starts preserve the frame-1 phase', abs(p.azimuth-195) < 1e-4)
before = cam.matrix_world.copy()
cam.location += Vector((100, 20, 30))
bpy.context.view_layer.update()
animation.sync(scene)
bpy.context.view_layer.update()
check('Animated camera rejects native manual repositioning', close(cam.location, before.translation))
try:
    figures.auto(bpy.context, cam)
    blocked = False
except ValueError:
    blocked = True
check('Auto cannot reposition an animated camera', blocked)
p.turn_frames = 0
check('Stopping rotation preserves displayed angle and releases locks', abs(p.azimuth-195) < 1e-4 and not any(cam.lock_location))
p.distance = .001
bpy.context.view_layer.update()
figures.clipping(cam)
check('Inside-region camera has a small positive near plane and sufficient far depth',
      cam.data.clip_start <= .000101 and cam.data.clip_end > max(target.dimensions))
p.distance = 100000
bpy.context.view_layer.update()
figures.clipping(cam)
check('Far clipping follows a distant camera', cam.data.clip_end > 100000)

project = OUT/'Project'
project_folder.set_directory(scene, str(project))
check('New project creates Movies immediately', (project/'Movies').is_dir())
path = animation.output_path(scene, cam)
check('Default animation path is project Movies', path.parent == project/'Movies' and path.suffix == '.mp4')
p.filepath = str(path)
path.write_bytes(b'camera animation save-copy fixture')
p.turn_frames, p.start, p.end = 240, 33, 51
saved = (p.azimuth, p.distance, p.target_x, p.target_y, p.target_z, image.fov, image.perspective_fov)
saving.save_project(str(project/'animation.blend'))
copy = OUT/'Copy'
saving.save_project(str(copy/'animation.blend'), copy=True)
check('Save Copy preserves Movies and restores live camera output path', (copy/'Movies'/path.name).read_bytes() == path.read_bytes() and p.filepath == str(path))
bpy.ops.wm.open_mainfile(filepath=str(copy/'animation.blend'), use_scripts=False)
scene = bpy.context.scene
cam = figures.camera_for(scene, scene.objects['Figure_001'])
p, image = cam.data.frelled_animation, cam.data.frelled_image
check('Reopen retains all camera and rotation values', all(abs(a-b) < 1e-4 for a, b in zip(saved,
      (p.azimuth, p.distance, p.target_x, p.target_y, p.target_z, image.fov, image.perspective_fov))) and (p.start, p.end, p.turn_frames) == (33, 51, 240))
check('Save As rebases animation output to copied Movies', Path(p.filepath) == copy/'Movies'/path.name)
viewer.unregister()
viewer.register()
check('Frame handler registers exactly once after re-registration', bpy.app.handlers.frame_change_pre.count(animation.frame_changed) == 1)
(OUT/'checks.json').write_text(json.dumps(dict(success=True, count=len(checks), checks=checks), indent=2)+'\n')
