"""Bounded median tracking, camera ownership and persistence checks in Blender."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import particles, particle_runtime, particle_tracking as tracking
from viewer import camera_animation as animation, figure_export, saving, work_paths

OUT = work_paths.directory('Checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS:', label, flush=True)


def near(left, right, tolerance=.01):
    return (Vector(left) - Vector(right)).length < tolerance


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled['spectral_stretch'] = 1.
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.mesh.primitive_cube_add(size=10, location=(40, 50, 60))
region = bpy.context.object
region['frelled_region'] = True
cam = figure_export.create(bpy.context, region)
p = cam.data.frelled_animation
p.altitude, p.azimuth, p.distance = 25, 35, 80
p.target_x += 2
p.target_y += 3
p.target_z -= 4
offsets = tuple(p.get('offset_' + axis, 0.) for axis in 'xyz')
original_target = animation.target_position(cam).copy()

t = np.linspace(-5, 5, 90)
xyz = np.vstack((np.column_stack((t, t * 2, t * 3)), np.full((10, 3), 1e6)))
translations = np.array(((0, 0, 0), (10000, -20000, 30000), (-50000, 80000, -10000)))
source = OUT / 'moving.txt'
np.savetxt(source, np.vstack([np.column_stack((xyz + shift, np.ones((100, 4))))
                            for shift in translations]))
bpy.ops.frelled.particle_add()
a = particles.active(scene)
a['particles_per_frame'] = 100
a.filepath = str(source)
check('Animation fixture loaded', a.loaded and (a.start_frame, a.end_frame) == (1, 3))
scene.frame_set(1)
a.track = True
target = tracking.tracker(a)
expected = np.median(xyz[:, [0, 2, 1]], axis=0)
check('Track activates at the component-wise median', a.track and target and near(target.location, expected))
check('Hidden empty is unselectable and excluded from rendering', target.hide_get() and target.hide_select and target.hide_render)
check('One selected existing region camera is attached', a.tracking_camera == cam)
check('Camera target equals the tracking median', near(animation.target_position(cam), expected))
check('Camera offset values remain untouched', tuple(p.get('offset_' + axis, 0.) for axis in 'xyz') == offsets)
spaces = list(tracking.view_spaces(scene))
check('Viewports lock to the hidden target', spaces and all(s.lock_object == target for s in spaces))
check('Initial framing rejects the distant 10 percent', all(s.region_3d.view_distance < 1000 for s in spaces))

spaces[0].region_3d.view_distance = 123
rotation = spaces[0].region_3d.view_rotation.copy()
scene.frame_set(2)
expected = np.median((xyz + translations[1])[:, [0, 2, 1]], axis=0)
check('Frame changes follow a distant displacement', near(target.location, expected))
check('Tracking preserves zoom and view rotation', spaces[0].region_3d.view_distance == 123 and spaces[0].region_3d.view_rotation == rotation)
check('Camera follows the same frame without handler lag', near(animation.target_position(cam), expected) and abs((cam.location - Vector(expected)).length - p.distance) < .02)
p.target_x = 99999
check('Camera target setters are blocked while tracking', near(animation.target_position(cam), expected) and tuple(p.get('offset_' + axis, 0.) for axis in 'xyz') == offsets)
p.altitude, p.azimuth, p.distance = -20, 120, 90
check('Camera rotation and distance remain editable', abs((cam.location - Vector(expected)).length - 90) < .02)
bpy.ops.object.select_all(action='DESELECT')
scene.frame_set(3)
check('Camera attachment survives selection changes', a.tracking_camera == cam and near(animation.target_position(cam), target.location))
a.visible = False
scene.frame_set(1)
check('Invisible tracking sources still follow their particles', near(target.location, np.median(xyz[:, [0, 2, 1]], axis=0)))
scene.frelled['spectral_stretch'] = 2.
particle_runtime.update_scene(scene)
expected = np.median(xyz[:, [0, 2, 1]], axis=0) * (1, 2, 1)
check('Tracking uses the displayed coordinate mapping and stretch', near(target.location, expected))
bpy.data.objects.remove(target, do_unlink=True)
tracking.sync(scene)
target = tracking.tracker(a)
check('Deleted target is rebuilt at the current position', target is not None and near(target.location, expected))

a.track = False
check('Disabling removes the empty and viewport lock', tracking.tracker(a) is None and all(s.lock_object is None for s in spaces))
check('Camera target and offsets return to their original values', near(animation.target_position(cam), original_target) and tuple(p.get('offset_' + axis, 0.) for axis in 'xyz') == offsets)
check('Camera target editing returns after tracking', tracking.camera_component(cam) is None)

single = OUT / 'single.txt'
np.savetxt(single, [[7, 8, 9], [70, 80, 90]])
bpy.ops.frelled.particle_add()
b = particles.active(scene)
b['particles_per_frame'] = 1
b.filepath = str(single)
spaces[0].region_3d.view_distance = 321
b.track = True
check('Single-particle source tracks its exact position', near(tracking.tracker(b).location, (7, 18, 8)))
check('Single-particle activation preserves zoom', spaces[0].region_3d.view_distance == 321)
check('No selected region means no camera attachment', b.tracking_camera is None)
a.track = True
check('Enabling another component transfers tracking', a.track and not b.track and tracking.tracker(b) is None)
b.track = True
check('Transfer is reversible and preserves single-point tracking', b.track and not a.track and near(tracking.tracker(b).location, (7, 18, 8)))
scene.frame_set(2)
check('Single-particle animation tracks exact new position', near(tracking.tracker(b).location, (70, 180, 80)))

# Reattach the region camera before saving, then deselect to test persisted ownership.
b.track = False
region.select_set(True)
bpy.context.view_layer.objects.active = region
b.track = True
bpy.ops.object.select_all(action='DESELECT')
project = OUT / 'Project' / 'tracking.blend'
check('Save with the maintained project helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
a, b = scene.frelled_particles.components
cam = b.tracking_camera
check('Tracking and camera ownership survive reopening', b.track and cam is not None and tracking.tracker(b) is not None)
check('Reopened camera tracks the saved current frame', near(animation.target_position(cam), (70, 180, 80)))
scene.frame_set(1)
check('Reopened source continues to track', near(animation.target_position(cam), (7, 18, 8)))
check('Saved tracker has no duplicates', sum(ob.get(tracking.TAG) == b.uid for ob in scene.objects) == 1)
viewer.unregister()
check('Unregister cleans up tracking empties', not any(ob.get(tracking.TAG) for ob in bpy.data.objects))
viewer.register()
scene = bpy.context.scene
a, b = scene.frelled_particles.components
check('Re-register resumes saved tracking and camera ownership', b.track and b.tracking_camera is not None and tracking.tracker(b) is not None)
scene.frelled_particles.index = 1
bpy.ops.frelled.particle_remove()
check('Removing the tracked component cleans up camera override and empty', len(scene.frelled_particles.components) == 1 and not any(ob.get(tracking.TAG) for ob in scene.objects))

# A source sequence holds its previous file across a missing frame.
for frame_number, location in ((1, (1, 2, 3)), (3, (100, 200, 300))):
    np.savetxt(OUT / f'gap_{frame_number:03}.txt', [location])
a['animation_source'] = 1  # SEQUENCE, avoiding a reload until the source is replaced.
a.filepath = str(OUT / 'gap_001.txt')
a.track = True
scene.frame_set(2)
check('Missing sequence frame tracks the held previous file', near(tracking.tracker(a).location, (1, 6, 2)))
scene.frame_set(3)
check('Variable sequence continues to the next available frame', near(tracking.tracker(a).location, (100, 600, 200)))
a.display_method = 'NATIVE'
check('Native display retains the same tracking target', near(tracking.tracker(a).location, (100, 600, 200)))
a.mode = 'SPH'
check('SPH display retains the same tracking target', near(tracking.tracker(a).location, (100, 600, 200)))
a.filepath = str(OUT / 'missing.txt')
check('A failed source load releases tracking', not a.track and tracking.tracker(a) is None)
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps({'passed': len(checks), 'checks': checks}, indent=2))
print(f'Particle tracking: {len(checks)} checks passed', flush=True)
