"""Isolated launch and idle-screen refresh checks using the actual levels worker."""
from pathlib import Path
import json, sys, time, traceback
import bpy
import numpy as np
from astropy.io import fits
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10b/navigation-2026-10-13'
sys.path.insert(0, str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
if '--preferences' in sys.argv:
    bpy.context.preferences.view.show_splash = False
    bpy.context.preferences.edit.use_mouse_depth_cursor = True
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import jobs, modes, navigation as nav, gpu_preparation
    assert viewer._registered, 'Trusted blend startup did not register the viewer'
    s = bpy.context.scene
    s.frelled.data_min = 11.; s.frelled.data_max = 22.
    s.frelled.show_fits = True
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    state = {'step':0}; report = {}
    def check(name, value):
        assert value, name
        report[name] = True
    def tick():
        global area, region
        try:
            step = state['step']
            if step == 0:
                # Startup's timeline editor swaps invalidate the original regions.
                area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
                region = next(r for r in area.regions if r.type == 'WINDOW')
                check('trusted_startup_surface_project_off', not bpy.context.preferences.edit.use_mouse_depth_cursor)
                check('trusted_startup_operator_debug_off', not bpy.app.debug_wm)
                # Restore contiguous sky indices for the frame-50 example.
                m = modes.manifest(s)
                m['indices']['XY'] = list(range(60))
                m['projections']['XY'] = [str(OUT/'XY'/f'{i:03}.png') for i in range(60)]
                s['frelled_manifest'] = json.dumps(m)
                modes.commit_mode(s,'3D')
                with bpy.context.temp_override(area=area, region=region):
                    bpy.ops.frelled.navigate(action='XY')
                area.spaces.active.shading.type = 'MATERIAL'
                area.spaces.active.region_3d.view_location = (5,30*s.frelled.spectral_stretch,4)
                area.spaces.active.region_3d.view_distance = 25
                next(r for r in area.regions if r.type=='UI').active_panel_category = 'FITS Display'
                # Exercise the same quiet redraw path used by GPU preparation.
                gpu_preparation.draw(bpy.context.window, area, region)
                state['step'] = 1
                return 1.
            if step == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'levels-before.png'))
                with bpy.context.temp_override(area=area, region=region):
                    check('real_levels_worker_started', bpy.ops.frelled.job(operation='levels') == {'FINISHED'})
                state['started'] = time.perf_counter(); state['step'] = 2
                return .1
            if step == 2:
                if jobs.active:
                    assert time.perf_counter()-state['started'] < 30, 'Levels worker timeout'
                    return .1
                check('levels_ready', s.frelled.status == 'Data levels ready')
                with fits.open(OUT/'display-sn.fits') as hdus:
                    expected = np.percentile(hdus[0].data, [s.frelled.lower_cut,s.frelled.upper_cut])
                check('levels_match_expected', np.allclose((s.frelled.data_min,s.frelled.data_max),expected))
                report['levels_elapsed_seconds'] = time.perf_counter()-state['started']
                state['step'] = 3
                # No redraw call, mouse movement or input event after launch.
                return .3
            if step == 3:
                bpy.ops.screen.screenshot(filepath=str(OUT/'levels-after-idle.png'))
                modes.commit_mode(s,'2D')
                for ob in s.objects: ob.select_set(False)
                with bpy.context.temp_override(area=area, region=region):
                    bpy.ops.frelled.navigate(action='XY')
                s.frame_set(50); s.cursor.location = (3.5,-100,2.5)
                state['step'] = 4
                return .2
            if step == 4:
                check('cursor_locked_without_input', np.allclose(s.cursor.location,(3.5,49*s.frelled.spectral_stretch,2.5)))
                next(r for r in area.regions if r.type=='UI').active_panel_category = 'FITS Analysis'
                state['step'] = 5
                return .5
            if step == 5:
                bpy.ops.screen.screenshot(filepath=str(OUT/'cursor-frame50.png'))
                check('surface_setting_stays_off', not bpy.context.preferences.edit.use_mouse_depth_cursor)
                (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
                viewer.unregister(); bpy.ops.wm.quit_blender(); return None
        except Exception:
            (OUT/'gui-failure.txt').write_text(traceback.format_exc())
            jobs.cancel_job(); viewer.unregister(); bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick, first_interval=1.5)
