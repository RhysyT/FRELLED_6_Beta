"""Normal/narrow native layout check after the pixel-size label adjustment."""
import json
import os
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode = True
import bpy
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, encoding_controls, runtime
OUT = work_paths.directory('panel')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
checks = []


def scenario():
    yield 2.
    runtime.setup()
    for fn in (runtime.setup, runtime.tick):
        if bpy.app.timers.is_registered(fn): bpy.app.timers.unregister(fn)
    window = bpy.context.window; scene = window.scene
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    sidebar = next(r for r in area.regions if r.type == 'UI')
    cls = encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(cls); cls.bl_options = set(); bpy.utils.register_class(cls)
    for name in dir(bpy.types):
        other = getattr(bpy.types, name)
        if (isinstance(other, type) and issubclass(other, bpy.types.Panel) and other != cls
                and getattr(other, 'bl_category', None) == 'FITS Management'):
            other.poll = classmethod(lambda cls, context: False)
    sidebar.active_panel_category = 'FITS Management'; area.spaces.active.show_region_ui = True
    original = scene.render.preview_pixel_size
    for width, name in ((509, 'normal'), (300, 'narrow')):
        yield .5
        y = area.y+area.height-120
        left = sidebar.x < area.x+10
        edge = sidebar.x+sidebar.width-1 if left else sidebar.x+1
        target = area.x+width if left else area.x+area.width-width
        for event in (dict(type='MOUSEMOVE', value='NOTHING', x=edge, y=y),
                      dict(type='LEFTMOUSE', value='PRESS', x=edge, y=y),
                      dict(type='MOUSEMOVE', value='NOTHING', x=target, y=y),
                      dict(type='LEFTMOUSE', value='RELEASE', x=target, y=y)):
            window.event_simulate(**event); yield .2
        area.tag_redraw(); yield .6
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        assert abs(sidebar.width-width) < 30, (width, sidebar.width)
        assert scene.render.preview_pixel_size == original
        checks.append(dict(case=name, width=sidebar.width, saved_pixel_size=original))
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True, checks=checks), indent=2)+'\n')
    bpy.ops.wm.quit_blender()


steps = scenario()
def tick():
    try: return next(steps)
    except StopIteration: return None
    except BaseException:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False, error=traceback.format_exc(), checks=checks), indent=2)+'\n')
        traceback.print_exc(); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(tick, first_interval=.5)
