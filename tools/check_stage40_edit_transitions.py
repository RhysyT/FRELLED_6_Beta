"""Compare M33 shading selected inside Edit Mode with the Object Mode result."""
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import (component_controls, direct_gpu, jobs, modes, native_fits,
                    project_folder, renderer_transition, runtime, work_paths)

OUT = work_paths.directory('edit-transitions')
checks = []
measurements = []
routing_ref = None
if '--routing-ref' in sys.argv:
    # Reproduce a recorded routing revision without editing the checkout or
    # touching retained viewers. Everything else uses the current runtime.
    import subprocess
    from viewer import lookup_transfer
    routing_ref = sys.argv[sys.argv.index('--routing-ref')+1]
    for module in (native_fits, lookup_transfer):
        path = 'FRELLED 6/viewer/'+module.__name__.rsplit('.', 1)[-1]+'.py'
        source = subprocess.check_output(['git', 'show', routing_ref+':'+path], cwd=REPO)
        exec(compile(source, path, 'exec'), module.__dict__)


def check(label, result):
    print('PASS' if result else 'FAIL', label, flush=True)
    checks.append(dict(label=label, passed=bool(result)))


def settle(scene):
    # Status can still describe the preceding draw immediately after a setting
    # change. Wait for actual redraws as well as a ready renderer.
    for i in range(240):
        area.tag_redraw()
        yield .05
        if i < 10 or jobs.active or modes.active_build or renderer_transition.busy():
            continue
        if direct_gpu._pending_fallbacks or direct_gpu._failures:
            raise AssertionError((direct_gpu._pending_fallbacks, direct_gpu._failures))
        if direct_gpu.status(scene) == 'Direct GPU (limited occlusion)':
            return
    raise AssertionError(direct_gpu.status(scene))


def screenshot(name):
    path = OUT/(name+'.png')
    bpy.ops.screen.screenshot(filepath=str(path))
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        values = np.empty(image.size[0]*image.size[1]*4, np.float32)
        image.pixels.foreach_get(values)
        values = values.reshape(image.size[1], image.size[0], 4)
        # Native viewport output, including any wrongly unsuppressed Eevee FITS.
        return values[region.y+20:region.y+region.height-20,
                      region.x+20:region.x+region.width-20, :3].copy()
    finally:
        bpy.data.images.remove(image)


def edit(source, target):
    with bpy.context.temp_override(area=area, region=region):
        bpy.context.view_layer.objects.active = source
        source.select_set(True)
        bpy.ops.object.mode_set(mode=target)


