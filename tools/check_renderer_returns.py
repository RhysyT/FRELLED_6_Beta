"""Default GPU choice, multi-volume UI and explicit temporary-renderer returns."""
import copy
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode = True
import bpy
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO/'FRELLED 6'), str(REPO/'tools')]
from viewer import components, direct_gpu, encoding_controls as controls, jobs, modes, renderer_return as returning, renderer_transition, runtime, ui, volumes, vr_view, work_paths
from check_renderer_modes import panel_picture
import check_renderer_modes as pictures

OUT = work_paths.directory('renderer-returns')
checks = []
return_region = None


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def settle(scene):
    for _ in range(160):
        area.tag_redraw()
        yield .05
        if renderer_transition.busy() or jobs.active or modes.active_build:
            continue
        if scene.frelled_encoding.renderer == 'GPU' and scene.get('frelled_dataset') and direct_gpu.status(scene) != 'Direct GPU (limited occlusion)':
            continue
        yield .1
        return
    raise AssertionError((scene.frelled_encoding.renderer, direct_gpu.status(scene)))


def key(event):
    bpy.context.window.event_simulate(type=event, value='PRESS')


def continue_eevee():
    popup = return_region
    x, y = round(popup.x+popup.width*.25), popup.y+35
    for kind, value in (('MOUSEMOVE','NOTHING'), ('LEFTMOUSE','PRESS'), ('LEFTMOUSE','RELEASE')):
        bpy.context.window.event_simulate(type=kind, value=value, x=x, y=y)


def offer(scene, label):
    for _ in range(100):
        yield .05
        if returning._requests.get(scene.as_pointer()):
            yield .3
            check(label+' offers GPU without switching automatically', scene.frelled_encoding.renderer == 'EEVEE')
            return
    raise AssertionError((label, scene.get(returning.KEY), direct_gpu.settings_reason(scene)))


def choose(scene, renderer):
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.viewport_renderer('EXEC_DEFAULT', renderer=renderer)
    yield from settle(scene)


def accepted(scene, operator, **kwargs):
    with bpy.context.temp_override(area=area, region=region):
        result = operator('EXEC_DEFAULT', switch_renderer=True, **kwargs)
    check('Confirmed temporary setting applies', result == {'FINISHED'})
    yield from settle(scene)


