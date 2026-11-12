"""Real viewport SPH profile/depth checks, playback, undo and a practical demo."""
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import gpu
import numpy as np
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Euler, Quaternion, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage21 SPH')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, particle_runtime as rt, particle_render as render, particle_jobs, runtime, saving
viewer.register()
state = {'step': 0, 'checks': [], 'views': [], 'pixels': {}, 'capture': False}
for name in (('reopen-error.txt', 'reopen-check.json') if '--reopen' in sys.argv
             else ('gui-error.txt', 'gui-checks.json', 'pixel-checks.json')):
    (OUT/name).unlink(missing_ok=True)


def check(label, condition):
    if not condition:
        details = dict(statuses=[c.status for c in bpy.context.scene.frelled_particles.components],
                       capture_components=state.get('capture_components'), pixels=state['pixels'])
        raise AssertionError(label + '\n' + json.dumps(details, indent=2))
    state['checks'].append(label)


original_draw = render.QuadRenderer.draw
def checked_draw(self):
    before = (gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get())
    original_draw(self)
    after = (gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get())
    assert before == after, (before, after)
    state['gpu_state_restored'] = True
    if state['capture'] and self.soft and bpy.context.region and bpy.context.region.as_pointer() == state.get('capture_region'):
        if particle_jobs.active is not None:
            return
        region, rv = bpy.context.region, bpy.context.region_data
        centre = location_3d_to_region_2d(region, rv, Vector((0, 0, 0)))
        edge = location_3d_to_region_2d(region, rv, Vector((30, 0, 0)))
        if centre is None or edge is None:
            return  # View matrices may still be settling after a timer edit.
        vx, vy, _, _ = gpu.state.viewport_get()
        left, bottom = int(centre.x)-256, int(centre.y)-1
        pixels = gpu.state.active_framebuffer_get().read_color(vx+left, vy+bottom, 512, 3, 4, 0, 'FLOAT')
        pixels.dimensions = 512*3*4
        state['line'] = np.array(pixels, dtype='f4').reshape(3, 512, 4).mean(axis=0)
        # The normal viewport framebuffer stores display sRGB. Decode it before
        # comparing additive light and opacity against the shader's linear values.
        rgb = state['line'][:, :3]
        state['line'][:, :3] = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
        state['readback'] = 'Display sRGB decoded to linear RGB for numerical checks.'
        state['centre_x'] = float(centre.x)-left
        state['radius_px'] = float(edge.x-centre.x)
        state['capture_components'] = [dict(name=c.name, loaded=c.loaded, count=c.particle_count,
            renderer=type(rt.entries.get(rt.key(c), {}).get('renderer')).__name__)
            for c in bpy.context.scene.frelled_particles.components]
        state['capture'] = False
render.QuadRenderer.draw = checked_draw


def capture():
    state['capture'] = True
    state['capture_deadline'] = time.monotonic() + 30


def sample(fraction=0):
    assert not state['capture'], 'Requested GPU capture did not run.'
    index = int(round(state['centre_x'] + fraction*state['radius_px']-.5))
    return state['line'][index, :3]


def shot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    state['views'].append(name)


def write_source(name, positions):
    path = OUT/name
    np.savetxt(path, np.asarray(positions), header='x y z')
    return str(path)


