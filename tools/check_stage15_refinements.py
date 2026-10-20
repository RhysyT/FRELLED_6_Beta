"""Timeline/slice coexistence, default destinations and generous depth bounds."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import camera_animation as animation, figure_export as figures
from viewer import work_paths, regions, modes, geometry, sampling, project_folder, saving
OUT = work_paths.directory('Stage15 refinement checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
scene = bpy.data.scenes.new('Refinement checks')
bpy.context.window.scene = scene
scene['frelled_viewer'] = True
target = regions.create(bpy.context, 'CameraTarget_001', 'CUBOID', (5, 3, 2), np.diag([1., 1., 1.]))
cam = figures.create(bpy.context, target)
scene.camera = cam
p = cam.data.frelled_animation
project_folder.set_directory(scene, str(OUT/'Project'))
checks = []

def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)

check('Unchosen output field displays the default Movies path', Path(p.filepath).parent == OUT/'Project/Movies')
scene.frame_start, scene.frame_end = 17, 310
p.turn_frames = 20
check('Rotation sets timeline availability to one full turn', (scene.frame_start, scene.frame_end) == (1, 20))
scene.frame_set(11)
angle, position = p.azimuth, cam.location.copy()
p.distance *= 2
bpy.context.view_layer.update()
check('Distance remains adjustable during rotation without changing phase', p.azimuth == angle and
      abs((cam.location-animation.target_position(cam)).length-p.distance) < 1e-5 and
      (cam.location-position).length > .1)
p.turn_frames = 0
check('Disabling 3D rotation restores the prior timeline range', (scene.frame_start, scene.frame_end) == (17, 310))

shape = [7, 5, 11]
projections, indices = {}, sampling.indices(shape)
folder = OUT/'Slices'
folder.mkdir(exist_ok=True)
for projection, axis in sampling.AXIS.items():
    projections[projection] = []
    dims = [n for i, n in enumerate(shape) if i != axis]
    for index in indices[projection]:
        path = folder/f'{projection}-{index}.png'
        Image.fromarray(np.full(dims, 20000+index*2000, dtype=np.uint16)).save(path)
        projections[projection].append(str(path))
manifest = dict(version=2, success=True, source='synthetic-timeline-fixture', shape=shape,
                encoding=sampling.ENCODING, sparse_factor=0, settings=dict(low=0, high=1, log=False),
                indices=indices, projections=projections)
scene['frelled_manifest'] = json.dumps(manifest)
scene['frelled_dataset'] = 'timeline-fixture'
scene['frelled_projection'] = 'XY'
scene.frelled.show_fits = True
for _ in geometry.build_cube(scene, manifest, 'timeline-fixture', '2D'):
    pass
p.turn_frames = 20
modes.enter_timeline(scene)
scene['frelled_mode'] = '2D'
animation.sync(scene)
modes.sync_slice(scene)
scene.frame_set(15)
check('2D rotation can run beyond the active projection slice count', scene.frame_current == 15 and scene.frame_end == 20)
slice_ob = next(c.objects[0] for c in scene.collection.children if c.get('projection') == 'XY')
check('Beyond the last slice, 2D retains its last available image', slice_ob.get('frelled_frame') == 7)
p.turn_frames = 8
modes.sync_slice(scene)
check('2D range uses the longest imported projection when longer than rotation', scene.frame_end == 11)
scene.frame_set(9)
modes.project(scene, 'XZ')
check('Projection changes retain the rotation frame and full timeline range', scene.frame_current == 9 and scene.frame_end == 11)
p.turn_frames = 0
check('Disabling rotation restores active-projection slice behaviour', scene.frame_end == 5 and scene.frame_current <= 5)
scene['frelled_mode'] = '3D'
modes.leave_timeline(scene)
animation.sync(scene)
check('Leaving 2D after disabling rotation restores original 3D timeline', (scene.frame_start, scene.frame_end) == (17, 310))

p.projection = 'PERSP'
for distance in (.01, 20, 10000):
    p.distance = distance
    bpy.context.view_layer.update()
    cam.data.frelled_image.clip_fits = False
    figures.clipping(cam)
    points = [Vector((x,y,z)) for x in (0,11) for y in (0,7) for z in (0,5)]
    depths = [-(cam.matrix_world.inverted() @ v).z for v in points]
    check(f'Whole-cube far clipping has padding at distance {distance}', cam.data.clip_end > max(depths)+10)
    check(f'Near clipping admits all forward cube points at distance {distance}',
          all(depth <= 0 or depth >= cam.data.clip_start for depth in depths))
cam.data.frelled_image.clip_fits = True
mesh = bpy.data.meshes.new('Distant label bounds')
mesh.from_pydata([(-1,-1,-1),(1,1,1)], [], [])
label = bpy.data.objects.new('Distant label bounds', mesh)
scene.collection.objects.link(label)
label['frelled_mapping_region'] = target
label.location = cam.location+(cam.matrix_world.to_quaternion() @ Vector((0,0,-20000)))
bpy.context.view_layer.update()
figures.clipping(cam)
check('Region-associated axes and labels contribute depth bounds', cam.data.clip_end > 20001)
bpy.data.objects.remove(label, do_unlink=True)
p.distance, p.altitude, p.azimuth = 20, 15, 20
p.turn_frames = 20
scene.frame_set(4)
saving.save_project(str(OUT/'Project/refinements.blend'))
check('Default destination survives project saving', Path(p.filepath).parent == OUT/'Project/Movies')
(OUT/'checks.json').write_text(json.dumps(dict(success=True, count=len(checks), checks=checks), indent=2))