def run():
    global area, region
    yield 1.
    runtime.setup()
    scene = bpy.context.scene
    fixture = Path(bpy.data.filepath)
    fixture_hash = hashlib.sha256(fixture.read_bytes()).hexdigest()
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    runtime.configure_render_defaults(scene)
    # Exercise the actual automatic "Load data" workflow, rather than inheriting
    # the input fixture's transfer ranges and other objects.
    for ob in scene.objects:
        if not ob.get('frelled_owner'):
            ob.hide_set(True)
    project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
    previous_token = scene.get('frelled_dataset')
    # A fresh suite fixture already has matching immutable images in another
    # disposable project. Explicitly retain them in place, rather than waiting
    # for the unrelated cross-project placement dialog during a shading check.
    jobs.start_job(scene, 'auto', source=direct_gpu.visible_item(scene)['manifest']['source'], reuse_location='KEEP')
    for _ in range(2400):
        yield .05
        if not jobs.active and not modes.active_build:
            break
    else:
        raise AssertionError('Default Load data did not finish: '+scene.frelled.status)
    check('Default Load data completed', scene.get('frelled_dataset') != previous_token and not jobs.active)
    component_controls.set_group_visible(scene, 'axes', False)
    space = area.spaces.active
    space.show_region_ui = space.show_region_toolbar = False
    space.overlay.show_overlays = False
    view = space.region_3d
    nz, ny, nx = direct_gpu.visible_item(scene)['manifest']['shape']
    view.view_rotation = Vector((.45, -1, .6)).to_track_quat('Z', 'Y')
    view.view_location = (nx/2, nz*scene.frelled.spectral_stretch/2, ny/2)
    view.view_distance = max(nx, ny, nz*scene.frelled.spectral_stretch)*1.6
    view.view_perspective = 'ORTHO'
    scene.frelled_encoding.renderer = 'GPU'
    scene.frelled.velocity_ui = False
    scene.frelled.intensity_shading = 'ACCUMULATION'
    component_controls.set_group_selectable(scene, 'fits', False)
    yield from settle(scene)
    baseline = screenshot('accumulation')
    expected_methods = {}
    for method in ('MAXIMUM', 'MEAN', 'SUM', 'MEDIAN', 'MINIMUM', 'ACCUMULATION'):
        component_controls.set_group_selectable(scene, 'fits', False)
        scene.frelled.intensity_shading = method
        yield from settle(scene)
        expected = screenshot(method.lower()+'-object')
        expected_methods[method] = expected
        scene.frelled.intensity_shading = 'ACCUMULATION' if method != 'ACCUMULATION' else 'MAXIMUM'
        component_controls.set_group_selectable(scene, 'fits', True)
        yield from settle(scene)
        source = direct_gpu.objects(scene)[0]
        edit(source, 'EDIT')
        yield from settle(scene)
        scene.frelled.intensity_shading = method
        yield from settle(scene)
        during = screenshot(method.lower()+'-edit')
        edit(source, 'OBJECT')
        for ob in bpy.context.selected_objects:
            ob.select_set(False)
        yield from settle(scene)
        after = screenshot(method.lower()+'-after')
        before_error = float(np.max(np.abs(expected-during)))
        after_error = float(np.max(np.abs(expected-after)))
        measurements.append(dict(method=method, edit_max_error=before_error, after_max_error=after_error,
                                 edit_mean_error=float(np.mean(np.abs(expected-during))),
                                 after_mean_error=float(np.mean(np.abs(expected-after))),
                                 difference_from_accumulation=float(np.mean(np.abs(expected-baseline)))))
        print('PIXELS', measurements[-1], flush=True)
        check(method+' selected in Edit Mode matches Object Mode pixels', before_error <= 1/255+.0001)
        check(method+' retains matching pixels after Edit Mode', after_error <= 1/255+.0001)
        check(method+' uses the requested renderer class', all(
            e['reduction'] == (method != 'ACCUMULATION') for e in direct_gpu._entries.values() if e['scene'] == scene))
        group = direct_gpu.eligible(scene)[1]
        check(method+' keeps native visibility connected', native_fits.output(group).links[0].from_node.name == native_fits.NODE
              and native_fits.hidden(group))
    source = direct_gpu.objects(scene)[0]
    edit(source, 'EDIT')
    for method, expected in expected_methods.items():
        scene.frelled.intensity_shading = method
        yield from settle(scene)
        actual = screenshot(method.lower()+'-consecutive-edit')
        check(method+' consecutive Edit Mode switch matches pixels', np.max(np.abs(actual-expected)) <= 1/255+.0001)
    edit(source, 'OBJECT')
    component_controls.set_group_selectable(scene, 'fits', False)
    scene.frelled.velocity_ui = True
    yield from settle(scene)
    expected = screenshot('velocity-object')
    scene.frelled.velocity_ui = False
    component_controls.set_group_selectable(scene, 'fits', True)
    yield from settle(scene)
    edit(source, 'EDIT')
    scene.frelled.velocity_ui = True
    yield from settle(scene)
    check('Velocity enabled in Edit Mode matches Object Mode pixels',
          np.max(np.abs(screenshot('velocity-edit')-expected)) <= 1/255+.0001)
    scene.frelled.velocity_ui = False
    edit(source, 'OBJECT')
    scene.frelled.intensity_shading = 'MAXIMUM'
    yield from settle(scene)
    # Simulate the bypass left by the preceding implementation. Detection must
    # inspect the connected output, and reconciliation must preserve appearance.
    from viewer import lookup_transfer
    group = direct_gpu.eligible(scene)[1]
    group.links.new(group.nodes['Lookup appearance'].outputs[0], native_fits.output(group))
    check('Disconnected visibility switch is detected', not native_fits.hidden(group))
    direct_gpu.suppress(scene)
    check('Suppression repairs a bypassed visibility switch', native_fits.hidden(group)
          and native_fits.output(group).links[0].from_node.name == native_fits.NODE)
    scene.frelled_encoding.renderer = 'EEVEE'
    yield .6
    check('Eevee restores native FITS drawing', all(not native_fits.hidden(g)
          for _, ob in direct_gpu.projection_objects(scene) for g in native_fits.groups(ob)))
    check('Eevee retains the selected native appearance',
          native_fits.appearance_input(group).links[0].from_node == group.nodes['Lookup appearance'])
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    source = direct_gpu.objects(scene)[0]
    for in_edit in (False, True):
        if in_edit:
            edit(source, 'EDIT')
        scene.frelled.show_fits = False
        yield .7
        check('Show FITS off without fallback, edit='+str(in_edit), not direct_gpu._pending_fallbacks
              and not direct_gpu._failures and scene.frelled_encoding.renderer == 'GPU')
        scene.frelled.show_fits = True
        if in_edit:
            edit(source, 'OBJECT')
        yield from settle(scene)
        check('Show FITS returns to GPU, edit='+str(in_edit), direct_gpu.status(scene) == 'Direct GPU (limited occlusion)')
    check('Input fixture blend preserved', hashlib.sha256(fixture.read_bytes()).hexdigest() == fixture_hash)
    result = dict(passed=sum(c['passed'] for c in checks), failed=sum(not c['passed'] for c in checks),
                  checks=checks, measurements=measurements, blender=bpy.app.version_string, routing_ref=routing_ref)
    (OUT/'results.json').write_text(json.dumps(result, indent=2))
    print('EDIT_TRANSITIONS_DONE', result['passed'], result['failed'], flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(flow)
    except StopIteration:
        return None
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error)
        bpy.ops.wm.quit_blender()
        return None


assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
flow = run()
bpy.app.timers.register(tick, first_interval=.5, persistent=True)
