"""Isolated live A/B particle-precision experiment; never installed in the viewer.

Bundled Python: --launch [saved.blend] opens the interactive experiment.
Blender: --python this_file -- --benchmark --quit writes a bounded comparison.
"""
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO/'FRELLED 6'))


def launch():
    import os
    import subprocess
    import tempfile
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location('preview_work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
    paths = module_from_spec(spec)
    spec.loader.exec_module(paths)
    environment = os.environ.copy()
    environment['FRELLED_WORK_DIR'] = str(Path(tempfile.gettempdir())/'FRELLED-particle-precision')
    os.environ['FRELLED_WORK_DIR'] = environment['FRELLED_WORK_DIR']
    config = paths.directory('config')
    environment['BLENDER_USER_CONFIG'] = str(config)
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    binary = Path(environment.get('FRELLED_BLENDER', REPO.parent/'blender-5.2.1-windows-x64/blender.exe'))
    args = sys.argv[sys.argv.index('--launch')+1:]
    blend = Path(args[0]) if args else REPO.parent/'User Stuff/PAT 2/PAT2.blend'
    if not binary.is_file() or not blend.is_file():
        raise FileNotFoundError('The development Blender or requested saved viewer was not found.')
    if not (config/'userpref.blend').is_file():
        setup = ("import bpy; from pathlib import Path; "
                 f"assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path({str(config)!r}); "
                 "bpy.context.preferences.use_preferences_save=False; "
                 "bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()")
        subprocess.run([str(binary), '--background', '--factory-startup', '--disable-autoexec',
                        '--python-exit-code', '1', '--python-expr', setup], env=environment, check=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    command = [str(binary), '--enable-autoexec', str(blend), '--python', str(Path(__file__))]
    if args[1:]:
        command.extend(['--', *args[1:]])
    if '--benchmark' in args[1:]:
        subprocess.run(command, env=environment, check=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    else:
        subprocess.Popen(command, env=environment,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


if '--launch' in sys.argv:
    launch()
    raise SystemExit

import json
import statistics
import time
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
import viewer
from viewer import particle_runtime as rt, particle_render, particle_clipping, work_paths

OUT = work_paths.directory('Particle precision preview')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
exec(compile((REPO/'FRELLED 6/viewer/launch_keymap.py').read_text(), 'launch_keymap.py', 'exec'))
buffers = {}
error = ''
compositor = None
quad = None
keymaps = []


def redraw(self=None, context=None):
    rt.redraw()


def composite_shader():
    info = gpu.types.GPUShaderCreateInfo()
    interface = gpu.types.GPUStageInterfaceInfo('precision_preview_uv')
    interface.smooth('VEC2', 'uv')
    info.vertex_in(0, 'VEC2', 'pos')
    info.vertex_out(interface)
    info.sampler(0, 'FLOAT_2D', 'image')
    info.fragment_out(0, 'VEC4', 'fragColor')
    info.vertex_source('void main() { uv=pos*0.5+0.5; gl_Position=vec4(pos,0.0,1.0); }')
    # The viewport overlay target performs sRGB encoding on write. Keep this
    # output linear, just like the existing custom particle shader.
    info.fragment_source('void main() { fragColor=texture(image,uv); }')
    return gpu.shader.create_from_info(info)


def target(width, height):
    key = bpy.context.region.as_pointer()
    existing = buffers.get(key)
    if existing is None or existing[0] != (width, height):
        color = gpu.types.GPUTexture((width, height), format='RGBA16F')
        depth = gpu.types.GPUTexture((width, height), format='DEPTH_COMPONENT24')
        framebuffer = gpu.types.GPUFrameBuffer(color_slots=(color,), depth_slot=depth)
        existing = buffers[key] = ((width, height), color, depth, framebuffer)
    return existing[1], existing[3]


def draw_float(scene):
    global compositor, quad
    view = bpy.context.region_data
    if particle_clipping.update_view(scene, bpy.context.space_data):
        bpy.context.area.tag_redraw()
    renderers = []
    for c in sorted(scene.frelled_particles.components, key=lambda c: c.mode == 'SPH'):
        entry = rt.entries.get(rt.key(c))
        renderer = entry.get('renderer') if entry and c.visible else None
        if isinstance(renderer, particle_render.QuadRenderer):
            renderers.append(renderer)
    if not renderers:
        rt.draw()
        return
    viewport = gpu.state.viewport_get()
    scissor = gpu.state.scissor_get()
    depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
    if compositor is None:
        compositor = composite_shader()
        quad = batch_for_shader(compositor, 'TRIS', {'pos': ((-1,-1), (1,-1), (1,1), (-1,1))},
                                indices=((0,1,2),(0,2,3)))
    color, framebuffer = target(viewport[2], viewport[3])
    try:
        first = True
        # Keep normal sharp-over and SPH-additive compositing separate. Reuse
        # the same float colour/depth allocation and retain sharp particle depth.
        for soft in (False, True):
            group = [r for r in renderers if r.soft == soft]
            if not group:
                continue
            with framebuffer.bind():
                gpu.state.viewport_set(0, 0, viewport[2], viewport[3])
                gpu.state.scissor_set(0, 0, viewport[2], viewport[3])
                gpu.state.depth_mask_set(True)
                if first:
                    framebuffer.clear(color=(0,0,0,0), depth=1.)
                else:
                    framebuffer.clear(color=(0,0,0,0))
                for renderer in group:
                    renderer.draw(view=view.view_matrix, projection=view.perspective_matrix)
            gpu.state.viewport_set(*viewport)
            gpu.state.scissor_set(*scissor)
            gpu.state.depth_test_set('NONE')
            gpu.state.depth_mask_set(False)
            gpu.state.blend_set('ADDITIVE_PREMULT' if soft else 'ALPHA_PREMULT')
            compositor.bind()
            compositor.uniform_sampler('image', color)
            quad.draw(compositor)
            first = False
        # Vectors retain their existing draw path.
        for c in scene.frelled_particles.components:
            entry = rt.entries.get(rt.key(c))
            renderer = entry.get('vector_renderer') if entry and c.visible and c.vector_enabled else None
            if renderer:
                renderer.draw(c.vector_settings)
    finally:
        gpu.state.viewport_set(*viewport)
        gpu.state.scissor_set(*scissor)
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(mask)
        gpu.state.blend_set(blend)


def draw():
    global error
    scene = bpy.context.scene
    if not scene or bpy.context.region_data is None:
        return
    if not bpy.context.window_manager.frelled_precision_preview:
        rt.draw()
        return
    try:
        draw_float(scene)
    except Exception as exc:
        error = str(exc)
        print('PARTICLE PRECISION PREVIEW:', error, flush=True)
        bpy.context.window_manager.frelled_precision_preview = False
        rt.draw()


class FRELLED_OT_precision_toggle(bpy.types.Operator):
    bl_idname = 'frelled.precision_preview_toggle'
    bl_label = 'Toggle particle precision experiment'
    def execute(self, context):
        context.window_manager.frelled_precision_preview = not context.window_manager.frelled_precision_preview
        redraw()
        return {'FINISHED'}


class FRELLED_PT_precision_preview(bpy.types.Panel):
    bl_label = 'Particle precision experiment'
    bl_space_type, bl_region_type, bl_category = 'VIEW_3D', 'UI', 'Precision test'
    def draw(self, context):
        col = self.layout.column()
        col.prop(context.window_manager, 'frelled_precision_preview', text='Float particle buffer')
        col.label(text='Applies to sharp GPU and SPH particles.')
        col.label(text='F8 switches between normal and float.')
        col.label(text='Session-only experiment. Normal viewer unchanged.')
        col.separator()
        col.label(text='Particle-only comparison: native scene')
        col.label(text='depth is not copied into the float pass.')
        col.label(text='Export appearance is not guaranteed to match.')
        if error:
            col.label(text=error, icon='ERROR')


bpy.types.WindowManager.frelled_precision_preview = bpy.props.BoolProperty(default=False, update=redraw)
for cls in (FRELLED_OT_precision_toggle, FRELLED_PT_precision_preview):
    bpy.utils.register_class(cls)
config = bpy.context.window_manager.keyconfigs.addon
if config:
    km = config.keymaps.new(name='3D View', space_type='VIEW_3D')
    keymaps.append((km, km.keymap_items.new('frelled.precision_preview_toggle', 'F8', 'PRESS')))
if rt.handle is not None:
    bpy.types.SpaceView3D.draw_handler_remove(rt.handle, 'WINDOW')
rt.handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')


def ready():
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    try:
        next(r for r in area.regions if r.type == 'UI').active_panel_category = 'Precision test'
    except (AttributeError, RuntimeError):
        pass
    if '--benchmark' in sys.argv:
        bpy.context.preferences.view.show_tooltips = False
        if '--radius-factor' in sys.argv:
            factor = float(sys.argv[sys.argv.index('--radius-factor')+1])
            if not factor > 0:
                raise ValueError('Radius factor must be positive.')
            for c in window.scene.frelled_particles.components:
                if c.size_source == 'CUSTOM':
                    c.size *= factor
                else:
                    c.size_multiplier *= factor
        if '--camera' in sys.argv and window.scene.camera:
            from viewer import figure_export
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                figure_export.view(bpy.context, window.scene.camera)
        benchmark(window, area)
    return None


def benchmark(window, area):
    from PIL import Image
    import numpy as np
    region = next(r for r in area.regions if r.type == 'WINDOW')
    result = dict(file=bpy.data.filepath, samples=[], error=None, viewport=(region.width, region.height),
                  view=area.spaces.active.region_3d.view_perspective,
                  components=[dict(name=c.name, mode=c.mode, count=c.particle_count,
                                   size_multiplier=c.size_multiplier, opacity_multiplier=c.opacity_multiplier)
                              for c in window.scene.frelled_particles.components])
    try:
        for mode in (False, True, False, True):
            window_manager = bpy.context.window_manager
            window_manager.frelled_precision_preview = mode
            times = []
            for i in range(23):
                with bpy.context.temp_override(window=window, area=area, region=region):
                    started = time.perf_counter()
                    bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
                    elapsed = time.perf_counter()-started
                if i >= 3:
                    times.append(elapsed)
            with bpy.context.temp_override(window=window, area=area, region=region):
                path = OUT/('float.png' if mode else 'normal.png')
                bpy.ops.screen.screenshot(filepath=str(path))
            result['samples'].append(dict(float=mode, median_seconds=statistics.median(times), seconds=times))
        normal, floating = [np.array(Image.open(OUT/name).convert('RGB'), dtype=float)
                            for name in ('normal.png', 'float.png')]
        h = normal.shape[0]
        # Full final-window screenshot pixels, not the uncomposited overlay target.
        # Exclude both sidebars from the comparison of the particle image.
        x, y, w, height = region.x, region.y, region.width, region.height
        for sidebar in area.regions:
            if sidebar.width <= 1:
                continue
            if sidebar.type == 'UI' and area.spaces.active.show_region_ui and sidebar.alignment == 'LEFT':
                right = sidebar.x+sidebar.width
                w -= max(0, right-x)
                x = max(x, right)
            if sidebar.type == 'TOOLS' and area.spaces.active.show_region_toolbar and sidebar.alignment == 'RIGHT':
                w = min(w, sidebar.x-x)
        a, b = [im[h-y-height:h-y, x:x+w] for im in (normal, floating)]
        result['final_view_difference'] = dict(mean_absolute=float(np.abs(a-b).mean()),
            normal_mean=float(a.mean()), float_mean=float(b.mean()))
        if error:
            raise RuntimeError(error)
    except Exception as exc:
        result['error'] = str(exc)
        raise
    finally:
        (OUT/'benchmark.json').write_text(json.dumps(result, indent=2))
        print('PARTICLE_PRECISION_BENCHMARK', json.dumps({k:v for k,v in result.items() if k != 'samples'}), flush=True)
        if '--quit' in sys.argv:
            bpy.ops.wm.quit_blender()


bpy.app.timers.register(ready, first_interval=2.)


@bpy.app.handlers.persistent
def before_load(_):
    buffers.clear()


bpy.app.handlers.load_pre.append(before_load)
