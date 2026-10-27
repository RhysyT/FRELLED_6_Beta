"""Compare old/far-only/adaptive clipping through actual particle GPU readback."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import gpu
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime, particle_render, particle_clipping, runtime

OUT = work_paths.directory('Viewport')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
scene.frelled['spectral_stretch'] = 1.

# An evenly populated volume at the full GADGET boundary-component scale.
axis = np.linspace(5000, 59000, 12)
xyz = np.asarray(np.meshgrid(axis, axis, axis)).reshape(3, -1).T
source = OUT / 'volume.txt'
np.savetxt(source, xyz)
bpy.ops.frelled.particle_add()
component = particles.active(scene)
component.name = 'Large simulation volume'
component.filepath = str(source)
component.size = 180
component.opacity = .15
component.colour = (1, 0, 0)
runtime.setup()

original_update = particle_clipping.update_view
original_draw = particle_render.QuadRenderer.draw
state = {'step': 0, 'measure': False, 'captures': {}, 'checks': []}


def controlled_update(scene, space):
    return original_update(scene, space) if state.get('automatic') else False


particle_clipping.update_view = controlled_update


def checked_draw(self):
    original_draw(self)
    if state['measure'] and bpy.context.region.as_pointer() == state.get('region'):
        x, y, width, height = gpu.state.viewport_get()
        pixels = gpu.state.active_framebuffer_get().read_color(x, y, width, height, 4, 0, 'FLOAT')
        pixels.dimensions = width * height * 4
        rgb = np.asarray(pixels).reshape(height, width, 4)[:, :, :3]
        threshold = state.get('threshold', .01)
        state['sample'] = {'red_pixels': int(((rgb[:, :, 0] > threshold) &
                                             (rgb[:, :, 0] > rgb[:, :, 1] * 2 + threshold * .5)).sum()),
                           'red_sum': float(rgb[:, :, 0].sum())}


particle_render.QuadRenderer.draw = checked_draw


def capture(name, space):
    sample = dict(state['sample'], near=space.clip_start, far=space.clip_end)
    state['captures'][name] = sample
    bpy.ops.screen.screenshot(filepath=str(OUT / f'{name}.png'))


def tick():
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        state['region'] = region.as_pointer()
        with bpy.context.temp_override(window=window, area=area, region=region):
            step = state['step']
            if step == 0:
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                space.region_3d.view_location = (32000, 32000, 32000)
                space.region_3d.view_distance = 110000
                space.region_3d.view_rotation = Euler((1.1, .25, .6)).to_quaternion()
                space.region_3d.view_perspective = 'PERSP'
                space.clip_start, space.clip_end = .001, 10000
                state['measure'] = True
            elif step == 1:
                capture('old-range', space)
                space.clip_start, space.clip_end = .001, 800000
                state['measure'] = True
            elif step == 2:
                capture('far-only', space)
                state['automatic'] = True
                state['measure'] = True
            elif step == 3:
                capture('adaptive-perspective', space)
                reference = state['captures']['adaptive-perspective']['red_pixels']
                assert reference > 1000, state
                assert reference > state['captures']['old-range']['red_pixels'] * 2, state
                state['checks'].append('Adaptive clipping restores the large volume in perspective')
                space.region_3d.view_perspective = 'ORTHO'
                state['measure'] = True
            elif step == 4:
                capture('adaptive-orthographic', space)
                assert state['sample']['red_pixels'] > 1000
                state['checks'].append('Full-volume orthographic view remains visible')
                space.region_3d.view_perspective = 'PERSP'
                bpy.ops.view3d.view_orbit(type='ORBITRIGHT', angle=.6)
                bpy.ops.view3d.view_orbit(type='ORBITUP', angle=.4)
                state['measure'] = True
            elif step == 5:
                capture('adaptive-orbit', space)
                assert state['sample']['red_pixels'] > 1000
                state['checks'].append('Oblique orbit preserves the volume')
                # Exercise the actual million-row gas file at Rhys's settings.
                gas = REPO.parent / 'User Stuff/ParticleTests/GADGET Simulation/GadgetDiskGalaxy/FRELLED/gas_200.fits'
                component.filepath = str(gas)
                component.mode = 'SPH'
                component.size, component.opacity = 10, .01
                particles.frame_component(scene, component)
                state['measure'] = True
            elif step == 6:
                capture('gadget-gas', space)
                assert component.loaded and component.particle_count == 1000000
                assert state['sample']['red_pixels'] > 1000
                state['checks'].append('GADGET gas is visible at size 10 and opacity .01')
                bpy.ops.view3d.view_orbit(type='ORBITRIGHT', angle=.45)
                state['measure'] = True
            elif step == 7:
                capture('gadget-gas-orbit', space)
                assert state['sample']['red_pixels'] > 1000
                state['checks'].append('GADGET gas remains visible after orbit')
                entry = particle_runtime.entries[particle_runtime.key(component)]
                peak = int(np.argmax(entry['source'].data[:, 7]))
                space.region_3d.view_location = entry['data'][peak, :3]
                space.region_3d.view_distance = 10
                state['threshold'] = .0001
                state['measure'] = True
            elif step == 8:
                capture('gadget-close', space)
                assert state['sample']['red_pixels'] > 1000
                assert space.clip_start <= .1 * 1.001
                state['checks'].append('Close inspection retains visible gas and a small near plane')
                # Add the large, coarse boundary component and frame the full box.
                bpy.ops.frelled.particle_add()
                boundary = particles.active(scene)
                boundary.filepath = str(REPO.parent / 'User Stuff/ParticleTests/GADGET Simulation/GadgetDiskGalaxy/FRELLED/collisionless_type2_200.fits')
                boundary.size, boundary.opacity = 10, .01
                boundary.colour = (1, 0, 0)
                particles.frame_component(scene, boundary)
                state['threshold'] = .01
                state['measure'] = True
            elif step == 9:
                capture('gas-and-boundary', space)
                assert particles.active(scene).particle_count == 1000000
                assert state['sample']['red_pixels'] > 1000
                assert space.clip_end > 100000
                state['checks'].append('Gas and the million-particle coarse boundary component coexist at full extent')
                (OUT / 'checks.json').write_text(json.dumps({'passed': len(state['checks']),
                     'checks': state['checks'], 'captures': state['captures']}, indent=2))
                print(json.dumps(state['captures']), flush=True)
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for a in window.screen.areas:
            a.tag_redraw()
        return 1.5
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        (OUT / 'partial.json').write_text(json.dumps({k:v for k,v in state.items() if k != 'sample'}, indent=2))
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3.)


def refresh():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    return .1


bpy.app.timers.register(refresh, first_interval=.1)
