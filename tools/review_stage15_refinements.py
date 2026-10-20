"""Full M33 frames, actual asynchronous cancellation, movie decoding and Timeline UI."""
import ast
import json
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from astropy.io import fits
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import camera_animation as animation, animation_recording as recording
from viewer import figure_export as figures, work_paths, runtime, geometry, sampling, project_folder
OUT = work_paths.directory('Stage15 refinement GPU checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'), use_scripts=True)
from viewer import figures as display_figures, region_annotations, region_figures
for cls in (display_figures.FRELLED_PT_figures, region_annotations.FRELLED_PT_annotations, region_figures.FRELLED_PT_region_figures):
    bpy.utils.unregister_class(cls)
bpy.utils.unregister_class(animation.FRELLED_PT_camera_animation)
animation.FRELLED_PT_camera_animation.bl_options = set()
bpy.utils.register_class(animation.FRELLED_PT_camera_animation)
fixture = ast.parse((REPO/'tools/review_stage15_camera_animation.py').read_text())
function = next(n for n in fixture.body if isinstance(n, ast.FunctionDef) and n.name == 'build_volume')
exec(ast.unparse(function).replace('np.linspace(0, data.shape[axis] - 1, 16, dtype=int).tolist()',
                                 'list(range(data.shape[axis]))'), globals())
checks, evidence = [], {}
state = {'step': 0}

def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def snapshot(scene, space):
    r = scene.render
    return (scene.frame_current, scene.frame_start, scene.frame_end, r.filepath,
            r.image_settings.media_type, r.image_settings.file_format,
            scene.eevee.taa_samples, scene.eevee.taa_render_samples,
            space.overlay.show_overlays, space.show_gizmo, space.region_3d.view_perspective)

def start(cam, format, name, end):
    p = cam.data.frelled_animation
    p.format, p.filepath, p.start, p.end = format, str(OUT/'Project/Movies'/name), 1, end
    # A new button event supplies a fresh area context. In particular the
    # diagnostic redraw before Cancel may clear a timer's outer area override.
    window = next(w for w in bpy.context.window_manager.windows if w.scene == cam.users_scene[0])
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=area, region=region):
        result = bpy.ops.frelled.camera_animation()
    check('Panel recording command returns with the job running', result == {'FINISHED'} and recording.active is not None)

def pixels(image):
    image.colorspace_settings.name = 'Non-Color'
    result = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(result)
    return result.reshape(-1,4)[:,:3]*255

