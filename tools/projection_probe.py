"""Standalone M33 projection experiment. No production viewer registration."""
import base64
import io
import json
import time

import bpy
from bpy.app.handlers import persistent
import numpy as np
from mathutils import Matrix, Vector

KEY = '_frelled_projection_probe'
MODES = ('ACCUMULATION', 'MAXIMUM', 'SUM', 'MEAN', 'MEDIAN', 'MINIMUM')
LABELS = ('Accumulation', 'Maximum', 'Sum', 'Mean', 'Median', 'Minimum')
_renderer = None
_handle = None
_error = ''
_elapsed = 0.
_sidebar_attempts = 0
_outline = None
_opaque = None

# Each ray crosses voxel-centre planes along its dominant voxel-coordinate axis.
# Stride skips planes on a fixed grid, rather than multiplying a sparse sum.
# Median uses two exact integer rank searches over the monotonic 16-bit codes.
FRAGMENT = '''
float decodeCode(float code) {
    float a = encoding.x + code * encoding.y / 65535.0;
    return encoding.z * (exp(a)-exp(-a))*0.5;
}
vec3 colour(float q) {
    if (options.w == 0) return vec3(q);
    return clamp(vec3(3.0*q,3.0*q-1.0,3.0*q-2.0),0.0,1.0);
}
bool sampleCode(vec3 pos, out float code, out float value) {
    if (any(lessThan(pos,vec3(0))) || any(greaterThanEqual(pos,vec3(textureSize(volume,0))))) return false;
    vec2 sampleValue=texelFetch(volume,ivec3(floor(pos)),0).rg;
    if (sampleValue.g < 0.5) return false;
    code=sampleValue.r;
    value=decodeCode(code);
    return controls.z < 0.5 || value >= controls.w;
}
void main() {
    vec4 nearPoint=inverseViewProjection*vec4(uv*2.0-1.0,-1,1);
    vec4 farPoint=inverseViewProjection*vec4(uv*2.0-1.0,1,1);
    vec3 origin=nearPoint.xyz/nearPoint.w;
    vec3 ray=farPoint.xyz/farPoint.w-origin;
    vec3 size=vec3(textureSize(volume,0));
    float enter=0.0, leave=1.0;
    bool diagnostic=(options.z & 1)!=0;
    if ((options.z & 2)!=0) {
        float depth=texture(opaqueDepth,uv).r;
        vec4 surface=inverseViewProjection*vec4(uv*2.0-1.0,depth*2.0-1.0,1);
        vec3 stop=surface.xyz/surface.w;
        leave=min(leave,dot(stop-origin,ray)/dot(ray,ray));
    }
    for (int a=0;a<3;a++) {
        if (abs(ray[a]) < 1e-8) {
            if (origin[a]<0.0 || origin[a]>=size[a]) { fragColor=vec4(0); return; }
        } else {
            float t0=-origin[a]/ray[a], t1=(size[a]-origin[a])/ray[a];
            enter=max(enter,min(t0,t1)); leave=min(leave,max(t0,t1));
        }
    }
    if (enter>=leave) { fragColor=vec4(0); return; }
    vec3 rate=abs(ray);
    int axis=rate.x>=rate.y && rate.x>=rate.z ? 0 : (rate.y>=rate.z ? 1 : 2);
    float stride=float(options.y);
    float low=min(origin[axis]+enter*ray[axis],origin[axis]+leave*ray[axis]);
    float high=max(origin[axis]+enter*ray[axis],origin[axis]+leave*ray[axis]);
    int first=max(0,int(ceil((low-0.5)/stride-0.00001)));
    int last=min(int((size[axis]-0.5)/stride),int(floor((high-0.5)/stride+0.00001)));
    int length=last-first+1;
    vec3 totalColour=vec3(0);
    float alpha=0.0, sumValue=0.0, minValue=3.4e38, maxValue=-3.4e38;
    int count=0;
    // Front-to-back for accumulation. Reductions are independent of this order.
    for (int j=0;j<length;j++) {
        int k=ray[axis]>0.0 ? first+j : last-j;
        float t=(float(k)*stride+0.5-origin[axis])/ray[axis];
        if (t<enter || t>=leave) continue;
        float code, value;
        if (!sampleCode(origin+ray*t,code,value)) continue;
        count++; sumValue+=value; minValue=min(minValue,value); maxValue=max(maxValue,value);
        if (options.x==0) {
            float q=clamp((value-displayRange.x)/(displayRange.y-displayRange.x),0.0,1.0);
            q=pow(q,1.0/controls.x);
            float a=q*controls.y;
            totalColour+=(1.0-alpha)*a*colour(q);
            alpha+=(1.0-alpha)*a;
        }
    }
    if (count==0) { fragColor=vec4(0); return; }
    float result=maxValue;
    if (options.x==2) result=sumValue;
    if (options.x==3) result=sumValue/float(count);
    if (options.x==5) result=minValue;
    if (options.x==4) {
        int lowA=0, highA=65535, lowB=0, highB=65535;
        int rankA=(count-1)/2, rankB=count/2;
        for (int bit=0;bit<16;bit++) {
            int midA=(lowA+highA)/2, midB=(lowB+highB)/2;
            int belowA=0, belowB=0;
            for (int j=0;j<length;j++) {
                float t=(float(first+j)*stride+0.5-origin[axis])/ray[axis];
                if (t<enter || t>=leave) continue;
                float code, value;
                if (!sampleCode(origin+ray*t,code,value)) continue;
                if (int(code)<=midA) belowA++;
                if (int(code)<=midB) belowB++;
            }
            if (belowA>rankA) highA=midA; else lowA=midA+1;
            if (belowB>rankB) highB=midB; else lowB=midB+1;
        }
        result=(decodeCode(float(lowA))+decodeCode(float(lowB)))*0.5;
    }
    if (diagnostic) { fragColor=vec4(result,float(count),1,1); return; }
    vec3 rgb=totalColour;
    if (options.x!=0) {
        float q=clamp((result-displayRange.x)/(displayRange.y-displayRange.x),0.0,1.0);
        rgb=colour(pow(q,1.0/controls.x));
    }
    // The normal POST_PIXEL path expects display RGB. Diagnostics stay linear.
    rgb=mix(rgb*12.92,1.055*pow(max(rgb,vec3(0)),vec3(1.0/2.4))-0.055,greaterThan(rgb,vec3(0.0031308)));
    // Preserve the first probe's appearance on black while allowing native
    // objects/overlays through dark projected pixels. This is display-space
    // premultiplied composition, not a physical opacity of the statistic.
    float coverage=max(rgb.r,max(rgb.g,rgb.b));
    if (options.x==0) coverage=max(coverage,alpha);
    fragColor=vec4(rgb,coverage);
}
'''