def run():
    global area, region
    yield 1.
    scene = bpy.context.scene
    runtime.setup()
    original_draw = controls.FRELLED_OT_restore_gpu.draw
    def capture_return(self, context):
        global return_region
        return_region = context.region_popup
        original_draw(self, context)
    controls.FRELLED_OT_restore_gpu.draw = capture_return
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    pictures.area = area
    pictures.region = region
    pictures.OUT = OUT
    check('New renderer RNA default is Direct GPU', scene.frelled_encoding.bl_rna.properties['renderer'].default == 'GPU')
    check('New intensity RNA default remains Standard accumulation', scene.frelled.bl_rna.properties['intensity_shading'].default == 'ACCUMULATION')
    if '--defaults' in sys.argv:
        check('Maintained empty template opens with GPU and Standard', scene.frelled_encoding.renderer == 'GPU' and scene.frelled.intensity_shading == 'ACCUMULATION')
        check('Empty GPU viewer shows forced Blink mode', scene.frelled.blink_mode)
        modes.request_mode(scene, '2D')
        check('Empty viewer changes to Eevee in 2D', scene.frelled_encoding.renderer == 'EEVEE')
        modes.request_mode(scene, '3D')
        check('Empty viewer returns to GPU in 3D', scene.frelled_encoding.renderer == 'GPU')
        scene.frelled_encoding.renderer = 'EEVEE'
        runtime.setup()
        check('Explicit Eevee choice survives setup despite the new default', scene.frelled_encoding.renderer == 'EEVEE')
        ordinary = bpy.data.scenes.new('Ordinary Blender scene default check')
        bpy.context.window.scene = ordinary
        try:
            with bpy.context.temp_override(area=area, region=region):
                direct_gpu.draw()
            check('New default does not activate GPU drawing in ordinary Blender scenes', ordinary.as_pointer() not in direct_gpu._statuses)
            returning.remember(ordinary, 'half')
            ordinary.frelled_encoding.renderer = 'EEVEE'
            check('Ordinary Blender scenes cannot acquire renderer return prompts', not returning.available(ordinary))
        finally:
            bpy.context.window.scene = scene
            bpy.data.scenes.remove(ordinary)
        return
    if '--controls' in sys.argv:
        yield from pictures.blink_checks(scene)
        checks.extend(pictures.checks)
        yield from choose(scene, 'EEVEE')
        scene.frelled.blink_mode = False
        for item in volumes.entries(scene):
            volumes.visibility(scene, item['id'], True)
        returning.remember(scene, 'shading')
        returning.request(scene)
        check('A GPU return is not offered over simultaneous volume overlays', not returning.available(scene) and not returning._requests)
        returning.clear(scene)
        with bpy.context.temp_override(area=area, region=region):
            result = bpy.ops.frelled.components('EXEC_DEFAULT', enabled=True)
        yield from settle(scene)
        check('Eevee enables Multi component without a renderer popup', result == {'FINISHED'} and components.enabled(scene) and scene.frelled_encoding.renderer == 'EEVEE' and not direct_gpu._pending_fallbacks)
        yield from panel_picture([ui.FRELLED_PT_volumes], 'multi-component.png')
        returning.remember(scene, 'half')
        check('Multi component blocks a GPU return offer', not returning.available(scene))
        returning.clear(scene)
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.frelled.components('EXEC_DEFAULT', enabled=False)
        yield from settle(scene)
        yield from choose(scene, 'GPU')
        check('Returning to Multi volume permits the explicit GPU choice', not components.enabled(scene) and scene.frelled_encoding.renderer == 'GPU')
        yield from choose(scene, 'EEVEE')
        returning.remember(scene, 'half')
        returning.request(scene)
        check('A compatible return can queue a native prompt', bool(returning._timers) and bool(returning._requests))
        returning.reset()
        check('Load/unregister cleanup cancels queued prompts and timers', not returning._timers and not returning._requests and not returning._watching)
        returning.clear(scene)
        removed = bpy.data.scenes.new('Removed pending-renderer scene')
        removed['frelled_viewer'] = True
        removed.render.engine = 'BLENDER_EEVEE'
        removed.view_settings.view_transform = 'Standard'
        removed.view_settings.look = 'None'
        removed.frelled_encoding.renderer = 'EEVEE'
        returning.remember(removed, 'half')
        pointer = removed.as_pointer()
        returning.request(removed)
        check('Scene-removal fixture has a queued return', pointer in returning._requests)
        bpy.data.scenes.remove(removed)
        for _ in range(50):
            yield .05
            if pointer not in returning._requests and not returning._timers:
                break
        check('Removing a scene releases its queued return and timer', pointer not in returning._requests and not returning._timers)
        return
    if '--native-returns' in sys.argv:
        for reason in ('half', 'shading', 'vr'):
            yield from choose(scene, 'GPU')
            original_running = vr_view.running
            if reason == 'half':
                scene.frelled_encoding.half = True
            elif reason == 'shading':
                area.spaces.active.shading.type = 'SOLID'
            else:
                vr_view.running = lambda context=None: True
            message = direct_gpu.settings_reason(scene)
            direct_gpu.request_fallback(scene, message)
            request_id = direct_gpu._pending_fallbacks[scene.as_pointer()]['id']
            check(reason+' native compatibility fallback is accepted', direct_gpu.resolve_fallback(scene, request_id, True))
            check(reason+' native compatibility fallback remembers GPU', scene.frelled_encoding.renderer == 'EEVEE' and scene[returning.KEY]['reason'] == reason)
            returning.clear(scene)
            scene.frelled_encoding.half = False
            area.spaces.active.shading.type = 'MATERIAL'
            vr_view.running = original_running
        yield from choose(scene, 'GPU')
        scene.frelled.intensity_shading = 'MAXIMUM'
        direct_gpu.request_fallback(scene, 'Injected actual GPU failure')
        request_id = direct_gpu._pending_fallbacks[scene.as_pointer()]['id']
        check('Actual GPU-error fallback is accepted', direct_gpu.resolve_fallback(scene, request_id, True))
        check('Actual GPU errors retain Standard fallback without a return offer', scene.frelled_encoding.renderer == 'EEVEE' and scene.frelled.intensity_shading == 'ACCUMULATION' and not scene.get(returning.KEY))
        returning.reset()
        return
    scene.frelled.intensity_shading = 'ACCUMULATION'
    yield from choose(scene, 'GPU')
    check('Component tooltip identifies Eevee', ui.FRELLED_OT_components.description(bpy.context, SimpleNamespace(enabled=True)).endswith('(requires Eevee).'))
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.components('EXEC_DEFAULT', enabled=True)
    check('GPU component request is refused without changing renderer', result == {'CANCELLED'} and scene.frelled_encoding.renderer == 'GPU')
    yield from panel_picture([ui.FRELLED_PT_volumes], 'multi-gpu.png')
    yield from choose(scene, 'EEVEE')
    yield from panel_picture([ui.FRELLED_PT_volumes], 'multi-eevee.png')
    yield from choose(scene, 'GPU')
    # Native entry confirmation remains, with no change on Cancel.
    with bpy.context.temp_override(area=area, region=region):
        scene.frelled_encoding.half_toggle = True
    yield .3
    check('Enabling half precision waits for its existing confirmation', not scene.frelled_encoding.half and scene.frelled_encoding.renderer == 'GPU')
    bpy.ops.screen.screenshot(filepath=str(OUT/'half-entry.png'))
    key('ESC'); yield .3
    check('Half entry Cancel keeps GPU and full precision', not scene.frelled_encoding.half and scene.frelled_encoding.renderer == 'GPU' and not scene.get(returning.KEY))
    yield from accepted(scene, bpy.ops.frelled.gpu_setting, setting='half')
    check('Half precision records the previous GPU renderer', scene.frelled_encoding.half and scene[returning.KEY]['reason'] == 'half')
    scene.frelled_encoding.half_toggle = False
    yield from offer(scene, 'Disabling half precision')
    bpy.ops.screen.screenshot(filepath=str(OUT/'half-return.png'))
    continue_eevee(); yield .3
    check('Continue with Eevee keeps the new full-precision setting', scene.frelled_encoding.renderer == 'EEVEE' and not scene.frelled_encoding.half and not scene.get(returning.KEY))
    yield from choose(scene, 'GPU')
    yield from accepted(scene, bpy.ops.frelled.gpu_setting, setting='half')
    scene.frelled_encoding.half_toggle = False
    yield from offer(scene, 'Second half-precision return')
    key('RET'); yield .3
    yield from settle(scene)
    check('Confirming half return restores GPU and consumes the offer', scene.frelled_encoding.renderer == 'GPU' and not scene.get(returning.KEY))
    for limited, full, response in (('SOLID','MATERIAL','RET'), ('WIREFRAME','RENDERED','CONTINUE')):
        yield from choose(scene, 'GPU')
        yield from accepted(scene, bpy.ops.frelled.shading, mode=limited)
        check(limited+' records a temporary shading switch', scene.frelled_encoding.renderer == 'EEVEE' and scene[returning.KEY]['reason'] == 'shading')
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.frelled.shading('EXEC_DEFAULT', mode=full, switch_renderer=False)
        yield from offer(scene, full+' shading')
        bpy.ops.screen.screenshot(filepath=str(OUT/(full.lower()+'-return.png')))
        if response == 'CONTINUE': continue_eevee()
        else: key(response)
        yield .3
        yield from settle(scene)
        check(full+' respects the return decision', scene.frelled_encoding.renderer == ('GPU' if response == 'RET' else 'EEVEE') and area.spaces.active.shading.type == full)
    # Changing a supported setting in an explicitly chosen Eevee session stays there.
    yield from choose(scene, 'EEVEE')
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.shading('EXEC_DEFAULT', mode='MATERIAL', switch_renderer=False)
    yield .3
    check('Manual Eevee choice produces no return offer', not scene.get(returning.KEY) and not returning._requests)
    yield from choose(scene, 'GPU')
    yield from accepted(scene, bpy.ops.frelled.shading, mode='SOLID')
    scene.frelled_encoding.half = True
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.shading('EXEC_DEFAULT', mode='MATERIAL', switch_renderer=False)
    yield .3
    check('Another GPU blocker defers the return offer', scene.get(returning.KEY) is not None and not returning._requests)
    scene.frelled_encoding.half_toggle = False
    yield from offer(scene, 'Removing the final blocker')
    continue_eevee(); yield .3
    check('Final-blocker Continue with Eevee consumes the remembered return', not scene.get(returning.KEY))
    # Velocity keeps its existing policy and does not gain a new return prompt.
    yield from choose(scene, 'GPU')
    yield from accepted(scene, bpy.ops.frelled.gpu_setting, setting='velocity_enabled')
    check('Velocity remains an Eevee-only setting without return tracking', scene.frelled.velocity_enabled and scene.frelled_encoding.renderer == 'EEVEE' and not scene.get(returning.KEY))
    scene.frelled.velocity_ui = False
    yield .2
    check('Disabling velocity does not introduce a GPU offer', not returning._requests and scene.frelled_encoding.renderer == 'EEVEE')
    # XR lifecycle is simulated. No headset or system XR runtime is started.
    originals = vr_view.running, vr_view.toggle_native, vr_view.prepare, vr_view.schedule
    running = [False]
    def fake_toggle():
        running[0] = not running[0]
        return {'FINISHED'}
    vr_view.running = lambda context=None: running[0]
    vr_view.toggle_native = fake_toggle
    vr_view.prepare = lambda context: {}
    vr_view.schedule = lambda *args: None
    try:
        yield from choose(scene, 'GPU')
        yield from accepted(scene, bpy.ops.frelled.vr_session)
        check('Confirmed VR start records GPU and keeps Eevee during XR', running[0] and scene[returning.KEY]['reason'] == 'vr' and not returning.available(scene))
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.frelled.vr_session('EXEC_DEFAULT', switch_renderer=False)
        yield from offer(scene, 'Stopping VR')
        bpy.ops.screen.screenshot(filepath=str(OUT/'vr-return.png'))
        key('RET'); yield .3
        yield from settle(scene)
        check('VR stop confirmation restores GPU', scene.frelled_encoding.renderer == 'GPU' and not running[0])
        yield from accepted(scene, bpy.ops.frelled.vr_session)
        yield .3
        running[0] = False
        yield from offer(scene, 'External XR termination')
        continue_eevee(); yield .3
        check('External XR termination Continue with Eevee consumes the offer', scene.frelled_encoding.renderer == 'EEVEE' and not scene.get(returning.KEY))
        yield from choose(scene, 'EEVEE')
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.frelled.vr_session('EXEC_DEFAULT', switch_renderer=False)
            bpy.ops.frelled.vr_session('EXEC_DEFAULT', switch_renderer=False)
        yield .3
        check('VR begun in Eevee has no GPU return offer', not scene.get(returning.KEY) and not returning._requests)
    finally:
        vr_view.running, vr_view.toggle_native, vr_view.prepare, vr_view.schedule = originals
    # Stale and cancelled requests cannot change a later renderer choice.
    returning.remember(scene, 'half')
    first = scene[returning.KEY]['token']
    returning.remember(scene, 'shading')
    second = scene[returning.KEY]['token']
    returning._requests[scene.as_pointer()] = second
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.restore_gpu('EXEC_DEFAULT', request_id=first)
    check('Stale return cannot invalidate a newer request', result == {'CANCELLED'} and returning._requests[scene.as_pointer()] == second)
    returning.clear(scene)
    check('Clear removes pending requests and watchers', not returning._requests and not returning._watching)


def tick():
    try:
        return next(flow)
    except StopIteration:
        (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
        print('RENDERER_RETURNS_DONE', len(checks), flush=True)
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
