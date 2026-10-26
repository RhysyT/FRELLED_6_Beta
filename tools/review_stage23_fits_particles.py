"""Build/review the actual M33 volume with static native/GPU particle planes.

Run --prepare in background first, then open the saved Project/M33 grids.blend
in a GUI with this script. Uses only the isolated work_paths config and project.
"""
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Euler

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(REPO/'tools'))
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage23 FITS particles')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import jobs, modes, particles, particle_runtime as rt, runtime, saving
startup_registered = viewer._registered
viewer.register()
scene = bpy.context.scene
scene['frelled_code_root'] = str(REPO/'FRELLED 6')

if '--check-data' in sys.argv:
    checks = []
    c = particles.active(scene)
    for record in json.loads((OUT/'Grids/grids.json').read_text())['files']:
        path = OUT/'Grids'/record['file']
        expected = np.loadtxt(path)
        assert bpy.ops.frelled.particle_source(filepath=str(path)) == {'FINISHED'}
        for method in ('GPU', 'NATIVE'):
            c.display_method = method
            rt.update(c, force=True)
            renderer = rt.entries[rt.key(c)]['renderer']
            if method == 'GPU':
                actual = renderer.data[:, :3]
            else:
                actual = np.empty((len(expected), 3), dtype='f4')
                renderer.ob.data.attributes['position'].data.foreach_get('vector', actual.ravel())
            mapped = expected[:, [0, 2, 1]].copy()
            mapped[:, 1] *= scene.frelled.spectral_stretch
            assert np.allclose(actual, mapped), (record['file'], method)
            checks.append(record['file']+': '+method+' actual renderer positions match FITS pixels')
    (OUT/'coordinate-checks.json').write_text(json.dumps(dict(checks=checks, passed=True), indent=2))
elif '--deliver' in sys.argv:
    from make_stage23_particle_grids import generate
    from regression_paths import input_fits
    from viewer import project_assets
    project_assets.restore_all()
    os.environ.pop('FRELLED_WORK_DIR', None)
    target = work_paths.directory('Stage23 FITS particles')
    generate(input_fits('M33.fits'), target/'Grids')
    assert bpy.ops.frelled.particle_source(filepath=str(target/'Grids/channel10_step3_001.txt')) == {'FINISHED'}
    scene.frelled.log_scale = True
    scene.frelled.show_fits = True
    modes.stash(scene)
    assert saving.save_project(str(target/'Project/M33 grids.blend')) == {'FINISHED'}
    (OUT/'delivery.json').write_text(json.dumps(dict(directory=str(target), source=particles.active(scene).filepath), indent=2))
elif '--reopen' in sys.argv:
    from viewer import project_assets, volumes
    project_assets.restore_all()
    c = particles.active(scene)
    assert startup_registered, 'Trusted embedded startup did not register the viewer'
    assert rt.load(c), c.status
    assert c.particle_count == 9000 and not c.status
    assert scene.frelled.log_scale and scene.frelled.show_fits
    assert len(volumes.entries(scene)) == 1
    paths = [path for volume in volumes.entries(scene) for projection in volume['manifest']['projections'].values() for path in projection]
    assert paths and all(Path(path).is_file() for path in paths)
    assert (scene.frame_start, scene.frame_end, scene.frame_current) == (1, 1, 1)
    (OUT/'reopen-check.json').write_text(json.dumps(dict(passed=True, trusted_startup=True, particles=c.particle_count,
        images=len(paths), source=bpy.path.abspath(c.filepath), project=bpy.data.filepath), indent=2))
elif '--repair-fixture' in sys.argv:
    assert saving.save_project(str(OUT/'Project/M33 grids.blend')) == {'FINISHED'}