def encode(data):
    """Retain finite signed values, with noise-scale precision and full dynamic range."""
    valid = np.isfinite(data)
    if not valid.any():
        raise ValueError('The cube has no finite samples.')
    soft = .001
    transformed = np.arcsinh(np.where(valid, data, 0).astype(np.float64)/soft)
    low, high = float(transformed[valid].min()), float(transformed[valid].max())
    span = high-low or 1.
    codes = np.rint(np.clip((transformed-low)/span, 0, 1)*65535).astype(np.uint16)
    return codes, valid, (low, span, soft)


def decode(codes, encoding):
    low, span, soft = encoding
    return (soft*np.sinh(low+np.asarray(codes, dtype=np.float64)*span/65535)).astype(np.float32)


class Renderer:
    def __init__(self, codes, valid, encoding):
        import gpu
        from gpu_extras.batch import batch_for_shader
        self.encoding = encoding
        self.shape = codes.shape
        values = np.stack((codes.astype(np.float32), valid.astype(np.float32)), axis=-1)
        self.texture = gpu.types.GPUTexture(tuple(reversed(codes.shape)), format='RG32F',
            data=gpu.types.Buffer('FLOAT', values.size, values.ravel()))
        self.texture.filter_mode(False)
        interface = gpu.types.GPUStageInterfaceInfo('projection_probe_uv')
        interface.smooth('VEC2', 'uv')
        info = gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0, 'VEC2', 'position')
        info.vertex_out(interface)
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.push_constant('MAT4', 'inverseViewProjection')
        info.push_constant('VEC3', 'encoding')
        info.push_constant('VEC2', 'displayRange')
        info.push_constant('VEC4', 'controls')
        info.push_constant('IVEC4', 'options')
        info.sampler(0, 'FLOAT_3D', 'volume')
        info.sampler(1, 'FLOAT_2D', 'opaqueDepth')
        info.vertex_source('void main(){uv=position*0.5+0.5;gl_Position=vec4(position,0,1);}')
        info.fragment_source(FRAGMENT)
        self.shader = gpu.shader.create_from_info(info)
        self.batch = batch_for_shader(self.shader, 'TRI_FAN',
            {'position': [(-1,-1),(1,-1),(1,1),(-1,1)]})
        self.target = None
        self.target_size = None
        self.dummy_depth=gpu.types.GPUTexture((1,1),format='R32F',
            data=gpu.types.Buffer('FLOAT',1,[1.]))

    def draw(self, inverse, mode, *, stride=1, limits=(0., .3), gamma=1., opacity=.1,
             cutoff=None, diagnostic=False, colour=0, depth_texture=None):
        self.shader.bind()
        self.shader.uniform_sampler('volume', self.texture)
        self.shader.uniform_float('inverseViewProjection', inverse)
        self.shader.uniform_float('encoding', self.encoding)
        self.shader.uniform_float('displayRange', limits)
        self.shader.uniform_float('controls', (gamma, opacity, cutoff is not None, cutoff or 0.))
        self.shader.uniform_sampler('opaqueDepth', depth_texture if depth_texture is not None else self.dummy_depth)
        flags=int(diagnostic)+(2 if depth_texture is not None else 0)
        self.shader.uniform_int('options', (MODES.index(mode), stride, flags, colour))
        self.batch.draw(self.shader)

    def offscreen(self, width, height, inverse, mode, **kwargs):
        import gpu
        if self.target_size != (width, height):
            self.close_target()
            self.target = gpu.types.GPUOffScreen(width, height, format='RGBA32F')
            self.target.texture_color.filter_mode(False)
            self.target_size = (width, height)
        depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        try:
            with self.target.bind():
                gpu.state.depth_test_set('NONE')
                gpu.state.depth_mask_set(False)
                gpu.state.blend_set('NONE')
                self.draw(inverse, mode, **kwargs)
        finally:
            gpu.state.depth_test_set(depth)
            gpu.state.depth_mask_set(mask)
            gpu.state.blend_set(blend)
        return self.target

    def close_target(self):
        if self.target:
            self.target.free()
        self.target = self.target_size = None


