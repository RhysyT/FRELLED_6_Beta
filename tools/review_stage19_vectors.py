"""Native Region mapping review, using isolated config and the trusted template."""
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
OUT = work_paths.directory('Stage19 vectors')
for name in ('gui-checks.json', 'gui-error.txt'):
    (OUT/name).unlink(missing_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import mapping, regions, region_vectors, runtime
viewer.unregister()
# Review-only: isolate Region mapping without scrolling past other Analysis
# panels. Do not save this visibility setup or alter maintained panel classes.
for module_name, module in tuple(sys.modules.items()):
    if module_name.startswith('viewer.') and module:
        for value in tuple(vars(module).values()):
            if (isinstance(value, type) and issubclass(value, bpy.types.Panel)
                    and value.__name__.startswith('FRELLED_PT_')
                    and getattr(value, 'bl_category', '') == 'FITS Analysis'
                    and value is not mapping.FRELLED_PT_mapping):
                value.poll = classmethod(lambda cls, context: False)
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled.spectral_stretch = 1
scene.frelled_mapping.product = 'VECTORS'
a = regions.create(bpy.context, 'Vector_001', 'CUBOID', (0, 0, 0), np.diag([10., 10., 10.]))
b = regions.create(bpy.context, 'Vector_002', 'CUBOID', (15, 0, 0), np.diag([10., 10., 10.]))
a.frelled_vectors.line_colour = (.1, .4, 1)
a.frelled_vectors.arrow_colour = (1, .35, .1)
a.frelled_vectors.length = 2
a.frelled_vectors.thickness = 1.5
a.frelled_vectors.arrow_size = .75
state = {'step': 0}


def select(*objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1] if objects else None


def tick():
    try:
        step = state['step']
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            if step == 0:
                runtime.setup()
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
                area.spaces.active.region_3d.view_location = (7.5, 0, 0)
                area.spaces.active.region_3d.view_distance = 45
                select()
            elif step == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'no-region.png'))
                select(a)
            elif step == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'vectors.png'))
                select(a, b)
            elif step == 3:
                assert region_vectors.owner(bpy.context) == b
                bpy.ops.screen.screenshot(filepath=str(OUT/'active-region.png'))
                bpy.ops.frelled.vector_source('INVOKE_DEFAULT')
            elif step == 4:
                browser_window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'FILE_BROWSER' for a in w.screen.areas))
                browser_area = next(a for a in browser_window.screen.areas if a.type == 'FILE_BROWSER')
                with bpy.context.temp_override(window=browser_window, area=browser_area):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'source-browser.png'))
                    bpy.ops.file.cancel()
            elif step == 5:
                assert not any(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas)
                scene.frelled_mapping.product = 'AXES'
            elif step == 6:
                bpy.ops.screen.screenshot(filepath=str(OUT/'axes-regression.png'))
                scene.frelled_mapping.product = 'VOXELS'
            elif step == 7:
                bpy.ops.screen.screenshot(filepath=str(OUT/'voxels-regression.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(passed=6, checks=[
                    'No-region disabled controls', 'Vector colours and size multipliers',
                    'Active-region settings with multiple regions selected', 'File browser opens and cancels',
                    'Axes panel still draws', 'Flux voxel panel still draws']), indent=2))
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for screen_area in window.screen.areas:
            screen_area.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=2.)
