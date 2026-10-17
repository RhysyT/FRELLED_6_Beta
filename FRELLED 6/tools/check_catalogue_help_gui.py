"""Isolated native help-window inspection and lifecycle checks. No service requests."""
from pathlib import Path
import json
import sys
import time
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/advanced-catalogues/help-skeleton'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.ui_scale = 1
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as h, catalogue_queries as q
from bl_ui import properties_scene
original_polls = [(cls, cls.__dict__.get('poll')) for cls in properties_scene.classes
                  if issubclass(cls, bpy.types.Panel)]

viewer.register()
main = bpy.context.window
main_area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
main_region = next(r for r in main_area.regions if r.type == 'WINDOW')
scene = main.scene
scene['frelled_viewer'] = True
q.add_rule(scene.frelled_catalogues, column='example', value='15')
report = {'checks': {}, 'events': []}
started = time.monotonic()
last = 0
pending = []
phase = 0


def target(name):
    if name == 'help':
        window, area = h.help_window(bpy.context)
    else:
        window, area = main, main_area
    return window, area, next(r for r in area.regions if r.type == 'WINDOW')


def check(name, value):
    assert value, name
    report['checks'][name] = True


def run():
    global phase, last, pending
    try:
        assert time.monotonic() - started < 600, 'Inspection timeout'
        if phase == 0:
            with bpy.context.temp_override(window=main, area=main_area, region=main_region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase = 1
            return 1
        if phase == 1:
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'query-before.png'))
            phase = 2
        if not pending:
            queue = OUT / 'commands.json'
            if queue.exists():
                try:
                    message = json.loads(queue.read_text())
                except (OSError, json.JSONDecodeError):
                    return .2
                if message['id'] > last:
                    last = message['id']
                    pending = message['commands']
        if pending:
            command = pending.pop(0)
            report['events'].append(command)
            kind = command[0]
            if kind == 'wait':
                return command[1]
            if kind == 'event':
                window, _, _ = target(command[1])
                window.event_simulate(type=command[2], value=command[3],
                                      x=int(command[4]), y=int(command[5]))
            elif kind == 'shot':
                window, area, region = target(command[1])
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT / command[2]))
            elif kind == 'verify':
                window, area, region = target('help')
                check('native_single_area_window', len(window.screen.areas) == 1 and area.type == 'PROPERTIES')
                check('dedicated_help_screen_tag', window.screen.get('frelled_catalogue_help'))
                check('original_window_preserved', main_area.type == 'VIEW_3D')
                check('draft_files_loaded', all(h.read_section(s[2]) for s in h.SECTIONS))
                with bpy.context.temp_override(window=window, area=area, region=region):
                    check('help_panel_visible', h.FRELLED_PT_catalogue_help.poll(bpy.context))
                    check('ordinary_properties_hidden', not bpy.types.SCENE_PT_scene.poll(bpy.context))
                with bpy.context.temp_override(window=main, area=main_area, region=main_region):
                    check('help_panel_absent_from_main', not h.FRELLED_PT_catalogue_help.poll(bpy.context))
            elif kind == 'open':
                pointer = target('help')[0].as_pointer() if h.help_window(bpy.context) else None
                scene.frelled_catalogues.tab = command[1]
                with bpy.context.temp_override(window=main, area=main_area, region=main_region):
                    check('help_action_' + command[1], bpy.ops.frelled.catalogue_action(action='HELP') == {'FINISHED'})
                if pointer:
                    check('reuse_help_' + command[1], target('help')[0].as_pointer() == pointer)
                settings = bpy.context.window_manager.frelled_catalogue_help
                check('context_section_' + command[1], getattr(settings, command[1].lower()))
            elif kind == 'expand_all':
                for field, _, _ in h.SECTIONS:
                    setattr(bpy.context.window_manager.frelled_catalogue_help, field, True)
                target('help')[1].tag_redraw()
            elif kind == 'collapse_check':
                check('native_section_collapse', not bpy.context.window_manager.frelled_catalogue_help.getting_started)
            elif kind == 'zoom':
                window, area, region = target('help')
                with bpy.context.temp_override(window=window, area=area, region=region):
                    for _ in range(command[1]):
                        bpy.ops.view2d.zoom_in()
            elif kind == 'main_scene':
                area = next(a for a in main.screen.areas if a.type == 'PROPERTIES')
                with bpy.context.temp_override(window=main, area=area):
                    area.spaces.active.context = 'SCENE'
            elif kind == 'close':
                window, area, region = target('help')
                with bpy.context.temp_override(window=window, area=area, region=region):
                    check('native_close_button', bpy.ops.frelled.catalogue_help_close() == {'FINISHED'})
            elif kind == 'finish':
                check('closed_help_keeps_main', len(bpy.context.window_manager.windows) == 1
                      and main in list(bpy.context.window_manager.windows))
                check('query_settings_preserved', len(scene.frelled_catalogues.rules) == 1
                      and scene.frelled_catalogues.rules[0].value == '15')
                check('preferences_autosave_disabled', not bpy.context.preferences.use_preferences_save)
                viewer.unregister()
                check('polls_and_property_removed', not h._panel_polls
                      and not hasattr(bpy.types.WindowManager, 'frelled_catalogue_help'))
                check('builtin_polls_restored', all(cls.__dict__.get('poll') is poll
                      for cls, poll in original_polls))
                viewer.register()
                viewer.unregister()
                check('registration_cycle', True)
                report['count'] = len(report['checks'])
                (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
                print('CATALOGUE_HELP_GUI', report['count'], 'checks passed', flush=True)
                with bpy.context.temp_override(window=main):
                    bpy.ops.wm.quit_blender()
                return None
        return .2
    except Exception:
        report['failure'] = traceback.format_exc()
        print(report['failure'], flush=True)
        (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
        with bpy.context.temp_override(window=main):
            bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run, first_interval=2)
