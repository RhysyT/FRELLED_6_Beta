"""Particle endpoints, display files and isolated real image-sequence capture."""
from copy import deepcopy
import ast
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO/'FRELLED 6'), str(REPO/'tools')]
import viewer
from viewer import particles, particle_runtime as rt, particle_animation as pa
from viewer import animation_setup, animation_frames, figure_export, regions, project_folder, work_paths
from frelled_animation import recipe, display_files as files

OUT = work_paths.directory('Particle animation')
OUT = OUT/('background' if bpy.app.background else 'viewport')
OUT.mkdir()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
checks = []


def check(name, condition):
    assert condition, name
    checks.append(name)


def reject(name, function):
    try: function()
    except (ValueError, TypeError): checks.append(name)
    else: raise AssertionError('Accepted invalid input: '+name)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
project_folder.set_directory(scene, str(OUT/'Project'))
components = []
for index, (mode, method) in enumerate((('NBODY','GPU'), ('SPH','GPU'), ('NBODY','NATIVE'), ('NBODY','GPU'))):
    path = OUT/f'particles-{index}.txt'
    # Four display styles occupy separate image quadrants.
    x, y = (-2 if index % 2 == 0 else 2), (-2 if index < 2 else 2)
    np.savetxt(path, [[x, y, 0, .5, .5], [x+.2, y+.2, 0, 1., 1.]], header='x y z radius alpha')
    bpy.ops.frelled.particle_add()
    c = particles.active(scene)
    rt.busy = True
    try:
        c.name = ('Sharp', 'SPH', 'Native', 'Multipliers')[index]
        c.filepath, c.mode, c.display_method = str(path), mode, method
    finally: rt.busy = False
    assert rt.load(c, reset_columns=True), c.status
    c.opacity, c.size, c.colour = .2, .25, (1, 0, 0)
    if index == 3:
        c.opacity_source, c.size_source = 'COLUMN_5', 'COLUMN_4'
        c.opacity_multiplier, c.size_multiplier = .2, .25
        for frame, shift in ((1, 0.), (3, .4)):
            np.savetxt(OUT/f'moving_{frame:03d}.txt',
                       [[x+shift, y, 0, .5, .5], [x+.2+shift, y+.2, 0, 1., 1.]], header='x y z radius alpha')
        rt.busy = True
        try:
            c.filepath = str(OUT/'moving_001.txt')
            c.animation_source = 'SEQUENCE'
        finally: rt.busy = False
        assert rt.load(c), c.status
    components.append(c)
