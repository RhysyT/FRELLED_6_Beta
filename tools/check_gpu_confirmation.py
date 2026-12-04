"""Native GPU failure rollback and explicit Eevee confirmation checks."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import traceback

sys.dont_write_bytecode = True
import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import direct_gpu, encoding_controls, runtime, work_paths

OUT = work_paths.directory('confirmation')
checks = []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def settle(scene):
    for _ in range(80):
        area.tag_redraw()
        yield .1
        if direct_gpu.status(scene) == 'Direct GPU (limited occlusion)' and direct_gpu._entries:
            yield .3
            return
    raise AssertionError(direct_gpu.status(scene))


def fail_draw(scene, message):
    with bpy.context.temp_override(area=area, region=region):
        ob, group, reason = direct_gpu.eligible(scene)
        assert not reason, reason
        entry = direct_gpu.prepare(bpy.context, ob, scene['frelled_projection'], group)
        for projection, source in direct_gpu.projection_objects(scene):
            direct_gpu.prepare(bpy.context, source, projection, group)
        direct_gpu.suppress(scene)
        def fail(*args, **kwargs):
            raise ValueError(message)
        entry['renderer'].offscreen = fail
        direct_gpu.draw()
    return direct_gpu._pending_fallbacks[scene.as_pointer()]


def run():
    global area, region
    yield 1.
    scene = bpy.context.scene
    runtime.setup()
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    p = scene.frelled
    scene.frelled_encoding.renderer = 'GPU'
    p.intensity_shading = 'ACCUMULATION'
    yield from settle(scene)
    check('Standard successfully draws before a mode change', direct_gpu._last_methods[scene.as_pointer()][1] == 'ACCUMULATION')
    p.intensity_shading = 'MAXIMUM'
    request = fail_draw(scene, 'Injected shading capacity failure')
    check('Failure keeps requested renderer on GPU', scene.frelled_encoding.renderer == 'GPU')
    check('Failure restores previously working Standard method', p.intensity_shading == 'ACCUMULATION')
    # Inspect the real operator's confirmation request without entering a modal.
    dialogs = []
    def confirm(*args, **kwargs):
        dialogs.append(kwargs)
        return {'RUNNING_MODAL'}
    ctx = SimpleNamespace(scene=scene, window_manager=SimpleNamespace(invoke_confirm=confirm, invoke_props_dialog=confirm))
    operator = SimpleNamespace(request_id=request['id'])
    result = encoding_controls.FRELLED_OT_gpu_fallback.invoke(operator, ctx, None)
    check('Failure asks for explicit Eevee confirmation', result == {'RUNNING_MODAL'} and dialogs[-1]['confirm_text'] == 'Switch to Eevee')
    check('Confirmation explains Standard accumulation in Eevee', 'Standard accumulation' in operator._renderer_message)
    encoding_controls.FRELLED_OT_gpu_fallback.cancel(operator, bpy.context)
    check('Cancel removes pending request without selecting Eevee', not direct_gpu._pending_fallbacks and scene.frelled_encoding.renderer == 'GPU')
    yield from settle(scene)
    check('Cancel recovers actual GPU drawing', p.intensity_shading == 'ACCUMULATION' and all(direct_gpu.MARKER in ob for _, ob in direct_gpu.projection_objects(scene)))
    check('Stale dialog cannot change renderer', not direct_gpu.resolve_fallback(scene, request['id'], True))
    p.intensity_shading = 'MAXIMUM'
    request = fail_draw(scene, 'Injected second shading failure')
    operator = SimpleNamespace(request_id=request['id'])
    result = encoding_controls.FRELLED_OT_gpu_fallback.execute(operator, bpy.context)
    check('Confirm selects Eevee and Standard explicitly', result == {'FINISHED'} and scene.frelled_encoding.renderer == 'EEVEE' and p.intensity_shading == 'ACCUMULATION')
    check('Confirm restores native meshes', all(direct_gpu.MARKER not in ob for _, ob in direct_gpu.projection_objects(scene)))
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    # Failure without a usable previous method must not draw native materials.
    direct_gpu._last_methods.clear()
    request = fail_draw(scene, 'Injected unrecoverable GPU failure')
    operator = SimpleNamespace(request_id=request['id'])
    encoding_controls.FRELLED_OT_gpu_fallback.cancel(operator, bpy.context)
    yield .6
    check('Unrecoverable Cancel does not silently draw Eevee', scene.frelled_encoding.renderer == 'GPU' and
          all(ob.display_type == 'BOUNDS' and direct_gpu.MARKER in ob for _, ob in direct_gpu.projection_objects(scene)))
    check('Unrecoverable Cancel does not repeat popup', not direct_gpu._pending_fallbacks)
    check('Unrecoverable state retains explanation', direct_gpu.status(scene).startswith('Direct GPU unavailable:'))
    scene.frelled_encoding.renderer = 'EEVEE'
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    check('Explicit retry can recover GPU drawing', direct_gpu.status(scene) == 'Direct GPU (limited occlusion)')
    # Existing optional colour approximation still requests consent before use.
    scene.view_settings.exposure = .2
    renderer = SimpleNamespace(renderer='GPU', approximate_colour=False)
    encoding_controls.FRELLED_OT_viewport_renderer.invoke(renderer, ctx, None)
    check('Approximate colour keeps existing proceed-anyway popup', dialogs[-1]['confirm_text'] == 'Use Direct GPU anyway' and renderer.approximate_colour)
    scene.view_settings.exposure = 0.
    view = area.spaces.active
    p.intensity_shading = 'MAXIMUM'
    view.shading.type = 'SOLID'
    with bpy.context.temp_override(area=area, region=region):
        direct_gpu.draw()
    request = direct_gpu._pending_fallbacks[scene.as_pointer()]
    check('Unexpected incompatible viewport also requests confirmation', 'Material Preview' in request['message'])
    check('Incompatible shading change restores last working method', p.intensity_shading == 'ACCUMULATION')
    encoding_controls.FRELLED_OT_gpu_fallback.cancel(SimpleNamespace(request_id=request['id']), bpy.context)
    yield .6
    check('Incompatible viewport Cancel stays suppressed without repeating', not direct_gpu._pending_fallbacks and
          all(ob.display_type == 'BOUNDS' for _, ob in direct_gpu.projection_objects(scene)))
    view.shading.type = 'MATERIAL'
    yield from settle(scene)
    check('Correcting incompatible viewport recovers GPU drawing', direct_gpu.status(scene) == 'Direct GPU (limited occlusion)')
    # A native popup is retained in the final screenshot, then the process exits.
    panel = encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(panel)
    panel.bl_options = set()
    bpy.utils.register_class(panel)
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if isinstance(cls, type) and issubclass(cls, bpy.types.Panel) and getattr(cls, 'bl_category', '') == 'FITS Management' and cls != panel:
            cls.poll = classmethod(lambda cls, context: False)
    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Management'
    yield .4
    direct_gpu._last_methods.clear()
    request = fail_draw(scene, 'Review check: intensity shading cannot be displayed')
    yield .7
    bpy.ops.screen.screenshot(filepath=str(OUT/'popup.png'))
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
    print('GPU_CONFIRMATION_DONE', len(checks), flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(flow)
    except StopIteration:
        return None
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    flow = run()
    bpy.app.timers.register(tick, first_interval=.5)
