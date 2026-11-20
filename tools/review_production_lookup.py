"""Native production M33 appearance, figure clipping and performance panel QA."""
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (work_paths, runtime, jobs, modes, geometry, lookup_transfer,
                    regions, figure_export, figure_preview, encoding_controls, saving)
OUT = work_paths.directory('gui')
checks, comparisons = [], []


def check(name, value):
    assert value, name
    checks.append(name); print('PASS', name, flush=True)


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def groups(scene):
    return [g for g in bpy.data.node_groups if g.get('frelled_owner') == scene.get('frelled_dataset')
            and g.get('frelled_mode', '3D') == '3D' and g.get('frelled_appearance_version') == 6]


def scenario():
    yield 2.
    runtime.setup()
    for fn in (runtime.tick, runtime.setup):
        if bpy.app.timers.is_registered(fn): bpy.app.timers.unregister(fn)
    scene = bpy.context.scene; window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    sidebar = next(r for r in area.regions if r.type == 'UI')
    space = area.spaces.active
    p, e = scene.frelled, scene.frelled_encoding
    original_pixel_size = scene.render.preview_pixel_size
    p.filepath = str(REPO.parent/'User Stuff/FITS Files/M33.fits')
    p.data_min, p.data_max = .001, 1.
    p['live_low'], p['live_high'] = .001, 1.
    p.log_scale = True; p.opacity = .1; e.encoding = 'LOG'; e.storage = 'PNG16'
    for axis in ('xy', 'xz', 'zy'):
        setattr(p, 'export_'+axis, axis == 'xy'); setattr(p, 'import_'+axis, axis == 'xy')
    p.sparse_factor = 0
    jobs.default_workers = lambda: 2
    jobs.start_job(scene, 'export')
    deadline = time.monotonic()+120
    while jobs.active:
        assert time.monotonic() < deadline, p.status
        jobs.poll_job(); yield .1
    check('Supplied M33 loads through production worker', scene.get('frelled_dataset') and not p.status.startswith('Operation failed'))
    check('M33 selects lookup', groups(scene) and all(g.get('frelled_lookup_active') for g in groups(scene)))
    check('Production setup preserves viewport pixel size', scene.render.preview_pixel_size == original_pixel_size)
    scene.render.preview_pixel_size = '1'  # Explicit test setting, not a new default.
    geometry.set_appearance(scene)
    geometry.apply_projection(scene, 'XY', False)
    runtime.frame_cube(scene, modes.manifest(scene)['shape'])
    space.shading.type = 'MATERIAL'; space.region_3d.view_perspective = 'ORTHO'
    space.region_3d.view_rotation = Vector((.7,-1,.5)).to_track_quat('Z','Y')
    yield 3.
    screenshot('m33-lookup')
    scene.frelled_analysis.filepath = p.filepath
    nz, ny, nx = modes.manifest(scene)['shape']; stretch = p.spectral_stretch
    with bpy.context.temp_override(window=window, area=area, region=region):
        target = regions.create(bpy.context, 'Lookup_001', 'CUBOID',
            (nx*.3, nz*.5*stretch, ny*.5), np.diag((nx*.35, nz*stretch, ny)))
        regions.display(target, 'WIRE')
        cam = figure_export.create(bpy.context, target)
        cam.data.frelled_image.width, cam.data.frelled_image.height = 400, 320
        cam.data.frelled_image.hide_others = False

    def capture(name):
        with bpy.context.temp_override(window=window, area=area, region=region):
            return figure_export.capture(bpy.context, cam, str(OUT/(name+'.png')), 'PNG')

    for scheme in ('GREY', 'viridis'):
        p.scheme = scheme; geometry.set_appearance(scene)
        cam.data.frelled_image.clip_fits = False
        for name, enabled in (('existing', False), ('lookup', True)):
            for group in groups(scene): lookup_transfer.route(group, enabled)
            for ob in scene.objects:
                if ob.get('frelled_owner') == scene['frelled_dataset'] and ob.type == 'MESH': ob.data.update()
            yield 1.
            capture(scheme+'-'+name)
        f = np.asarray(Image.open(OUT/(scheme+'-existing.png')).convert('RGB'), dtype=float)
        l = np.asarray(Image.open(OUT/(scheme+'-lookup.png')).convert('RGB'), dtype=float)
        difference = float(np.abs(f-l).mean())
        comparisons.append(dict(scheme=scheme, mean_absolute_byte_difference=difference))
        check(scheme+' production figure matches fallback', difference < .25 and np.count_nonzero(l.max(axis=2)>25)>500)
    cam.data.frelled_image.clip_fits = True
    yield 1.
    capture('clipped-lookup')
    clipped = np.asarray(Image.open(OUT/'clipped-lookup.png').convert('RGB'), dtype=float)
    check('Figure clipping changes FITS footprint', np.abs(l-clipped).mean() > .1)
    check('Figure capture restores temporary clipping', not any(g.get('frelled_capture_clip') for g in bpy.data.node_groups))
    for group in groups(scene): lookup_transfer.route(group, False)
    yield 1.
    capture('clipped-existing')
    fclip = np.asarray(Image.open(OUT/'clipped-existing.png').convert('RGB'), dtype=float)
    check('Clipped lookup matches clipped fallback', np.abs(fclip-clipped).mean() < .25)
    geometry.set_appearance(scene)
    # Exercise display changes on successive frames, as used by animation.
    alpha = []
    for frame, opacity in ((1, .1), (2, .7)):
        scene.frame_set(frame); p.opacity = opacity; geometry.set_appearance(scene)
        yield .5
        alpha.append(float(max(groups(scene)[0].nodes['Transfer lookup'].image.pixels[3::4])))
        capture(f'frame-{frame}')
    a, b = [np.asarray(Image.open(OUT/f'frame-{i}.png').convert('RGB'), dtype=float) for i in (1,2)]
    check('Successive display frames update lookup and output', np.allclose(alpha,[.1,.7]) and np.abs(a-b).mean()>.1)
    figure_preview.clear(scene)
    p.opacity = .1; geometry.set_appearance(scene)
    # Isolate the affected panel for a readable layout capture.
    cls = encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(cls); cls.bl_options = set(); bpy.utils.register_class(cls)
    for other in (viewer.project_management.FRELLED_PT_project_management,
                  viewer.safety_limits.FRELLED_PT_safety_limits,
                  viewer.blender_controls.FRELLED_PT_blender_controls,
                  viewer.component_controls.FRELLED_PT_components):
        other.poll = classmethod(lambda cls, context: False)
    sidebar.active_panel_category = 'FITS Management'
    space.show_region_ui = True
    yield 1.
    screenshot('performance-panel')
    check('Panel and help retain agreed name and identity', cls.bl_label == 'Encoding and performance controls'
          and viewer.panel_help.PAGES['encoding'][1] == 'management-encoding.md')
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True, checks=checks, comparisons=comparisons), indent=2)+'\n')
    print('PRODUCTION_LOOKUP_GUI', len(checks), flush=True)
    bpy.ops.wm.quit_blender()


assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
# Enable-autoexec is supplied before the trusted template is opened. Open it
# before registering the driver timer because file loading removes timers.
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
steps = scenario()
def tick():
    try: return next(steps)
    except StopIteration: return None
    except BaseException:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False, checks=checks, comparisons=comparisons,
            error=traceback.format_exc()), indent=2)+'\n')
        traceback.print_exc(); screenshot('failure'); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(tick, first_interval=.5)
