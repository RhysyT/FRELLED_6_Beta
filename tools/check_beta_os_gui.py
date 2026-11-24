"""Trusted template load, help timer recovery and Navigation layout checks."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import panel_help, catalogue_help, work_paths

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/gui')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT.parent/'resources/config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
viewer.register()
report = {'checks': {}, 'observed': {}}
phase = 0


def check(name, condition):
    report['checks'][name] = bool(condition)
    assert condition, name


def run():
    global phase
    try:
        if phase == 0:
            phase = 1
            # Match installed startup: registration precedes the trusted load.
            bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
            return 2.
        if phase == 1:
            check('trusted_template_loaded', not bpy.app.autoexec_fail)
            report['observed']['panel_timer_after_load'] = bpy.app.timers.is_registered(panel_help.maintain_windows)
            report['observed']['catalogue_timer_after_load'] = bpy.app.timers.is_registered(catalogue_help.maintain_titles)
            main = bpy.context.window_manager.windows[0]
            source = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
            with bpy.context.temp_override(window=main, area=source,
                    region=next(r for r in source.regions if r.type == 'WINDOW')):
                panel_help.open_help(bpy.context, 'navigation')
                panel_help.open_help(bpy.context, 'main')
                catalogue_help.open_help(bpy.context, 'GLOBAL')
            check('panel_timer_restored', bpy.app.timers.is_registered(panel_help.maintain_windows))
            check('catalogue_timer_restored', bpy.app.timers.is_registered(catalogue_help.maintain_titles))
        elif phase == 2:
            for module, page in ((panel_help, 'navigation'), (panel_help, 'main'), (catalogue_help, 'GLOBAL')):
                window, area = module.help_window(bpy.context, page)
                nav = next(r for r in area.regions if r.type == 'NAVIGATION_BAR')
                check('hidden_'+page, nav.width <= 1)
                with bpy.context.temp_override(window=window, area=area):
                    bpy.ops.screen.screenshot(filepath=str(OUT/(page+'-help.png')))
            # Reopening an existing page should keep the sidebar suppressed.
            main = next(w for w in bpy.context.window_manager.windows
                        if not w.screen.get('frelled_panel_help') and not w.screen.get('frelled_catalogue_help'))
            source = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
            with bpy.context.temp_override(window=main, area=source):
                panel_help.open_help(bpy.context, 'navigation')
            for window in list(bpy.context.window_manager.windows):
                if window != main:
                    with bpy.context.temp_override(window=window): bpy.ops.wm.window_close()
        elif phase == 3:
            main = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT/'navigation-panel.png'))
            viewer.unregister()
            check('panel_timer_removed', not bpy.app.timers.is_registered(panel_help.maintain_windows))
            check('catalogue_timer_removed', not bpy.app.timers.is_registered(catalogue_help.maintain_titles))
            viewer.register()
            viewer.unregister()
            check('registration_cycle', True)
            report['passed'] = True
            (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
            print('OS_GUI', len(report['checks']), 'checks passed', report['observed'], flush=True)
            bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 1.5
    except Exception:
        report['failure'] = traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['failure'], flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run, first_interval=2., persistent=True)
