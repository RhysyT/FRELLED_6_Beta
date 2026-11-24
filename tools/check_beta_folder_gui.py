"""Observe first-run directory-dialog redraws without starting a viewer."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/folder')
os.environ['FRELLED_LAUNCH_SOURCE'] = str(REPO/'FRELLED 6')
os.environ['FRELLED_PROFILE_DIR'] = str(OUT.parent)
os.environ['FRELLED_WORKSPACE_SUGGESTION'] = str(OUT/'before')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
spec = importlib.util.spec_from_file_location('bootstrap_check', REPO/'FRELLED 6/viewer/profile_bootstrap.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
report = {'drawn': []}
live_operator = None
operator = bootstrap.FRELLED_OT_setup_working_folder
draw = operator.draw


def observed_draw(self, context):
    global live_operator
    live_operator = self
    report['draw_context'] = dict(region=context.region.type,
        popup=context.region_popup.type if context.region_popup else None)
    report['drawn'].append(self.directory)
    draw(self, context)


operator.draw = observed_draw
bpy.utils.register_class(operator)
phase = 0


def run():
    global phase
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            if phase == 0:
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=700, y=550)
            elif phase == 1:
                bpy.ops.frelled.setup_working_folder('INVOKE_DEFAULT')
            elif phase == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'dialog.png'))
                print('FOLDER_DIALOG_READY', str(OUT/'dialog.png'), flush=True)
            elif phase == 3:
                # Coordinates determined from the initial dialog screenshot.
                for kind, value in (('MOUSEMOVE', 'NOTHING'), ('LEFTMOUSE', 'PRESS'), ('LEFTMOUSE', 'RELEASE')):
                    window.event_simulate(type=kind, value=value, x=1030, y=window.height-490)
            elif phase == 4:
                browser_window, browser = next((w, a) for w in bpy.context.window_manager.windows
                    for a in w.screen.areas if a.type == 'FILE_BROWSER')
                chosen = OUT/'chosen'
                chosen.mkdir(exist_ok=True)
                browser.spaces.active.params.directory = os.fsencode(str(chosen)+os.sep)
                with bpy.context.temp_override(window=browser_window, area=browser,
                        region=next(r for r in browser.regions if r.type == 'WINDOW')):
                    bpy.ops.file.execute()
                # No mouse events after returning to the popup.
            elif phase == 5:
                bpy.ops.screen.screenshot(filepath=str(OUT/'after.png'))
                report['current'] = live_operator.directory
                assert report['drawn'][-1].rstrip('\\/') == str(OUT/'chosen'), 'Popup did not redraw the chosen directory'
                window.event_simulate(type='ESC', value='PRESS')
                window.event_simulate(type='ESC', value='RELEASE')
            elif phase == 6:
                assert bootstrap.state.get('cancelled'), 'Dialog cancellation was not delivered'
                assert 'directory_region' not in bootstrap.state, 'Popup region reference leaked'
                assert not (OUT.parent/'workspace.json').exists(), 'Cancelling persisted a workspace'
                assert not bootstrap.state['opened'], 'Cancelling started a viewer'
                report['passed'] = True
                report['cancelled_without_starting'] = True
                (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
                print('FOLDER_DIALOG', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 1.
    except Exception:
        report['failure'] = traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['failure'], flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run, first_interval=2.)
