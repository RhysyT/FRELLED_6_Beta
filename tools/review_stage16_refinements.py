"""Bounded checks against a read-only user viewer, with isolated GPU captures."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from PIL import Image
from bpy_extras.object_utils import world_to_camera_view

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
args = sys.argv[sys.argv.index('--')+1:]
fixture, out = map(Path, args[:2])
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == out/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
import viewer
from viewer import (axes, camera_animation as camera, figure_export as figures, runtime,
                    display_animation, animation_setup, animation_frames, project_assets, project_folder, saving)
from frelled_animation import recipe
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=False)
checks, evidence = [], {}
state = dict(phase='tests')


def check(name, value):
    assert value, name
    checks.append(name)
    print('PASS: '+name, flush=True)


def pixels(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(int)


def tests():
    scene = bpy.context.scene
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=area, region=region):
        project_assets.restore_all()
        runtime.setup()
        for callback in (runtime.tick, runtime.setup):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        cam = figures.cameras(scene)[0]
        target = cam['frelled_camera_region']
        for ob in bpy.context.selected_objects: ob.select_set(False)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        camera.sync(scene)
        target.select_set(False)
        check('Camera controls retain the last region after deselection', camera.control_camera(bpy.context) == cam)
        bpy.context.view_layer.objects.active = None
        check('Camera controls do not require an active object', camera.control_camera(bpy.context) == cam)
        other = bpy.data.objects.new('Unrelated object', None)
        scene.collection.objects.link(other)
        other.select_set(True)
        bpy.context.view_layer.objects.active = other
        check('Camera controls remain available while editing another object', camera.control_camera(bpy.context) == cam)
        other.select_set(False)
        check('Default movie frame rate is 25', cam.data.frelled_animation.bl_rna.properties['fps'].default == 25)
        package = scene.frelled_display_animation.package
        t = time.perf_counter()
        record, _, _ = recipe.read(bpy.path.abspath(package))
        evidence['validation_seconds'] = time.perf_counter()-t
        display_animation._preview_record.cache_clear()
        original = recipe.validate
        def forbidden(*args, **kwargs): raise AssertionError('Redraw must not validate frames')
        recipe.validate = forbidden
        try:
            t = time.perf_counter()
            for _ in range(100): preview = display_animation.preview_record(package)
            evidence['preview_seconds_per_call'] = (time.perf_counter()-t)/100
            check('Output preview does not validate animation frames', preview['output'] == record['output'])
            check('Repeated redraw metadata uses one bounded cache entry', display_animation._preview_record.cache_info().misses == 1)
        finally: recipe.validate = original
        # External edits must invalidate the preview too, including after reopen.
        metadata = out/'preview.json'
        recipe.write_json(metadata, dict(end=dict(region='a'), output=dict(path=str(out/'one.png'), format='PNG')))
        display_animation.preview_record(str(metadata))
        recipe.write_json(metadata, dict(end=dict(region='b'), output=dict(path=str(out/'changed.png'), format='JPEG')))
        check('Preview detects an externally edited package', display_animation.preview_record(str(metadata))['end']['region'] == 'b')
        p = cam.data.frelled_animation
        p.turn_frames = 0
        p.altitude, p.azimuth = 15, 20
        image = cam.data.frelled_image
        image.width, image.height = 480, 400
        figures.view(bpy.context, cam)
        figures.capture(bpy.context, cam, str(out/'before-auto.png'), 'PNG')
        evidence['old_fov'] = image.fov
        figures.auto(bpy.context, cam)
        evidence['auto_fov'] = image.fov
        coll = axes.collection(scene)
        visible = [ob for ob in coll.objects if ob.visible_get()]
        points = [world_to_camera_view(scene,cam,v) for ob in visible for v in figures.corners(ob)]
        check('WholeCube Auto fits visible main-axis labels', bool(points) and all(-.001 <= v.x <= 1.001 and -.001 <= v.y <= 1.001 for v in points))
        p.projection = 'PERSP'
        figures.auto(bpy.context,cam)
        points = [world_to_camera_view(scene,cam,v) for ob in visible for v in figures.corners(ob)]
        check('WholeCube perspective Auto fits visible main-axis labels', all(-.001 <= v.x <= 1.001 and -.001 <= v.y <= 1.001 for v in points))
        p.projection = 'ORTHO'
        figures.auto(bpy.context,cam)
        figures.capture(bpy.context, cam, str(out/'with-axes.png'), 'PNG')
        scene.frelled_analysis.hide = True
        axes.update(scene)
        figures.capture(bpy.context, cam, str(out/'without-axes.png'), 'PNG')
        difference = np.abs(pixels(out/'with-axes.png')-pixels(out/'without-axes.png')).max(axis=2)
        evidence['axis_pixels'] = int((difference > 12).sum())
        check('Unselected WholeCube capture renders main axes', evidence['axis_pixels'] > 100)
        scene.frelled_analysis.hide = False
        axes.update(scene)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        axes.update(scene)
        box = next(ob for ob in coll.objects if ob.get('axes_part') == 'box')
        hidden_before = box.hide_get()
        with figures.capture_state(bpy.context,cam):
            check('Selected WholeCube retains its bounding axes during capture', box.visible_get())
        check('Capture restores the viewport selection suppression', box.hide_get() == hidden_before)
        figures.capture(bpy.context, cam, str(out/'selected-axes.png'), 'PNG')
        evidence['selected_box_visible_before'] = next(ob for ob in coll.objects if ob.get('axes_part') == 'box').visible_get()
        # Real Stage 15 recording and Stage 16 frame-local captures, using short intervals.
        from viewer import animation_recording
        target.select_set(False)
        p.start, p.end, p.format = 1, 1, 'PNG'
        p.filepath = str(out/'unselected.png')
        check('Native render operator accepts an unselected region', bpy.ops.frelled.camera_animation() == {'FINISHED'})
        job = animation_recording.active
        while not job.done: job.step()
        check('Native unselected render completes', not job.error and (out/'unselected_0001.png').is_file())
        target.select_set(True)
        p.start, p.end, p.turn_frames, p.format = 1, 2, 12, 'PNG'
        p.filepath = str(out/'turn.png')
        result = camera.render(bpy.context, cam)
        check('Selected WholeCube turntable writes two frames', all((out/f'turn_{f:04d}.png').is_file() for f in (1,2)))
        p.turn_frames = 0
        base = animation_setup.snapshot(bpy.context,1)
        base['product'] = None
        end = deepcopy(base)
        end['frame'] = 2
        base['camera']['turn_frames'] = end['camera']['turn_frames'] = 12
        end['volumes'][base['active_volume']]['display']['opacity'] *= .8
        short = animation_setup.make_recipe(base,end)
        animation_setup.preflight(short)
        (out/'frames').mkdir()
        runner = animation_frames.Frames(bpy.context,short,out/'frames',lambda message,stats=None: print('FRAME: '+message,flush=True),
            output=dict(path=str(out/'display.png'),format='PNG'))
        try:
            runner.frame(1)
            runner.frame(2)
            evidence['timings'] = runner.stats['timings']
            check('Display animation prints only the filename and total frame time',
                  len(runner.stats['timings']) == 2 and all(t['message'] == f'{t["path"]}: {t["total"]:.3f} s' for t in runner.stats['timings']))
        finally: runner.close()
        # The test copy alone is saved, so fallback-camera persistence can be checked.
        project_folder.set_directory(scene,str(out/'Copy'),adopt=False)
        saving.save_project(str(out/'Copy/viewer.blend'),copy=True)
    # File loading invalidates the previous window/area override.
    bpy.ops.wm.open_mainfile(filepath=str(out/'Copy/viewer.blend'),use_scripts=False)
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=window,area=area,region=region):
        scene = bpy.context.scene
        for ob in bpy.context.selected_objects: ob.select_set(False)
        bpy.context.view_layer.objects.active = None
        check('Camera fallback survives saving and reopening a project copy', camera.control_camera(bpy.context) is not None)
        for callback in (runtime.tick,runtime.setup):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        # Show real panels with no selected region.
        for cls in (camera.FRELLED_PT_camera_animation, display_animation.FRELLED_PT_display_animation):
            bpy.utils.unregister_class(cls)
            cls.bl_options = set()
            bpy.utils.register_class(cls)
        area.spaces.active.show_region_ui = True


def panel(select):
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=window,area=area,region=region):
        if select:
            for name in dir(bpy.types):
                cls = getattr(bpy.types,name)
                if (isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and cls.is_registered
                        and name.startswith('FRELLED_PT') and getattr(cls,'bl_category','') == 'FITS Figures'
                        and cls not in (camera.FRELLED_PT_camera_animation,display_animation.FRELLED_PT_display_animation)):
                    bpy.utils.unregister_class(cls)
            next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
        else:
            check('Clearing the active object dismisses object context', bpy.context.object is None)
            original = recipe.validate
            recipe.validate = lambda *_: (_ for _ in ()).throw(AssertionError('Frame validation during panel redraw'))
            try: bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=3)
            finally: recipe.validate = original
            bpy.ops.screen.screenshot(filepath=str(out/'panels.png'))


def tick():
    try:
        if state['phase'] == 'tests':
            tests()
            state['phase'] = 'select'
            return .5
        if state['phase'] == 'select':
            panel(True)
            state['phase'] = 'screenshot'
            return .5
        panel(False)
        recipe.write_json(out/'results.json', dict(success=True,checks=checks,evidence=evidence))
    except BaseException:
        traceback.print_exc()
        recipe.write_json(out/'results.json', dict(success=False,checks=checks,evidence=evidence,error=traceback.format_exc()))
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=1.,persistent=True)
