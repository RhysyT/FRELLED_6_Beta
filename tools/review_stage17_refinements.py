"""Native panels, region orientation and font browser in an isolated GUI."""
import json
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage17 refinements')
for name in ('gui-error.txt', 'gui-checks.json'):
    (OUT/name).unlink(missing_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import figures, spectrum_ui, regions, region_axes, analysis, axes, runtime
# Keep the native Spectral analysis panel visible without scrolling past the
# other analysis panels. These review-only class changes are not saved.
for module_name, module in tuple(sys.modules.items()):
    if module_name.startswith('viewer.') and module:
        for value in tuple(vars(module).values()):
            if (isinstance(value, type) and issubclass(value, bpy.types.Panel)
                    and value.__name__.startswith('FRELLED')
                    and getattr(value, 'bl_category', '') != 'FITS Display'
                    and value not in (figures.FRELLED_PT_figures, spectrum_ui.FRELLED_PT_spectra)):
                value.poll = classmethod(lambda cls, context: False)
spectrum_ui.FRELLED_PT_spectra.poll = classmethod(lambda cls, context: bool(context.scene.get('frelled_viewer')))
spectrum_ui.FRELLED_PT_spectra.bl_options = set()
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled_analysis.filepath = str(REPO.parent/'User Stuff/FITS Files/M33.fits')
assert analysis.redraw(scene)
target = regions.create(bpy.context, 'Review_001', 'CUBOID', (150,80,135), np.diag((120,80,100)))
for ob in bpy.context.selected_objects: ob.select_set(False)
target.select_set(True)
bpy.context.view_layer.objects.active = target
region_axes.generate(bpy.context)
scene.frelled_analysis.hide = True
state = {'step': 0}

def tick():
    try:
        i = state['step']
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        with bpy.context.temp_override(window=window, area=area, region=region):
            if i == 0:
                runtime.setup()
                space.show_region_toolbar = False
                space.show_region_ui = True
                bpy.ops.view3d.view_axis(type='FRONT')
                space.region_3d.view_location = target.location
                space.region_3d.view_distance = 235
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
                figures.load_font(scene, 'C:/Windows/Fonts/arial.ttf')
            elif i == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'figures-font.png'))
                assert bpy.ops.frelled.figure_font_reset() == {'FINISHED'}
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
            elif i == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'spectral-panel.png'))
                bpy.ops.view3d.view_axis(type='TOP')
                assert bpy.ops.frelled.redraw_axes() == {'FINISHED'}
                coll = region_axes.collections(scene)[0]
                assert json.loads(coll['frelled_region_axes_layout'])[0] == 'XZ'
            elif i == 3:
                bpy.ops.screen.screenshot(filepath=str(OUT/'region-xz.png'))
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
                figures.load_font(scene, 'C:/Windows/Fonts/arial.ttf')
                bpy.ops.frelled.figure_font('INVOKE_DEFAULT', filepath='C:/Windows/Fonts/arial.ttf')
            elif i == 4:
                browser_window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'FILE_BROWSER' for a in w.screen.areas))
                browser = next(a for a in browser_window.screen.areas if a.type == 'FILE_BROWSER')
                with bpy.context.temp_override(window=browser_window, area=browser):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'font-browser.png'))
                    assert bpy.ops.frelled.figure_font_reset() == {'FINISHED'}
                assert not scene.frelled_figures.font and not scene.frelled_figures.font_path
            elif i == 5:
                assert not any(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas)
                bpy.ops.screen.screenshot(filepath=str(OUT/'font-restored.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(passed=4, checks=[
                    'Native figure and spectral panels draw', 'Region redraw follows native XZ view',
                    'Font browser opens with custom draw', 'Reset restores internal font and closes the browser']), indent=2))
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(tick, first_interval=1.)