scene.frelled_particles.index = 0
window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=window, area=area, region=region):
    target = regions.create(bpy.context, 'ParticleFrame_001', 'CUBOID', (0, 0, 0), np.diag((10., 4., 10.)))
    regions.display(target, 'WIRE')
    target.hide_render = True
    cam = figure_export.create(bpy.context, target)
    cam.data.frelled_image.width, cam.data.frelled_image.height = 200, 200
    cam.data.frelled_image.fov = 10
    cam.data.frelled_animation.altitude = cam.data.frelled_animation.azimuth = 0
    cam.data.frelled_animation.distance = 20
    cam.data.frelled_animation.filepath = str(OUT/'Project/Movies/particles.png')
    a = animation_setup.snapshot(bpy.context, 1)
    for c in components:
        c.opacity, c.size, c.colour = .8, .8, (0, 0, 1)
        if c == components[-1]: c.opacity_multiplier, c.size_multiplier = .8, .8
    b = animation_setup.snapshot(bpy.context, 3)
    record = animation_setup.make_recipe(a, b, animate_camera=False)
    mid = recipe.evaluate(record, 2)
    check('Particle-only endpoints require no FITS volume', not b['volumes'] and len(b['particles']) == 4)
    for c in components:
        item = mid['particles'][c.uid]
        check(c.name+' has linear opacity/RGB/size midpoints', np.allclose(
            [item['opacity'], *item['colour'], item['size']], [.5, .5, 0, .5, .525]))
    altered = deepcopy(record)
    altered['start']['particles'][components[0].uid]['fixed']['mode'] = 'SPH'
    check('Non-numeric particle modes use the recorded end value at every frame', all(
        recipe.evaluate(altered, frame)['particles'][components[0].uid]['fixed']['mode'] == 'NBODY' for frame in (1,2,3)))
    components[0].mode = 'SPH'
    components[-1].opacity_source = components[-1].size_source = 'CUSTOM'
    for frame in (1,2,3):
        state = recipe.evaluate(record, frame)
        scene.frame_set(99)  # Particle time must not follow the FITS slice/scene frame.
        pa.apply(scene, state)
        check('End display mode and column choices are applied at frame '+str(frame),
              components[0].mode == 'NBODY' and components[-1].opacity_source == 'COLUMN_5' and
              components[-1].size_source == 'COLUMN_4')
        for c in components:
            packed = rt.entries[rt.key(c)]['data']
            expected = state['particles'][c.uid]
            check(c.name+' runtime uses frame '+str(frame)+' values', np.allclose(packed[0, 4:7], expected['colour']) and
                  np.isclose(packed[0, 3], expected['size']*(.5 if c == components[-1] else 1)) and
                  np.isclose(packed[-1, 7], expected['opacity']))
        check('Particle source uses animation time at frame '+str(frame), np.isclose(
            rt.entries[rt.key(components[-1])]['data'][0,0], 2.4 if frame == 3 else 2.))
    names = files.parameters(record, 2)
    check('Active particle exposes three readable aliases', all(name in names for name in
        ('PARTICLE_OPACITY', 'PARTICLE_RGB', 'PARTICLE_SIZE')))
    check('Other components have stable readable prefixes', all('PARTICLE.'+c.uid+'.SIZE' in names for c in components[1:]))
    folder = OUT/'DisplayFiles'
    folder.mkdir()
    for frame in (1,2,3):
        values = files.parameters(record, frame)
        if frame == 2: values['PARTICLE_OPACITY'] = .65
        files.write_display_file(folder/f'display_{frame}.txt', values)
    compiled, _ = files.compile_files(record, folder)
    check('Display files override exact particle values', recipe.evaluate(compiled, 2)['particles'][components[0].uid]['opacity'] == .65)
    # Execute the recommended additions in an in-memory copy of the real
    # template function. Do not import/run the template's top-level write action.
    template = REPO/'FRELLED 6/examples/animate_display.py'
    function = next(n for n in ast.parse(template.read_text(encoding='utf-8')).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'custom_values')
    for node in function.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'OPACITY' for t in node.targets):
            node.value = ast.Constant(None)
    additions = ast.parse('PARTICLE_OPACITY = 0.2 + 0.6*t\nPARTICLE_RGB = [1-t, 0, t]\nPARTICLE_SIZE = 0.5 + 1.5*t').body
    function.body[-1:-1] = additions
    namespace = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), '<particle example>', 'exec'), namespace)
    example = OUT/'ExampleDisplayFiles'
    example.mkdir()
    for frame in (1,2,3):
        values = namespace['custom_values'](frame, (frame-1)/2)
        files.write_display_file(example/f'frame-{frame}.txt', dict(FRAME=frame, **values))
    example_record, _ = files.compile_files(record, example)
    example_mid = recipe.evaluate(example_record, 2)['particles'][components[0].uid]
    check('Suggested additions work with the unchanged template locals return',
          example_mid['opacity'] == .5 and example_mid['colour'] == [.5,0,.5] and example_mid['size'] == 1.25)
    invalid = deepcopy(record)
    invalid['overrides'] = {'2': {'particles': {components[0].uid: {'mode': 'SPH'}}}}
    reject('Non-numeric particle overrides are rejected', lambda: recipe.validate(invalid))
    for key, value in (('opacity', True), ('opacity', -1), ('size', 0), ('colour', [1,0]), ('colour', [1,0,2])):
        invalid = deepcopy(record)
        invalid['overrides'] = {'2': {'particles': {components[0].uid: {key: value}}}}
        reject('Invalid particle '+key+' '+repr(value), lambda: recipe.validate(invalid))
    legacy = deepcopy(record)
    # An older FITS-only recipe must not acquire particle overrides or fixed data.
    for endpoint in ('start','end'): legacy[endpoint].pop('particles'); legacy[endpoint].pop('active_particle')
    check('Older evaluation retains no particle registry', 'particles' not in recipe.evaluate(legacy, 2))
    # Actual GUI endpoints are persisted and a copied scene is used by the worker.
    package = animation_setup.prepare(bpy.context, record, OUT/'Project/Animations/Particles')
    check('Preparation saves a particle-only scene and recipe', package.is_file() and (package.parent/'setup.blend').is_file())
    stale = deepcopy(record)
    identities = stale['end']['particles'][components[0].uid]['sources']
    next(iter(identities.values()))['size'] += 1
    reject('Changed particle sources are rejected before rendering', lambda: animation_setup.preflight(stale))
    config = dict(start=dict(frame=1, particles={'active':dict(opacity=.1, colour=[1,1,1], size=.2)}),
                  end=dict(frame=3, particles={'active':dict(opacity=.9, colour=[0,1,0], size=.8)}))
    configured = animation_setup.configure_endpoints(bpy.context, config)
    check('Endpoint CONFIG accepts the active particle alias', np.isclose(
        recipe.evaluate(configured,2)['particles'][components[0].uid]['opacity'], .5))


