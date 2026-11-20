"""Real M33 diagnostic, composed with the checked uniform-probe controller."""
import bpy
from pathlib import Path

_entry_name = __name__
__name__ = 'm33_probe_helpers'
_base = bpy.data.texts.get('probe_common.py')
_source = _base.as_string() if _base else Path(__file__).with_name('transparency_path_probe.py').read_text(encoding='utf-8')
exec(compile(_source, 'probe_common.py', 'exec'), globals())
__name__ = _entry_name

VERSION = '2.0-m33'
KEY = '_frelled_m33_texture_probe'
COUNTS = ('80','270','300')
PROJECTIONS = {'80':'XY','270':'XZ','300':'ZY'}
NORMAL = {'80':1,'270':2,'300':0}
ALPHA = .1
_textures = {}
_last_side = {}
_original_snapshot = snapshot
_original_cleanup = cleanup
_original_ensure = ensure_gpu
_original_start = start


def geometry(count):
    projection = PROJECTIONS[str(count)]
    result = []
    for i in range(count):
        if projection == 'XY':
            q = [(-150,(i-40)*3.75,-135),(150,(i-40)*3.75,-135),
                 (150,(i-40)*3.75,135),(-150,(i-40)*3.75,135)]
        elif projection == 'XZ':
            q = [(-150,-150,i-135),(150,-150,i-135),
                 (150,150,i-135),(-150,150,i-135)]
        else:
            q = [(i-150,-150,-135),(i-150,-150,135),
                 (i-150,150,135),(i-150,150,-135)]
        result.extend(q)
    return result


