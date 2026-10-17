"""Capture the actual Stage 9 panel in an isolated Blender session."""
from pathlib import Path
import json
import sys
import time
import traceback

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / 'work/viewer-checks/query-gui/visual'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False

import viewer
from viewer import analysis, navigation, regions, mapping, queries, runtime

for cls in (analysis.FRELLED_PT_analysis_files, analysis.FRELLED_PT_analysis_coordinates,
            navigation.FRELLED_PT_navigation, regions.FRELLED_PT_regions,
            mapping.FRELLED_PT_mapping):
    cls.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
phase = 0
started = time.monotonic()
report = {}
interactive = '--' in sys.argv and 'review' in sys.argv[sys.argv.index('--')+1:]


def run():
    global phase
    try:
        assert time.monotonic() - started < 45, 'GUI capture timed out'
        scene = bpy.context.scene
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        if phase == 0:
            scene['frelled_viewer'] = True
            for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
            runtime.setup()
            scene.frelled_analysis.filepath = str(ROOT / 'AGESM33_Smaller.fits')
            ob = regions.create(bpy.context, 'Query_001', 'CUBOID', (20, 3, 16), np.diag((40, 6, 32)))
            ob.select_set(True); bpy.context.view_layer.objects.active = ob
            p = scene.frelled_queries
            bpy.ops.frelled.query_type(key='GROUPS:GALAXIES')
            bpy.ops.frelled.query_type(key='SIMBAD:PN')
            p.fov = 0
            area.spaces.active.shading.type = 'MATERIAL'
            phase = 1
            return 2
        if phase == 1:
            next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
            phase = 2
            return 3
        if phase == 2:
            if interactive:
                scene.frelled_queries.images = True
                bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'query-ui-review.blend'))
                return None
            bpy.ops.screen.screenshot(filepath=str(OUT / 'query-panel-compact.png'))
            report['compact_panel'] = str(OUT / 'query-panel-compact.png')
            scene.frelled_queries.import_objects = True
            scene.frelled_queries.images = True
            area.tag_redraw()
            phase = 3
            return 2
        if phase == 3:
            bpy.ops.screen.screenshot(filepath=str(OUT / 'query-panel-expanded.png'))
            report['expanded_panel'] = str(OUT / 'query-panel-expanded.png')
            region = next(r for r in area.regions if r.type == 'UI')
            with bpy.context.temp_override(area=area, region=region):
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            phase = 4
            return 2
        if phase == 4:
            bpy.ops.screen.screenshot(filepath=str(OUT / 'object-types.png'))
            report['object_types'] = str(OUT / 'object-types.png')
            report['isolated_config'] = bpy.utils.user_resource('CONFIG')
            report['preferences_autosave_disabled'] = not bpy.context.preferences.use_preferences_save
            (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
            bpy.ops.wm.quit_blender()
            return None
    except Exception:
        report['failure'] = traceback.format_exc()
        print(report['failure'])
        (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None
    return 1


bpy.app.timers.register(run, first_interval=2)
