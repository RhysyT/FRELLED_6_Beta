"""Paged ray reductions of the displayed scalar planes, with opaque termination."""
import math
import numpy as np
from mathutils import Matrix,Vector
from . import gpu_clipping, slice_gpu, transfer

MODES=('ACCUMULATION','MAXIMUM','SUM','MEAN','MEDIAN','MINIMUM')
LABELS=('Standard accumulation','Maximum','Sum','Mean','Median','Minimum')
HEADER='Choose which method to use for displaying the data'
ITEMS=[(mode,label,HEADER+'\n'+description,i) for i,(mode,label,description) in enumerate(zip(MODES,LABELS,(
    'Standard accumulated value along the line of sight.',
    'Maximum : Show the peak value along the line of sight.',
    'Sum : Show the sum of the values along the line of sight.',
    'Mean : Show the mean value along the line of sight.',
    'Median : Show the median value along the line of sight.\nWarning : can be much slower than the other shaders.',
    'Minimum : Show the minimum value along the line of sight.')))]


def display_limits(scene,settings):
    from . import modes,volumes
    low,high=settings['low'],settings['high']
    if scene.frelled_encoding.renderer=='GPU' and scene.frelled.intensity_shading=='SUM' and modes.current(scene)=='3D':
        item=volumes.active(scene)
        count=max(map(len,item['manifest']['projections'].values())) if item else 1
        return min(0.,low*count),max(0.,high*count)
    return low,high

