"""Native panel captures and GPU inspection for the final loading refinements."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import jobs, modes, runtime, work_paths, encoding_controls

OUT = work_paths.directory('Stage29 Loading Visibility GUI')
config = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == config
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
# Configure before trusted startup registers the panel's RNA options.
encoding_controls.FRELLED_PT_encoding.bl_options = set()
encoding_draws = []
original_encoding_draw = encoding_controls.FRELLED_PT_encoding.draw


def observed_encoding_draw(self, context):
    original_encoding_draw(self, context)
    encoding_draws.append(context.area.width)


encoding_controls.FRELLED_PT_encoding.draw = observed_encoding_draw
bpy.ops.wm.open_mainfile(filepath=str(REPO / 'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
viewer.register()
jobs.default_workers = lambda: 2
checks, probes = [], []


def capture(name):
    bpy.ops.screen.screenshot(filepath=str(OUT / (name + '.png')))


def scenario():
    yield 1.
    scene, window = bpy.context.scene, bpy.context.window
    scene['frelled_viewer'] = True
    runtime.setup()
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    sidebar = next(r for r in area.regions if r.type == 'UI')
    area.spaces.active.show_region_ui = True
    for cls in (viewer.project_management.FRELLED_PT_project_management,
                viewer.safety_limits.FRELLED_PT_safety_limits,
                viewer.blender_controls.FRELLED_PT_blender_controls,
                viewer.component_controls.FRELLED_PT_components,
                viewer.recreation.FRELLED_PT_recreation,
                viewer.survey_mirrors.FRELLED_PT_survey_mirrors):
        cls.poll = classmethod(lambda cls, context: False)
    sidebar.active_panel_category = 'FITS Management'
    p, e = scene.frelled, scene.frelled_encoding
    e.renderer = 'EEVEE'  # Texture inspection includes half precision, which uses Eevee.
    path = OUT / 'ramp.fits'
    fits.writeto(path, np.linspace(0, 8, 5*12*16, dtype='f4').reshape(5, 12, 16), overwrite=True)
    p.filepath = str(path)
    p.data_min, p.data_max = 0., 8.
    e.encoding = 'LINEAR'
    for storage in ('PNG16', 'TIFF32'):
        e.storage = storage
        jobs.start_job(scene, 'export')
        assert not p.show_fits
        while jobs.active:
            assert not p.show_fits
            yield .1
        assert p.show_fits and not p.status.startswith('Operation failed'), p.status
        for half in (False, True):
            e.half = half
            with bpy.context.temp_override(window=window, area=area):
                assert bpy.ops.frelled.inspect_textures() == {'FINISHED'}
            report = encoding_controls.inspect_textures(scene)
            expected = 'R16F' if half else 'R32F'
            assert {row['format'] for row in report['groups']} == {expected}, report
            assert report['base_gpu_bytes_estimate'] > 0 and report['files_bytes'] > 0
            probes.append(dict(storage=storage, half=half, **report))
    e.storage = 'PNG16'
    e.half = False
    p.spectral_stretch = 2.5
    appearance = modes.snapshot(scene)
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.rebuild_textures()
    while jobs.active:
        assert not p.show_fits
        yield .1
    assert p.show_fits and p.spectral_stretch == 2.5 and modes.snapshot(scene) == appearance
    checks.append('Native rebuild retains appearance, stretch and visibility')
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.frelled.inspect_textures()
    yield 1.
    for width, name in ((509, 'encoding-normal'), (300, 'encoding-narrow')):
        y = area.y + area.height - 120
        left = sidebar.x < area.x + 10
        edge = sidebar.x + sidebar.width - 1 if left else sidebar.x + 1
        target = area.x + width if left else area.x + area.width - width
        for event in (dict(type='MOUSEMOVE', value='NOTHING', x=edge, y=y),
                      dict(type='LEFTMOUSE', value='PRESS', x=edge, y=y),
                      dict(type='MOUSEMOVE', value='NOTHING', x=target, y=y),
                      dict(type='LEFTMOUSE', value='RELEASE', x=target, y=y)):
            window.event_simulate(**event)
            yield .3
        yield 1.
        capture(name)
        assert encoding_draws, 'Encoding controls must be expanded and drawn'
        checks.append(dict(case=name, width=sidebar.width, encoding_draws=len(encoding_draws)))
        if width == 509:
            sidebar.active_panel_category = 'FITS Display'
            yield 1.
            capture('main-manual-data-range-normal')
            sidebar.active_panel_category = 'FITS Management'
            yield .5
    sidebar.active_panel_category = 'FITS Display'
    yield 1.
    capture('main-manual-data-range')
    checks.append('Main panel label capture')
    # Keep a real replacement pending long enough to inspect the hidden view.
    previous = scene['frelled_dataset']
    jobs.start_job(scene, 'export')
    assert not p.show_fits and scene['frelled_dataset'] == previous
    next(jobs.active['builder'])  # Cached load has staged its builder synchronously.
    for coll in scene.collection.children:
        if coll.get('frelled_owner') == previous:
            assert coll.hide_render and all(ob.hide_get() for ob in coll.objects)
    capture('replacement-hidden')
    jobs.cancel_job()
    assert p.show_fits and scene['frelled_dataset'] == previous
    checks.append('Native staged replacement hides retained FITS and cancellation restores it')
    (OUT / 'checks.json').write_text(json.dumps(dict(passed=True, checks=checks, gpu=probes), indent=2) + '\n')
    print('STAGE29_LOADING_VISIBILITY_GUI', len(checks), len(probes), flush=True)
    bpy.ops.wm.quit_blender()


steps = scenario()


def tick():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        capture('failure')
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=1.)
