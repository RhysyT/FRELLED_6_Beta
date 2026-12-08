"""High precision default/persistence and actual viewport accumulation checks."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, particle_precision as precision
from viewer import figure_export, regions, saving

OUT = work_paths.directory('Particle precision checks')
OUT = OUT/('background' if bpy.app.background else 'viewport')
OUT.mkdir()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.show_tooltips = False
if not bpy.app.background:
    viewer.ui.FRELLED_PT_main.bl_options = {'DEFAULT_CLOSED'}
    particles.FRELLED_PT_particles.bl_options = set()
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
checks = []


def check(name, passed):
    assert passed, name
    checks.append(name)


settings = scene.frelled_particles
check('High precision defaults off', not settings.high_precision)
check('High precision has the requested tooltip', settings.bl_rna.properties['high_precision'].description ==
      'Display particles with high-precision colours.')
components = []
for name, position, count, mode, method, opacity, colour in (
        ('Sharp', (-1, 0, 0), 500, 'NBODY', 'GPU', .001, (1,1,1)),
        ('SPH', (1, 0, 0), 500, 'SPH', 'GPU', .001, (1,1,1)),
        ('Opaque', (0, 1, 0), 1, 'NBODY', 'GPU', 1, (.2,.2,.2)),
        ('Native', (0,-1, 0), 1, 'NBODY', 'NATIVE', 1, (.2,.2,.2))):
    path = OUT/(name+'.txt')
    np.savetxt(path, np.tile(position, (count, 1)), header='x y z')
    bpy.ops.frelled.particle_add()
    c = particles.active(scene)
    rt.busy = True
    c.name, c.filepath, c.mode, c.display_method = name, str(path), mode, method
    c.size, c.opacity, c.colour = .3, opacity, colour
    rt.busy = False
    assert rt.load(c, reset_columns=True)
    components.append(c)
data_ids = [id(rt.entries[rt.key(c)]['data']) for c in components]
settings.high_precision = True
check('Toggling precision does not repack or reread particle data',
      data_ids == [id(rt.entries[rt.key(c)]['data']) for c in components])
check('No float buffers are allocated outside drawing', not precision._targets)


def save(error=None):
    (OUT/'checks.json').write_text(json.dumps(dict(passed=error is None, checks=checks, error=error), indent=2))
    print(f'High precision: {len(checks)} checks'+(' passed' if error is None else ': '+error), flush=True)


if bpy.app.background:
    project = OUT/'Project/precision.blend'
    project.parent.mkdir()
    check('Save high precision through the maintained project helper', saving.save_project(str(project)) == {'FINISHED'})
    bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=not bpy.app.background)
    settings = bpy.context.scene.frelled_particles
    check('High precision survives save/reopen', settings.high_precision)
    del settings['high_precision']
    check('Earlier projects with no saved precision field use standard display', not settings.high_precision)
    viewer.unregister()
    check('Unregister clears precision GPU resources', not precision._targets)
    viewer.register()
    check('Re-registration retains the normal particle draw lifecycle', hasattr(bpy.types.Scene, 'frelled_particles'))
    viewer.unregister()
    save()
else:
    from PIL import Image
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=area, region=region):
        target = regions.create(bpy.context, 'Precision_001', 'CUBOID', (0,0,0), np.diag((5., 2., 5.)))
        regions.display(target, 'WIRE')
        target.hide_set(True)
        cam = figure_export.create(bpy.context, target)
        cam.data.frelled_image.fov = 4
        cam.data.frelled_image.width = cam.data.frelled_image.height = 200
        cam.data.frelled_animation.distance = 10
    settings.high_precision = False
    state = dict(step=0)

    def capture(name, region, space):
        path = OUT/(name+'.png')
        bpy.ops.screen.screenshot(filepath=str(path))
        rgb = np.asarray(Image.open(path).convert('RGB'), dtype=float)
        result = {}
        for name, pos in (('Sharp', (-1,0,0)), ('SPH', (1,0,0)), ('Opaque', (0,0,1)), ('Native', (0,0,-1))):
            pixel = location_3d_to_region_2d(region, space.region_3d, Vector(pos))
            x, y = round(region.x+pixel.x), rgb.shape[0]-round(region.y+pixel.y)
            result[name] = float(np.median(rgb[y-2:y+3, x-2:x+3]))
        return result

    def tick():
        try:
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            space = area.spaces.active
            with bpy.context.temp_override(window=window, area=area, region=region):
                step = state['step']
                if step == 0:
                    figure_export.view(bpy.context, cam)
                    space.overlay.show_cursor = False
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                elif step == 1:
                    state['normal'] = capture('normal', region, space)
                    settings.high_precision = True
                elif step == 2:
                    state['float'] = capture('high-precision', region, space)
                    for name in ('Sharp', 'SPH'):
                        check(name+' retains more faint overlapping light', state['float'][name] > state['normal'][name]+5)
                    for name in ('Opaque', 'Native'):
                        check(name+' colour is retained', abs(state['float'][name]-state['normal'][name]) < 3)
                    check('High precision remains enabled without drawing errors', settings.high_precision and
                          all('failed' not in c.status.lower() for c in components))
                    state['buffer_ids'] = {k:id(v) for k,v in precision._targets.items()}
                    settings.high_precision = False
                elif step == 3:
                    again = capture('normal-again', region, space)
                    check('Turning precision off restores the normal particle image', all(
                        abs(again[k]-state['normal'][k]) < 3 for k in again))
                    settings.high_precision = True
                elif step == 4:
                    check('Repeated toggles reuse the float viewport allocation', state['buffer_ids'] ==
                          {k:id(v) for k,v in precision._targets.items()})
                    from viewer import particle_animation
                    captures = []
                    for high in (False, True):
                        settings.high_precision = high
                        with figure_export.capture_state(bpy.context, cam, animation=True):
                            image = particle_animation.capture(bpy.context, cam)
                            try:
                                captures.append(np.asarray(image.pixels[:]))
                            finally:
                                bpy.data.images.remove(image)
                    check('The live precision toggle does not change exported particle colour',
                          np.allclose(captures[0], captures[1], atol=.002))
                    precision.clear()
                    for c in components[:-1]:
                        c.visible = False
                elif step == 5:
                    check('Native-only scenes need no float target', not precision._targets)
                    native = capture('native-only', region, space)
                    check('Native-only display remains visible', native['Native'] > 80)
                    for c in components[:-1]:
                        c.visible = True
                    state['draw'] = precision.draw
                    def fail(_):
                        raise RuntimeError('Deliberate test failure')
                    precision.draw = fail
                elif step == 6:
                    precision.draw = state.pop('draw')
                    check('A float-pass failure falls back to standard drawing', not settings.high_precision and
                          any('Using standard display' in c.status for c in components))
                    check('Float failure preserves valid particle sources/renderers', all(
                        c.loaded and rt.entries[rt.key(c)]['renderer'] is not None for c in components))
                    (OUT/'measurements.json').write_text(json.dumps({k:state[k] for k in ('normal', 'float')}, indent=2))
                    rt.clear()
                    check('Particle lifecycle cleanup releases float resources', not precision._targets)
                    save()
                    bpy.ops.wm.quit_blender()
                    return None
            state['step'] += 1
            return .5
        except Exception:
            if 'draw' in state:
                precision.draw = state.pop('draw')
            save(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=2.)
