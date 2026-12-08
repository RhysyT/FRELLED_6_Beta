"""Exercise the installed first-run popup with a separate Preferences window."""
import importlib
import json
import os
from pathlib import Path
import sys
import traceback
from types import ModuleType

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ['FRELLED_WORK_DIR'])
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
checks = []
draws = []


def check(label, result):
    assert result, label
    checks.append(label)
    print('PASS', label, flush=True)


def run():
    yield .4
    package = ModuleType('_frelled_folder_popup')
    package.__path__ = [str(ROOT/'FRELLED 6')]
    sys.modules[package.__name__] = package
    entry = importlib.import_module(package.__name__+'.extension_entry')
    operator = entry.FRELLED_OT_extension_working_folder
    original_draw = operator.draw

    def observe(self, context):
        draws.append((context.window.as_pointer(), context.area.type))
        original_draw(self, context)

    operator.draw = observe
    bpy.utils.register_class(operator)
    entry._registered = True
    entry.save_activation_preference = lambda: None
    entry.workspace = lambda: None
    main = bpy.context.window
    main_area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
    main_region = next(r for r in main_area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=main, area=main_area, region=main_region):
        bpy.ops.screen.userpref_show('INVOKE_DEFAULT')
    yield .5
    preferences = next(w for w in bpy.context.window_manager.windows
                       if any(a.type == 'PREFERENCES' for a in w.screen.areas))
    check('Preferences opens in a separate native window', preferences != main)

    def cancel(window):
        window.event_simulate(type='ESC', value='PRESS')
        window.event_simulate(type='ESC', value='RELEASE')

    for name in ('first-run', 'invalid-folder', 'open-interface'):
        draws.clear()
        entry.state.clear()

        def invalid():
            raise ValueError('Test: saved working folder is unavailable')

        entry.workspace = invalid if name == 'invalid-folder' else lambda: None
        with bpy.context.temp_override(window=main, area=main_area, region=main_region):
            (entry.open_layout if name == 'open-interface' else entry.startup)()
        yield .4
        check(name+' popup belongs to Preferences', bool(draws) and all(
            window == preferences.as_pointer() and area == 'PREFERENCES' for window, area in draws))
        with bpy.context.temp_override(window=preferences):
            bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        cancel(preferences)
        yield .3
        check(name+' Cancel works in Preferences', entry.state.get('chooser_cancelled'))
        check(name+' Cancel leaves workspace unconfigured', 'workspace' not in entry.state)

    entry.state.clear()
    draws.clear()
    pref_area = next(a for a in preferences.screen.areas if a.type == 'PREFERENCES')
    with bpy.context.temp_override(window=preferences, area=pref_area):
        bpy.ops.frelled.extension_working_folder('INVOKE_DEFAULT')
    yield .3
    check('Manual Choose working folder retains Preferences parent', bool(draws) and all(
        window == preferences.as_pointer() for window, _ in draws))
    cancel(preferences)
    yield .3
    with bpy.context.temp_override(window=preferences):
        bpy.ops.wm.window_close()
    yield .3
    entry.workspace = lambda: None
    draws.clear()
    entry.state.clear()
    with bpy.context.temp_override(window=main, area=main_area, region=main_region):
        entry.startup()
    yield .4
    check('Without Preferences the popup uses the main window', bool(draws) and all(
        window == main.as_pointer() for window, _ in draws))
    bpy.ops.screen.screenshot(filepath=str(OUT/'main-window.png'))
    cancel(main)
    yield .3
    check('Main-window Cancel works', entry.state.get('chooser_cancelled'))
    check('Cancel writes no working-folder configuration', not list(OUT.rglob('workspace.json')))
    bpy.utils.unregister_class(operator)
    entry._registered = False
    check('Popup operator unregisters cleanly', not operator.is_registered)


def tick():
    try:
        return next(flow)
    except StopIteration:
        result = dict(passed=len(checks), checks=checks, blender=bpy.app.version_string)
        (OUT/'results.json').write_text(json.dumps(result, indent=2))
        print('WORKING_FOLDER_POPUP_DONE', len(checks), flush=True)
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error)
    bpy.ops.wm.quit_blender()
    return None


if bpy.app.background:
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
else:
    flow = run()
    bpy.app.timers.register(tick, first_interval=.5)
