"""Standalone diagnostic controller. Runs only in the supplied probe blend.

No FRELLED imports, automatic motion, preference saves or science-file writes.
Source is also embedded verbatim in the generated blend for manual startup.
"""
import datetime
import json
import math
from pathlib import Path
import platform
import statistics
import time

import bpy
from bpy.app.handlers import persistent
from mathutils import Quaternion, Vector

KEY = '_frelled_transparency_path_probe'
VERSION = '1.0'
MARKER = 'frelled_transparency_probe'
COLOUR = (0.25, 0.65, 1.0)
ALPHA = 0.02
COUNTS = ('0', '40', '80', '160', '300')
_handle = None
_shader = _composite = _quad = _offscreen = None
_batches = {}
_size = None
_trial = None
_results = []
_error = ''
_draws = 0
_sidebar_attempts = 0


def points(count):
    # One fixed orientation and full extent for every count. No projection switch.
    return [(x, -150 + 300 * (i + .5) / count, z)
            for i in range(count) for x, z in
            ((-150, -135), (150, -135), (150, 135), (-150, 135))]


def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'
    mat.use_transparency_overlap = True
    mat.use_backface_culling = mat.use_transparent_shadow = False
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*COLOUR, 1)
    mix = nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = ALPHA
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    mat.diffuse_color = (*COLOUR, ALPHA)
    return mat


def views():
    for window in bpy.context.window_manager.windows:
        if window.scene.get(MARKER) == VERSION:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    yield window, area


def apply(self=None, context=None):
    global _error
    _error = ''
    for window, area in views():
        scene = window.scene
        p = scene.transparency_probe
        scene.eevee.taa_samples = int(p.samples)
        scene.render.preview_pixel_size = p.pixels
        for ob in scene.objects:
            if ob.get('probe_mode'):
                visible = (not p.paused and ob['probe_mode'] == p.mode
                           and ob['probe_count'] == int(p.count))
                ob.hide_set(not visible, view_layer=window.view_layer)
                ob.hide_render = not visible
        area.spaces.active.shading.type = 'SOLID' if p.mode == 'C' or p.paused else 'MATERIAL'
        area.tag_redraw()


def reset_view():
    for _, area in views():
        rv = area.spaces.active.region_3d
        rv.view_rotation = Vector((1.2, -1.5, 1.0)).to_track_quat('Z', 'Y')
        rv.view_location = (0, 0, 0)
        rv.view_distance = 750
        rv.view_perspective = 'ORTHO'
        area.tag_redraw()


def ensure_gpu(count):
    global _shader, _composite, _quad
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _shader is None:
        info = gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0, 'VEC3', 'position')
        info.push_constant('MAT4', 'viewProjection')
        info.push_constant('VEC4', 'colour')
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.vertex_source('void main(){gl_Position=viewProjection*vec4(position,1.0);}')
        info.fragment_source('void main(){fragColor=colour;}')
        _shader = gpu.shader.create_from_info(info)
        info = gpu.types.GPUShaderCreateInfo()
        interface = gpu.types.GPUStageInterfaceInfo('probe_uv')
        interface.smooth('VEC2', 'uv')
        info.vertex_in(0, 'VEC2', 'position')
        info.vertex_out(interface)
        info.sampler(0, 'FLOAT_2D', 'image')
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.vertex_source('void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}')
        # POST_VIEW is before Blender's final viewport display conversion.
        info.fragment_source('void main(){fragColor=vec4(texture(image,uv).rgb,1);}')
        _composite = gpu.shader.create_from_info(info)
        _quad = batch_for_shader(_composite, 'TRIS',
            {'position': ((-1,-1),(1,-1),(1,1),(-1,1))}, indices=((0,1,2),(0,2,3)))
    if count and count not in _batches:
        # Both orders are explicit. Uniform colour/alpha itself is order invariant.
        _batches[count] = tuple(batch_for_shader(_shader, 'TRIS',
            {'position': points(count)}, indices=[t for i in order for t in
                ((4*i,4*i+1,4*i+2),(4*i,4*i+2,4*i+3))])
            for order in (range(count), reversed(range(count))))


