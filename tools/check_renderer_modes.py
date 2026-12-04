"""Native 2D renderer policy, 3D Blink mode and standard checkbox checks."""
import copy
import json
import os
from pathlib import Path
import sys
import traceback
import uuid
from types import SimpleNamespace

sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO/'FRELLED 6'), str(REPO/'tools')]
from viewer import direct_gpu, encoding_controls, geometry, jobs, modes, progress, renderer_transition, runtime, volumes, work_paths
OUT = work_paths.directory('renderer-modes')
checks = []
original_polls = {}


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def settle(scene):
    for _ in range(240):
        area.tag_redraw()
        yield .05
        if jobs.active or modes.active_build or renderer_transition.busy():
            continue
        if scene.frelled_encoding.renderer == 'GPU' and direct_gpu.status(scene) != 'Direct GPU (limited occlusion)':
            continue
        yield .15
        return
    raise AssertionError((scene.frelled_encoding.renderer, scene.frelled.status, direct_gpu.status(scene)))


def switch(scene, target):
    with bpy.context.temp_override(area=area, region=region):
        result = bpy.ops.frelled.mode('INVOKE_DEFAULT', target=target)
    check('Mode button accepts '+target+' without a confirmation', result == {'FINISHED'})
    yield from settle(scene)
    check('Mode finishes in '+target, modes.current(scene) == target)


def panel_picture(classes, name):
    for typename in dir(bpy.types):
        candidate = getattr(bpy.types, typename)
        if isinstance(candidate, type) and issubclass(candidate, bpy.types.Panel) and getattr(candidate, 'bl_category', '') == 'FITS Display' and candidate not in original_polls:
            method = getattr(candidate, 'poll', None)
            original_polls[candidate] = getattr(method, '__func__', method)
    for cls in classes:
        bpy.utils.unregister_class(cls)
        cls.bl_options = {'HIDE_HEADER'}
        if original_polls.get(cls):
            cls.poll = classmethod(original_polls[cls])
        bpy.utils.register_class(cls)
    for typename in dir(bpy.types):
        cls = getattr(bpy.types, typename)
        if isinstance(cls, type) and issubclass(cls, bpy.types.Panel) and getattr(cls, 'bl_category', '') == 'FITS Display' and cls not in classes:
            cls.poll = classmethod(lambda cls, context: False)
    yield .2
    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/name))


