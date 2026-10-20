"""Bounded native/offscreen M33 render profiling in an isolated GUI."""
import ast
import json
from pathlib import Path
import sys
from time import perf_counter
import traceback
import bpy
import gpu
import numpy as np
from astropy.io import fits
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import camera_animation as animation, figure_export as figures, figure_preview, work_paths
from viewer import runtime, geometry, sampling
OUT = work_paths.directory('Stage15 render profile')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(Path(__import__('os').environ['FRELLED_STAGE14_FIXTURE'])), use_scripts=True)
fixture = ast.parse((REPO/'tools/review_stage15_camera_animation.py').read_text())
function = next(n for n in fixture.body if isinstance(n, ast.FunctionDef) and n.name == 'build_volume')
# Profile every supplied M33 plane, rather than the original 16-plane sample.
function_source = ast.unparse(function).replace('np.linspace(0, data.shape[axis] - 1, 16, dtype=int).tolist()', 'list(range(data.shape[axis]))')
exec(function_source, globals())

def step():
    try:
        scene = bpy.context.scene
        for cb in (runtime.setup, runtime.tick):
            if bpy.app.timers.is_registered(cb): bpy.app.timers.unregister(cb)
        area = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(area=area, region=region):
            shape = build_volume(scene)
            target = scene.objects['Figure_001']
            target.dimensions = (shape[2]*.8, shape[0]*.8, shape[1]*.8)
            cam = figures.camera_for(scene, target)
            figures.sync(scene)
            p = cam.data.frelled_animation
            p.altitude, p.azimuth, p.distance = 20, 30, 500
            p.target_x, p.target_y, p.target_z = target.location
            p.projection = 'PERSP'
            p.turn_frames = 120
            image = cam.data.frelled_image
            image.width, image.height = 1000, 800
            image.clip_fits = False
            figures.view(bpy.context, cam)
            results = []
            for samples in (64, 16):
                with figure_preview.suspended(scene), figures.capture_state(bpy.context, cam, animation=True):
                    scene.eevee.taa_samples = scene.eevee.taa_render_samples = samples
                    for frame in (1, 2, 3):
                        start = perf_counter()
                        scene.frame_set(frame)
                        animation.prepare_view(scene, cam)
                        bpy.context.view_layer.update()
                        prepared = perf_counter()
                        bpy.ops.render.opengl(write_still=False, view_context=True)
                        drawn = perf_counter()
                        scene.render.image_settings.file_format = 'PNG'
                        bpy.data.images['Render Result'].save_render(str(OUT/f'native-{samples}-{frame}.png'), scene=scene)
                        saved = perf_counter()
                        results.append(dict(method='native', samples=samples, frame=frame,
                            prepare=prepared-start, draw=drawn-prepared, write=saved-drawn))
                        print('PROFILE', results[-1], flush=True)
            print('GPU DOCUMENTATION', gpu.types.GPUOffScreen.draw_view3d.__doc__, flush=True)
            with figure_preview.suspended(scene), figures.capture_state(bpy.context, cam, animation=True):
                scene.eevee.taa_samples = scene.eevee.taa_render_samples = 16
                offscreen = gpu.types.GPUOffScreen(image.width, image.height, format='RGBA8')
                try:
                    for frame in (1, 2, 3):
                        start = perf_counter()
                        scene.frame_set(frame)
                        animation.prepare_view(scene, cam)
                        bpy.context.view_layer.update()
                        prepared = perf_counter()
                        projection = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=image.width, y=image.height)
                        offscreen.draw_view3d(scene, bpy.context.view_layer, area.spaces.active, region,
                            cam.matrix_world.inverted(), projection, do_color_management=True, draw_background=True)
                        drawn = perf_counter()
                        with offscreen.bind():
                            buf = gpu.state.active_framebuffer_get().read_color(0, 0, image.width, image.height, 4, 0, 'UBYTE')
                        pixels = np.frombuffer(buf, dtype=np.uint8).reshape(image.height, image.width, 4)
                        Image.fromarray(np.flipud(pixels[:,:,:3])).save(OUT/f'offscreen-{frame}.png', compress_level=3)
                        saved = perf_counter()
                        results.append(dict(method='offscreen', samples=16, frame=frame,
                            prepare=prepared-start, draw=drawn-prepared, write=saved-drawn))
                        print('PROFILE', results[-1], flush=True)
                finally: offscreen.free()
            (OUT/'profile.json').write_text(json.dumps(dict(shape=shape, results=results), indent=2))
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
    return None

bpy.app.timers.register(step, first_interval=4)