def direct_draw(context):
    global _offscreen, _size
    import gpu
    p = context.scene.transparency_probe
    count = int(p.count)
    ensure_gpu(count)
    width, height = context.region.width, context.region.height
    size = (max(1, math.ceil(width/int(p.pixels))), max(1, math.ceil(height/int(p.pixels))))
    if size != _size:
        if _offscreen:
            _offscreen.free()
        _offscreen = gpu.types.GPUOffScreen(*size, format='RGBA16F')
        _offscreen.texture_color.filter_mode(False)
        _size = size
    depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
    viewport = gpu.state.viewport_get()
    try:
        gpu.state.depth_test_set('NONE')
        gpu.state.depth_mask_set(False)
        with _offscreen.bind():
            gpu.state.viewport_set(0, 0, *size)
            gpu.state.active_framebuffer_get().clear(color=(0,0,0,1))
            gpu.state.blend_set('ALPHA')
            if count:
                _shader.bind()
                _shader.uniform_float('viewProjection', context.region_data.perspective_matrix)
                _shader.uniform_float('colour', (*COLOUR, ALPHA))
                direction = context.region_data.view_rotation @ Vector((0,0,1))
                _batches[count][int(direction.y < 0)].draw(_shader)
        gpu.state.viewport_set(*viewport)
        gpu.state.blend_set('NONE')
        _composite.bind()
        _composite.uniform_sampler('image', _offscreen.texture_color)
        _quad.draw(_composite)
    finally:
        gpu.state.viewport_set(*viewport)
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(mask)
        gpu.state.blend_set(blend)


def snapshot(context):
    import gpu
    p = context.scene.transparency_probe
    rv = context.space_data.region_3d
    region = next(r for r in context.area.regions if r.type == 'WINDOW')
    return dict(mode=p.mode, planes=int(p.count), pixel_size=int(p.pixels),
        eevee_samples=int(p.samples), paused=p.paused,
        shading=context.space_data.shading.type,
        viewport_pixels=[region.width, region.height],
        view_rotation=list(rv.view_rotation), view_location=list(rv.view_location),
        view_distance=rv.view_distance, perspective=rv.view_perspective,
        gpu=dict(renderer=gpu.platform.renderer_get(), vendor=gpu.platform.vendor_get(),
                 version=gpu.platform.version_get(), backend=gpu.platform.backend_type_get()),
        blender=bpy.app.version_string, build_hash=bpy.app.build_hash.decode(),
        platform=platform.platform(), probe_version=VERSION)


def draw():
    global _error, _draws
    context = bpy.context
    if not context.scene or context.scene.get(MARKER) != VERSION or not context.region_data:
        return
    p = context.scene.transparency_probe
    try:
        if p.mode == 'C' and not p.paused and not _error:
            direct_draw(context)
            _draws += 1
        if _trial and _trial.get('pending') and context.area.as_pointer() == _trial['area'].as_pointer():
            import gpu
            # Forces work preceding this callback to finish, including our pass.
            # Blender's later viewport composition/presentation is not measured.
            gpu.state.active_framebuffer_get().read_color(0, 0, 1, 1, 4, 0, 'UBYTE')
            elapsed = (time.perf_counter() - _trial.pop('pending')) * 1000
            _trial['times'].append(elapsed)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        _error = str(exc)
        finish_trial('Drawing failed: ' + str(exc))


def finish_trial(reason='completed'):
    global _trial
    if not _trial:
        return
    trial, _trial = _trial, None
    area = trial['area']
    try:
        area.spaces.active.region_3d.view_rotation = trial['rotation']
        area.tag_redraw()
    except ReferenceError:
        pass
    times = trial['times'][2:]
    _results.append(dict(settings=trial['settings'], reason=reason,
        warmup_ms=trial['times'][:2], draw_callback_ms=times,
        median_ms=statistics.median(times) if times else None,
        maximum_ms=max(times) if times else None))


def sample_tick():
    if not _trial:
        return None
    if _trial.get('pending'):
        if time.perf_counter()-_trial['pending'] > 5:
            finish_trial('Stopped after a redraw timeout')
            return None
        return .1
    if _trial['times'] and _trial['times'][-1] > 1000:
        finish_trial('Stopped after a redraw took over one second')
        return None
    if len(_trial['times']) >= 8:
        finish_trial()
        return None
    area = _trial['area']
    rv = area.spaces.active.region_3d
    angle = math.radians(.8 * (len(_trial['times'])+1))
    rv.view_rotation = Quaternion((0,0,1), angle) @ _trial['rotation']
    _trial['pending'] = time.perf_counter()
    area.tag_redraw()
    return .25


