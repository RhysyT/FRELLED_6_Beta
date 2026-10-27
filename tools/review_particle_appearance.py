"""Inspect compact appearance rows and measure per-particle alpha/log transfers."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import gpu
import numpy as np
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, runtime

OUT = work_paths.directory('Viewport')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
source = OUT / 'three.txt'
np.savetxt(source, [[-18, 0, 0, 5, 1], [0, 0, 0, 5, 10], [18, 0, 0, 5, 100]],
           header='x y z radius property')
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.name = 'Appearance test'
c.filepath = str(source)
c.size = 5
c.colour = (1, 0, 0)
c.opacity = .6
runtime.setup()
state = {'step': 0, 'samples': {}, 'checks': [], 'read': False}


def check(label, result):
    assert result, label
    state['checks'].append(label)


def readback():
    if not state['read'] or bpy.context.region_data is None:
        return
    region, view = bpy.context.region, bpy.context.region_data
    if region.as_pointer() != state.get('region'):
        return
    vx, vy, _, _ = gpu.state.viewport_get()
    values = []
    for x in (-18, 0, 18):
        xy = location_3d_to_region_2d(region, view, Vector((x, 0, 0)))
        if xy is None:
            return
        pixels = gpu.state.active_framebuffer_get().read_color(vx + int(xy.x) - 2,
                    vy + int(xy.y) - 2, 5, 5, 4, 0, 'FLOAT')
        pixels.dimensions = 100
        rgb = np.asarray(pixels).reshape(25, 4)[:, :3]
        linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
        values.append(linear.mean(axis=0).tolist())
    state['latest'] = values


def capture(name, *, native=False):
    sample = np.asarray(state['latest'])
    path = OUT / f'{name}.png'
    bpy.ops.screen.screenshot(filepath=str(path))
    if native:
        # Eevee's native colour is composited separately from the GPU overlay FBO.
        from PIL import Image
        image = np.asarray(Image.open(path), dtype='f8')[:, :, :3] / 255
        rgb = []
        region, view = bpy.context.region, bpy.context.region_data
        for x in (-18, 0, 18):
            xy = location_3d_to_region_2d(region, view, Vector((x, 0, 0)))
            px = int(region.x + xy.x)
            py = image.shape[0] - 1 - int(region.y + xy.y)
            patch = image[py-2:py+3, px-2:px+3]
            linear = np.where(patch <= .04045, patch / 12.92, ((patch + .055) / 1.055) ** 2.4)
            rgb.append(linear.mean(axis=(0, 1)))
        sample = np.asarray(rgb)
    state['samples'][name] = sample.tolist()
    return sample


def tick():
    try:
        scene = bpy.context.scene
        c = particles.active(scene)
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        state['region'] = region.as_pointer()
        with bpy.context.temp_override(window=window, area=area, region=region):
            step = state['step']
            if '--layout-only' in sys.argv and step:
                if step == 1:
                    c.opacity_source = c.colour_source = 'COLUMN_5'
                    c.opacity_log = c.colour_log = True
                    c.opacity_multiplier = .6
                    c.colour_scheme = 'jet'
                    state['step'] = 2
                    area.tag_redraw()
                    return 1.5
                capture('compact-controls')
                (OUT / 'layout-check.json').write_text(json.dumps({'passed': True, 'layout': 'Opacity, colour, size with aligned Log checkboxes'}))
                bpy.ops.wm.quit_blender()
                return None
            if step == 0:
                bpy.ops.view3d.view_axis(type='FRONT')
                space.region_3d.view_perspective = 'ORTHO'
                space.region_3d.view_location = (-8, 0, 0)
                space.region_3d.view_distance = 85
                space.overlay.show_cursor = space.overlay.show_floor = False
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                state['read'] = True
            elif step == 1:
                capture('custom')
                c.opacity_source = 'COLUMN_5'
                c.opacity_multiplier = .6
            elif step == 2:
                values = capture('gpu-linear-opacity')[:, 0]
                check('GPU column opacity hides the minimum and varies visible particles', values[0] < .001 and 0 < values[1] < values[2] * .3)
                c.opacity_log = True
            elif step == 3:
                values = capture('gpu-log-opacity')[:, 0]
                previous = np.asarray(state['samples']['gpu-linear-opacity'])[:, 0]
                check('GPU opacity log raises the middle value and preserves endpoints', values[1] > previous[1] * 2 and abs(values[2] - previous[2]) < .01)
                c.mode = 'SPH'
            elif step == 4:
                values = capture('sph-log-opacity')[:, 0]
                check('SPH receives variable logarithmic base opacity', values[0] < .001 and 0 < values[1] < values[2])
                c.mode = 'NBODY'
                c.display_method = 'NATIVE'
                c.opacity_log = False
            elif step == 5:
                values = capture('native-linear-opacity', native=True)[:, 0]
                check('Native particles receive varying column opacity', values[0] < .001 and 0 < values[1] < values[2])
                c.opacity_log = True
            elif step == 6:
                values = capture('native-log-opacity', native=True)[:, 0]
                previous = np.asarray(state['samples']['native-linear-opacity'])[:, 0]
                check('Native log opacity brightens the middle particle', values[1] > previous[1] * 1.5)
                c.display_method = 'GPU'
                c.opacity_source = 'CUSTOM'
                c.colour_source = 'COLUMN_5'
                c.colour_scheme = 'GREY'
                c.colour_log = False
            elif step == 7:
                capture('linear-colour')
                c.colour_log = True
            elif step == 8:
                values = capture('log-colour')[:, 0]
                previous = np.asarray(state['samples']['linear-colour'])[:, 0]
                check('Colour log changes the rendered middle colour', values[1] > previous[1] * 2)
                check('Colour log leaves Custom opacity unchanged', np.allclose(rt.entries[rt.key(c)]['data'][:, 7], .6))
                c.opacity_source = 'COLUMN_5'
                c.opacity_multiplier = .6
                c.colour_scheme = 'jet'
            elif step == 9:
                capture('compact-controls')
                state['saved'] = (c.opacity_source, c.opacity_log, c.colour_source, c.colour_log)
                bpy.ops.ed.undo_push(message='Appearance original')
                c.opacity_log = c.colour_log = False
                c.opacity_multiplier = .2
                bpy.ops.ed.undo_push(message='Appearance changed')
                bpy.ops.ed.undo()
            elif step == 10:
                check('Undo restores column selections and independent log flags',
                      (c.opacity_source, c.opacity_log, c.colour_source, c.colour_log) == state['saved'])
                check('Undo restores opacity multiplier', abs(c.opacity_multiplier - .6) < 1e-6)
                (OUT / 'checks.json').write_text(json.dumps({'passed': len(state['checks']),
                    'checks': state['checks'], 'samples': state['samples']}, indent=2))
                print(f'Particle appearance viewport: {len(state["checks"])} checks passed', flush=True)
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        area.tag_redraw()
        return 3. if state['step'] in (5, 6) else 1.5
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        (OUT / 'partial.json').write_text(json.dumps(state, indent=2))
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


def refresh():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    return .1


bpy.types.SpaceView3D.draw_handler_add(readback, (), 'WINDOW', 'POST_PIXEL')
bpy.app.timers.register(refresh, first_interval=.1)
bpy.app.timers.register(tick, first_interval=3.)
