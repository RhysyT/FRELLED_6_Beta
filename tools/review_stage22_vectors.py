"""Live GPU vector colours, widths, heads, visibility and undo, with screenshots."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import gpu
import numpy as np
from mathutils import Euler, Quaternion

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage22 vectors')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import mapping, regions, runtime, saving, vector_runtime as rt, vector_render, particles, particle_runtime as pr

viewer.unregister()
# Review-only panel isolation, never saved as a change to the maintained GUI.
for name, module in tuple(sys.modules.items()):
    if name.startswith('viewer.') and module:
        for cls in tuple(vars(module).values()):
            if (isinstance(cls, type) and issubclass(cls, bpy.types.Panel)
                    and cls.__name__.startswith('FRELLED_PT_')
                    and getattr(cls, 'bl_category', '') in {'FITS Analysis', 'FITS Display'}
                    and cls not in (mapping.FRELLED_PT_mapping, particles.FRELLED_PT_particles)):
                cls.poll = classmethod(lambda cls, context: False)
viewer.register()
state = dict(step=0, checks=[], pixels={}, shots=[], capture=False)
original_draw = vector_render.GPUVectors.draw
original_update_vectors = pr.update_vectors


def checked_update_vectors(component, entry, rows):
    original_update_vectors(component, entry, rows)
    if state.get('playback'):
        state['played_frames'].append(component.id_data.frame_current)
pr.update_vectors = checked_update_vectors


def check(label, condition):
    assert condition, label
    state['checks'].append(label)


def checked_draw(self, props):
    before = (gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get(), gpu.state.line_width_get())
    original_draw(self, props)
    after = (gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get(), gpu.state.line_width_get())
    assert before == after, (before, after)
    state['restored'] = True
    if state['capture'] and bpy.context.region.as_pointer() == state.get('capture_region'):
        x, y, width, height = gpu.state.viewport_get()
        pixels = gpu.state.active_framebuffer_get().read_color(x, y, width, height, 4, 0, 'FLOAT')
        pixels.dimensions = width*height*4
        rgb = np.asarray(pixels).reshape(height, width, 4)[:, :, :3]
        state['sample'] = dict(red=int(((rgb[:, :, 0] > .5) & (rgb[:, :, 1] < .05) & (rgb[:, :, 2] < .05)).sum()),
                               green=int(((rgb[:, :, 1] > .5) & (rgb[:, :, 0] < .05) & (rgb[:, :, 2] < .05)).sum()))
        state['capture'] = False
vector_render.GPUVectors.draw = checked_draw


def sample(name):
    check(name+' capture ran', not state['capture'])
    state['pixels'][name] = dict(state['sample'])
    return state['sample']


def shot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    state['shots'].append(name)


def tick():
    try:
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        state['capture_region'] = region.as_pointer()
        with bpy.context.temp_override(window=window, area=area, region=region):
            scene = bpy.context.scene
            rv = area.spaces.active.region_3d
            step = state['step']
            a = bpy.data.objects.get('Vector_001')
            if step == 0:
                scene['frelled_viewer'] = True
                runtime.setup()
                scene.frelled.spectral_stretch = 1
                scene.frelled_mapping.product = 'VECTORS'
                project = OUT/'Demo'
                project.mkdir(exist_ok=True)
                scene.frelled_project.directory = str(project)
                for ob in bpy.context.selected_objects:
                    ob.select_set(False)
                a = regions.create(bpy.context, 'Vector_001', 'CUBOID', (0, 0, 0), np.diag([60., 40., 60.]))
                rows = np.array([[-20, 0, -15, 10, 0, 0], [-5, 0, -15, -10, 0, 0],
                                 [10, 0, -15, 0, 0, 10], [20, 0, 0, 0, 0, -10],
                                 [-20, 0, 10, 0, 10, 0], [-5, 0, 10, 0, -10, 0],
                                 [10, 0, 10, 8, 5, 8], [0, 0, 0, 0, 0, 0]])
                source = OUT/'demo-vectors.csv'
                np.savetxt(source, rows, delimiter=',', header='x y z dx dy dz')
                p = a.frelled_vectors
                p.filepath = str(source)
                p.line_colour = (1, 0, 0)
                p.arrow_colour = (0, 1, 0)
                p.thickness = 2
                check('Live Generate dispatch succeeds', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
                area.spaces.active.overlay.show_floor = False
                area.spaces.active.overlay.show_axis_x = False
                area.spaces.active.overlay.show_axis_y = False
                scene.cursor.location = (10000, 10000, 10000)
                rv.view_location = (0, 0, 0)
                rv.view_distance = 115
                rv.view_rotation = Quaternion((1, 0, 0, 0))
                rv.view_perspective = 'ORTHO'
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
                state['capture'] = True
            elif step == 1:
                counts = sample('heads')
                check('GPU shader draws separate shaft and head colours', counts['red'] > 100 and counts['green'] > 50)
                # The native snapshot must contribute no grey anchor points.
                proxy = rt.objects(scene)[0]
                evaluated = proxy.evaluated_get(bpy.context.evaluated_depsgraph_get())
                mesh = evaluated.to_mesh()
                check('Native evaluated vector geometry has no tail points', len(mesh.vertices) == 0)
                evaluated.to_mesh_clear()
                check('GPU state restored after vector draws', state.get('restored', False))
                shot('vectors-heads')
                a.frelled_vectors.arrow_size = 0
                state['capture'] = True
            elif step == 2:
                counts = sample('headless')
                check('Zero arrow size removes green heads while retaining shafts', counts['red'] > 100 and counts['green'] == 0)
                shot('vectors-headless')
                a.frelled_vectors.thickness = 4
                state['capture'] = True
            elif step == 3:
                counts = sample('thick')
                check('Thickness changes rendered shaft width', counts['red'] > 1.6*state['pixels']['headless']['red'])
                a.frelled_vectors.length = .5
                state['capture'] = True
            elif step == 4:
                counts = sample('short')
                check('Length multiplier changes projected line extent', .35 < counts['red']/state['pixels']['thick']['red'] < .65)
                a.frelled_vectors.length = 1
                a.frelled_vectors.thickness = 2
                a.frelled_vectors.arrow_size = 2
                state['capture'] = True
            elif step == 5:
                counts = sample('large-heads')
                check('Arrow size changes head extent independently of shaft width', counts['green'] > 1.6*state['pixels']['heads']['green'])
                shot('vectors-large-heads')
                bpy.ops.ed.undo_push(message='Vectors before deletion')
                bpy.ops.frelled.mapping_placeholder(action='DELETE')
                bpy.ops.ed.undo_push(message='Vectors deleted')
                check('Delete releases the GPU snapshot and textures', not rt.objects(scene) and not rt.entries)
                bpy.ops.ed.undo()
            elif step == 6:
                check('Undo restores the saved snapshot and real GPU renderer', len(rt.objects(scene)) == 1 and bool(rt.entries))
                bpy.ops.ed.redo()
            elif step == 7:
                check('Redo removes the vector snapshot and renderer again', not rt.objects(scene) and not rt.entries)
                bpy.ops.ed.undo()
            elif step == 8:
                a = bpy.data.objects['Vector_001']
                a.frelled_vectors.arrow_size = 1
                scene.frelled.spectral_stretch = 2
                rv.view_rotation = Euler((.9, .2, .4), 'XYZ').to_quaternion()
                rv.view_distance = 190
            elif step == 9:
                check('Orbit and stretch retain a drawable GPU map', bool(rt.entries) and not scene.frelled_mapping.status.startswith('Vector drawing failed'))
                shot('vectors-oblique-stretched')
                check('Practical vector demo saves through maintained helper', saving.save_project(str(OUT/'Demo'/'Vectors.blend')) == {'FINISHED'})
                # This is our own trusted project, matching the maintained launcher.
                bpy.ops.wm.open_mainfile(filepath=str(OUT/'Demo'/'Vectors.blend'), use_scripts=True)
                # Startup can replace the screen. Discard this tick's UI references.
                state['step'] = 10
                return 2.
            elif step == 10:
                check('Reopen rebuilds the GPU renderer from the snapshot', bool(rt.entries) and len(rt.objects(scene)) == 1)
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
            elif step == 11:
                shot('vectors-reopened')
                # Native deletion bypasses the FRELLED remove helper.
                bpy.data.objects.remove(bpy.data.objects['Vector_001'], do_unlink=True)
                bpy.context.view_layer.update()
            elif step == 12:
                check('Native region deletion cleans orphaned maps and GPU resources', not rt.objects(scene) and not rt.entries)
                for ob in bpy.context.selected_objects:
                    ob.select_set(False)
                frames = np.array([[[-20, 0, -12, 12, 0, 3], [0, 0, -10, -10, 0, 0],
                                    [-10, 0, 10, 0, 0, 10], [15, 0, 12, 5, 2, -10]],
                                   [[-15, 0, -10, 6, 0, 8], [5, 0, -5, 0, 0, 12],
                                    [-5, 0, 15, 10, 0, -8], [20, 0, 5, -10, 0, -4]]], dtype=float)
                state['frames'] = frames.tolist()
                source = OUT/'animated-vectors.txt'
                np.savetxt(source, frames.reshape(-1, 6), header='NPARTICLES=4\nx y z dx dy dz')
                bpy.ops.frelled.particle_add()
                c = particles.active(scene)
                c.name = 'Animated particle vectors'
                c.vector_enabled = True
                c.filepath = str(source)
                c.size = .75
                c.colour = (.1, .3, 1)
                c.vector_settings.line_colour = (1, 0, 0)
                c.vector_settings.arrow_colour = (0, 1, 0)
                c.vector_settings.thickness = 2
                scene.frelled.spectral_stretch = 1
                scene.frame_set(1)
                rv.view_rotation = Quaternion((1, 0, 0, 0))
                rv.view_location = (0, 0, 0)
                rv.view_distance = 100
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                state['capture'] = True
            elif step == 13:
                c = particles.active(scene)
                counts = sample('component-vectors')
                check('Component GPU draws arrows alongside real particles', counts['red'] > 100 and counts['green'] > 50 and
                      pr.entries[pr.key(c)]['renderer'].shader is not None and not c.vector_status)
                shot('particle-vectors-frame1')
                scene.frame_set(2)
                state['capture'] = True
            elif step == 14:
                c = particles.active(scene)
                counts = sample('component-frame2')
                check('Timeline changes real GPU vectors and particle anchors', counts['red'] > 100 and counts['green'] > 50 and
                      np.array_equal(pr.entries[pr.key(c)]['vector_data'], np.array(state['frames'][1])[:, [0, 2, 1, 3, 5, 4]]))
                shot('particle-vectors-frame2')
                c.vector_enabled = False
            elif step == 15:
                c = particles.active(scene)
                check('Disabled vector button retains the particle renderer', pr.entries[pr.key(c)]['renderer'] is not None and
                      pr.entries[pr.key(c)]['vector_renderer'] is None)
                shot('particle-vectors-disabled')
                c.vector_enabled = True
                c.visible = False
            elif step == 16:
                c = particles.active(scene)
                check('Component visibility releases both GPU displays', pr.entries[pr.key(c)]['renderer'] is None and
                      pr.entries[pr.key(c)]['vector_renderer'] is None)
                shot('particle-vectors-hidden')
                c.visible = True
                c.display_method = 'NATIVE'
            elif step == 17:
                c = particles.active(scene)
                check('Native N-body particles coexist with drawn component vectors',
                      pr.entries[pr.key(c)]['vector_renderer'].shader is not None and not c.vector_status)
                shot('particle-vectors-native')
                c.mode = 'SPH'
                c.size = 2
            elif step == 18:
                c = particles.active(scene)
                check('SPH halos coexist with drawn component vectors', pr.entries[pr.key(c)]['renderer'].soft and
                      pr.entries[pr.key(c)]['vector_renderer'].shader is not None and not c.status and not c.vector_status)
                shot('particle-vectors-sph')
                bpy.ops.ed.undo_push(message='Component vectors on')
                c.vector_enabled = False
                bpy.ops.ed.undo_push(message='Component vectors off')
                bpy.ops.ed.undo()
            elif step == 19:
                c = particles.active(scene)
                check('Undo restores component vector toggle and real GPU renderer', c.vector_enabled and
                      pr.entries[pr.key(c)]['vector_renderer'].shader is not None)
                bpy.ops.ed.redo()
            elif step == 20:
                c = particles.active(scene)
                check('Redo hides arrows and keeps particle display', not c.vector_enabled and
                      pr.entries[pr.key(c)]['vector_renderer'] is None and pr.entries[pr.key(c)]['renderer'] is not None)
                c.vector_enabled = True
                c.mode = 'NBODY'
                c.display_method = 'GPU'
                c.size = .75
                # Use actual Timeline playback, then stop before saving a reproducible frame.
                scene.render.fps = 2
                scene.frame_set(1)
                state['played_frames'] = []
                state['playback'] = True
                bpy.ops.screen.animation_play()
            elif step == 21:
                c = particles.active(scene)
                check('Timeline playback runs both particle and vector draws without errors',
                      bpy.context.screen.is_animation_playing and pr.entries[pr.key(c)]['vector_renderer'].shader is not None and
                      not c.status and not c.vector_status and set(state['played_frames']) == {1, 2})
                state['playback'] = False
                bpy.ops.screen.animation_cancel(restore_frame=False)
                scene.frame_set(2)
                check('Animated vector demo saves through maintained helper', saving.save_project(str(OUT/'Demo'/'Animated vectors.blend')) == {'FINISHED'})
                bpy.ops.wm.open_mainfile(filepath=str(OUT/'Demo'/'Animated vectors.blend'), use_scripts=True)
                state['step'] = 22
                return 2.
            elif step == 22:
                c = particles.active(scene)
                check('Trusted reopen restores animated vectors and the saved frame', c.vector_enabled and scene.frame_current == 2 and
                      pr.entries[pr.key(c)]['vector_renderer'].shader is not None and not c.vector_status)
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
            elif step == 23:
                shot('particle-vectors-reopened')
                check('Component removal releases particle and vector resources', bpy.ops.frelled.particle_remove() == {'FINISHED'} and not pr.entries)
                state.pop('frames', None)
                (OUT/'gui-checks.json').write_text(json.dumps({k: v for k, v in state.items() if k != 'sample'}, indent=2))
                vector_render.GPUVectors.draw = original_draw
                pr.update_vectors = original_update_vectors
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for item in window.screen.areas:
            item.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        (OUT/'gui-partial.json').write_text(json.dumps(state, indent=2))
        vector_render.GPUVectors.draw = original_draw
        pr.update_vectors = original_update_vectors
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3., persistent=True)
