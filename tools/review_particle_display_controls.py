"""M33 live particle cuts through Display controls, undo and all three styles."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from PIL import Image
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from regression_paths import input_fits
import viewer
from viewer import work_paths, particles, particle_runtime as rt, runtime

OUT = work_paths.directory('Particle display viewport')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.name = 'M33 image'
assert bpy.ops.frelled.particle_source(filepath=str(input_fits('M33.fits'))) == {'FINISHED'}
c.size = .35
c.colour_scheme = 'GREY'
values = rt.entries[rt.key(c)]['source'].data[:, 3]
low, high = [float(v) for v in np.percentile(values, [50, 95])]
maximum = float(values.max())
del values
runtime.setup()
state = dict(step=0, checks=[], measurements={})


def check(label, condition):
    assert condition, label
    state['checks'].append(label)


def capture(name, region, space):
    path = OUT / f'{name}.png'
    bpy.ops.screen.screenshot(filepath=str(path))
    rgb = np.asarray(Image.open(path).convert('RGB')) / 255.
    a = location_3d_to_region_2d(region, space.region_3d, Vector((40, 0, 40)))
    b = location_3d_to_region_2d(region, space.region_3d, Vector((260, 0, 230)))
    x0, x1 = sorted((int(region.x+a.x), int(region.x+b.x)))
    y0, y1 = sorted((rgb.shape[0]-int(region.y+a.y), rgb.shape[0]-int(region.y+b.y)))
    patch = rgb[y0:y1, x0:x1]
    state['measurements'][name] = dict(mean=float(patch.mean()), std=float(patch.std()))
    return patch


def tick():
    try:
        scene = bpy.context.scene
        c = particles.active(scene)
        entry = rt.entries[rt.key(c)]
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        check('M33 count and draw status at step ' + str(state['step']),
              c.particle_count == 5633920 and 'failed' not in c.status.lower())
        with bpy.context.temp_override(window=window, area=area, region=region):
            step = state['step']
            if step == 0:
                bpy.ops.view3d.view_axis(type='FRONT')
                space.region_3d.view_perspective = 'ORTHO'
                space.region_3d.view_location = (150, 40, 135)
                space.region_3d.view_distance = 530
                space.overlay.show_floor = space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.overlay.show_cursor = False
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
            elif step == 1:
                capture('full-range', region, space)
                c.enable_display_controls = True
                c['display_live_low'] = c['display_live_high'] = maximum
            elif step == 2:
                empty = capture('zero-opacity', region, space)
                check('Editing range fields updates GPU particles through the normal UI timer',
                      np.all(entry['data'][:, 7] == 0) and empty.mean() < .001)
                for prefix in ('live', 'colour'):
                    c[f'display_{prefix}_low'], c[f'display_{prefix}_high'] = low, high
                c.opacity_multiplier = .06
                panel = next(r for r in area.regions if r.type == 'UI')
                with bpy.context.temp_override(region=panel):
                    bpy.ops.view2d.scroll_down(page=True)
            elif step == 3:
                state['linear'] = capture('narrowed-ranges', region, space)
                check('Narrow cuts reveal a nonuniform visible M33 map', state['linear'].mean() > .005 and state['linear'].std() > .02)
                bpy.ops.ed.undo_push(message='M33 narrowed ranges')
                c['display_live_high'] = maximum
                bpy.ops.ed.undo_push(message='M33 wider range')
                bpy.ops.ed.undo()
            elif step == 4:
                capture('undo', region, space)
                check('Undo restores enabled ranges and opacity multiplier', c.enable_display_controls and np.allclose(rt.display_bounds(c, 'live'), [low, high]) and abs(c.opacity_multiplier-.06) < 1e-6)
                c.colour_log = True
            elif step == 5:
                logarithmic = capture('log-colour', region, space)
                check('Independent logarithmic colour visibly changes M33', np.mean(np.abs(logarithmic-state['linear'])) > .001)
                c.display_independent_colours = False
                c.mode = 'SPH'
            elif step == 6:
                capture('sph-linked', region, space)
                check('SPH uses the linked saved transfer ranges', entry['renderer'].soft and rt.display_bounds(c, 'colour') == rt.display_bounds(c, 'live'))
                c.mode = 'NBODY'
                c.display_method = 'NATIVE'
            elif step == 7:
                native = capture('native-ranges', region, space)
                check('Native displays M33 with narrowed ranges', len(entry['renderer'].ob.data.points) == 5633920 and native.std() > .01)
                c.display_method = 'GPU'
                c.enable_display_controls = False
            elif step == 8:
                capture('disabled', region, space)
                check('Disabling returns Display controls to FITS', particles.display_target(scene) is None)
                (OUT / 'checks.json').write_text(json.dumps(dict(passed=len(state['checks']),
                    checks=state['checks'], measurements=state['measurements'], m33_cuts=[low, high]), indent=2))
                print(f'Particle display viewport: {len(state["checks"])} checks passed', flush=True)
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        area.tag_redraw()
        return 4.
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3.)