def step():
    try:
        scene = bpy.context.scene
        area = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        with bpy.context.temp_override(area=area, region=region):
            target = scene.objects['Figure_001']
            cam = figures.camera_for(scene, target)
            p, image = cam.data.frelled_animation, cam.data.frelled_image
            i = state['step']
            if i == 0:
                runtime.setup()
                for cb in (runtime.tick, runtime.setup):
                    if bpy.app.timers.is_registered(cb): bpy.app.timers.unregister(cb)
                build_volume(scene)
                check('Performance fixture contains all 650 M33 planes', sum(len(c.objects[0].data.polygons) for c in scene.collection.children if c.get('frelled_owner') == 'stage15-m33') == 650)
                space.show_region_toolbar, space.show_region_ui = False, True
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
                for ob in bpy.context.selected_objects: ob.select_set(False)
                target.select_set(True)
                bpy.context.view_layer.objects.active = target
                figures.sync(scene)
                p.altitude, p.azimuth, p.distance = 20, 30, 500
                p.target_x, p.target_y, p.target_z = target.location
                p.projection = 'PERSP'
                image.width, image.height, image.perspective_fov = 1000, 800, 50
                image.clip_fits = False
                figures.view(bpy.context, cam)
                project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
                p.filepath = ''
                check('Inline field shows default Movies destination', Path(p.filepath).parent == OUT/'Project/Movies')
                p.turn_frames = 120
                scene.frame_set(4)
                state['before'] = snapshot(scene, space)
            elif i == 1:
                timeline = next(a for a in bpy.context.window.screen.areas if a.type == 'DOPESHEET_EDITOR')
                tr = next(r for r in timeline.regions if r.type == 'WINDOW')
                left = tr.view2d.region_to_view(0,0)[0]
                right = tr.view2d.region_to_view(tr.width,0)[0]
                evidence['timeline'] = dict(left=left, right=right, expected_left=-10.9, expected_right=131.9)
                check('Timeline view has approximately ten percent padding at both ends', abs(left+10.9)<2 and abs(right-131.9)<2)
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel-idle.png'))
                start(cam, 'PNG', 'cancel.png', 200)
                check('Animation uses 16 samples when the viewport has unlimited samples', scene.eevee.taa_samples == 16)
            elif i == 2:
                if recording.active and len(recording.active.frames) < 3: return .05
                check('Cancel is available while frame capture is active', recording.active is not None)
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel-rendering.png'))
                bpy.ops.frelled.cancel_camera_animation()
                check('Cancel stops the timer before the recording range completes', recording.active is None and recording.last_result['status']=='Cancelled' and recording.last_result['frames']<200)
                check('Cancel retains completed sequence frames', len(list((OUT/'Project/Movies').glob('cancel_*.png'))) == recording.last_result['frames'])
                check('Cancelled capture restores frame, output, sampling and viewport', snapshot(scene, space) == state['before'])
                p.format = 'MP4'
                p.filepath = str(OUT/'Project/Movies/cancel-movie.mp4')
                Path(p.filepath).write_bytes(b'Existing movie to preserve on cancellation')
                start(cam, 'MP4', 'cancel-movie.mp4', 2)
            elif i == 3:
                if recording.active and recording.active.process is None: return .05
                check('Movie encoding runs in a separately cancellable process', recording.active is not None and recording.active.process.poll() is None)
                process = recording.active.process
                bpy.ops.frelled.cancel_camera_animation()
                check('Cancel stops the owned encoder process', process.poll() is not None and recording.active is None)
                check('Cancelling a movie preserves any existing destination', (OUT/'Project/Movies/cancel-movie.mp4').read_bytes() == b'Existing movie to preserve on cancellation')
                check('Cancelling encoding restores viewer state', snapshot(scene, space) == state['before'])
                start(cam, 'PNG', 'whole-cube.png', 4)
            elif i == 4:
                if recording.active: return .05
                check('Whole-cube sequence completes successfully', recording.last_result['status']=='Saved' and recording.last_result['frames']==4)
                evidence['whole_cube'] = recording.last_result
                image.clip_fits = True
                start(cam, 'PNG', 'region.png', 4)
            elif i == 5:
                if recording.active: return .05
                check('Clipped region sequence completes successfully', recording.last_result['status']=='Saved' and recording.last_result['frames']==4)
                evidence['region'] = recording.last_result
                start(cam, 'MP4', 'success.mp4', 4)
            elif i == 6:
                if recording.active: return .05
                check('Asynchronous MP4 finishes successfully', recording.last_result['status']=='Saved')
                evidence['movie'] = recording.last_result
                path = OUT/'Project/Movies/success.mp4'
                clip = bpy.data.movieclips.load(str(path))
                check('Encoded movie has exact frame count and dimensions', clip.frame_duration==4 and tuple(clip.size)==(1000,800))
                bpy.data.movieclips.remove(clip)
                movie = bpy.data.images.load(str(path))
                reference = bpy.data.images.load(str(OUT/'Project/Movies/region_0001.png'))
                difference = abs(pixels(movie)-pixels(reference))
                evidence['movie_colour_difference'] = dict(mean=float(difference.mean()), percentile99=float(np.quantile(difference,.99)))
                check('Movie encoding preserves displayed colours', difference.mean()<2 and np.quantile(difference,.99)<15)
                bpy.data.images.remove(movie)
                bpy.data.images.remove(reference)
                check('Successful recording also restores viewer state', snapshot(scene, space) == state['before'])
                p.turn_frames = 0
                image.width, image.height = 640, 480
                for distance, angle in ((.01,45),(500,220)):
                    p.distance, p.azimuth = distance, angle
                    for clip_fits in (False, True):
                        image.clip_fits = clip_fits
                        bpy.context.view_layer.update()
                        animation.prepare_view(scene, cam)
                        figures.clipping(cam)
                        figures.capture(bpy.context, cam, str(OUT/f'clipping-{distance}-{clip_fits}.png'), 'PNG')
                        check(f'Generous clipping admits visible region bounds at distance {distance}, clip {clip_fits}',
                              cam.data.clip_start<=.01 and cam.data.clip_end>max(-(cam.matrix_world.inverted()@v).z for v in figures.corners(target)))
                (OUT/'checks.json').write_text(json.dumps(dict(success=True, count=len(checks), checks=checks, evidence=evidence), indent=2))
                bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
                return None
        state['step'] += 1
        return .15
    except Exception:
        recording.cancel()
        (OUT/'error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
        return None

bpy.app.timers.register(step, first_interval=4)