class ProbeSettings(bpy.types.PropertyGroup):
    mode: bpy.props.EnumProperty(name='Drawing method', items=[
        ('A', 'A: Eevee, separate materials', 'One minimal material per plane'),
        ('B', 'B: Eevee, shared material', 'One minimal material for the whole stack'),
        ('C', 'C: Direct GPU', 'Draw the same planes without Eevee, then display the result')],
        default='A', update=apply)
    count: bpy.props.EnumProperty(name='Planes', items=[(s, s, 'Empty display baseline' if s=='0' else s+' overlapping planes') for s in COUNTS], default='80', update=apply)
    pixels: bpy.props.EnumProperty(name='Viewport pixel size', items=[(s,s,s+' screen pixels along each side') for s in ('1','2','4')], default='1', update=apply)
    samples: bpy.props.EnumProperty(name='Eevee samples', items=[
        ('1','1','One sample, without continuous refinement'),
        ('16','16','Up to sixteen samples for a stationary view'),
        ('0','Unlimited (FRELLED default)','Zero in Blender means unlimited sampling')], default='1', update=apply)
    paused: bpy.props.BoolProperty(name='Pause drawing', default=False, update=apply)
    notes: bpy.props.StringProperty(name='Notes', description='Optional observation included in the saved report')


class PROBE_OT_reset(bpy.types.Operator):
    bl_idname = 'transparency_probe.reset_view'
    bl_label = 'Reset view'
    bl_description = 'Restore the same initial framing and orientation for all methods'
    def execute(self, context):
        reset_view()
        return {'FINISHED'}


class PROBE_OT_pause(bpy.types.Operator):
    bl_idname = 'transparency_probe.pause'
    bl_label = 'Pause drawing'
    bl_description = 'Stop the short sample and hide the stack'
    def execute(self, context):
        finish_trial('Cancelled')
        context.scene.transparency_probe.paused = not context.scene.transparency_probe.paused
        return {'FINISHED'}


class PROBE_OT_sample(bpy.types.Operator):
    bl_idname = 'transparency_probe.sample'
    bl_label = 'Record short sample'
    bl_description = 'Measure eight small view changes (two warm-ups and six recorded drawing samples). Includes scheduling and GPU readback, excludes final presentation. Not FPS'
    def execute(self, context):
        global _trial
        if _trial or context.scene.transparency_probe.paused or _error:
            return {'CANCELLED'}
        _trial = dict(area=context.area, rotation=context.space_data.region_3d.view_rotation.copy(),
                      settings=snapshot(context), times=[])
        if not bpy.app.timers.is_registered(sample_tick):
            bpy.app.timers.register(sample_tick, first_interval=.25)
        return {'FINISHED'}


class PROBE_OT_save(bpy.types.Operator):
    bl_idname = 'transparency_probe.save_report'
    bl_label = 'Save report'
    bl_description = 'Save hardware, view settings, notes and any short samples as a JSON file'
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    def invoke(self, context, event):
        self._snapshot = snapshot(context)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        self.filepath = str(Path(bpy.data.filepath).parent / ('probe-results-'+stamp+'.json'))
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self, context):
        current = getattr(self, '_snapshot', None)
        if current is None and context.area and context.area.type == 'VIEW_3D':
            current = snapshot(context)
        report = dict(current=current, notes=context.scene.transparency_probe.notes,
            timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), samples=_results,
            error=_error, protocol='Eight requested small view changes, two warm-ups, six measured. '
            'Request-to-POST_VIEW-callback wall time with one-pixel synchronous readback. '
            'Includes event scheduling and preceding GPU work, excludes later viewport '
            'composition/presentation. Not GPU-only timing or mouse-input FPS.')
        try:
            with Path(self.filepath).open('x', encoding='utf-8') as stream:
                json.dump(report, stream, indent=2)
                stream.write('\n')
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Probe report saved')
        return {'FINISHED'}


