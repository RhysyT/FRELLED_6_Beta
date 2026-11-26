"""Capture the production mirror panel with its catalogue waiting limit."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import survey_mirrors,work_paths
OUT=work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/panel')
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)


class FRELLED_PT_retry_review(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Query retries'
    bl_label='Survey mirrors'
    draw=survey_mirrors.FRELLED_PT_survey_mirrors.draw


phase=0


def run():
    global phase
    try:
        window=bpy.context.window_manager.windows[0]
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=window,area=area,region=region):
            if phase==0:
                assert Path(bpy.utils.user_resource('CONFIG')).resolve()==OUT.parent/'resources/config'
                assert not bpy.app.autoexec_fail
                bpy.utils.register_class(FRELLED_PT_retry_review)
                area.spaces.active.show_region_ui=True
            elif phase==1:
                next(r for r in area.regions if r.type=='UI').active_panel_category='Query retries'
            else:
                bpy.ops.screen.screenshot(filepath=str(OUT/'catalogue-retries.png'))
                assert bpy.context.window_manager.frelled_survey_mirrors.catalogue_retries==10
                (OUT/'checks.json').write_text(json.dumps(dict(passed=True,default=10,screenshot='catalogue-retries.png'))+'\n')
                bpy.ops.wm.quit_blender()
                return None
        phase+=1
        return 1.
    except Exception:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False,failure=traceback.format_exc()))+'\n')
        print(traceback.format_exc(),flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run,first_interval=2.)