def native_region(scene, with_map=False):
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from viewer import regions, spectral
    view = area.spaces.active
    view.region_3d.view_rotation = Vector((0, -1, 0)).to_track_quat('Z', 'Y')
    view.region_3d.view_perspective = 'ORTHO'
    modes.project(scene, 'XY')
    scene.frame_set(max(1, len(modes.manifest(scene)['indices']['XY'])//2))
    centre = Vector(spectral.centre(modes.manifest(scene)['shape'], scene.frelled.spectral_stretch))
    centre.y = direct_gpu_source_2d(scene).location.y
    basis = Matrix.Diagonal(Vector((18, 30, 18)))
    with bpy.context.temp_override(area=area, region=region):
        ob = regions.create(bpy.context, 'NativeReview_001', 'CUBOID', centre, basis)
    regions.display(ob, 'WIRE')
    ob.color = (1, .2, .1, 1)
    scene.cursor.location = centre
    map_object = None
    if with_map:
        from viewer import maps
        token = uuid.uuid4().hex
        image = bpy.data.images.new('Synthetic map display check', width=4, height=4, alpha=True, float_buffer=True)
        image.colorspace_settings.name = 'Non-Color'
        image.pixels[:] = [.4, .4, .4, 1.]*16
        mat = maps.material(image, token)
        mesh = bpy.data.meshes.new('Synthetic map display quad')
        mesh.from_pydata([tuple(centre+Vector((x*7, -.5, z*7))) for x,z in ((-1,-1),(1,-1),(1,1),(-1,1))], [], [(0,1,2,3)])
        uv = mesh.uv_layers.new()
        for loop, xy in zip(uv.data, ((0,0),(1,0),(1,1),(0,1))):
            loop.uv = xy
        map_object = bpy.data.objects.new('Synthetic map display quad', mesh)
        scene.collection.objects.link(map_object)
        map_object.hide_select = True
        mesh.materials.append(mat)
        map_object['frelled_scientific_map'] = True
        map_object['frelled_mapping_product'] = 'FLUX'
        map_object['frelled_mapping_region'] = ob
        map_object['frelled_map_token'] = token
        map_object['frelled_map_stats'] = json.dumps(dict(minimum=0, maximum=1, texture_origin=0, texture_scale=1,
            units='test units', low=(0, 0, 0), high=(4, 4, 4), shape=(4, 4, 4)))
        props = scene.frelled_mapping.flux
        props.display = next(e.identifier for e in props.bl_rna.properties['display'].enum_items if e.identifier != 'TRANSPARENT')
        props.opacity = .5
        props.display = 'TRANSPARENT'
    yield .4
    if with_map:
        check('Map transparency remains on Eevee without a GPU fallback popup',
            scene.frelled_encoding.renderer == 'EEVEE' and not direct_gpu._pending_fallbacks
            and bool(mat.node_tree.nodes['Surface mix'].inputs[0].links))
    bpy.ops.screen.screenshot(filepath=str(OUT/'native-before-selection.png'))
    attempts = []
    for edge in ob.data.edges:
        midpoint = sum((ob.matrix_world @ ob.data.vertices[i].co for i in edge.vertices), Vector())*.5
        xy = location_3d_to_region_2d(region, view.region_3d, midpoint)
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.object.select_all(action='DESELECT')
            result = bpy.ops.view3d.select(location=(round(xy.x), round(xy.y)))
        attempts.append(dict(x=float(xy.x), y=float(xy.y), result=list(result), visible=ob.visible_get(), selected=ob.select_get()))
        if ob.select_get():
            break
    (OUT/'selection.json').write_text(json.dumps(attempts, indent=2), encoding='utf-8')
    check('Native wireframe region can be selected over the FITS plane', ob.select_get())
    bpy.ops.screen.screenshot(filepath=str(OUT/'native-2d-region.png'))
    if map_object:
        bpy.data.objects.remove(map_object, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.materials.remove(mat)
        bpy.data.images.remove(image)
    regions.remove(ob)


def direct_gpu_source_2d(scene):
    return next(o for c in scene.collection.children if c.get('frelled_owner') == scene.get('frelled_dataset')
        and c.get('frelled_mode') == '2D' and c.get('projection') == scene['frelled_projection'] for o in c.objects)


def blink_checks(scene):
    from viewer import ui
    scene.frelled_encoding.renderer = 'EEVEE'
    original = copy.deepcopy(volumes.entries(scene)[0])
    second = copy.deepcopy(original)
    second['id'] = uuid.uuid4().hex
    second['name'] = 'Second M33 test binding'
    items = [original, second]
    token = uuid.uuid4().hex
    builder = volumes.build(scene, items, token, '3D')
    for _ in builder:
        yield .01
    job = dict(scene=scene, token=token, entries=items, active_volume=original['id'], mode='3D',
        manifest=original['manifest'], operation='assembly', volume_action='add')
    volumes.commit(job)
    p = scene.frelled
    p.blink_mode = False
    volumes.visibility(scene, original['id'], True)
    volumes.visibility(scene, second['id'], True)
    check('Eevee overlay permits both volumes', sum(v['visible'] for v in volumes.entries(scene)) == 2)
    p.blink_mode = True
    check('Enabling Eevee Blink mode leaves one volume visible', sum(v['visible'] for v in volumes.entries(scene)) == 1)
    p.volume_items[1].visible = True
    check('Eevee Blink mode eye selects the other volume', [v['id'] for v in volumes.entries(scene) if v['visible']] == [second['id']])
    p.blink_mode = False
    check('Disabling Blink mode retains the current visibility choice', [v['id'] for v in volumes.entries(scene) if v['visible']] == [second['id']])
    p.volume_items[0].visible = True
    check('Disabling Blink mode permits overlays again', sum(v['visible'] for v in volumes.entries(scene)) == 2)
    yield from panel_picture([ui.FRELLED_PT_volumes], 'blink-eevee.png')
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    check('GPU forces Blink mode and one visible volume', p.blink_mode and sum(v['visible'] for v in volumes.entries(scene)) == 1)
    p.blink_mode = False
    check('GPU Blink mode cannot be disabled through the property', p.blink_mode and volumes.exclusive(scene))
    yield from panel_picture([ui.FRELLED_PT_volumes], 'blink-gpu.png')
    yield from switch(scene, '2D')
    p.volume_items[0].visible = True
    p.volume_items[1].visible = True
    check('2D permits overlays despite the remembered Blink mode', scene.frelled_encoding.renderer == 'EEVEE' and sum(v['visible'] for v in volumes.entries(scene)) == 2)
    yield from switch(scene, '3D')
    check('3D restores GPU and exclusive volume visibility', scene.frelled_encoding.renderer == 'GPU' and sum(v['visible'] for v in volumes.entries(scene)) == 1)


def run():
    global area, region
    yield 1.
    scene = bpy.context.scene
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    if '--legacy' in sys.argv:
        check('Saved experimental 2D GPU viewer reopens using Eevee', modes.current(scene) == '2D' and scene.frelled_encoding.renderer == 'EEVEE')
        check('Saved experimental viewer remembers GPU for 3D', scene.get('frelled_3d_renderer') == 'GPU')
        check('Legacy renderer change is announced', scene.frelled.status == modes.EEVEE_2D_MESSAGE)
        yield from switch(scene, '3D')
        check('Legacy viewer restores GPU in 3D', scene.frelled_encoding.renderer == 'GPU')
        scene.view_settings.exposure = .25
        scene['frelled_gpu_approximate_colour'] = True
        yield from switch(scene, '2D')
        check('Automatic 2D switch banks an accepted approximate-colour choice', scene.get('frelled_3d_gpu_approximate_colour') and not scene.get('frelled_gpu_approximate_colour'))
        yield from switch(scene, '3D')
        check('Returning to GPU restores its accepted approximate-colour choice', scene.frelled_encoding.renderer == 'GPU' and scene.get('frelled_gpu_approximate_colour') and not direct_gpu._pending_fallbacks)
        return
    runtime.setup()
    if '--map' in sys.argv:
        scene.frelled_encoding.renderer = 'GPU'
        yield from settle(scene)
        yield from switch(scene, '2D')
        yield from native_region(scene, with_map=True)
        return
    from viewer import ui, blender_controls
    blender_controls.view_updates = False
    p = scene.frelled
    scene.frelled_encoding.renderer = 'GPU'
    p.intensity_shading = 'MAXIMUM'
    yield from settle(scene)
    progress.status(scene, 'Loaded M33.fits')
    appearance = modes.snapshot(scene)
    yield from switch(scene, '2D')
    check('GPU to 2D selects Eevee and announces the change', scene.frelled_encoding.renderer == 'EEVEE' and p.status == modes.EEVEE_2D_MESSAGE)
    check('2D has no GPU renderers, suppressed FITS or pending popup', not direct_gpu._entries and not direct_gpu._suppressed and not direct_gpu._pending_fallbacks)
    check('2D FITS stays in the native scene', direct_gpu_source_2d(scene).display_type != 'BOUNDS')
    yield from native_region(scene)
    yield from switch(scene, '3D')
    check('3D restores GPU without a ready message', scene.frelled_encoding.renderer == 'GPU' and p.status == 'Loaded M33.fits')
    check('3D preserves Maximum and its appearance', modes.snapshot(scene) == appearance)
    scene.frelled_encoding.renderer = 'EEVEE'
    progress.status(scene, 'Loaded M33.fits')
    yield from switch(scene, '2D')
    check('Eevee to 2D retains the loading status', p.status == 'Loaded M33.fits')
    yield from switch(scene, '3D')
    check('Eevee return to 3D retains renderer and loading status', scene.frelled_encoding.renderer == 'EEVEE' and p.status == 'Loaded M33.fits')
    # Force separate-image associations through the existing asynchronous assembly.
    item = volumes.entries(scene)[0]
    item['variants'] = {mode:copy.deepcopy(item['manifest']) for mode in ('2D','3D')}
    item['variants']['2D']['renderer_policy_fixture'] = True
    volumes.write(scene, [item])
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    yield from switch(scene, '2D')
    check('Separate-image assembly applies the same 2D renderer notice', scene.frelled_encoding.renderer == 'EEVEE' and p.status == modes.EEVEE_2D_MESSAGE)
    yield from switch(scene, '3D')
    check('Separate-image assembly restores GPU and the preceding status', scene.frelled_encoding.renderer == 'GPU' and p.status == 'Loaded M33.fits')
    # Standard checkbox enables velocity without changing the renderer.
    yield from panel_picture([ui.FRELLED_PT_velocity], 'velocity-checkbox.png')
    with bpy.context.temp_override(area=area, region=region):
        p.velocity_ui = True
    yield .3
    check('Velocity checkbox silently selects Standard on GPU', p.velocity_enabled and
          p.intensity_shading == 'ACCUMULATION' and scene.frelled_encoding.renderer == 'GPU')
    bpy.ops.screen.screenshot(filepath=str(OUT/'velocity-gpu.png'))
    p.velocity_ui = False
    yield from settle(scene)
    check('Disabling velocity keeps GPU and the checkbox off', not p.velocity_ui and scene.frelled_encoding.renderer == 'GPU')
    yield from switch(scene, '2D')
    yield from panel_picture([ui.FRELLED_PT_heightfields], 'height-checkbox.png')
    p.height_enabled = True
    yield .2
    check('Native 2D heightfield checkbox works without a renderer prompt', p.height_enabled and scene.frelled_encoding.renderer == 'EEVEE' and not direct_gpu._pending_fallbacks)
    p.height_enabled = False
    yield from switch(scene, '3D')
    yield from blink_checks(scene)
    check('Blink tooltip matches the requested text', p.bl_rna.properties['blink_mode'].description == 'Only show one volume at a time. Overlaying multiple regions requires Eevee.')


def tick():
    try:
        return next(flow)
    except StopIteration:
        (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
        print('RENDERER_MODES_DONE', len(checks), flush=True)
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
