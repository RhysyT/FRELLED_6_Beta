"""Visible GPU checks: real M33 volume, clipping extremes, sequences and MP4."""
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
from viewer import camera_animation as animation, figure_export as figures, work_paths
from viewer import runtime, geometry, sampling, modes, figure_preview, saving, project_folder

OUT = work_paths.directory('Camera animation GPU checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'),
                         use_scripts=True)
# Open only the relevant panels for this isolated screenshot.
from viewer import figures as display_figures, region_annotations, region_figures
for cls in (display_figures.FRELLED_PT_figures, region_annotations.FRELLED_PT_annotations,
            region_figures.FRELLED_PT_region_figures):
    bpy.utils.unregister_class(cls)
for cls in (figures.FRELLED_PT_figure_image, animation.FRELLED_PT_camera_animation):
    bpy.utils.unregister_class(cls)
    cls.bl_options = set()
    bpy.utils.register_class(cls)
checks, evidence = [], {}
state = {'step': 0}


def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)


def raw_pixels(scene, cam, name):
    """Bypass automatic camera clipping so the experiment can set near/far."""
    render = scene.render
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '8'
    bpy.context.space_data.overlay.show_overlays = False
    bpy.context.space_data.show_gizmo = False
    bpy.context.space_data.shading.type = 'MATERIAL'
    figures.dimensions(scene, cam)
    animation.prepare_view(scene, cam)
    bpy.context.view_layer.update()
    figure_preview.resume(scene)
    bpy.ops.render.opengl(write_still=False, view_context=True)
    path = OUT/(name+'.png')
    bpy.data.images['Render Result'].save_render(str(path), scene=scene)
    return np.asarray(Image.open(path).convert('RGB')).astype(int)