def atlas_uv(count):
    image = bpy.data.images['Atlas_'+PROJECTIONS[str(count)]]
    cols, rows = image['columns'], image['rows']
    return [((i%cols+u)/cols,(i//cols+v)/rows) for i in range(count)
            for u,v in ((0,0),(1,0),(1,1),(0,1))]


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
                visible = not p.paused and p.mode=='A' and ob['probe_count']==int(p.count)
                ob.hide_set(not visible, view_layer=window.view_layer)
                ob.hide_render = not visible
        for mat in bpy.data.materials:
            if mat.get('m33_slice'):
                node = mat.node_tree.nodes['Opacity']
                if abs(node.inputs[1].default_value-p.opacity)>1e-7:
                    node.inputs[1].default_value = p.opacity
        area.spaces.active.shading.type = 'SOLID' if p.mode=='C' or p.paused else 'MATERIAL'
        area.tag_redraw()


def ensure_gpu(count):
    global _shader
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _shader is None:
        _original_ensure(0)  # Reuse the offscreen composition shader only.
        info = gpu.types.GPUShaderCreateInfo()
        interface = gpu.types.GPUStageInterfaceInfo('m33_uv')
        interface.smooth('VEC2','uv')
        info.vertex_in(0,'VEC3','position')
        info.vertex_in(1,'VEC2','texCoord')
        info.vertex_out(interface)
        info.push_constant('MAT4','viewProjection')
        info.push_constant('VEC4','colour')
        info.sampler(0,'FLOAT_2D','scalarMap')
        info.fragment_out(0,'VEC4','fragColor')
        info.vertex_source('void main(){uv=texCoord;gl_Position=viewProjection*vec4(position,1);}')
        info.fragment_source('void main(){float s=texture(scalarMap,uv).r;fragColor=vec4(vec3(s),s*colour.a);}')
        _shader = gpu.shader.create_from_info(info)
    if count not in _batches:
        _batches[count] = tuple(batch_for_shader(_shader,'TRIS',
            {'position':geometry(count),'texCoord':atlas_uv(count)},
            indices=[t for i in order for t in ((4*i,4*i+1,4*i+2),(4*i,4*i+2,4*i+3))])
            for order in (range(count),reversed(range(count))))
        image = bpy.data.images['Atlas_'+PROJECTIONS[str(count)]]
        _textures[count] = gpu.texture.from_image(image)
        _textures[count].filter_mode(False)


def direct_draw(context):
    global _offscreen, _size
    import gpu
    p = context.scene.transparency_probe
    count = int(p.count)
    ensure_gpu(count)
    size = (max(1,math.ceil(context.region.width/int(p.pixels))),
            max(1,math.ceil(context.region.height/int(p.pixels))))
    if size != _size:
        if _offscreen:
            _offscreen.free()
        _offscreen = gpu.types.GPUOffScreen(*size,format='RGBA16F')
        _offscreen.texture_color.filter_mode(False)
        _size = size
    depth,mask,blend = gpu.state.depth_test_get(),gpu.state.depth_mask_get(),gpu.state.blend_get()
    viewport = gpu.state.viewport_get()
    try:
        gpu.state.depth_test_set('NONE')
        gpu.state.depth_mask_set(False)
        with _offscreen.bind():
            gpu.state.viewport_set(0,0,*size)
            gpu.state.active_framebuffer_get().clear(color=(0,0,0,1))
            gpu.state.blend_set('ALPHA')
            _shader.bind()
            _shader.uniform_float('viewProjection',context.region_data.perspective_matrix)
            _shader.uniform_float('colour',(1,1,1,p.opacity))
            _shader.uniform_sampler('scalarMap',_textures[count])
            direction = context.region_data.view_rotation @ Vector((0,0,1))
            _batches[count][int(direction[NORMAL[p.count]]<0)].draw(_shader)
        gpu.state.viewport_set(*viewport)
        gpu.state.blend_set('NONE')
        _composite.bind()
        _composite.uniform_sampler('image',_offscreen.texture_color)
        _quad.draw(_composite)
    finally:
        gpu.state.viewport_set(*viewport)
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(mask)
        gpu.state.blend_set(blend)


_original_draw = draw


def draw():
    context = bpy.context
    if context.scene and context.scene.get(MARKER)==VERSION and context.region_data:
        p=context.scene.transparency_probe
        if p.mode=='A' and not p.paused:
            direction=context.region_data.view_rotation @ Vector((0,0,1))
            reverse=direction[NORMAL[p.count]]<0
            ob=bpy.data.objects['A_'+p.count]
            if _last_side.get(p.count) != reverse:
                mats=sorted(list(ob.data.materials), key=lambda m:m['slice_index'],reverse=reverse)
                ob.data.materials.clear()
                for mat in mats:
                    ob.data.materials.append(mat)
                for poly in ob.data.polygons:
                    poly.material_index=int(p.count)-1-poly.index if reverse else poly.index
                ob.data.update()
                _last_side[p.count]=reverse
                context.area.tag_redraw()
    _original_draw()


def snapshot(context):
    result=_original_snapshot(context)
    p=context.scene.transparency_probe
    result.update(projection=PROJECTIONS[p.count],opacity=p.opacity,notes=p.notes,
                  encoding=dict(low=.001,high=1,log=True,bits=16),
                  source_sha256=context.scene['fits_sha256'])
    return result


class M33Settings(bpy.types.PropertyGroup):
    __annotations__=dict(ProbeSettings.__annotations__)
    mode: bpy.props.EnumProperty(name='Drawing method',items=[
        ('A','A: Eevee, slice images','One scalar PNG and material per slice'),
        ('C','C: Direct GPU, texture atlas','The same scalar pixels packed into a single texture per projection')],default='C',update=apply)
    count: bpy.props.EnumProperty(name='Projection',items=[
        ('80','XY (80)','80 spectral planes'),('270','XZ (270)','270 spatial planes'),
        ('300','ZY (300)','300 spatial planes')],default='80',update=apply)
    opacity: bpy.props.FloatProperty(name='Maximum opacity',default=.1,min=0,max=1,update=apply)


class M33Panel(bpy.types.Panel):
    bl_label='M33 texture comparison'
    bl_idname='PROBE_PT_m33'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Probe'
    @classmethod
    def poll(cls,context):
        return context.scene.get(MARKER)==VERSION and hasattr(context.scene,'transparency_probe')
    def draw(self,context):
        layout=self.layout
        p=context.scene.transparency_probe
        c=layout.column()
        c.enabled=_trial is None
        c.prop(p,'mode',text='')
        c.label(text='Projection (all slices)')
        c.row().prop(p,'count',expand=True)
        c.prop(p,'opacity')
        c.label(text='Viewport pixel size')
        c.row().prop(p,'pixels',expand=True)
        s=c.column();s.enabled=p.mode=='A'
        s.label(text='Eevee samples');s.prop(p,'samples',text='')
        c.operator('transparency_probe.reset_view')
        layout.operator('transparency_probe.pause',text='Resume drawing' if p.paused else 'Pause drawing')
        layout.label(text='Brief comparisons and cooling pauses.')
        row=layout.row();row.enabled=_trial is None and not p.paused and not _error
        row.operator('transparency_probe.sample')
        if _trial:
            layout.label(text=f"Recording {len(_trial['times'])}/8 samples...")
        elif _results and _results[-1]['median_ms'] is not None:
            layout.label(text=f"Last: {_results[-1]['median_ms']:.1f} ms (not FPS)")
        if _error:
            layout.label(text='GPU error. Please save a report.',icon='ERROR')
        layout.label(text='Notes for the next sample')
        layout.prop(p,'notes',text='')
        row=layout.row();row.enabled=_trial is None
        row.operator('transparency_probe.save_report')
        layout.label(text=f'Samples in memory: {len(_results)}')


ProbeSettings=M33Settings
CLASSES=(M33Settings,PROBE_OT_reset,PROBE_OT_pause,PROBE_OT_sample,PROBE_OT_save,M33Panel)


def cleanup():
    _textures.clear()
    _last_side.clear()
    _original_cleanup()


if __name__=='__main__':
    start()