elif '--prepare' in sys.argv:
    from make_stage23_particle_grids import generate
    from regression_paths import input_fits
    info = generate(input_fits('M33.fits'), OUT/'Grids')
    scene['frelled_viewer'] = True
    (OUT/'Project').mkdir(exist_ok=True)
    scene.frelled_project.directory = str(OUT/'Project')
    scene.frelled.filepath = info['source']
    jobs.start_job(scene, 'auto')
    deadline = time.monotonic()+240
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, scene.frelled.status
        jobs.poll_job()
        modes.poll()
        time.sleep(.02)
    assert modes.ready(scene, '3D'), scene.frelled.status
    modes.reopen(scene)
    scene.frelled.log_scale = True
    modes.stash(scene)
    bpy.ops.frelled.particle_add()
    c = particles.active(scene)
    c.name = 'Channel 10, every third pixel'
    assert bpy.ops.frelled.particle_source(filepath=str(OUT/'Grids/channel10_step3_001.txt')) == {'FINISHED'}
    c.size = .45
    c.colour = (1, 0, 0)
    assert c.loaded and not c.status, c.status
    assert saving.save_project(str(OUT/'Project/M33 grids.blend')) == {'FINISHED'}
    (OUT/'prepare.json').write_text(json.dumps(dict(grids=info, stretch=scene.frelled.spectral_stretch,
        log=scene.frelled.log_scale, live_low=scene.frelled.get('live_low'), live_high=scene.frelled.get('live_high'),
        blender=bpy.app.version_string, status=scene.frelled.status), indent=2))
    # First-run UI suppression is confined to the asserted isolated config.
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
else:
    state = dict(index=-1, captures=[], checks=[], wait=0)
    cases = []
    for view in ('low', 'high', 'oblique'):
        for stride in (3, 1):
            for channel in (10, 25, 50, 65):
                if view == 'oblique' and (stride != 3 or channel not in (10, 65)):
                    continue
                for method in ('NATIVE', 'GPU'):
                    cases.append(dict(view=view, stride=stride, channel=channel, method=method, fits=True))
    # Controls establish the unoccluded shape of both renderers.
    for method in ('NATIVE', 'GPU'):
        cases.append(dict(view='low', stride=3, channel=25, method=method, fits=False))

    def tick():
        try:
            window = bpy.context.window
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                c = particles.active(scene)
                if state['index'] == -1:
                    runtime.setup()
                    scene.frelled.log_scale = True
                    modes.stash(scene)
                    for ob in bpy.context.selected_objects:
                        ob.select_set(False)
                    scene.cursor.location = (10000, 10000, 10000)
                    space = area.spaces.active
                    space.show_region_ui = False
                    space.show_region_toolbar = False
                    space.overlay.show_floor = False
                    space.overlay.show_axis_x = space.overlay.show_axis_y = False
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                    state['index'] = 0
                elif state['wait']:
                    state['wait'] -= 1
                    if state['wait']:
                        area.tag_redraw()
                        return 1.
                    case = cases[state['index']]
                    assert c.loaded and not c.status, c.status
                    assert scene.frelled.log_scale, 'Logarithmic scaling must be active for every capture'
                    expected = np.loadtxt(OUT/'Grids'/f"channel{case['channel']:02d}_step{case['stride']}_001.txt")
                    entry = rt.entries[rt.key(c)]
                    data = rt.packed(c, expected)
                    assert c.particle_count == len(expected)
                    assert np.allclose(data[:, 1], case['channel']*scene.frelled.spectral_stretch)
                    if case['method'] == 'NATIVE':
                        assert len(entry['renderer'].ob.data.points) == len(expected)
                    else:
                        assert entry['renderer'].shader is not None
                    name = f"{case['view']}-step{case['stride']}-ch{case['channel']:02d}-{case['method'].lower()}"+('' if case['fits'] else '-no-fits')
                    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
                    state['captures'].append(dict(name=name, viewport=[region.x, region.y, region.width, region.height],
                        count=c.particle_count, log_scale=scene.frelled.log_scale, opacity=scene.frelled.opacity,
                        live_low=scene.frelled.get('live_low'), live_high=scene.frelled.get('live_high'), **case))
                    state['checks'].append(name+': loaded, rendered, count and stretched channel match')
                    state['index'] += 1
                if state['index'] == len(cases):
                    scene.frelled.show_fits = True
                    c.display_method = 'GPU'
                    bpy.ops.frelled.particle_source(filepath=str(OUT/'Grids/channel10_step3_001.txt'))
                    c.name = 'Channel 10, every third pixel'
                    area.spaces.active.show_region_ui = True
                    area.spaces.active.region_3d.view_distance = 600
                    modes.stash(scene)
                    assert saving.save_project(str(OUT/'Project/M33 grids.blend')) == {'FINISHED'}
                    (OUT/'gui-checks.json').write_text(json.dumps(state, indent=2))
                    bpy.ops.wm.quit_blender()
                    return None
                case = cases[state['index']]
                bpy.ops.frelled.particle_source(filepath=str(OUT/'Grids'/f"channel{case['channel']:02d}_step{case['stride']}_001.txt"))
                c.name = f"Channel {case['channel']}, step {case['stride']}"
                c.display_method = case['method']
                c.size = .45
                c.colour = (1, 0, 0)
                scene.frelled.show_fits = case['fits']
                rv = area.spaces.active.region_3d
                dims = json.loads((OUT/'Grids/grids.json').read_text())['dimensions_xyz']
                rv.view_location = ((dims[0]-1)/2, (dims[2]-1)*scene.frelled.spectral_stretch/2, (dims[1]-1)/2)
                rv.view_distance = max(dims[:2])*2
                rv.view_rotation = Euler((math.pi/2, 0, 0 if case['view']=='low' else math.pi)).to_quaternion() if case['view'] != 'oblique' else Euler((1.05, 0, .65)).to_quaternion()
                rv.view_perspective = 'ORTHO'
                state['wait'] = 4
                area.tag_redraw()
            return 1.
        except Exception:
            (OUT/'gui-error.txt').write_text(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=4.)
