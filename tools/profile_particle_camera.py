"""Read-only profiling of a supplied particle project (never saves the blend)."""
import cProfile
import io
import json
import math
from pathlib import Path
import pstats
import sys
import time

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths

OUT = work_paths.directory('Particle camera profile')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import runtime, particle_runtime as rt, figure_export, camera_animation

viewer.register()
scene = bpy.context.scene
result = {
    'objects': len(scene.objects),
    'components': [{k: getattr(c, k) for k in (
        'name', 'loaded', 'particle_count', 'animation_source', 'filepath', 'track', 'mode', 'display_method')}
        for c in scene.frelled_particles.components],
    'cameras': [{'name': c.name, 'period': c.data.frelled_animation.turn_frames}
                for c in figure_export.cameras(scene)],
    'screens': [{'type': a.type, 'shading': a.spaces.active.shading.type,
                 'view': a.spaces.active.region_3d.view_perspective}
                for a in bpy.context.screen.areas if a.type == 'VIEW_3D'],
}

def measure(name, callback, count):
    profile = cProfile.Profile()
    start = time.perf_counter()
    profile.enable()
    for i in range(count):
        callback(i)
    profile.disable()
    result[name] = (time.perf_counter()-start)/count
    stream = io.StringIO()
    pstats.Stats(profile, stream=stream).strip_dirs().sort_stats('cumulative').print_stats(28)
    (OUT/(name+'.txt')).write_text(stream.getvalue())

measure('idle_tick', lambda _: runtime.tick(), 12)
measure('warm_idle_tick', lambda _: runtime.tick(), 40)
measure('camera_sync', lambda _: figure_export.sync(scene), 20)
measure('frame_set', lambda i: scene.frame_set(i+1), 12)
def collect_updates(scene, graph):
    idle_updates.append([(u.id.name, u.is_updated_transform, u.is_updated_geometry) for u in graph.updates])
idle_updates = []
bpy.context.view_layer.update()
bpy.app.handlers.depsgraph_update_post.append(collect_updates)
for _ in range(5):
    figure_export.sync(scene)
    bpy.context.view_layer.update()
bpy.app.handlers.depsgraph_update_post.remove(collect_updates)
result['idle_camera_depsgraph_updates'] = idle_updates
from mathutils import Euler, Matrix, Vector
for cam in figure_export.cameras(scene):
    p = cam.data.frelled_animation
    a, z = math.radians(p.altitude), math.radians(p.azimuth)
    direction = Vector((math.cos(a)*math.sin(z), -math.cos(a)*math.cos(z), math.sin(a)))
    desired = Matrix.LocRotScale(camera_animation.target_position(cam)+direction*p.distance,
                                Euler((math.pi/2-a, 0., z)), Vector((1, 1, 1)))
    result['camera_matrix_error'] = [[cam.matrix_world[i][j]-desired[i][j] for j in range(4)] for i in range(4)]
(OUT/'background.json').write_text(json.dumps(result, indent=2))
print('PARTICLE_CAMERA_PROFILE', json.dumps(result))

if not bpy.app.background:
    # Let normal startup and GPU allocation finish before measuring interaction.
    phases = iter(('outside_before', 'camera', 'outside_after', 'record', 'outside_recorded'))

    def next_phase():
        try:
            phase = next(phases)
        except StopIteration:
            (OUT/'viewport.json').write_text(json.dumps(result, indent=2))
            print('VIEWPORT_PROFILE', json.dumps(result), flush=True)
            bpy.ops.wm.quit_blender()
            return None
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        with bpy.context.temp_override(area=area, region=region):
            if phase == 'record':
                from viewer import animation_recording
                cam = scene.camera
                p = cam.data.frelled_animation
                p.start, p.end = 1, 250
                p.format = 'PNG'
                p.filepath = str(OUT/'capture/turntable.png')
                result['capture_size'] = [cam.data.frelled_image.width, cam.data.frelled_image.height]
                measure('record', lambda _: animation_recording.start(bpy.context, cam, asynchronous=False), 1)
            if (space.region_3d.view_perspective == 'CAMERA') != (phase == 'camera'):
                bpy.ops.view3d.view_camera()
            measure(phase+'_tick', lambda _: runtime.tick(), 40)
            measure(phase+'_redraw', lambda _: bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1), 12)
            measure(phase+'_frames', lambda i: (
                scene.frame_set(i+15), bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)), 12)
        print('PHASE', phase, flush=True)
        return 2.

    bpy.app.timers.register(next_phase, first_interval=5.)
