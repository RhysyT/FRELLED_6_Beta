"""Delayed native tools on/off review, including real checkbox clicks."""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import blender_controls as controls

def mark(text):
    with (BASE/'steps.txt').open('a', encoding='utf-8') as f:
        f.write(text+'\n')
    print(text, flush=True)

def settings():
    return getattr(bpy.context.scene, 'frelled_blender', None) or bpy.context.window_manager.frelled_blender

bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)

def scenario():
    yield 1.5
    if not viewer._registered:
        viewer.register()
    bpy.context.preferences.use_preferences_save = False
    bpy.ops.frelled.open_management()
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'UI')
    yield .5
    with bpy.context.temp_override(area=area, region=region):
        for _ in range(20):
            bpy.ops.view2d.scroll_down()
    yield .5
    for index in range(3):
        mark(f'Enabling tools {index}')
        settings().standard_tools = True
        yield .7
        mark(f'Disabling drawn tools {index}')
        settings().standard_tools = False
        yield .7
        assert not area.spaces.active.show_region_header
        mark(f'Disabled successfully {index}')
    bpy.ops.screen.screenshot(filepath=str(BASE/'tools-disabled.png'))
    mark('PROGRAMMATIC_TOGGLE_OK')
    for index in range(6):
        with bpy.context.temp_override(area=area, region=region):
            for _ in range(20):
                bpy.ops.view2d.scroll_down()
        yield .3
        # The fixed isolated layout places this first control 258px above the
        # sidebar bottom after scrolling fully down (see retained screenshot).
        x, y = region.x + 55, region.y + 258
        expected = not settings().standard_tools
        mark(f'Native checkbox press {index}: {x}, {y}, height={window.height}')
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
        yield .35  # Include a held click, rather than only a quick tap.
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x+3, y=y)
        window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x+3, y=y)
        yield .7
        assert settings().standard_tools == expected, (index, settings().standard_tools, expected)
        assert area.spaces.active.show_region_header == expected
        mark(f'Native checkbox release succeeded {index}')
    bpy.ops.screen.screenshot(filepath=str(BASE/'tools-clicks-disabled.png'))
    mark('NATIVE_CLICK_TOGGLE_OK')
    from viewer import saving
    p = settings()
    p.standard_tools = True
    p.live_updates = p.view_updates = False
    p.verbose = True
    p.log_path = str(BASE/'Saved/console.txt')
    p.logging = True
    saved = controls.snapshot()
    yield .5
    target = BASE/'Saved/viewer.blend'
    saving.save_project(str(target))
    p.standard_tools = False
    p.live_updates = p.view_updates = True
    p.verbose = p.logging = False
    p.log_path = ''
    bpy.ops.wm.open_mainfile(filepath=str(target), use_scripts=True)
    yield 1.5
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    assert controls.snapshot() == saved
    assert area.spaces.active.show_region_header
    mark('GUI_SAVED_CONTROLS_RESTORED')
    bpy.ops.frelled.toggle_blender_tools()
    yield .7
    assert not settings().standard_tools and not area.spaces.active.show_region_header
    mark('REOPENED_TOOLS_DISABLE_OK')
    (BASE/'checks.json').write_text(json.dumps({'programmatic_cycles': 3, 'native_click_cycles': 3,
        'gui_saved_state_restored': True, 'reopened_tools_disable': True, 'success': True}))
    viewer.unregister()
    bpy.ops.wm.quit_blender()

steps = scenario()
def advance():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (BASE/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(advance, first_interval=1., persistent=True)
