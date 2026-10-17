"""Inspect four independent help pages and monitor-relative native window sizing."""
from pathlib import Path
import json
import sys
import time
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/advanced-catalogues/help-pages'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as h, catalogue_queries as q, help_window_geometry as g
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
report = {'checks': {}, 'windows': {}, 'events': []}
started = time.monotonic()
phase = 0
last = 0
pending = []


def check(name, value):
    assert value, name
    report['checks'][name] = True


def target(page):
    if page == 'main':
        window, area = main, main_area
    else:
        window, area = h.help_window(bpy.context, page)
    return window, area, next(r for r in area.regions if r.type == 'WINDOW')


def run():
    global phase, last, pending
    try:
        assert time.monotonic() - started < 900, 'Inspection timeout'
        if phase == 0:
            with bpy.context.temp_override(window=main, area=main_area, region=main_region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase = 1
            return 1
        if phase == 1:
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'query.png'))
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
            elif kind == 'open':
                page = command[1]
                old = h.help_window(bpy.context, page)
                pointer = old[0].as_pointer() if old else None
                tab = scene.frelled_catalogues.tab
                if page != 'GLOBAL':
                    scene.frelled_catalogues.tab = page
                with bpy.context.temp_override(window=main, area=main_area, region=main_region):
                    result = bpy.ops.frelled.catalogue_action(action='HELP_GLOBAL' if page == 'GLOBAL' else 'HELP')
                check('action_' + page, result == {'FINISHED'})
                if pointer:
                    check('reuse_' + page, target(page)[0].as_pointer() == pointer)
                if page == 'GLOBAL':
                    check('global_keeps_query_tab', scene.frelled_catalogues.tab == tab)
            elif kind == 'verify':
                page = command[1]
                window, area, region = target(page)
                check('single_area_' + page, len(window.screen.areas) == 1 and area.type == 'PROPERTIES')
                check('page_identity_' + page, window.screen.get('frelled_help_page') == page)
                with bpy.context.temp_override(window=window, area=area, region=region):
                    check('help_visible_' + page, h.FRELLED_PT_catalogue_help.poll(bpy.context))
                    check('scene_panels_hidden_' + page, not bpy.types.SCENE_PT_scene.poll(bpy.context))
                handle = h.native_handle(window)
                check('native_window_identified_' + page, handle is not None)
                monitor, rect = g.dimensions(handle)
                expected = [(monitor.monitor.right - monitor.monitor.left) // 3,
                            (monitor.monitor.bottom - monitor.monitor.top) // 2]
                actual = [rect.right - rect.left, rect.bottom - rect.top]
                check('monitor_relative_size_' + page, all(abs(a - b) <= 2 for a, b in zip(actual, expected)))
                report['windows'][page] = {'outer': actual, 'expected': expected,
                                           'client': [window.width, window.height]}
                headings = [text for kind, text in h.read_section(h.PAGES[page][1]) if kind == 'heading']
                if page != 'GLOBAL':
                    other_pages = {v[0] for k, v in h.PAGES.items() if k not in ('GLOBAL', page)}
                    check('only_own_page_' + page, not any(t in other_pages for t in headings))
                else:
                    blocks = h.read_section(h.PAGES[page][1])
                    check('three_example_placeholders', sum(kind == 'subheading' and text.startswith('Example ') for kind, text in blocks) == 3)
                    check('global_tab_summaries', all(t in headings for t in ('Catalogue', 'Conditions', 'Results')))
            elif kind == 'scroll':
                window, _, _ = target(command[1])
                for _ in range(command[2]):
                    window.event_simulate(type='WHEELDOWNMOUSE', value='PRESS', x=300, y=220)
            elif kind == 'collapse_check':
                check('global_summary_native_toggle', bpy.context.window_manager.frelled_catalogue_help.catalogue)
            elif kind == 'close':
                window, area, region = target(command[1])
                with bpy.context.temp_override(window=window, area=area, region=region):
                    check('close_' + command[1], bpy.ops.frelled.catalogue_help_close() == {'FINISHED'})
            elif kind == 'finish':
                check('all_help_closed_main_preserved', len(bpy.context.window_manager.windows) == 1
                      and main_area.type == 'VIEW_3D')
                check('query_settings_preserved', len(scene.frelled_catalogues.rules) == 1
                      and scene.frelled_catalogues.rules[0].value == '15')
                check('preferences_autosave_disabled', not bpy.context.preferences.use_preferences_save)
                viewer.unregister()
                check('polls_restored', all(cls.__dict__.get('poll') is poll for cls, poll in original_polls))
                viewer.register()
                viewer.unregister()
                check('registration_cycle', True)
                report['count'] = len(report['checks'])
                (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
                print('CATALOGUE_HELP_PAGES', report['count'], 'checks passed', flush=True)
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
