"""Isolated native panel, popup, help and centring review with retained screenshots."""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import component_controls as cc, regions, blender_controls, panel_help
original_select = cc.set_group_selectable
def trace_select(scene, group, value):
    print('NATIVE_SELECT_SET', group, value, flush=True)
    original_select(scene, group, value)
cc.set_group_selectable = trace_select

errors, checks, dialogs = [], [], {}
for cls in cc.CLASSES:
    if hasattr(cls, 'draw'):
        original = cls.draw
        def audit(self, context, draw=original):
            try:
                draw(self, context)
                if context.region_popup:
                    r = context.region_popup
                    dialogs[self.bl_idname] = (r.x, r.y, r.width, r.height)
            except Exception:
                errors.append(traceback.format_exc())
                raise
        cls.draw = audit

bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
if not viewer._registered:
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
OUT = BASE/'gui'
OUT.mkdir(exist_ok=True)

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def scenario():
    yield 2.
    scene, window = bpy.context.scene, bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'UI')
    owner = regions.create(bpy.context, 'Stage28_001', 'CUBOID', (0,0,0), np.eye(3)*4)
    regions.display(owner, 'WIRE')
    scene.frelled_component_controls.object_name = owner.name
    with bpy.context.temp_override(area=area):
        bpy.ops.frelled.open_management()
        bpy.ops.frelled.component_centre()
    yield 1.
    with bpy.context.temp_override(area=area, region=region):
        for _ in range(30):
            bpy.ops.view2d.scroll_down()
    yield .6
    screenshot('panel')
    checks.append('Native management panel draws without errors')
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=450, y=430)
    yield .1
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.component_controls_popup('INVOKE_DEFAULT')
    yield .7
    screenshot('components-popup')
    print('POPUP_BOUNDS', dialogs, flush=True)
    # Popup is at the bottom left when invoked from a timer. Retained screenshot
    # establishes the two checkbox columns and the region row coordinates.
    (OUT/'popup.json').write_text(json.dumps(dialogs))
    # Coordinates established from the inspected 1400 x 982 native screenshot.
    # Regions row: visibility x=802, selection x=938, y=343 from the window bottom.
    for field, x in (('visible_regions', 802), ('select_regions', 938)):
        p = scene.frelled_component_controls
        screenshot('before-'+field)
        for _ in range(3):
            for expected in (False, True):
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=343)
                yield .3
                window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=343)
                yield .15
                window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=343)
                yield .4
                assert getattr(p, field) == expected, (field, expected, getattr(p, field))
        checks.append('Three native checkbox off/on cycles: '+field)
    yield .2
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')
    yield .5
    p = scene.frelled_component_controls
    p.object_visible = False
    p.object_selectable = False
    yield .3
    with bpy.context.temp_override(area=area):
        assert bpy.ops.frelled.component_centre() == {'FINISHED'}
    yield .2
    assert np.allclose(area.spaces.active.region_3d.view_location, (0,0,0))
    checks.append('Hidden-object centring works in native view')
    p.object_visible = True
    p.object_selectable = True
    scene.cursor.location = (3,2,1)
    with bpy.context.temp_override(area=area):
        bpy.ops.frelled.component_centre(cursor=True)
    yield .5
    assert np.allclose(area.spaces.active.region_3d.view_location, (3,2,1))
    checks.append('Native cursor centring reaches the cursor')
    with bpy.context.temp_override(area=area):
        bpy.ops.frelled.panel_help_open(page='components')
    yield 1.
    help_window, help_area = panel_help.help_window(bpy.context, 'components')
    assert help_window is not None
    with bpy.context.temp_override(window=help_window):
        screenshot('placeholder-help')
    checks.append('Normal help window opens the placeholder')
    assert not errors, errors
    (OUT/'checks.json').write_text(json.dumps(checks, indent=2))
    print('STAGE28_GUI_PASSED', len(checks), flush=True)
    bpy.ops.wm.quit_blender()


steps = scenario()
def advance():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(advance, first_interval=1.)
