"""Inspect the two export dialogues and cancel a replacement in isolated Blender."""
from pathlib import Path
import hashlib
import json
import sys
import time
import traceback
import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/fits-operations/gui'; OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
import viewer
from viewer import regions, fits_export, runtime
for module in (viewer.analysis, viewer.navigation, viewer.regions, viewer.mapping,
               viewer.queries, viewer.catalogue_queries):
    for cls in module.CLASSES:
        if issubclass(cls, bpy.types.Panel):
            cls.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
source = OUT/'dialogue-input.fits'
fits.writeto(source, np.ones((8, 9, 10), np.float32), overwrite=True)
scene.frelled_analysis.filepath = str(source)
ob = regions.create(bpy.context, 'Example_001', 'SPHERE', (5, 3, 4), np.diag([4, 4, 4]))
runtime.setup()
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
area.spaces.active.show_region_ui = True
area.spaces.active.region_3d.view_location = (5, 3, 4)
area.spaces.active.region_3d.view_distance = 15
region = next(r for r in area.regions if r.type == 'WINDOW')
state = {'step': 0}; started = time.monotonic()
target = OUT/'existing.fits'
fits.writeto(target, np.full((2, 2, 2), 17., np.float32), overwrite=True)
target_hash = hashlib.sha256(target.read_bytes()).hexdigest()


def browser():
    return next((w, a) for w in bpy.context.window_manager.windows
                for a in w.screen.areas if a.type == 'FILE_BROWSER')


def tick():
    try:
        assert time.monotonic()-started < 110, 'GUI timeout'
        step = state['step']
        if step == 0:
            next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
        elif step == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'panel.png'))
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.frelled.mask_fits('INVOKE_DEFAULT')
        elif step == 2:
            w, a = browser(); params = a.spaces.active.params
            assert params.filename == 'dialogue-input_masked.fits', params.filename
            assert Path(params.directory.decode()).resolve() == OUT.resolve()
            state['mask_defaults'] = True
            with bpy.context.temp_override(window=w, area=a):
                bpy.ops.screen.screenshot(filepath=str(OUT/'mask-dialogue.png'))
                bpy.ops.file.cancel()
        elif step == 3:
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.frelled.make_fits('INVOKE_DEFAULT')
        elif step == 4:
            w, a = browser(); params = a.spaces.active.params
            assert Path(params.directory.decode()).resolve() == OUT.resolve()
            state['cubelet_directory_default'] = True
            with bpy.context.temp_override(window=w, area=a):
                bpy.ops.screen.screenshot(filepath=str(OUT/'cubelet-dialogue.png'))
                bpy.ops.file.cancel()
        elif step == 5:
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.frelled.mask_fits('INVOKE_DEFAULT')
        elif step == 6:
            w, a = browser()
            a.spaces.active.params.filename = target.name
            with bpy.context.temp_override(window=w, area=a):
                bpy.ops.file.execute()
        elif step == 7:
            assert scene.get('frelled_fits_export_status') == 'Confirm replacement of existing FITS outputs.'
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
            bpy.ops.screen.screenshot(filepath=str(OUT/'overwrite-dialogue.png'))
            state['overwrite_no_write_before_confirmation'] = hashlib.sha256(target.read_bytes()).hexdigest() == target_hash
            window.event_simulate(type='ESC', value='PRESS')
            window.event_simulate(type='ESC', value='RELEASE')
        else:
            assert scene.get('frelled_fits_export_status') == 'FITS export cancelled.'
            assert hashlib.sha256(target.read_bytes()).hexdigest() == target_hash
            assert not (OUT/'dialogue-input_masked.fits').exists()
            assert not (OUT/'dialogue-input_Example_001.fits').exists()
            state['cancel_preserves_outputs'] = True
            state['analysis_unchanged'] = scene.frelled_analysis.filepath == str(source)
            state['success'] = True
            (OUT/'checks.json').write_text(json.dumps(state, indent=2))
            bpy.ops.wm.quit_blender(); return None
        state['step'] += 1
        return 2
    except Exception:
        state['error'] = traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(state, indent=2))
        bpy.ops.wm.quit_blender(); return None

bpy.app.timers.register(tick, first_interval=3)
