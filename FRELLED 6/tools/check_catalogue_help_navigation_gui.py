"""Offline native-title and scoped Ctrl+wheel checks for overview/catalogue help."""
from pathlib import Path
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/advanced-catalogues/help-navigation'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as h, help_window_geometry as g
viewer.register()
main = bpy.context.window
source = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
props = next(a for a in main.screen.areas if a.type == 'PROPERTIES')
props.spaces.active.context = 'SCENE'
report = {'checks': {}, 'titles': {}}
phase = 0
scroll_before = {}

def check(name, value):
    assert value, name
    report['checks'][name] = True

def target(page):
    window, area = h.help_window(bpy.context, page)
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return window, area, region

def wheel(window, kind, ctrl, x=300, y=200):
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    window.event_simulate(type=kind, value='PRESS', ctrl=ctrl, x=x, y=y)

def run():
    global phase
    try:
        if phase == 0:
            with bpy.context.temp_override(window=main, area=source,
                    region=next(r for r in source.regions if r.type == 'WINDOW')):
                for page in ('GLOBAL', 'CATALOGUE'): h.open_help(bpy.context, page)
        elif phase == 1:
            for page in ('GLOBAL', 'CATALOGUE'):
                window, area, region = target(page)
                handle = h.native_handle(window)
                report['titles'][page] = g.title(handle)
                check('native_title_' + page, g.title(handle) == h.window_title(page))
                check('navigation_hidden_' + page, next(r for r in area.regions
                    if r.type == 'NAVIGATION_BAR').width <= 1)
                with bpy.context.temp_override(window=window, area=area, region=region):
                    check('guard_poll_' + page, h.FRELLED_OT_catalogue_help_keep_page.poll(bpy.context))
                    bpy.ops.screen.screenshot(filepath=str(OUT / (page.lower() + '.png')))
                wheel(window, 'WHEELUPMOUSE', True)
                wheel(window, 'WHEELDOWNMOUSE', True)
        elif phase == 2:
            for page in ('GLOBAL', 'CATALOGUE'):
                window, area, region = target(page)
                check('ctrl_wheel_keeps_scene_' + page, area.spaces.active.context == 'SCENE')
                check('title_after_events_' + page, g.title(h.native_handle(window)) == h.window_title(page))
                scroll_before[page] = region.view2d.region_to_view(100, 100)
                wheel(window, 'WHEELDOWNMOUSE', False)
                wheel(window, 'WHEELDOWNMOUSE', False)
            with bpy.context.temp_override(window=main, area=props,
                    region=next(r for r in props.regions if r.type == 'WINDOW')):
                check('ordinary_properties_guard_false', not h.FRELLED_OT_catalogue_help_keep_page.poll(bpy.context))
            wheel(main, 'WHEELDOWNMOUSE', True, props.x + props.width // 2, props.y + props.height // 2)
        elif phase == 3:
            check('ordinary_properties_still_cycle', props.spaces.active.context != 'SCENE')
            for page in ('GLOBAL', 'CATALOGUE'):
                window, area, region = target(page)
                check('ordinary_scroll_' + page, region.view2d.region_to_view(100, 100) != scroll_before[page])
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.frelled.catalogue_help_close()
            viewer.unregister()
            check('keymaps_cleaned', not h._keymaps)
            check('title_timer_cleaned', not bpy.app.timers.is_registered(h.maintain_titles))
            viewer.register()
            viewer.unregister()
            check('registration_cycle', True)
            (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
            print('HELP_NAVIGATION', len(report['checks']), 'checks passed', flush=True)
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 1.5
    except Exception:
        report['failure'] = traceback.format_exc()
        (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
        print(report['failure'], flush=True)
        with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(run, first_interval=2)
