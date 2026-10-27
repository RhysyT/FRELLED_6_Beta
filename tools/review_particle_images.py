"""Actual M33 viewport: default controls, hardware batching, GPU, SPH and Native."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import gpu
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from regression_paths import input_fits
import viewer
from viewer import work_paths, particles, particle_runtime as rt, runtime

OUT = work_paths.directory('Particle image viewport')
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
runtime.setup()
original_limit = gpu.capabilities.max_texture_size_get
# Force three real texture pairs on M33 to exercise batching without larger cubes.
gpu.capabilities.max_texture_size_get = lambda: 2048
state = dict(step=0, checks=[])


def check(label, condition):
    assert condition, label
    state['checks'].append(label)


def capture(name, region):
    path = OUT / f'{name}.png'
    bpy.ops.screen.screenshot(filepath=str(path))
    rgb = np.asarray(Image.open(path).convert('RGB'))
    y = rgb.shape[0] - region.y - region.height
    return rgb[y:y+region.height, region.x:region.x+region.width].copy()


def tick():
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        component = particles.active(scene)
        entry = rt.entries[rt.key(component)]
        check('No particle drawing error at step ' + str(state['step']),
              component.particle_count == 5633920 and 'failed' not in component.status.lower())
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
                capture('defaults', region)
                renderer = entry['renderer']
                check('Full M33 draws across three hardware-limited batches',
                      len(renderer.counts) == 3 and sum(renderer.counts) == component.particle_count)
                component.size = .2
            elif step == 2:
                state['split'] = capture('gpu-small-split', region)
                gpu.capabilities.max_texture_size_get = original_limit
                entry['renderer'].dirty = True
            elif step == 3:
                single = capture('gpu-small', region)
                difference = np.abs(single.astype(int) - state.pop('split').astype(int))
                state['batch_pixel_difference_max'] = int(difference.max())
                check('Split and single texture draws produce the same M33 viewport', difference.max() <= 1)
                check('GPU texture pairs include all M33 particles', sum(entry['renderer'].counts) == 5633920)
                component.mode = 'SPH'
                component.opacity_multiplier = .08
            elif step == 4:
                capture('sph-small', region)
                check('SPH draws all M33 voxels', entry['renderer'].soft and sum(entry['renderer'].counts) == 5633920)
                component.mode = 'NBODY'
                component.display_method = 'NATIVE'
            elif step == 5:
                capture('native-small', region)
                check('Native viewport contains every M33 point', len(entry['renderer'].ob.data.points) == 5633920)
                component.display_method = 'GPU'
                component.opacity_source = component.colour_source = 'CUSTOM'
                component.opacity = .08
                component.colour = (1, .3, .05)
            elif step == 6:
                capture('custom', region)
                check('Image Custom controls remain usable in the viewport',
                      component.opacity_source == component.colour_source == 'CUSTOM')
                (OUT / 'checks.json').write_text(json.dumps(dict(passed=len(state['checks']),
                    checks=state['checks'], batch_pixel_difference_max=state['batch_pixel_difference_max']), indent=2))
                print(f'M33 viewport: {len(state["checks"])} checks passed', flush=True)
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        area.tag_redraw()
        return 5.
    except Exception:
        gpu.capabilities.max_texture_size_get = original_limit
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


def refresh():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    return .2


bpy.app.timers.register(refresh, first_interval=.2)
bpy.app.timers.register(tick, first_interval=3.)