class OpaqueDepth:
    """Demo-only nearest opaque mesh pass, following production's bounded approach."""
    def __init__(self):
        import gpu
        info=gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0,'VEC3','position'); info.push_constant('MAT4','matrix')
        info.fragment_out(0,'VEC4','fragColor')
        info.vertex_source('void main(){gl_Position=matrix*vec4(position,1);}')
        info.fragment_source('void main(){fragColor=vec4(0);}')
        self.shader=gpu.shader.create_from_info(info)
        self.texture=self.framebuffer=self.size=None
        self.meshes={}

    @staticmethod
    def opaque(mat):
        if mat is None: return True
        if not mat.use_nodes: return mat.diffuse_color[3]>=1
        output=next((n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not output or not output.inputs['Surface'].links: return False
        source=output.inputs['Surface'].links[0].from_node
        if source.type in {'EMISSION','BSDF_DIFFUSE','BSDF_GLOSSY'}: return True
        if source.type=='BSDF_PRINCIPLED':
            alpha=source.inputs['Alpha']
            return not alpha.is_linked and alpha.default_value>=1
        return False

    def render(self,context,width,height):
        import gpu
        from gpu_extras.batch import batch_for_shader
        if self.size!=(width,height):
            self.texture=gpu.types.GPUTexture((width,height),format='DEPTH_COMPONENT32F')
            self.texture.filter_mode(False)
            self.framebuffer=gpu.types.GPUFrameBuffer(depth_slot=self.texture)
            self.size=(width,height)
        depsgraph=context.evaluated_depsgraph_get()
        commands=[]
        alive=set()
        for ob in context.view_layer.objects:
            if ob.type!='MESH' or ob.display_type in {'WIRE','BOUNDS'} or ob.show_in_front:
                continue
            if not ob.visible_get(view_layer=context.view_layer,viewport=context.space_data): continue
            pointer=ob.as_pointer(); alive.add(pointer)
            if pointer not in self.meshes:
                evaluated=ob.evaluated_get(depsgraph); mesh=evaluated.to_mesh()
                try:
                    mesh.calc_loop_triangles()
                    batches=[]
                    for index in {tri.material_index for tri in mesh.loop_triangles}:
                        positions=[tuple(mesh.vertices[v].co) for tri in mesh.loop_triangles if tri.material_index==index for v in tri.vertices]
                        batches.append((index,batch_for_shader(self.shader,'TRIS',{'position':positions})))
                    self.meshes[pointer]=batches
                finally: evaluated.to_mesh_clear()
            for index,batch in self.meshes[pointer]:
                mat=ob.material_slots[index].material if index<len(ob.material_slots) else None
                if context.space_data.shading.type=='SOLID' or self.opaque(mat):
                    commands.append((batch,context.region_data.perspective_matrix @ ob.evaluated_get(depsgraph).matrix_world,
                        bool(mat and mat.use_backface_culling)))
        self.meshes={key:value for key,value in self.meshes.items() if key in alive}
        state=gpu.state.depth_test_get(),gpu.state.depth_mask_get(),gpu.state.blend_get()
        viewport,scissor=gpu.state.viewport_get(),gpu.state.scissor_get()
        try:
            with self.framebuffer.bind():
                gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_mask_set(True)
                self.framebuffer.clear(depth=1.)
                gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(True); gpu.state.blend_set('NONE')
                self.shader.bind()
                for batch,matrix,cull in commands:
                    gpu.state.face_culling_set('BACK' if cull else 'NONE')
                    self.shader.uniform_float('matrix',matrix); batch.draw(self.shader)
        finally:
            gpu.state.face_culling_set('NONE')
            gpu.state.depth_test_set(state[0]); gpu.state.depth_mask_set(state[1]); gpu.state.blend_set(state[2])
            gpu.state.viewport_set(*viewport); gpu.state.scissor_set(*scissor)
        return self.texture


@persistent
def geometry_changed(scene,depsgraph):
    if _opaque and any(update.is_updated_geometry for update in depsgraph.updates):
        _opaque.meshes.clear()


def unpack():
    blob = base64.b64decode(bpy.data.texts['PROJECTION_DATA'].as_string())
    with np.load(io.BytesIO(blob), allow_pickle=False) as data:
        return data['codes'], data['valid'], tuple(data['encoding'])


def renderer():
    global _renderer
    if _renderer is None:
        _renderer = Renderer(*unpack())
    return _renderer


def model_matrix(shape):
    z, y, x = shape
    # FITS axes X,Y,Z -> Blender X,Z,Y. Stretch spectral axis as in prior M33 probes.
    return Matrix(((1,0,0,-x/2),(0,0,3.75,-z*3.75/2),(0,1,0,-y/2),(0,0,0,1)))


def redraw(self=None, context=None):
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def switched(self, context):
    saved = self.id_data.get('projection_ranges')
    low, high = json.loads(saved)[self.mode] if saved else (0., 1.5)
    self.low, self.high = low, high
    redraw()


def contrast_changed(self, context):
    if self.high > self.low:
        ranges = json.loads(self.id_data.get('projection_ranges', '{}'))
        ranges[self.mode] = [self.low, self.high]
        self.id_data['projection_ranges'] = json.dumps(ranges)
    redraw()


def draw():
    global _error, _elapsed, _opaque
    context = bpy.context
    if not context.scene or not context.scene.get('projection_probe') or _error:
        return
    p = context.scene.projection_settings
    if p.paused or p.high <= p.low:
        return
    try:
        import gpu
        from gpu_extras.presets import draw_texture_2d
        r = renderer()
        inverse = (context.region_data.perspective_matrix @ model_matrix(r.shape)).inverted()
        width, height = context.region.width, context.region.height
        size=max(1,width//int(p.pixels)),max(1,height//int(p.pixels))
        if _opaque is None: _opaque=OpaqueDepth()
        opaque_depth=_opaque.render(context,*size) if p.occlusion else None
        start = time.perf_counter()
        target = r.offscreen(*size, inverse, p.mode,
            stride=int(p.stride), limits=(p.low,p.high), gamma=p.gamma, opacity=p.opacity,
            cutoff=p.cutoff if p.use_cutoff else None, colour=int(p.colour),depth_texture=opaque_depth)
        depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        try:
            gpu.state.depth_test_set('NONE'); gpu.state.depth_mask_set(False); gpu.state.blend_set('ALPHA_PREMULT')
            draw_texture_2d(target.texture_color, (0,0), width, height)
            draw_selected_bounds(context)
        finally:
            gpu.state.depth_test_set(depth); gpu.state.depth_mask_set(mask); gpu.state.blend_set(blend)
        _elapsed = (time.perf_counter()-start)*1000
    except Exception as exc:
        import traceback
        traceback.print_exc()
        _error = str(exc)


def draw_selected_bounds(context):
    """Keep the selectable reference's outline above the fullscreen probe image."""
    global _outline
    ob=context.scene.objects.get('M33 bounds (X, spectral, Y)')
    if not ob or not ob.select_get() or not context.space_data.overlay.show_overlays:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _outline is None:
        info=gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0,'VEC3','position'); info.push_constant('MAT4','viewProjection')
        info.fragment_out(0,'VEC4','fragColor')
        info.vertex_source('void main(){gl_Position=viewProjection*vec4(position,1);}')
        info.fragment_source('void main(){fragColor=vec4(1,0.5,0.05,1);}')
        shader=gpu.shader.create_from_info(info)
        corners=[tuple(c) for c in ob.bound_box]
        edges=[(i,j) for i in range(8) for j in range(i+1,8) if sum(a!=b for a,b in zip(ob.bound_box[i],ob.bound_box[j]))==1]
        _outline=(shader,batch_for_shader(shader,'LINES',{'position':corners},indices=edges))
    shader,batch=_outline
    shader.bind(); shader.uniform_float('viewProjection',context.region_data.perspective_matrix @ ob.matrix_world)
    batch.draw(shader)


class ProjectionSettings(bpy.types.PropertyGroup):
    mode: bpy.props.EnumProperty(name='Projection', items=[(a,b,b+' along the viewing direction') for a,b in zip(MODES,LABELS)], default='MAXIMUM', update=switched)
    low: bpy.props.FloatProperty(name='Black level', default=0., precision=6, update=contrast_changed)
    high: bpy.props.FloatProperty(name='White level', default=1.5, precision=6, update=contrast_changed)
    gamma: bpy.props.FloatProperty(name='Faint detail', description='Higher values brighten faint structure', default=1., min=.1, max=6., update=redraw)
    opacity: bpy.props.FloatProperty(name='Maximum opacity', default=.1, min=0, max=1, update=redraw)
    stride: bpy.props.EnumProperty(name='Sample every', items=[(str(n),str(n)+' plane'+('s' if n>1 else ''),'Sample one in every '+str(n)+' voxel planes') for n in (1,2,4,8)], default='1', update=redraw)
    pixels: bpy.props.EnumProperty(name='Viewport pixel size', items=[(str(n),str(n),'Larger pixels reduce the drawing cost') for n in (1,2,4)], default='2', update=redraw)
    colour: bpy.props.EnumProperty(name='Colour scheme', items=[('0','Greyscale','Black to white'),('1','Heat','Black through red and yellow to white')], default='1', update=redraw)
    use_cutoff: bpy.props.BoolProperty(name='Apply intensity cutoff', description='Exclude samples below "Intensity cutoff" from every projection', default=False, update=redraw)
    cutoff: bpy.props.FloatProperty(name='Intensity cutoff', default=.005, precision=6, update=redraw)
    paused: bpy.props.BoolProperty(name='Pause drawing', default=False, update=redraw)
    occlusion: bpy.props.BoolProperty(name='Opaque object occlusion',description='Stop each ray at the nearest opaque mesh surface',default=True,update=redraw)


class PROJECTION_OT_view(bpy.types.Operator):
    bl_idname = 'projection_probe.view'
    bl_label = 'View cube'
    direction: bpy.props.EnumProperty(items=[('SKY','Sky','Spectral line of sight'),('SIDE','Side','Spatial line of sight'),('OBLIQUE','Oblique','Arbitrary viewing direction')])
    def execute(self, context):
        rotation = {'SKY':(1.57079632679,0,0), 'SIDE':(1.57079632679,0,1.57079632679), 'OBLIQUE':(1.12,-.25,.65)}[self.direction]
        from mathutils import Euler
        for area in context.screen.areas:
            if area.type=='VIEW_3D':
                rv=area.spaces.active.region_3d
                rv.view_rotation=Euler(rotation,'XYZ').to_quaternion()
                rv.view_location=(0,0,0); rv.view_distance=610; rv.view_perspective='ORTHO'
        redraw()
        return {'FINISHED'}


class PROJECTION_OT_fit(bpy.types.Operator):
    bl_idname = 'projection_probe.fit'
    bl_label = 'Fit contrast to view'
    bl_description = 'Set "Black level" and "White level" from the central 98 percent of valid projected values in this view'
    def execute(self, context):
        if context.scene.projection_settings.mode=='ACCUMULATION':
            self.report({'INFO'}, 'Accumulation uses sample intensities. Its contrast can be adjusted with "Black level" and "White level".')
            return {'CANCELLED'}
        p=context.scene.projection_settings
        region=next(r for r in context.area.regions if r.type=='WINDOW')
        inverse=(context.space_data.region_3d.perspective_matrix @ model_matrix(renderer().shape)).inverted()
        global _opaque
        height=max(1,int(256*region.height/region.width))
        if _opaque is None: _opaque=OpaqueDepth()
        with bpy.context.temp_override(region=region):
            depth=_opaque.render(bpy.context,256,height) if p.occlusion else None
        target=renderer().offscreen(256,height,inverse,p.mode,
            diagnostic=True,stride=int(p.stride),cutoff=p.cutoff if p.use_cutoff else None,depth_texture=depth)
        values=np.array(target.texture_color.read()).reshape(-1,4)
        values=values[(values[:,1]>0)&np.isfinite(values[:,0]),0]
        if values.size:
            low,high=np.percentile(values,(1,99))
            if high>low:
                p.low, p.high=float(low),float(high)
        redraw()
        return {'FINISHED'}


class PROJECTION_PT_panel(bpy.types.Panel):
    bl_label='M33 line-of-sight projections'
    bl_idname='PROJECTION_PT_panel'
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category='Projection'
    @classmethod
    def poll(cls, context):
        return context.scene.get('projection_probe')
    def draw(self, context):
        p=context.scene.projection_settings
        col=self.layout.column()
        col.prop(p,'mode',text='')
        row=col.row(align=True)
        for value,text in [('SKY','Sky'),('SIDE','Side'),('OBLIQUE','Oblique')]:
            row.operator('projection_probe.view',text=text).direction=value
        col.separator()
        col.prop(p,'low'); col.prop(p,'high'); col.prop(p,'gamma')
        col.operator('projection_probe.fit')
        col.label(text='Colour scheme'); col.prop(p,'colour',text='')
        if p.mode=='ACCUMULATION': col.prop(p,'opacity')
        col.separator()
        col.prop(p,'use_cutoff')
        row=col.row(); row.enabled=p.use_cutoff; row.prop(p,'cutoff')
        col.label(text='Sample every'); col.prop(p,'stride',text='')
        col.label(text='Viewport pixel size'); col.row().prop(p,'pixels',expand=True)
        col.prop(p,'occlusion'); col.prop(p,'paused')
        col.separator()
        col.label(text='Finite samples (including negatives).')
        col.label(text='Sum adds samples without weighting.')
        if p.mode=='MEDIAN': col.label(text='Median takes more GPU time.')
        if p.high<=p.low: col.label(text='White level must exceed black level.',icon='ERROR')
        if _error: col.label(text=_error,icon='ERROR')


CLASSES=(ProjectionSettings,PROJECTION_OT_view,PROJECTION_OT_fit,PROJECTION_PT_panel)


@persistent
def before_load(_):
    cleanup()


def cleanup():
    global _handle, _renderer, _outline, _opaque
    if bpy.app.timers.is_registered(sidebar): bpy.app.timers.unregister(sidebar)
    if _handle:
        bpy.types.SpaceView3D.draw_handler_remove(_handle,'WINDOW')
        _handle=None
    if _renderer: _renderer.close_target()
    _renderer=None
    _outline=None
    _opaque=None
    if before_load in bpy.app.handlers.load_pre: bpy.app.handlers.load_pre.remove(before_load)
    if geometry_changed in bpy.app.handlers.depsgraph_update_post: bpy.app.handlers.depsgraph_update_post.remove(geometry_changed)
    if hasattr(bpy.types.Scene,'projection_settings'): del bpy.types.Scene.projection_settings
    for cls in reversed(CLASSES): bpy.utils.unregister_class(cls)
    bpy.app.driver_namespace.pop(KEY,None)


def sidebar():
    global _sidebar_attempts
    _sidebar_attempts+=1
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.show_region_ui=True
                try: next(r for r in area.regions if r.type=='UI').active_panel_category='Projection'
                except (TypeError,RuntimeError,AttributeError): pass
                area.tag_redraw()
    return .3 if _sidebar_attempts<8 else None


def start():
    global _handle, _error, _sidebar_attempts
    old=bpy.app.driver_namespace.get(KEY)
    if old: old['cleanup']()
    _error=''; _sidebar_attempts=0
    bpy.context.preferences.use_preferences_save=False
    for cls in CLASSES: bpy.utils.register_class(cls)
    bpy.types.Scene.projection_settings=bpy.props.PointerProperty(type=ProjectionSettings)
    _handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_PIXEL')
    bpy.app.handlers.load_pre.append(before_load)
    bpy.app.handlers.depsgraph_update_post.append(geometry_changed)
    bpy.app.driver_namespace[KEY]={'cleanup':cleanup,'module':globals()}
    if not bpy.app.background: bpy.app.timers.register(sidebar,first_interval=.5)
    redraw()
    print('PROJECTION_PROBE_READY',flush=True)


if __name__=='__main__': start()
