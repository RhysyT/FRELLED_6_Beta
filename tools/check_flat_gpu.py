"""Known-value opaque GPU plane checks and production 2D lifecycle checks."""
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO/'FRELLED 6'), str(REPO/'tools')]
from viewer import geometry, palettes, shader_transfer, display_parameters, slice_gpu, transfer, work_paths

OUT = work_paths.directory('flat-gpu')
checks = []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def numerical():
    import gpu
    props = SimpleNamespace(contrast=1., brightness=0., opacity=1., clip_alpha=0.,
        affect_transparency=False, base_colour=(1, 1, 1), scheme='GREY', velocity_scheme='viridis', velocity_enabled=False)
    group = geometry.appearance_group('flat-oracle', props, opaque=True)
    points = [[(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]]
    uvs = [[(0, 0), (1, 0), (1, 1), (0, 1)]]
    for storage in ('PNG8', 'PNG16', 'TIFF32'):
        values = np.array([[0, .0031, .14, .43], [.58, .78, .93, 1]], np.float32)
        if storage != 'TIFF32':
            maximum = 255 if storage == 'PNG8' else 65535
            values = np.round(values*maximum)/maximum
        renderer = slice_gpu.Renderer([values], points, uvs, continuous=True, opaque=True)
        for log_export, log_display, scheme, independent in (
                (False, False, 'GREY', False), (True, False, 'GREY', False),
                (True, True, 'viridis', False), (False, True, 'GREY', True)):
            settings = dict(low=.001, high=2., log=log_export)
            low, high = ((1.7, .07) if independent else (.03, 1.8))
            shader_transfer.configure(group, settings, log_display, log_display)
            geometry.set_palette(group, 'flat-oracle', scheme)
            ranges = transfer.coordinates(settings, low, high)*2
            display_parameters.update(group, [*ranges, 0., 1., 1.3, .7, .7, .9, .8, 1., float(scheme != 'GREY'), 0., 1., 0.]
                + transfer.display_parameters(low, high, log_display)*2)
            renderer.float_transfer(group)
            actual = slice_gpu.pixels(renderer.offscreen(4, 2, Matrix.Identity(4), format='RGBA32F'))
            colour = transfer.remap(values, settings, low, high, log_display)
            colour = np.where(values > 0, np.clip((colour-.5)*1.3+.7, 0, 1), 0)
            rgb = np.repeat(colour[..., None], 3, axis=2) if scheme == 'GREY' else np.asarray(palettes.table(scheme))[np.minimum((colour*256).astype(int), 255), :3]
            expected = np.concatenate((rgb*np.array([.7, .9, .8]), np.ones((2, 4, 1))), axis=2)
            check(f'{storage} export-log={log_export} display-log={log_display} {scheme} reversed={independent}',
                np.allclose(actual, expected, atol=3e-5, rtol=2e-4))
        shader, target = renderer.shader, renderer.target
        for i in range(24):
            renderer.update_plane(values if i % 2 else values[::-1].copy())
        check(storage+' channel replacement retains shader and target', renderer.shader == shader and renderer.target is target and len(renderer.pages) == 1)
        renderer.update_plane(values)
        clipped = slice_gpu.pixels(renderer.offscreen(4, 2, Matrix.Identity(4), format='RGBA32F', clip_planes=((1, 0, 0, 0),)))
        check(storage+' clipping preserves the right half only', np.all(clipped[:, :2, 3] == 0) and np.all(clipped[:, 2:, 3] == 1))
        for depth, visible in ((.25, False), (.75, True)):
            def blocker():
                gpu.state.active_framebuffer_get().clear(depth=depth)
            result = slice_gpu.pixels(renderer.offscreen(4, 2, Matrix.Identity(4), format='RGBA32F', depth_pass=blocker))
            check(f'{storage} opaque blocker depth {depth}', np.all(result[..., 3] == int(visible)))
        renderer.close()
        check(storage+' renderer releases pages and targets', not renderer.pages and renderer.target is None)


def settle(scene):
    from viewer import direct_gpu, renderer_transition
    for _ in range(160):
        area.tag_redraw()
        yield .05
        if (not renderer_transition.busy() and direct_gpu.status(scene) == 'Direct GPU (limited occlusion)'
                and direct_gpu._entries):
            yield .15
            return
    raise AssertionError((direct_gpu.status(scene), list(direct_gpu._pending_fallbacks)))


def plane_values(context):
    from viewer import direct_gpu
    ob, group, reason = direct_gpu.eligible(context.scene)
    assert not reason, reason
    renderer = direct_gpu.prepare(context, ob, context.scene['frelled_projection'], group)['renderer']
    scalar, points, _ = slice_gpu.production_slices(ob, world=False)
    from mathutils import Vector
    q = [Vector(v) for v in points[0]]
    u, v = q[1]-q[0], q[3]-q[0]
    centre = (q[0]+q[2])*.5
    a, b = 2*u/u.length_squared, 2*v/v.length_squared
    n = u.cross(v).normalized() / max(u.length, v.length)
    matrix = Matrix(((*a, -a.dot(centre)), (*b, -b.dot(centre)), (*n, -n.dot(centre)), (0, 0, 0, 1)))
    actual = slice_gpu.pixels(renderer.offscreen(renderer.size[0], renderer.size[1], matrix,
        format='RGBA32F', diagnostic=1))
    check('Current channel pixels match the bound image', np.allclose(actual[..., 0], scalar[0], atol=2e-6) and np.all(actual[..., 3] == 1))
    return ob, renderer


def composition(scene, region):
    """Compare a native opaque plane with GPU drawing around other objects."""
    from mathutils import Vector
    from PIL import Image
    from viewer import direct_gpu, modes
    view = area.spaces.active
    modes.project(scene, 'XY')
    scene.frame_set(max(1, len(modes.manifest(scene)['indices']['XY'])//2))
    appearance = modes.snapshot(scene)
    scene.frelled.scheme = 'GREY'
    scene.frelled.brightness = 0.
    scene.frelled.independent_colours = False
    scene.frelled['live_low'] = scene.frelled['live_high'] = modes.manifest(scene)['settings']['high']
    geometry.set_appearance(scene)
    view.region_3d.view_rotation = Vector((0, -1, 0)).to_track_quat('Z', 'Y')
    yield from settle(scene)
    ob = direct_gpu.objects(scene)[0]
    _, points, _ = slice_gpu.production_slices(ob)
    q = [Vector(v) for v in points[0]]
    u, v = q[1]-q[0], q[3]-q[0]
    normal = Vector((0, -1, 0))
    centre = q[0]+u*.72+v*.62
    saved = [(o, o.hide_get()) for o in scene.objects if o.type == 'MESH' and o != ob]
    for other, _ in saved:
        other.hide_set(True)
    overlays = view.overlay.show_overlays
    view.overlay.show_overlays = False
    mat = bpy.data.materials.new('Flat composition check')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (.02, .8, .03, 1)
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    mesh = bpy.data.meshes.new('Flat composition quad')
    mesh.from_pydata([tuple(centre+x*u*.06+y*v*.06) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))], [], [(0,1,2,3)])
    patch = bpy.data.objects.new('Flat composition quad', mesh)
    scene.collection.objects.link(patch)
    mesh.materials.append(mat)
    records = []
    for perspective in ('ORTHO', 'PERSP'):
        view.region_3d.view_perspective = perspective
        for material_kind in ('opaque', 'unmaterialled', 'transparent'):
            transparent_front = material_kind == 'transparent'
            mesh.materials.clear()
            if material_kind != 'unmaterialled':
                mesh.materials.append(mat)
            links.new(mix.outputs[0] if transparent_front else emission.outputs[0], output.inputs['Surface'])
            mix.inputs[0].default_value = .5
            for front in (False, True):
                patch.location = normal*(max(u.length, v.length)*(.1 if front else -.1))
                case = f'{perspective}-{material_kind}-{"front" if front else "behind"}'
                if transparent_front:
                    from viewer import encoding_controls, ui
                    scene.frelled_encoding.renderer = 'EEVEE'
                    reason = direct_gpu.settings_reason(scene)
                    check(case+' requires Eevee before selecting GPU', 'object materials' in reason)
                    check(case+' mode button also requires Eevee', bool(ui.FRELLED_OT_mode.eevee_reason(SimpleNamespace(target='2D'), bpy.context)))
                    dialogs = []
                    fake_context = SimpleNamespace(scene=scene, window_manager=SimpleNamespace(
                        invoke_confirm=lambda *args, **kwargs: dialogs.append(kwargs) or {'RUNNING_MODAL'}))
                    operator = SimpleNamespace(renderer='GPU', approximate_colour=False)
                    result = encoding_controls.FRELLED_OT_viewport_renderer.invoke(operator, fake_context, None)
                    check(case+' renderer menu asks before switching', result == {'RUNNING_MODAL'} and dialogs[-1]['confirm_text'] == 'Use Eevee')
                    scene.frelled_encoding.renderer = 'GPU'
                    with bpy.context.temp_override(area=area, region=region):
                        direct_gpu.draw()
                    request = direct_gpu._pending_fallbacks.get(scene.as_pointer())
                    check(case+' API change also requests explicit fallback', request is not None and 'object materials' in request['message'])
                    direct_gpu.resolve_fallback(scene, request['id'], False)
                    check(case+' cancellation suppresses incorrect GPU composition', scene.frelled_encoding.renderer == 'GPU' and ob.display_type == 'BOUNDS')
                    scene.frelled_encoding.renderer = 'EEVEE'
                    records.append(dict(case=case, fallback=reason))
                    continue
                samples = []
                for renderer in ('EEVEE', 'GPU'):
                    scene.frelled_encoding.renderer = renderer
                    if renderer == 'GPU':
                        yield from settle(scene)
                    yield .6
                    filename = OUT/f'{case}-{renderer}.png'
                    bpy.ops.screen.screenshot(filepath=str(filename))
                    projected = view.region_3d.perspective_matrix @ Vector((*(centre+patch.location), 1))
                    x = round(region.x+(projected.x/projected.w+1)*region.width/2)
                    with Image.open(filename) as screenshot:
                        y = screenshot.height-round(region.y+(projected.y/projected.w+1)*region.height/2)
                        samples.append(np.array(screenshot.convert('RGB'))[y-2:y+3, x-2:x+3].mean(axis=(0,1)))
                error = float(np.max(np.abs(samples[0]-samples[1])))
                records.append(dict(case=case, native=samples[0].tolist(), gpu=samples[1].tolist(), max_difference_255=error))
                print('COMPOSITION', records[-1], flush=True)
                if not transparent_front:
                    check(case+' matches Eevee at the patch centre', error <= 5)
    (OUT/'composition.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    bpy.data.objects.remove(patch, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.materials.remove(mat)
    view.overlay.show_overlays = overlays
    modes.restore(scene, appearance)
    geometry.set_appearance(scene)
    for other, hidden in saved:
        other.hide_set(hidden)
    view.region_3d.view_perspective = 'ORTHO'
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)


def integration():
    global area
    from mathutils import Vector
    from viewer import runtime, modes, direct_gpu, spectral, volumes, ui, encoding_controls, renderer_transition, blender_controls
    runtime.setup()
    scene = bpy.context.scene
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    view = area.spaces.active
    blender_controls.view_updates = False
    view.shading.type = 'MATERIAL'
    check('Retained supplied-cube fixture is single volume', len(volumes.entries(scene)) == 1)
    scene.frelled.height_enabled = False
    scene.frelled.velocity_enabled = False
    scene.frelled_encoding.half = False
    scene.frelled_encoding.renderer = 'GPU'
    scene.frelled.intensity_shading = 'MAXIMUM'
    scene.frelled.scheme = 'viridis'
    geometry.set_appearance(scene)
    yield from settle(scene)
    check('Existing 3D Maximum draws before entering 2D', all(e['reduction'] for e in direct_gpu._entries.values()))
    previous_bank = modes.snapshot(scene)
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.mode('EXEC_DEFAULT', target='2D')
        check('Normal 2D operator preserves Direct GPU', result == {'FINISHED'} and scene.frelled_encoding.renderer == 'GPU')
    for _ in range(160):
        if modes.active_build is None and modes.current(scene) == '2D':
            break
        yield .05
    check('2D geometry finishes building', modes.current(scene) == '2D' and modes.ready(scene, '2D'))
    yield from settle(scene)
    check('Old 3D GPU renderers are released on entry', all(e['opaque'] and not e['reduction'] for e in direct_gpu._entries.values()))
    scene.frelled.scheme = 'plasma'
    scene.frelled.brightness = .1
    geometry.set_appearance(scene)
    for projection, direction in (('XY', (0, -1, 0)), ('XZ', (0, 0, 1)), ('ZY', (1, 0, 0))):
        view.region_3d.view_rotation = Vector(direction).to_track_quat('Z', 'Y')
        view.region_3d.view_perspective = 'ORTHO'
        modes.project(scene, projection)
        yield from settle(scene)
        check(projection+' prepares only the selected 2D projection', [p for p, _ in direct_gpu.projection_objects(scene)] == [projection])
        count = len(modes.manifest(scene)['indices'][projection])
        retained = None
        for frame in (1, max(1, count//2), count, 1):
            scene.frame_set(frame)
            yield from settle(scene)
            with bpy.context.temp_override(area=area, region=region):
                ob, renderer = plane_values(bpy.context)
            index = modes.manifest(scene)['indices'][projection][frame-1]
            expected = spectral.position(projection, index, modes.manifest(scene)['shape'], scene.frelled.spectral_stretch)
            check(f'{projection} frame {frame} matches its physical position', ob['frelled_frame'] == frame and abs(ob.location[spectral.AXES[projection]]-expected) < 1e-4)
            if retained is None:
                retained = renderer
            else:
                check(projection+' channel changes retain the renderer', renderer is retained)
        check(projection+' keeps one scalar plane on GPU', renderer.scalar_bytes == np.prod(renderer.size)*4 and len(renderer.pages) == 1)
        yield .3
        bpy.ops.screen.screenshot(filepath=str(OUT/f'{projection}-gpu.png'))
    # Actual Blender playback must update image bindings, as well as manual scrubbing.
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.screen.animation_play()
    yield 1.
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.screen.animation_cancel(restore_frame=False)
    yield from settle(scene)
    with bpy.context.temp_override(area=area, region=region):
        ob, _ = plane_values(bpy.context)
    check('Timeline playback leaves the current image bound', ob['frelled_frame'] == scene.frame_current)
    # Both the UI guard and direct API eligibility cover unsupported features.
    original = scene.frelled.height_enabled
    scene.frelled.height_enabled = True
    check('Heightfields remain in Eevee', direct_gpu.settings_reason(scene) == 'Heightfields use Eevee')
    check('Heightfield switch asks for Eevee', encoding_controls.FRELLED_OT_gpu_setting.eevee_reason(SimpleNamespace(setting='height_enabled'), bpy.context) == 'Heightfields require Eevee.')
    check('Mode switch also recognises heightfields', 'heightfields' in ui.FRELLED_OT_mode.eevee_reason(SimpleNamespace(target='2D'), bpy.context))
    scene.frelled.height_enabled = original
    modes.sync_slice(scene)
    # Clear any asynchronous fallback generated by the deliberate API-only change.
    direct_gpu._pending_fallbacks.clear()
    direct_gpu.changed(scene.frelled_encoding, bpy.context)
    yield from settle(scene)
    item = volumes.entries(scene)[0]
    volumes.write(scene, [item, dict(item, id='flat-test-second')])
    check('2D multiple loaded cubes remain in Eevee', direct_gpu.settings_reason(scene) == '2D multi-volume overlays use Eevee')
    check('Mode switch also recognises multiple cubes', 'multi-volume' in ui.FRELLED_OT_mode.eevee_reason(SimpleNamespace(target='2D'), bpy.context))
    volumes.write(scene, [item])
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.viewport_renderer('EXEC_DEFAULT', renderer='EEVEE')
    for _ in range(160):
        if not renderer_transition.busy():
            break
        yield .05
    check('2D renderer switch restores native mesh', scene.frelled_encoding.renderer == 'EEVEE' and all(direct_gpu.MARKER not in o for _, o in direct_gpu.projection_objects(scene)))
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'ZY-eevee.png'))
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.viewport_renderer('EXEC_DEFAULT', renderer='GPU')
    yield from settle(scene)
    yield from composition(scene, region)
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.mode('EXEC_DEFAULT', target='3D')
    yield from settle(scene)
    check('Returning to 3D restores Maximum and its appearance', modes.current(scene) == '3D' and modes.snapshot(scene) == previous_bank)
    check('Returning to 3D uses reduction renderers again', all(e['reduction'] and not e['opaque'] for e in direct_gpu._entries.values()))
    scene.frelled.intensity_shading = 'ACCUMULATION'
    yield from settle(scene)
    check('3D Standard remains available', all(not e['reduction'] and not e['opaque'] for e in direct_gpu._entries.values()))
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.frelled.mode('EXEC_DEFAULT', target='2D')
    yield from settle(scene)
    check('2D appearance survives the return trip', scene.frelled.scheme == 'plasma' and abs(scene.frelled.brightness-.1) < 1e-6)
    panel = ui.FRELLED_PT_heightfields
    bpy.utils.unregister_class(panel)
    panel.bl_options = set()
    bpy.utils.register_class(panel)
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if isinstance(cls, type) and issubclass(cls, bpy.types.Panel) and getattr(cls, 'bl_category', '') == 'FITS Display' and cls != panel:
            cls.poll = classmethod(lambda cls, context: False)
    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
    yield .3
    bpy.ops.screen.screenshot(filepath=str(OUT/'heightfields-gpu.png'))
    direct_gpu.clear_scene(scene)
    check('Scene cleanup releases 2D renderers', not direct_gpu._entries and not direct_gpu._suppressed)
    import check_intensity_shading as regression
    regression.numerical()
    regression.mask_checks()
    (OUT/'volume-regression.json').write_text(json.dumps(dict(passed=len(regression.checks), checks=regression.checks), indent=2), encoding='utf-8')
    print('VOLUME_REGRESSION_DONE', len(regression.checks), flush=True)


def finish():
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
    print('FLAT_GPU_DONE', len(checks), flush=True)
    bpy.ops.wm.quit_blender()


def height_ui():
    global area
    from viewer import runtime, modes, ui
    runtime.setup()
    scene = bpy.context.scene
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    scene.frelled.height_enabled = False
    scene.frelled_encoding.renderer = 'GPU'
    modes.request_mode(scene, '2D')
    for _ in range(160):
        if modes.active_build is None and modes.current(scene) == '2D':
            break
        yield .05
    yield from settle(scene)
    panel = ui.FRELLED_PT_heightfields
    bpy.utils.unregister_class(panel)
    panel.bl_options = {'HIDE_HEADER'}
    bpy.utils.register_class(panel)
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if isinstance(cls, type) and issubclass(cls, bpy.types.Panel) and getattr(cls, 'bl_category', '') == 'FITS Display' and cls != panel:
            cls.poll = classmethod(lambda cls, context: False)
    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'heightfields-gpu.png'))
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.gpu_setting('INVOKE_DEFAULT', setting='height_enabled')
    check('Native heightfield control opens an Eevee confirmation', result == {'RUNNING_MODAL'})
    check('Heightfield confirmation leaves the current renderer and geometry pending', scene.frelled_encoding.renderer == 'GPU' and not scene.frelled.height_enabled)
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'heightfields-confirmation.png'))


def tick():
    try:
        return next(flow)
    except StopIteration:
        finish()
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
        bpy.ops.wm.quit_blender()


def run():
    yield 1.
    if '--height-ui' in sys.argv:
        yield from height_ui()
    else:
        numerical()
        if '--integration' in sys.argv:
            yield from integration()


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    if bpy.app.background:
        bpy.context.preferences.view.show_splash = False
        bpy.ops.wm.save_userpref()
    else:
        flow = run()
        bpy.app.timers.register(tick, first_interval=.5)