def build_volume(scene):
    source = Path(scene.frelled_analysis.filepath)
    data = fits.getdata(source)
    finite = np.isfinite(data) & (abs(data) < 1e20)
    low, high = np.percentile(data[finite], [75, 99.8])
    folder = OUT/'M33 planes'
    folder.mkdir(exist_ok=True)
    projections, indices = {}, {}
    for projection, axis in sampling.AXIS.items():
        ix = np.linspace(0, data.shape[axis]-1, 16, dtype=int).tolist()
        indices[projection] = ix
        projections[projection] = []
        for index in ix:
            values = np.take(data, index, axis=axis)
            values = np.nan_to_num(np.clip((values-low)/(high-low), 0, 1))
            # A diagnostic floor makes genuinely empty sightlines visible too.
            # No supplied FITS data are changed.
            values = .15+.85*values
            # Match the maintained scalar encoding (image values are linear).
            path = folder/f'{projection}-{index:04d}.png'
            Image.fromarray(np.flipud(np.rint(values*65535).astype(np.uint16))).save(path)
            projections[projection].append(str(path))
    manifest = dict(version=2, success=True, source=str(source), shape=list(data.shape),
                    settings=dict(low=float(low), high=float(high), log=False), encoding=sampling.ENCODING,
                    sparse_factor=0, projections=projections, indices=indices)
    token = 'stage15-m33'
    scene['frelled_dataset'] = token
    scene['frelled_manifest'] = json.dumps(manifest)
    scene['frelled_mode'] = '3D'
    scene.frelled.show_fits = True
    scene.frelled.opacity = .5
    scene.frelled.scheme = 'GREY'
    scene.frelled.base_colour = (.2, .6, 1)
    scene.frelled.velocity_enabled = False
    for _ in geometry.build_cube(scene, manifest, token):
        pass
    geometry.set_appearance(scene)
    geometry.apply_projection(scene, 'XY', False)
    bpy.context.view_layer.update()
    return data.shape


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
                for callback in (runtime.setup, runtime.tick):
                    if bpy.app.timers.is_registered(callback):
                        bpy.app.timers.unregister(callback)
                space.show_region_toolbar = False
                space.show_region_ui = True
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
                for ob in bpy.context.selected_objects:
                    ob.select_set(False)
                target.select_set(True)
                bpy.context.view_layer.objects.active = target
                figures.sync(scene)
                shape = build_volume(scene)
                # Full-volume region, keeping the existing M33 axes/bar fixture.
                target.dimensions = (shape[2]*.8, shape[0]*.8, shape[1]*.8)
                bpy.context.view_layer.update()
                p.target_x, p.target_y, p.target_z = target.location
                p.altitude, p.azimuth, p.distance = 15, 10, max(shape)*1.7
                image.width, image.height = 320, 240
                image.fov = max(shape)*1.2
                image.perspective_fov = 50
                p.projection = 'PERSP'
                figures.view(bpy.context, cam)
                project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
                p.filepath = str(OUT/'Project/Movies/turn.mp4')
                p.start, p.end, p.turn_frames = 3, 6, 12
                scene.frame_set(4)
            elif i == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel.png'))
                before = (scene.frame_current, scene.frame_start, scene.frame_end, scene.render.filepath,
                          scene.render.image_settings.file_format, space.overlay.show_overlays, space.show_gizmo,
                          tuple(ob.name for ob in bpy.context.selected_objects), scene.render.ffmpeg.codec)
                p.format = 'PNG'
                # Audit clipping stays attached to every projection during rotation.
                observed = []
                def observe(scene, depsgraph=None):
                    materials = [mat for ob in scene.objects if ob.get('frelled_owner') == 'stage15-m33'
                                 and ob.visible_get() for mat in ob.data.materials]
                    observed.append((scene.frame_current, scene.get('frelled_projection'), bool(materials) and
                                     all(any(n.type == 'GROUP' and n.node_tree.name.startswith('FRELLED temporary figure')
                                             for n in mat.node_tree.nodes) for mat in materials)))
                bpy.app.handlers.frame_change_post.append(observe)
                try:
                    path = animation.render(bpy.context, cam)
                finally:
                    bpy.app.handlers.frame_change_post.remove(observe)
                after = (scene.frame_current, scene.frame_start, scene.frame_end, scene.render.filepath,
                         scene.render.image_settings.file_format, space.overlay.show_overlays, space.show_gizmo,
                         tuple(ob.name for ob in bpy.context.selected_objects), scene.render.ffmpeg.codec)
                check('Sequence render restores frame, range, output, overlays and selection', before == after)
                paths = [path.with_name(path.stem+f'_{frame:04d}.png') for frame in range(3, 7)]
                check('Image sequence records exact inclusive non-one frame range', all(v.is_file() for v in paths)
                      and not path.with_name(path.stem+'_0002.png').exists())
                arrays = [np.asarray(Image.open(v).convert('RGB')).astype(int) for v in paths]
                check('Recorded sequence has exact dimensions and visibly changing viewpoints',
                      all(a.shape == (240, 320, 3) for a in arrays) and np.mean(abs(arrays[0]-arrays[-1])) > 1)
                evidence['projection_frames'] = observed
                # The final restored frame is outside the capture context.
                check('Animation switches FITS projection while clipping all visible materials',
                      len({v[1] for v in observed[:-1]}) > 1 and all(v[2] for v in observed[:-1]))
                scene.frame_set(3)
                animation.prepare_view(scene, cam)
                figures.capture(bpy.context, cam, str(OUT/'frame-3-reference.png'), 'PNG')
                reference = np.asarray(Image.open(OUT/'frame-3-reference.png').convert('RGB')).astype(int)
                # Movies now use finite viewport samples, while figures retain
                # at least 64. Check the viewpoint allowing different edge AA.
                check('First recorded frame agrees with a still at the same frame',
                      np.mean(abs(reference-arrays[0])) < .5 and np.quantile(abs(reference-arrays[0]), .99) <= 8)
                scene.frame_set(4)
                p.format = 'JPEG'
                jpeg_path = animation.render(bpy.context, cam)
                with Image.open(jpeg_path.with_name(jpeg_path.stem+'_0003.jpg')) as jpeg:
                    check('JPEG sequence has the requested dimensions', jpeg.size == (320, 240) and jpeg.format == 'JPEG')
                p.format = 'MP4'
                path = animation.render(bpy.context, cam)
                evidence['movie_files'] = [v.name for v in path.parent.glob('*.mp4')]
                check('MP4 is written at the selected filename', path.is_file() and path.stat().st_size > 1000)
                clip = bpy.data.movieclips.load(str(path))
                check('Blender decodes MP4 with four frames and exact dimensions',
                      clip.frame_duration == 4 and tuple(clip.size) == (320, 240))
                bpy.data.movieclips.remove(clip)
                # Exercise failure after all temporary recording state is active.
                from unittest.mock import patch
                before = (scene.frame_current, scene.frame_start, scene.frame_end, scene.render.filepath,
                          scene.render.image_settings.media_type, scene.render.image_settings.file_format,
                          scene.render.ffmpeg.codec, scene.render.ffmpeg.format, space.overlay.show_overlays)
                failed = False
                with patch.object(animation, 'prepare_view', side_effect=RuntimeError('Deliberate recording failure')):
                    try:
                        animation.render(bpy.context, cam)
                    except RuntimeError:
                        failed = True
                after = (scene.frame_current, scene.frame_start, scene.frame_end, scene.render.filepath,
                         scene.render.image_settings.media_type, scene.render.image_settings.file_format,
                         scene.render.ffmpeg.codec, scene.render.ffmpeg.format, space.overlay.show_overlays)
                check('Recording failure restores the frame, output, encoding and display', failed and before == after and animation._recording is None)
                scene.render.image_settings.media_type = 'VIDEO'
                scene.render.image_settings.file_format = 'FFMPEG'
                figures.capture(bpy.context, cam, str(OUT/'still-from-video-mode.png'), 'PNG')
                check('Still export restores an existing video output mode',
                      scene.render.image_settings.media_type == 'VIDEO' and scene.render.image_settings.file_format == 'FFMPEG')
                scene.render.image_settings.media_type = 'IMAGE'
                scene.render.image_settings.file_format = 'PNG'
                p.turn_frames = 0
                p.projection = 'PERSP'
                p.distance = .01
                image.perspective_fov = 65
                image.width, image.height = 480, 360
                # Exclude map/labels to inspect FITS depth directly.
                for ob in scene.objects:
                    if not ob.get('frelled_owner') and ob != cam:
                        ob.hide_set(True)
            elif i == 2:
                comparisons = []
                for mode in ('PERSP', 'ORTHO'):
                    p.projection = mode
                    image.fov = 70
                    for angle in (15, 45, 95):
                        p.azimuth = angle
                        bpy.context.view_layer.update()
                        figures.clipping(cam)
                        near, far = cam.data.clip_start, cam.data.clip_end
                        cam.data.clip_start = .1
                        baseline = raw_pixels(scene, cam, f'inside-{mode}-{angle}-bounded')
                        for requested, far_value in ((.01, far), (.001, far), (.0001, far),
                                                     (0., far), (1e-6, far), (.1, 1e12), (0., 1e12)):
                            cam.data.clip_start, cam.data.clip_end = requested, far_value
                            wide = raw_pixels(scene, cam, f'inside-{mode}-{angle}-near-{requested}-far-{far_value:.0f}')
                            comparisons.append(dict(mode=mode, angle=angle, requested=requested,
                                actual=cam.data.clip_start, far=far_value, bounded_near=.1, bounded_far=far,
                                mean_difference=float(np.mean(abs(wide-baseline))),
                                maximum_difference=int(np.max(abs(wide-baseline))),
                                bounded_visible=int(np.count_nonzero(baseline[:,:,2] > baseline[:,:,0]+10)),
                                wide_visible=int(np.count_nonzero(wide[:,:,2] > wide[:,:,0]+10))))
                        cam.data.clip_start, cam.data.clip_end = near, far
                evidence['clipping'] = comparisons
                check('Camera inside real M33 planes remains visible with bounded clipping',
                      all(v['bounded_visible'] > 100 for v in comparisons))
                check('Zero near clipping is clamped to a positive limit',
                      all(abs(v['actual']-1e-6) < 1e-10 for v in comparisons if v['requested'] == 0))
                check('Chosen near limit preserves FITS appearance with bounded far clipping',
                      all(v['mean_difference'] < .2 for v in comparisons if v['requested'] == .0001))
                check('Extremely wide orthographic clipping changes visible FITS rendering',
                      all(v['mean_difference'] > 20 for v in comparisons if v['mode'] == 'ORTHO' and v['far'] == 1e12))
                # Capture native browser and confirm format/path persistence.
                p.projection = 'PERSP'
                p.distance = 300
                target.hide_set(False)
                target.select_set(True)
                bpy.context.view_layer.objects.active = target
                p.filepath = ''
                p.format = 'MP4'
                check('Animation output browser opens', bpy.ops.frelled.animation_path('INVOKE_DEFAULT') == {'RUNNING_MODAL'})
            elif i == 3:
                # Let the new native window finish its initial layout and redraw
                # after the preceding GPU comparison batch.
                for window in bpy.context.window_manager.windows:
                    for browser in window.screen.areas:
                        if browser.type == 'FILE_BROWSER':
                            browser.tag_redraw()
            elif i == 4:
                window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'FILE_BROWSER' for a in w.screen.areas))
                browser = next(a for a in window.screen.areas if a.type == 'FILE_BROWSER')
                with bpy.context.temp_override(window=window, area=browser):
                    operator = browser.spaces.active.active_operator
                    check('Browser starts in Movies and offers movie format', Path(operator.filepath).parent == OUT/'Project/Movies'
                          and operator.output_format == 'MP4')
                    bpy.ops.screen.screenshot(filepath=str(OUT/'browser.png'))
                    operator.output_format = 'PNG'
                    bpy.ops.file.execute()
            elif i == 5:
                check('Browser confirmation stores chosen sequence format', p.format == 'PNG' and p.filepath.endswith('.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True, count=len(checks),
                    checks=checks, evidence=evidence), indent=2)+'\n')
                bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
                return None
        state['step'] += 1
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        (OUT/'partial-evidence.json').write_text(json.dumps(evidence, indent=2))
        traceback.print_exc()
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
        return None


bpy.app.timers.register(step, first_interval=4)
