"""Isolated native UI screenshots for the phase-2 refinements."""
from pathlib import Path
import json
import shutil
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'FRELLED 6/work/phase2-ux/gui'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    sys.path.insert(0, str(ROOT/'FRELLED 6'))
    import viewer
    viewer.register()
    scene = bpy.context.scene
    scene['frelled_viewer'] = True
    exec(compile((ROOT/'FRELLED 6/viewer/launch_keymap.py').read_text(), 'launch_keymap.py', 'exec'))
    fits_dir = OUT/'fits'
    fits_dir.mkdir(exist_ok=True)
    source = fits_dir/'M33.fits'
    if not source.exists(): shutil.copyfile(ROOT/'AGESM33_Smaller.fits', source)
    scene.frelled_analysis.filepath = str(source)
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    state = {'step': 0}
    def escape():
        window.event_simulate(type='ESC', value='PRESS')
        window.event_simulate(type='ESC', value='RELEASE')
    def tick():
        try:
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                step = state['step']
                if step == 0:
                    viewer.runtime.setup()
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
                elif step == 1:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'files-unset.png'))
                    viewer.project_folder.set_directory(scene, str(OUT/'project'))
                    area.tag_redraw()
                elif step == 2:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'files-set.png'))
                    if '--files-only' in sys.argv:
                        bpy.ops.wm.quit_blender()
                        return None
                    window.cursor_warp(area.x+area.width//2, area.y+area.height//2)
                    bpy.ops.wm.call_panel(name='FRELLED_PT_spectra', keep_open=True)
                elif step == 3:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'spectra.png'))
                    escape()
                elif step == 4:
                    bpy.ops.frelled.project_setup('INVOKE_DEFAULT')
                elif step == 5:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'define-folder.png'))
                    # Wait for a coordinate file to exercise the actual popup button.
                    state['step'] = 6
                    return 1
                elif step == 6:
                    action = OUT/'click.json'
                    if not action.exists(): return 1
                    point = json.loads(action.read_text()); action.unlink()
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', **point)
                    window.event_simulate(type='LEFTMOUSE', value='PRESS', **point)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', **point)
                elif step == 7:
                    assert viewer.project_folder.directory(scene) == fits_dir, 'FITS folder choice did not run'
                    assert not viewer.project_folder._pending
                    (OUT/'checks.json').write_text(json.dumps({'manual_define_fits_choice': True,
                        'keymap': bpy.context.window_manager.keyconfigs.active.name,
                        'shading': area.spaces.active.shading.type}, indent=2))
                    bpy.ops.screen.screenshot(filepath=str(OUT/'files-fits.png'))
                    bpy.ops.wm.quit_blender()
                    return None
                state['step'] += 1
                (OUT/'state.json').write_text(json.dumps(state))
            return 2
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None
    bpy.app.timers.register(tick, first_interval=3)