FRAGMENT='''
const vec2 decode=vec2(0);
float decoded(float s) {
    if(projection.encoding.z>0.0 && s>0.0 && s<1.0)
        s=exp((s-1.0)*projection.encoding.z)*(-expMinusOne(-s*projection.encoding.z))/projection.encoding.w;
    return projection.encoding.x+s*projection.encoding.y;
}
bool valueAt(int index, vec3 origin, vec3 ray, float enter, float leave, out float scalar) {
    int axis=int(projection.spec.x);
    if(abs(ray[axis])<1e-12) return false;
    float position=texelFetch(positions,ivec2(index,0),0).r;
    float t=(position-origin[axis])/ray[axis];
    if(t<enter || t>=leave) return false;
    vec3 point=origin+ray*t;
    vec2 uv=vec2(dot(projection.uMap,vec4(point,1)),dot(projection.vMap,vec4(point,1)));
    if(any(lessThan(uv,vec2(0))) || any(greaterThanEqual(uv,vec2(1)))) return false;
    scalar=sampleScalar(index,uv);
    return scalar>=0.0 && !isnan(scalar) && !isinf(scalar);
}
bool restrictRay(vec4 plane, vec3 origin, vec3 ray, inout float enter, inout float leave) {
    float distance=dot(plane,vec4(origin,1)), slope=dot(plane.xyz,ray);
    if(abs(slope)<1e-12) return distance>=0.0;
    if(slope>0.0) enter=max(enter,-distance/slope);
    else leave=min(leave,-distance/slope);
    return enter<leave;
}
void main() {
    vec2 ndc=uv*2.0-1.0;
    mat4 rows=transpose(projection.viewProjection);
    // Intersect the two screen planes at slice coordinate zero. Inverting the
    // production near/far matrix and unprojecting its endpoints loses precision
    // at a .001/10000 clipping range, especially as the viewer moves away.
    vec4 horizontal=rows[0]-ndc.x*rows[3], vertical=rows[1]-ndc.y*rows[3];
    int axis=int(projection.spec.x), u=(axis+1)%3, v=(axis+2)%3;
    float determinant=horizontal[u]*vertical[v]-horizontal[v]*vertical[u];
    if(abs(determinant)<1e-20) {fragColor=vec4(0);return;}
    vec3 origin=vec3(0),ray=vec3(0);
    origin[u]=(horizontal[v]*vertical.w-horizontal.w*vertical[v])/determinant;
    origin[v]=(horizontal.w*vertical[u]-horizontal[u]*vertical.w)/determinant;
    ray[axis]=1.0;
    ray[u]=(horizontal[v]*vertical[axis]-horizontal[axis]*vertical[v])/determinant;
    ray[v]=(horizontal[axis]*vertical[u]-horizontal[u]*vertical[axis])/determinant;
    float enter=-3.4e38,leave=3.4e38;
    if(!restrictRay(rows[3]+rows[2],origin,ray,enter,leave) ||
       !restrictRay(rows[3]-rows[2],origin,ray,enter,leave) ||
       !restrictRay(rows[3],origin,ray,enter,leave)) {fragColor=vec4(0);return;}
    if(options.z!=0) {
        float depth=texture(opaqueDepth,uv).r;
        if(options.w!=0) {
            if(depth>0.0 && !restrictRay(vec4(0,0,0,depthScale)-depth*rows[3],origin,ray,enter,leave)) {fragColor=vec4(0);return;}
        }
        else if(!restrictRay((depth*2.0-1.0)*rows[3]-rows[2],origin,ray,enter,leave)) {fragColor=vec4(0);return;}
    }
    for(int i=0;i<clipCount;i++) {
        if(!restrictRay(clip.planes[i],origin,ray,enter,leave)) {fragColor=vec4(0);return;}
    }
    if(enter>=leave) {fragColor=vec4(0);return;}
    int length=int(projection.spec.y),count=0;
    float sumValue=0.0,minimum=3.4e38,maximum=-3.4e38;
    for(int i=0;i<length;i++) {
        float scalar;
        if(!valueAt(i,origin,ray,enter,leave,scalar)) continue;
        count++;
        if(options.x==2 || options.x==3) sumValue+=decoded(scalar);
        minimum=min(minimum,scalar);maximum=max(maximum,scalar);
    }
    if(count==0) {fragColor=vec4(0);return;}
    float result=decoded(maximum);
    if(options.x==2) result=sumValue;
    if(options.x==3) result=sumValue/float(count);
    if(options.x==5) result=decoded(minimum);
    if(options.x==4) {
        int lowA=0,lowB=0,highA=int(projection.spec.z),highB=highA;
        int rankA=(count-1)/2,rankB=count/2;
        for(int bit=0;bit<int(projection.spec.w);bit++) {
            int midA=lowA+(highA-lowA)/2,midB=lowB+(highB-lowB)/2;
            int belowA=0,belowB=0;
            for(int i=0;i<length;i++) {
                float scalar;
                if(!valueAt(i,origin,ray,enter,leave,scalar)) continue;
                int code=projection.spec.w>20.0 ? floatBitsToInt(scalar) : int(round(scalar*projection.spec.z));
                if(code<=midA) belowA++; if(code<=midB) belowB++;
            }
            if(belowA>rankA) highA=midA; else lowA=midA+1;
            if(belowB>rankB) highB=midB; else lowB=midB+1;
        }
        float sa=projection.spec.w>20.0 ? intBitsToFloat(lowA) : float(lowA)/projection.spec.z;
        float sb=projection.spec.w>20.0 ? intBitsToFloat(lowB) : float(lowB)/projection.spec.z;
        result=(decoded(sa)+decoded(sb))*0.5;
    }
    if(isnan(result)||isinf(result)) {fragColor=vec4(0);return;}
    if(options.y!=0) {fragColor=vec4(result,float(count),1,1);return;}
    vec4 mapped=appearance((result-projection.encoding.x)/projection.encoding.y);
    mapped.rgb*=mapped.a;
    fragColor=mapped;
}
'''


