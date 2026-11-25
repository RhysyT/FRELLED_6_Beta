"""Capture the production mapping panel and check hidden-FITS click depth."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
import viewer
OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/panel')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
fixture = work_paths.root()/'renzo-lock/renzograms/Project/Animations/Display/renzograms.blend'
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=True)
from viewer import mapping, navigation, modes, geometry


class FRELLED_PT_channel_review(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Channel check'
    bl_label = 'Region mapping'
    draw = mapping.FRELLED_PT_mapping.draw


phase = 0
report = {'checks': {}}


def run():
    global phase
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        scene = window.scene
        with bpy.context.temp_override(window=window, area=area, region=region):
            if phase == 0:
                assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT.parent/'resources/config'
                scene.frelled_mapping.product = 'RENZOGRAM'
                scene.frelled_mapping.renzogram.palette = 'jet'
                scene.frelled_mapping.renzogram.lock_to_channel = False
                bpy.utils.register_class(FRELLED_PT_channel_review)
                area.spaces.active.show_region_ui = True
            elif phase == 1:
                ui_region = next(r for r in area.regions if r.type == 'UI')
                ui_region.active_panel_category = 'Channel check'
            elif phase == 2:
                scene.frelled.show_fits = False
                scene.cursor.location = area.spaces.active.region_3d.view_location + Vector((1.,1.,1.))
                before = scene.cursor.location.copy()
                coord = (region.width*.6, region.height*.6)
                point = navigation.clicked_location(bpy.context, coord)
                matrix = area.spaces.active.region_3d.view_matrix
                report['checks']['hidden_fits_click_keeps_view_depth'] = abs((matrix@point).z-(matrix@before).z) < .001
                report['checks']['hidden_fits_calculation_does_not_snap_cursor'] = scene.cursor.location == before
                scene.frelled.show_fits = True
                point = navigation.clicked_location(bpy.context, coord)
                projection = navigation.projection(scene)
                indices = modes.manifest(scene)['indices'][projection]
                index = indices[min(scene.frame_current-1,len(indices)-1)]
                expected = index*scene.frelled.spectral_stretch if projection=='XY' else index
                report['checks']['visible_fits_click_uses_slice_plane'] = abs(point[geometry.AXES[projection]]-expected) < .001
                bpy.ops.screen.screenshot(filepath=str(OUT/'mapping.png'))
                assert all(report['checks'].values()), report
                report['passed'] = True
                (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
                print('CHANNEL_PANEL', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 1.
    except Exception:
        report['failure'] = traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
        print(report['failure'],flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run,first_interval=2.)