class PROBE_PT_panel(bpy.types.Panel):
    bl_label = 'Transparent stack comparison'
    bl_idname = 'PROBE_PT_transparency'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Probe'
    @classmethod
    def poll(cls, context):
        return context.scene.get(MARKER) == VERSION and hasattr(context.scene, 'transparency_probe')
    def draw(self, context):
        layout = self.layout
        p = context.scene.transparency_probe
        controls = layout.column()
        controls.enabled = _trial is None
        controls.prop(p, 'mode', text='')
        controls.label(text='Planes')
        controls.row().prop(p, 'count', expand=True)
        controls.label(text='Viewport pixel size')
        controls.row().prop(p, 'pixels', expand=True)
        samples = controls.column()
        samples.enabled = p.mode != 'C'
        samples.label(text='Eevee samples')
        samples.prop(p, 'samples', text='')
        controls.operator('transparency_probe.reset_view')
        layout.operator('transparency_probe.pause', text='Resume drawing' if p.paused else 'Pause drawing', icon='PAUSE' if not p.paused else 'PLAY')
        layout.separator()
        layout.label(text='Brief manual comparisons are enough.')
        layout.label(text='Allow the GPU to cool between trials.')
        row = layout.row()
        row.enabled = _trial is None and not p.paused and not _error
        row.operator('transparency_probe.sample')
        if _trial:
            layout.label(text=f"Recording {len(_trial['times'])}/8 samples...")
        elif _results:
            last = _results[-1]
            if last['median_ms'] is not None:
                layout.label(text=f"Last median: {last['median_ms']:.1f} ms (not FPS)")
            layout.label(text=last['reason'])
        if _error:
            layout.label(text='GPU error. Please save a report.', icon='ERROR')
        layout.label(text='Notes (optional)')
        layout.prop(p, 'notes', text='')
        row = layout.row()
        row.enabled = _trial is None
        row.operator('transparency_probe.save_report')
        layout.label(text=f'Samples in memory: {len(_results)}')


CLASSES = (ProbeSettings, PROBE_OT_reset, PROBE_OT_pause, PROBE_OT_sample, PROBE_OT_save, PROBE_PT_panel)


@persistent
def on_load(_):
    cleanup()


def cleanup():
    global _handle, _offscreen, _trial, _shader, _composite, _quad, _size
    _trial = None
    if bpy.app.timers.is_registered(sample_tick):
        bpy.app.timers.unregister(sample_tick)
    if bpy.app.timers.is_registered(select_sidebar):
        bpy.app.timers.unregister(select_sidebar)
    if _handle:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
    if _offscreen:
        _offscreen.free()
        _offscreen = None
    _shader = _composite = _quad = _size = None
    _batches.clear()
    if on_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(on_load)
    if hasattr(bpy.types.Scene, 'transparency_probe'):
        del bpy.types.Scene.transparency_probe
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    bpy.app.driver_namespace.pop(KEY, None)


def select_sidebar():
    global _sidebar_attempts
    _sidebar_attempts += 1
    retry = False
    for _, area in views():
        area.spaces.active.show_region_ui = True
        try:
            next(r for r in area.regions if r.type == 'UI').active_panel_category = 'Probe'
        except (AttributeError, RuntimeError, TypeError):
            retry = True  # Newly registered categories appear after a UI draw.
        area.tag_redraw()
    return .2 if retry and _sidebar_attempts < 10 else None


def start():
    global _handle
    if bpy.context.scene.get(MARKER) != VERSION:
        raise RuntimeError('This controller requires the supplied Transparency_Path_Probe.blend')
    old = bpy.app.driver_namespace.get(KEY)
    if old:
        old['cleanup']()
    bpy.context.preferences.use_preferences_save = False
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if (area.type == 'TEXT_EDITOR' and area.spaces.active.text
                    and area.spaces.active.text.name == 'START_PROBE.py'):
                area.type = 'VIEW_3D'
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.transparency_probe = bpy.props.PointerProperty(type=ProbeSettings)
    _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')
    bpy.app.handlers.load_pre.append(on_load)
    bpy.app.driver_namespace[KEY] = dict(cleanup=cleanup, module=globals())
    apply()
    bpy.app.timers.register(select_sidebar, first_interval=.2)
    print('TRANSPARENCY_PROBE_READY', flush=True)


if __name__ == '__main__':
    start()
