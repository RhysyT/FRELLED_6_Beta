"""Native file-browser directory and central 2D preview visual checks."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import jobs, modes, particles, runtime, work_paths

OUT = work_paths.directory('Stage29 GUI')
checks = []
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
viewer.register()


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def scenario():
    yield 2.
    scene = bpy.context.scene
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    directory = OUT/'Particle input'
    directory.mkdir(exist_ok=True)
    source = directory/'points.txt'
    source.write_text('0 0 0\n1 1 1\n2 2 2\n')
    bpy.ops.frelled.particle_add()
    assert bpy.ops.frelled.particle_source(filepath=str(source)) == {'FINISHED'}
    bpy.ops.frelled.particle_remove()
    bpy.ops.frelled.particle_add()
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.particle_source('INVOKE_DEFAULT')
    yield 1.
    browsers = [(w, a) for w in bpy.context.window_manager.windows
                for a in w.screen.areas if a.type == 'FILE_BROWSER']
    assert len(browsers) == 1
    browser_window, browser_area = browsers[0]
    actual = browser_area.spaces.active.params.directory
    actual = actual.decode() if isinstance(actual, bytes) else actual
    assert Path(actual).resolve() == directory.resolve(), actual
    checks.append('Native particle picker opens the last selected directory for a new component')
    with bpy.context.temp_override(window=browser_window, area=browser_area):
        screenshot('particle-picker')
        bpy.ops.file.cancel()
    yield .5
    assert Path(scene.frelled_particles.source_directory).resolve() == directory.resolve()
    assert not particles.active(scene).filepath
    checks.append('Cancelling the picker preserves its directory without selecting a source')

    # A deliberately non-shortest XZ view must show just its central plane.
    z, y, x = np.indices((12, 16, 24))
    data = np.exp(-((x-12)**2/30+(y-8)**2/15+(z-6)**2/10)).astype('f4')
    fits_source = OUT/'preview.fits'
    fits.writeto(fits_source, data, overwrite=True)
    p = scene.frelled
    p.filepath = str(fits_source)
    p.data_min, p.data_max = 0, 1
    p['live_low'], p['live_high'] = 0., 1.
    p.scheme = 'viridis'
    scene['frelled_mode'] = '2D'
    p.sparse_factor = 4
    area.spaces.active.region_3d.view_rotation = Vector((0, 0, 1)).to_track_quat('Z', 'Y')
    area.spaces.active.region_3d.view_perspective = 'ORTHO'
    scene.frame_current = 100
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.job(operation='preview')
    while jobs.active or modes.active_build:
        yield .1
    assert modes.manifest(scene)['indices'] == {'XZ': [7]}, p.status
    assert scene.frame_current == scene.frame_start == scene.frame_end == 1
    assert not scene.get('frelled_slice_error')
    checks.append('Native 2D preview uses the viewed XZ central slice with a one-frame timeline')
    runtime.frame_cube(scene, data.shape)
    area.spaces.active.shading.type = 'MATERIAL'
    area.spaces.active.region_3d.view_distance *= 1.4
    from viewer import navigation
    navigation.frame_slice_timeline(scene)
    yield 3.
    assert not bpy.app.autoexec_fail
    with bpy.context.temp_override(window=window):
        screenshot('central-preview')
    checks.append('Central preview and its timeline are captured in the native viewer')
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.mode(target='3D')
    yield 1.
    token = scene['frelled_dataset']
    assert modes.current(scene) == '3D' and all(c.hide_render and all(ob.hide_get() for ob in c.objects)
        for c in scene.collection.children if c.get('frelled_owner') == token)
    with bpy.context.temp_override(window=window):
        screenshot('preview-3d-axes-only')
    checks.append('Switching a preview-only viewer to 3D hides the image and retains the axes')
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.mode(target='2D')
    yield .5
    p.sparse_factor = 0
    for axis in ('xy', 'xz', 'zy'):
        setattr(p, 'export_'+axis, True)
        setattr(p, 'import_'+axis, True)
    jobs.start_job(scene, 'export')
    while jobs.active:
        yield .1
    jobs.start_job(scene, 'preview')
    while jobs.active:
        yield .1
    assert modes.manifest(scene)['indices'] == {'XZ': [7]}
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.mode(target='3D')
    assert jobs.active is not None and jobs.active.get('process') is None
    while jobs.active:
        yield .1
    assert modes.current(scene) == '3D' and set(modes.manifest(scene)['projections']) == {'XY', 'XZ', 'ZY'}
    area.spaces.active.region_3d.view_rotation = Vector((1, -1, 1)).to_track_quat('Z', 'Y')
    yield 2.
    with bpy.context.temp_override(window=window):
        screenshot('preview-cached-3d')
    checks.append('Switching a preview to 3D restores previously exported projections without exporting')
    (OUT/'checks.json').write_text(json.dumps(checks, indent=2))
    print('STAGE29_GUI_PASSED', len(checks), flush=True)
    bpy.ops.wm.quit_blender()


steps = scenario()
def advance():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(advance, first_interval=1.)
