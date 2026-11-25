"""Capture the production coordinate and Navigation panels with a resolver reply."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import analysis, work_paths

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/panels')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
phase = 0


class FRELLED_PT_coordinates_review(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'TOOLS'
    bl_category = ''
    bl_label = 'Coordinate configuration'
    bl_order = 1
    draw = analysis.FRELLED_PT_analysis_coordinates.draw


def run():
    global phase
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            if phase == 0:
                assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT.parent/'resources/config'
                window.scene.frelled_navigation.status = (
                    'M33: RA 23.462100 deg, Dec 30.659942 deg. '
                    'Resolved sky coordinates. No spectral coordinate is available for this source.')
                cls = analysis.FRELLED_PT_analysis_coordinates
                bpy.utils.unregister_class(cls)
                bpy.utils.register_class(FRELLED_PT_coordinates_review)
            else:
                bpy.ops.screen.screenshot(filepath=str(OUT/'coordinate-navigation.png'))
                checks = {
                    'trusted_template_loaded': not bpy.app.autoexec_fail,
                    'production_panels_captured': (OUT/'coordinate-navigation.png').is_file()}
                assert all(checks.values()), checks
                (OUT/'checks.json').write_text(json.dumps({'passed': True, 'checks': checks}, indent=2)+'\n')
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2.
    except Exception:
        (OUT/'checks.json').write_text(json.dumps({'passed': False, 'failure': traceback.format_exc()}, indent=2)+'\n')
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run, first_interval=2.)