def save(name, error=None):
    (OUT/name).write_text(json.dumps(dict(passed=error is None, checks=checks, error=error), indent=2), encoding='utf-8')
    print(f'Particle animation: {len(checks)} checks'+(' passed' if error is None else ': '+error), flush=True)


if bpy.app.background:
    save('background.json')
    viewer.unregister()
else:
    from viewer import display_animation
    with bpy.context.temp_override(window=window, area=area, region=region):
        pa.apply(scene, recipe.evaluate(record, 1))
        figure_export.view(bpy.context, cam)
        job = display_animation.start(bpy.context, str(package))
    diagnostic = False
    phase = 'particles'
    mixed_record = None

    def tick():
        global diagnostic, phase, job, mixed_record
        try:
            if phase == 'prepare_mixed':
                from regression_paths import input_fits
                from viewer import jobs
                current_area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
                current_region = next(r for r in current_area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=window, area=current_area, region=current_region):
                    scene.frelled.filepath = str(input_fits('M33.fits'))
                    scene.frelled.sparse_factor = 30
                    for name in ('xy','xz','zy'):
                        setattr(scene.frelled, 'import_'+name, name == 'xy')
                        setattr(scene.frelled, 'export_'+name, name == 'xy')
                    jobs.start_job(scene, 'auto', reuse_location='KEEP')
                    while jobs.active: jobs.poll_job()
                    check('Mixed integration loads only supplied M33 FITS', bool(scene.get('frelled_dataset')))
                    scene.frelled.show_fits = False
                    scene.frelled_mapping.product = 'AXES'
                    for ob in bpy.context.selected_objects: ob.select_set(False)
                    target.select_set(True)
                    bpy.context.view_layer.objects.active = target
                    mixed_end = animation_setup.snapshot(bpy.context, 3)
                    mixed_end['particles'] = deepcopy(record['end']['particles'])
                    mixed_end['output']['path'] = str(OUT/'Project/Movies/mixed.png')
                    mixed_start = deepcopy(mixed_end)
                    mixed_start['frame'] = 1
                    mixed_start['particles'] = deepcopy(record['start']['particles'])
                    mixed_record = animation_setup.make_recipe(mixed_start, mixed_end, animate_camera=False)
                    mixed_package = animation_setup.prepare(bpy.context, mixed_record, OUT/'Project/Animations/Mixed')
                from frelled_animation import client
                job = client.run(mixed_package, interval=(2,2))
                phase = 'mixed'
                return .2
            if not diagnostic:
                current_area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
                current_region = next(r for r in current_area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=window, area=current_area, region=current_region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'viewer-before-render.png'))
                diagnostic = True
            result = job.poll()
            if result is None: return .2
            if phase == 'mixed':
                (OUT/'mixed-render-result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
                check('M33 plus particle animation renders without FITS re-export',
                      result.get('success') and result.get('frames') == 1 and result.get('exports') == 0)
                from PIL import Image
                im = np.asarray(Image.open(recipe.frame_paths(mixed_record, interval=(2,2))[0]).convert('RGB'), dtype=float)
                check('Mixed animation captures interpolated purple particle colour',
                      np.count_nonzero((im[:,:,0] > im[:,:,1]+20) & (im[:,:,2] > im[:,:,1]+20)) > 20)
                save('viewport.json')
                bpy.ops.wm.quit_blender()
                return None
            (OUT/'render-result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            if not result.get('success'): raise AssertionError(result)
            check('Normal Run animation worker completes three particle frames', result.get('success') and result.get('frames') == 3)
            from PIL import Image
            images = [np.asarray(Image.open(path).convert('RGB'), dtype=float) for path in recipe.frame_paths(record)]
            # Both GPU particle styles and native particles must survive viewport capture.
            for name, (row, col) in zip(('Sharp','SPH','Native','Multipliers'), ((1,0),(1,1),(0,0),(0,1))):
                first, last = [im[row*100:(row+1)*100, col*100:(col+1)*100] for im in (images[0], images[-1])]
                check(name+' appears red at start and blue at end',
                      np.count_nonzero(first[:,:,0] > first[:,:,2]+20) > 4 and
                      np.count_nonzero(last[:,:,2] > last[:,:,0]+20) > 4)
                check(name+' image changes with its animated appearance', np.abs(first-last).mean() > .1)
            check('Rendered endpoint images retain requested dimensions', images[0].shape == (200,200,3))
            # The older turntable recorder must also capture custom GPU draws.
            from viewer import animation_recording
            current_area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            current_region = next(r for r in current_area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=current_area, region=current_region):
                pa.apply(scene, recipe.evaluate(record, 3))
                p = cam.data.frelled_animation
                p.start, p.end, p.format = 1, 3, 'PNG'
                p.filepath = str(OUT/'Project/Movies/turntable.png')
                def live_state():
                    return (scene.frame_current, scene.eevee.taa_samples, scene.eevee.taa_render_samples,
                            current_area.spaces.active.region_3d.view_perspective, current_area.spaces.active.overlay.show_overlays)
                before = live_state()
                animation_recording.start(bpy.context, cam, asynchronous=False)
                check('Turntable capture restores frame, sampling, view and overlays', live_state() == before)
                check('Turntable capture releases temporary GPU frame images', not any(
                    im.name.startswith('FRELLED particle animation frame') for im in bpy.data.images))
                im = np.asarray(Image.open(OUT/'Project/Movies/turntable_0002.png').convert('RGB'), dtype=float)
                for name, (row, col) in zip(('Sharp','SPH','Native','Multipliers'), ((1,0),(1,1),(0,0),(0,1))):
                    quadrant = im[row*100:(row+1)*100, col*100:(col+1)*100]
                    check('Turntable captures '+name, np.count_nonzero(quadrant[:,:,2] > quadrant[:,:,0]+20) > 4)
                for c in components:
                    c.visible = c == components[2]
                p.start, p.end = 1, 1
                p.filepath = str(OUT/'Project/Movies/native-only.png')
                animation_recording.start(bpy.context, cam, asynchronous=False)
                im = np.asarray(Image.open(OUT/'Project/Movies/native-only_0001.png').convert('RGB'), dtype=float)
                check('Turntable without GPU particles retains native capture', np.count_nonzero(im[:,:,2] > im[:,:,0]+20) > 4)
                pa.apply(scene, recipe.evaluate(record, 1))
            phase = 'prepare_mixed'
            return .3
        except Exception:
            save('viewport.json', traceback.format_exc())
            if job.poll() is None: job.cancel()
        bpy.ops.wm.quit_blender()
        return None

    bpy.app.timers.register(tick, first_interval=.5)