def tick():
    try:
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        state['capture_region'] = region.as_pointer()
        if particle_jobs.active is not None or state['capture']:
            deadline = state.setdefault('wait_deadline', time.monotonic() + 30)
            capture_deadline = state['capture_deadline'] if state['capture'] else deadline
            if time.monotonic() > min(deadline, capture_deadline):
                raise TimeoutError('Particle loading or viewport capture did not complete within 30 seconds.')
            area.tag_redraw()
            return .1
        state.pop('wait_deadline', None)
        with bpy.context.temp_override(window=window, area=area, region=region):
            scene = bpy.context.scene
            rv = area.spaces.active.region_3d
            c = scene.frelled_particles.components[0] if scene.frelled_particles.components else None
            step = state['step']
            if step == 0:
                scene['frelled_viewer'] = True
                runtime.setup()
                scene.cursor.location = (10000, 10000, 10000)
                bpy.ops.frelled.particle_add()
                c = particles.active(scene)
                c.name = 'Profile test'
                c.mode = 'SPH'
                c.filepath = write_source('point.txt', [(0, 0, 0)])
                c.size = 30
                c.opacity = .25
                c.colour = (1, 0, 0)
                rv.view_location = (0, 0, 0)
                rv.view_rotation = Quaternion((1, 0, 0, 0))
                rv.view_distance = 250
                rv.view_perspective = 'ORTHO'
                capture()
            elif step == 1:
                check('SPH shader compiles and draws without errors', c.loaded and not c.status and rt.entries[rt.key(c)]['renderer'].shader is not None)
                fractions = [0, .25, .5, .75, .9, 1.1]
                values = [float(sample(f)[0]) for f in fractions]
                state['pixels']['profile'] = dict(fractions=fractions, red=values, radius_pixels=state['radius_px'])
                expected = [.25*(1-3*f*f+2*f*f*f) if f < 1 else 0 for f in fractions]
                check('Rendered radial profile matches smoothstep fade', np.allclose(values, expected, atol=.012))
                check('Halo fades monotonically to zero outside its support', all(a > b for a, b in zip(values, values[1:])) and values[-1] < .002)
                state['peak'] = values[0]
                shot('radial-profile')
                c.opacity = .125
                capture()
            elif step == 2:
                value = float(sample()[0])
                state['pixels']['half_opacity_peak'] = value
                check('Halving Base opacity halves the drawn contribution', abs(value/state['peak']-.5) < .025)
                c.opacity = 0
                capture()
            elif step == 3:
                check('Zero Base opacity removes the halo', float(sample().max()) < .002)
                c.opacity = .25
                c.filepath = write_source('overlap.txt', [(0, 0, 0), (0, 0, 0)])
                capture()
            elif step == 4:
                if not state.get('sharp_prepare'):
                    value = float(sample()[0])
                    state['pixels']['overlap_peak'] = value
                    check('Two overlapping halos add their contributions', abs(value/state['peak']-2) < .025)
                    shot('additive-overlap')
                    c.filepath = str(OUT/'point.txt')
                    state['sharp_prepare'] = True
                    return .1
                bpy.ops.frelled.particle_add()
                stars = particles.active(scene)
                stars.name = 'Opaque N-body depth test'
                stars.filepath = write_source('front.txt', [(0, 20, 0)])
                stars.size = 10
                stars.colour = (0, 1, 0)
                capture()
            elif step == 5:
                colour = sample()
                state['pixels']['sharp_foreground_centre'] = colour.tolist()
                check('Fuzzy-first component order still respects opaque GPU particle depth', colour[0] < .002 and colour[1] > .95 and sample(.6)[0] > .05)
                shot('sharp-depth')
                particles.active(scene).display_method = 'NATIVE'
            elif step == 6:
                state['native_waits'] = state.get('native_waits', 0)+1
                if state['native_waits'] < 4:
                    return 2.
                check('Native N-body and SPH draw together without callback errors', not c.status and
                      isinstance(rt.entries[rt.key(particles.active(scene))]['renderer'], render.NativeRenderer))
                shot('native-and-sph')
                bpy.ops.frelled.particle_remove()
                mesh = bpy.data.meshes.new('Stage21 opaque plane')
                mesh.from_pydata([(-10, -10, 20), (10, -10, 20), (10, 10, 20), (-10, 10, 20)], [], [(0, 1, 2, 3)])
                plane = bpy.data.objects.new('Stage21 opaque plane', mesh)
                scene.collection.objects.link(plane)
                mat = bpy.data.materials.new('Stage21 opaque green')
                mat.use_nodes = True
                nodes, links = mat.node_tree.nodes, mat.node_tree.links
                nodes.clear()
                output = nodes.new('ShaderNodeOutputMaterial')
                emission = nodes.new('ShaderNodeEmission')
                emission.inputs['Color'].default_value = (0, 1, 0, 1)
                links.new(emission.outputs[0], output.inputs['Surface'])
                mesh.materials.append(mat)
                capture()
            elif step == 7:
                if not state.get('sequence_prepare'):
                    state['plane_waits'] = state.get('plane_waits', 0)+1
                    if state['plane_waits'] < 3:
                        capture()
                        return 2.
                    colour = sample()
                    state['pixels']['opaque_geometry_centre'] = colour.tolist()
                    # Eevee's opaque colour is composited separately from this
                    # POST_VIEW buffer. Check the rear halo contribution here.
                    check('Opaque Blender geometry removes the rear halo contribution', colour[0] < .003)
                    check('Halo outside the opaque occluder remains visible', sample(.6)[0] > .05)
                    shot('opaque-geometry-depth')
                    plane = bpy.data.objects['Stage21 opaque plane']
                    mesh = plane.data
                    mat = mesh.materials[0]
                    bpy.data.objects.remove(plane, do_unlink=True)
                    bpy.data.meshes.remove(mesh)
                    bpy.data.materials.remove(mat)
                    c.animation_source = 'SEQUENCE'
                    state['sequence_prepare'] = True
                    return .1
                source = work_paths.directory('Stage20 N-body')/'M33 halo sequence/halo_001.txt'
                check('Existing 100-frame fixture loads in SPH mode', bpy.ops.frelled.particle_source(filepath=str(source)) == {'FINISHED'})
                c.name = 'Fuzzy halo'
                c.size_source = 'COLUMN_4'
                c.size_multiplier = 8
                c.opacity = .02
                c.colour = (.25, .65, 1)
                particles.frame_component(scene, c)
                rv.view_rotation = Euler((1.1, 0, .3)).to_quaternion()
                rv.view_distance = 620
                scene.frame_set(1)
            elif step == 8:
                check('10,000 fuzzy particles draw with the shared column controls', c.particle_count == 10000 and not c.status and c.sph_display_method == 'GPU')
                shot('sph-frame001')
                c.colour_source = 'COLUMN_5'
                c.colour_scheme = 'viridis'
                scene.frame_set(100)
            elif step == 9:
                check('SPH sequence reaches frame 100', c.particle_count == 10000 and rt.entries[rt.key(c)]['source'].cached_frame == 100 and not c.status)
                shot('sph-frame100-colour')
                bpy.ops.screen.animation_play()
            elif step == 10:
                check('Real SPH timeline playback runs', bpy.context.screen.is_animation_playing)
                bpy.ops.screen.animation_cancel(restore_frame=False)
                check('Playback refreshed SPH frames without shader errors', not c.status and rt.entries[rt.key(c)]['source'].cached_frame == scene.frame_current)
                state['playback_frame'] = scene.frame_current
                shot('sph-playback')
                bpy.ops.frelled.particle_add()
                stars = particles.active(scene)
                stars.name = 'N-body comparison'
                stars.animation_source = 'SEQUENCE'
                stars.filepath = c.filepath
                stars.display_method = 'NATIVE'
                stars.size_source = 'CUSTOM'
                stars.size = .25
                stars.colour = (.8, .8, 1)
            elif step == 11:
                state['mixed_waits'] = state.get('mixed_waits', 0)+1
                if state['mixed_waits'] < 3:
                    return 2.
                check('Mixed 10,000 native and 10,000 SPH components coexist', all(v.loaded and not v.status for v in scene.frelled_particles.components))
                shot('mixed-components')
                particles.active(scene).visible = False
                scene.frelled_particles.index = 0
                c.opacity = .02
                bpy.ops.ed.undo_push(message='SPH before opacity edit')
                c.opacity = .03
                bpy.ops.ed.undo_push(message='SPH opacity edit')
                bpy.ops.ed.undo()
            elif step == 12:
                check('Undo restores the fuzzy renderer and opacity', c.loaded and c.mode == 'SPH' and np.isclose(c.opacity, .02) and rt.entries[rt.key(c)]['renderer'].soft)
                bpy.ops.ed.redo()
            elif step == 13:
                check('Redo restores the fuzzy renderer and edited opacity', c.loaded and np.isclose(c.opacity, .03) and rt.entries[rt.key(c)]['renderer'].soft)
                c.opacity = .02
                c.colour_source = 'CUSTOM'
                scene.frame_set(1)
                project = OUT/'Demo'/'Fuzzy halo.blend'
                project.parent.mkdir(exist_ok=True)
                check('Practical SPH demo saves with the maintained helper', saving.save_project(str(project)) == {'FINISHED'})
                state['demo'] = str(project)
            elif step == 14:
                shot('sph-demo')
                check('GPU depth/blend state restored after particle draws', state.get('gpu_state_restored', False))
                report = {k: v for k, v in state.items() if k not in {'line', 'capture'}}
                (OUT/'gui-checks.json').write_text(json.dumps(report, indent=2))
                (OUT/'pixel-checks.json').write_text(json.dumps(state['pixels'], indent=2))
                render.QuadRenderer.draw = original_draw
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for a in window.screen.areas:
            a.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        (OUT/'pixel-checks.json').write_text(json.dumps(state['pixels'], indent=2))
        render.QuadRenderer.draw = original_draw
        bpy.ops.wm.quit_blender()
        return None


def reopen():
    try:
        if not state.get('configured'):
            runtime.setup()
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
            state['configured'] = True
            return 2.
        scene = bpy.context.scene
        c, stars = scene.frelled_particles.components
        assert c.loaded and c.mode == 'SPH' and c.particle_count == 10000 and not c.status
        assert rt.entries[rt.key(c)]['renderer'].soft and rt.entries[rt.key(c)]['renderer'].shader is not None
        assert stars.loaded and not stars.visible and rt.entries[rt.key(stars)]['renderer'] is None
        assert (scene.frame_start, scene.frame_end, scene.frame_current) == (1, 100, 1)
        bpy.ops.screen.screenshot(filepath=str(OUT/'demo-reopened.png'))
        (OUT/'reopen-check.json').write_text(json.dumps(dict(passed=True, count=10000, frame=1,
            range=[1, 100], sph=True, native_comparison_hidden=True), indent=2))
    except Exception:
        (OUT/'reopen-error.txt').write_text(traceback.format_exc())
    render.QuadRenderer.draw = original_draw
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(reopen if '--reopen' in sys.argv else tick, first_interval=3.)
