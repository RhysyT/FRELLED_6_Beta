"""Native button order, explicit renderer choices and persistent return dialogs."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import direct_gpu, encoding_controls as controls, renderer_return as returning, renderer_transition, runtime, work_paths
OUT = work_paths.directory('renderer-dialogs')
checks = []
bounds = {}
original_draws = {}
regions = {}


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def capture(cls):
    original_draws[cls] = cls.draw
    def draw(self, context):
        popup = context.region_popup
        if popup:
            regions[cls.bl_idname] = popup
            bounds[cls.bl_idname] = (popup.x, popup.y, popup.width, popup.height)
        original_draws[cls](self, context)
    cls.draw = draw


def click(x, y):
    window = bpy.context.window
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=round(x), y=round(y))
    yield .15
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=round(x), y=round(y))
    yield .1
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=round(x), y=round(y))
    yield .15


def button(operator, right):
    popup = regions[operator]
    x, y, width, height = bounds[operator] = (popup.x, popup.y, popup.width, popup.height)
    print('CLICK', operator, (x, y, width, height), right, flush=True)
    yield from click(x+width*(.75 if right else .25), y+35)


def settle(scene):
    for _ in range(160):
        yield .05
        if renderer_transition.busy():
            continue
        if scene.frelled_encoding.renderer == 'GPU' and direct_gpu.status(scene) != 'Direct GPU (limited occlusion)':
            continue
        yield .1
        return
    raise AssertionError((scene.frelled_encoding.renderer, direct_gpu.status(scene)))


def run():
    yield 1.
    scene = bpy.context.scene
    runtime.setup()
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    scene.frelled_encoding.renderer = 'GPU'
    scene.frelled.intensity_shading = 'ACCUMULATION'
    yield from settle(scene)
    for cls in (controls.FRELLED_OT_gpu_setting, controls.FRELLED_OT_restore_gpu, controls.FRELLED_OT_gpu_fallback):
        capture(cls)
    bpy.context.window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=650, y=450)
    yield .3
    with bpy.context.temp_override(area=area, region=region):
        scene.frelled_encoding.half_toggle = True
    yield .4
    check('Entry dialog leaves GPU active until a choice', scene.frelled_encoding.renderer == 'GPU' and not scene.frelled_encoding.half)
    yield from button('frelled.gpu_setting', False)
    check('Left entry Cancel retains GPU and full precision', scene.frelled_encoding.renderer == 'GPU' and not scene.frelled_encoding.half and not scene.get(returning.KEY))
    with bpy.context.temp_override(area=area, region=region):
        scene.frelled_encoding.half_toggle = True
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'switch-eevee.png'))
    yield from button('frelled.gpu_setting', True)
    yield .3
    yield from settle(scene)
    bpy.ops.screen.screenshot(filepath=str(OUT/'after-entry.png'))
    check('Right entry action switches to Eevee and applies half precision', scene.frelled_encoding.renderer == 'EEVEE' and scene.frelled_encoding.half)
    scene.frelled_encoding.half_toggle = False
    for _ in range(80):
        yield .05
        if returning._requests.get(scene.as_pointer()):
            yield .3
            break
    check('Return dialog offers a choice while Eevee remains active', scene.frelled_encoding.renderer == 'EEVEE' and bool(returning._requests))
    bpy.ops.screen.screenshot(filepath=str(OUT/'restore-gpu.png'))
    popup = regions['frelled.restore_gpu']
    x, y, width, height = (popup.x, popup.y, popup.width, popup.height)
    outside_x = x-25 if x > 30 else x+width+25
    assert 0 < outside_x < bpy.context.window.width and not x <= outside_x <= x+width
    yield from click(outside_x, min(bpy.context.window.height-30, y+height/2))
    yield .4
    check('Outside click retains the pending return choice', scene.frelled_encoding.renderer == 'EEVEE' and bool(scene.get(returning.KEY)) and bool(returning._requests))
    bpy.ops.screen.screenshot(filepath=str(OUT/'restore-after-outside.png'))
    bpy.context.window.event_simulate(type='ESC', value='PRESS')
    bpy.context.window.event_simulate(type='ESC', value='RELEASE')
    yield .4
    check('Escape also retains the pending explicit return choice', scene.frelled_encoding.renderer == 'EEVEE' and bool(scene.get(returning.KEY)) and bool(returning._requests))
    yield from button('frelled.restore_gpu', False)
    yield .3
    check('Left Continue with Eevee consumes the offer and retains full precision', scene.frelled_encoding.renderer == 'EEVEE' and not scene.frelled_encoding.half and not scene.get(returning.KEY))
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.gpu_setting('EXEC_DEFAULT', setting='half', switch_renderer=True)
    yield from settle(scene)
    scene.frelled_encoding.half_toggle = False
    for _ in range(80):
        yield .05
        if returning._requests.get(scene.as_pointer()):
            yield .3
            break
    yield from button('frelled.restore_gpu', True)
    yield .3
    yield from settle(scene)
    check('Right Restore Direct GPU switches and consumes the offer', scene.frelled_encoding.renderer == 'GPU' and not scene.get(returning.KEY))
    # Actual GPU failure retains its own Switch to Eevee decision.
    direct_gpu.request_fallback(scene, 'Dialog button-order check')
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'fallback-eevee.png'))
    yield from button('frelled.gpu_fallback', True)
    yield .3
    yield from settle(scene)
    check('Right fallback action switches to Eevee', scene.frelled_encoding.renderer == 'EEVEE' and not direct_gpu._pending_fallbacks)
    check('Renderer dialog handoffs release scheduled callbacks', not returning._timers)
    (OUT/'bounds.json').write_text(json.dumps(bounds, indent=2), encoding='utf-8')


def tick():
    try:
        return next(flow)
    except StopIteration:
        (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
        print('RENDERER_DIALOGS_DONE', len(checks), flush=True)
        bpy.ops.wm.quit_blender()
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
        bpy.ops.wm.quit_blender()


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    flow = run()
    bpy.app.timers.register(tick, first_interval=.5)
