"""Exercise the real modal switcher in a visible, disposable prototype window.

Changes view direction through Blender's API; not a mouse-orbit/FPS test.
Leaves the window at its initial view for the user after testing.
"""
import bpy
import json
from pathlib import Path
import runpy
import time
from mathutils import Vector

root = Path(__file__).resolve().parent.parent
out = root/'feasibility/m33_materials'
runpy.run_path(str(out/'collection_switcher.py'), run_name='__main__')
states = []
directions = [(0,0,6),(0,0,-6),(0,6,0),(0,-6,0),(6,0,0),(-6,0,0)]
expected = ['M33_XY','M33_XY','M33_XZ','M33_XZ','M33_ZY','M33_ZY']
step = 0
phase = 'set'
started = time.monotonic()

def tick():
    global step, phase
    try:
        areas = [a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D']
        area = max(areas,key=lambda a:a.width*a.height)
        view = area.spaces.active.region_3d
        if step < len(directions):
            if phase == 'set':
                view.view_rotation = (-Vector(directions[step])).to_track_quat('-Z','Y')
                phase = 'check'
                return 1.5
            visible = [n for n in expected[::2] if not bpy.data.collections[n].hide_viewport]
            states.append(dict(direction=directions[step],expected=expected[step],visible=visible,
                               passed=visible == [expected[step]]))
            step += 1
            phase = 'set'
            return 0.3
        view.view_rotation = (-Vector((3.2,-4.5,6))).to_track_quat('-Z','Y')
        if phase != 'finish':
            # Run start again to exercise replacement without duplicate active state.
            bpy.ops.view3d.m33_start_switching()
            phase = 'finish'
            return 1.5
        import gpu
        report = dict(checks=states, passed=all(s['passed'] for s in states),
                      active_state=bpy.app.driver_namespace['_m33_material_test_switcher']['active'],
                      gpu=dict(vendor=gpu.platform.vendor_get(),renderer=gpu.platform.renderer_get(),version=gpu.platform.version_get()),
                      seconds=time.monotonic()-started,
                      limitations='Programmatic viewport rotations with actual modal events; no manual input or FPS measurement.')
        (out/'interactive-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('M33_INTERACTIVE_CHECK',json.dumps(report),flush=True)
        return None
    except Exception as exc:
        (out/'interactive-checks.json').write_text(json.dumps(dict(passed=False,error=repr(exc))),encoding='utf-8')
        raise

bpy.app.timers.register(tick,first_interval=4)