class Renderer:
    continuous=True
    float_transfer=slice_gpu.Renderer.float_transfer

    def __init__(self,scalars,points,settings,storage='PNG16',*,limit=None):
        import gpu
        from gpu_extras.batch import batch_for_shader
        self.settings=dict(settings)
        self.count=len(scalars)
        self.size=(scalars[0].shape[1],scalars[0].shape[0])
        self.limit=min(gpu.capabilities.max_texture_size_get(),limit or max(4096,*self.size))
        if self.count>gpu.capabilities.max_texture_size_get():
            raise ValueError('Too many displayed planes for intensity shading. Increase the sparse factor')
        packed=slice_gpu.pack(scalars,self.limit)
        capacity=getattr(gpu.capabilities,'max_textures_frag_get',lambda:16)()-4
        if len(packed)>capacity: raise ValueError('Intensity shading exceeds the GPU page limit. Increase the sparse factor')
        p0,p1,p3=(Vector(points[0][i]) for i in (0,1,3))
        u,v=p1-p0,p3-p0
        normal=u.cross(v)
        self.axis=max(range(3),key=lambda a:abs(normal[a]))
        self.uMap=(*tuple(u/u.length_squared),-p0.dot(u)/u.length_squared)
        self.vMap=(*tuple(v/v.length_squared),-p0.dot(v)/v.length_squared)
        positions=np.asarray([quad[0][self.axis] for quad in points],np.float32)
        self.positions=gpu.types.GPUTexture((len(positions),1),format='R32F',
            data=gpu.types.Buffer('FLOAT',positions.size,positions))
        self.positions.filter_mode(False)
        self.codes,self.bits=(255,8) if storage=='PNG8' else ((65535,16) if storage=='PNG16' else (1065353216,30))
        interface=gpu.types.GPUStageInterfaceInfo('frelled_projection_uv');interface.smooth('VEC2','uv')
        info=gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0,'VEC2','position');info.vertex_out(interface);info.fragment_out(0,'VEC4','fragColor')
        info.typedef_source('''struct FrelledClip {vec4 planes[12];};
          struct ProjectionParameters {mat4 viewProjection;vec4 uMap;vec4 vMap;vec4 encoding;vec4 spec;};''')
        info.uniform_buf(0,'FrelledClip','clip');info.uniform_buf(1,'ProjectionParameters','projection')
        info.push_constant('INT','clipCount');info.push_constant('IVEC4','options')
        info.push_constant('FLOAT','depthScale')
        self.pages=[]
        self.maximum_pages=[]
        self.points=points
        self.maximum=None
        fetch=['float sampleScalar(int index,vec2 uv){','ivec2 pixel=ivec2(clamp(floor(uv*vec2(%d,%d)),vec2(0),vec2(%d,%d)));'%(*self.size,self.size[0]-1,self.size[1]-1)]
        for page_index,page in enumerate(packed):
            name='scalarPage'+str(page_index)
            info.sampler(page_index,'FLOAT_2D',name)
            start,count,cols,data=(page[k] for k in ('start','count','columns','data'))
            fetch.append('if(index<%d){int local=index-%d;return texelFetch(%s,ivec2((local%%%d)*%d,(local/%d)*%d)+pixel,0).r;}'%
                (start+count,start,name,cols,self.size[0],cols,self.size[1]))
            texture=gpu.types.GPUTexture((data.shape[1],data.shape[0]),format='R32F',
                data=gpu.types.Buffer('FLOAT',data.size,data.ravel()))
            texture.filter_mode(False);self.pages.append(texture)
            self.maximum_pages.append((texture,start,count,cols))
        fetch.append('return -1.0;}')
        for i,name in enumerate(('positions','opaqueDepth','parameters','transferMap'),start=len(packed)):
            info.sampler(i,'FLOAT_2D',name)
        info.vertex_source('void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}')
        # The source scalar has already been decoded before display remapping.
        appearance=slice_gpu.FLOAT_TRANSFER.replace('alpha *= scalar > 0.0 ? style.x : 0.0;','alpha *= style.x;')
        # Constant declaration must precede appearance(), which references decode.
        info.fragment_source('const vec2 decode=vec2(0);\n'+'\n'.join(fetch)+'\n'+appearance+'\n'+FRAGMENT.replace('const vec2 decode=vec2(0);',''))
        self.shader=gpu.shader.create_from_info(info)
        self.batch=batch_for_shader(self.shader,'TRI_FAN',{'position':[(-1,-1),(1,-1),(1,1),(-1,1)]})
        self.clipping=gpu_clipping.Buffer()
        self.uniform=None
        self.target=self.target_size=None
        self.ray_target=self.ray_target_size=None
        self.lookup=self.parameters=None
        self.parameter_values=self.palette_key=None
        self.uploads=0
        self.scalar_bytes=sum(page['data'].nbytes for page in packed)
        self.dummy_depth=gpu.types.GPUTexture((1,1),format='R32F',data=gpu.types.Buffer('FLOAT',1,[1.]))
        self.dummy_depth.filter_mode(False)

    def offscreen(self,width,height,matrix,reverse=False,*,format='RGBA16F',mode='MAXIMUM',
                  diagnostic=0,depth_pass=None,clip_planes=(),world=None,raster=True):
        import gpu
        key=(width,height,format,depth_pass is not None)
        if max(width,height)>gpu.capabilities.max_texture_size_get() or width*height*16>256*1024**2:
            raise ValueError('Intensity shading exceeds the viewport target budget')
        if raster and mode=='MAXIMUM' and diagnostic in (0,2) and width*height*32<=256*1024**2:
            from . import projection_raster
            if self.maximum is None:
                self.maximum=projection_raster.Maximum(self.maximum_pages,self.points,self.size,self.settings,self.axis,self.uMap,self.vMap)
            texture=self.maximum.offscreen(width,height,matrix,
                self.parameters if self.parameters is not None else self.dummy_depth,
                self.lookup if self.lookup is not None else self.dummy_depth,
                format=format,diagnostic=diagnostic==2,depth_pass=depth_pass,clip_planes=clip_planes,world=world)
            self.target=self.maximum.target
            self.target_size=None
            return texture
        if key!=self.ray_target_size:
            colour=gpu.types.GPUTexture((width,height),format=format)
            depth=gpu.types.GPUTexture((width,height),format='DEPTH_COMPONENT32F') if depth_pass else None
            if depth: depth.filter_mode(False)
            self.ray_target=(colour,gpu.types.GPUFrameBuffer(color_slots=(colour,)),depth,
                gpu.types.GPUFrameBuffer(depth_slot=depth) if depth else None)
            self.ray_target_size=key
        self.target,self.target_size=self.ray_target,self.ray_target_size
        colour,framebuffer,depth,depth_framebuffer=self.target
        old=gpu.state.depth_test_get(),gpu.state.depth_mask_get(),gpu.state.blend_get()
        viewport,scissor=gpu.state.viewport_get(),gpu.state.scissor_get()
        try:
            if depth_pass:
                with depth_framebuffer.bind():
                    gpu.state.viewport_set(0,0,width,height);gpu.state.scissor_set(0,0,width,height)
                    depth_pass()
            with framebuffer.bind():
                gpu.state.viewport_set(0,0,width,height);gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_test_set('NONE');gpu.state.depth_mask_set(False);gpu.state.blend_set('NONE')
                settings=self.settings
                span=transfer.log_span(settings) if settings['log'] else 0.
                values=np.asarray([*matrix.transposed()[0],*matrix.transposed()[1],*matrix.transposed()[2],*matrix.transposed()[3],
                    *self.uMap,*self.vMap,settings['low'],settings['high']-settings['low'],span,-math.expm1(-span),
                    self.axis,self.count,self.codes,self.bits],np.float32)
                if self.uniform is None: self.uniform=gpu.types.GPUUniformBuf(values)
                else: self.uniform.update(values)
                self.shader.bind()
                self.shader.uniform_block('projection',self.uniform)
                self.shader.uniform_block('clip',self.clipping.set(clip_planes,world if world is not None else Matrix.Identity(4)))
                self.shader.uniform_int('clipCount',len(clip_planes))
                depth_scale=getattr(depth_pass,'depth_scale',0.)
                self.shader.uniform_float('depthScale',depth_scale)
                self.shader.uniform_int('options',(MODES.index(mode),int(diagnostic),int(depth_pass is not None),int(depth_scale>0)))
                for i,texture in enumerate(self.pages):self.shader.uniform_sampler('scalarPage'+str(i),texture)
                self.shader.uniform_sampler('positions',self.positions)
                self.shader.uniform_sampler('opaqueDepth',depth if depth is not None else self.dummy_depth)
                self.shader.uniform_sampler('parameters',self.parameters if self.parameters is not None else self.dummy_depth)
                self.shader.uniform_sampler('transferMap',self.lookup if self.lookup is not None else self.dummy_depth)
                self.batch.draw(self.shader)
        finally:
            gpu.state.depth_test_set(old[0]);gpu.state.depth_mask_set(old[1]);gpu.state.blend_set(old[2])
            gpu.state.viewport_set(*viewport);gpu.state.scissor_set(*scissor)
        return colour

    def close(self):
        if self.maximum is not None:self.maximum.close()
        self.maximum=None
        self.target=self.target_size=None
        self.ray_target=self.ray_target_size=None
        self.pages.clear()
        self.maximum_pages.clear();self.points=None
        self.lookup=self.parameters=self.positions=self.dummy_depth=None
        self.clipping=self.uniform=self.shader=self.batch=None
