"""Maximum selection through scalar depth, sharing the existing encoded pages."""
import math
import numpy as np
from mathutils import Matrix
from . import gpu_clipping, slice_gpu, transfer


class Maximum:
    def __init__(self, pages, points, size, settings, axis, u_map, v_map):
        import gpu
        from gpu_extras.batch import batch_for_shader
        self.size = size
        self.axis,self.u_map,self.v_map=axis,u_map,v_map
        self.sampling=None
        interface = gpu.types.GPUStageInterfaceInfo('frelled_maximum_uv')
        interface.flat('FLOAT', 'slice'); interface.flat('VEC2', 'origin')
        info = gpu.types.GPUShaderCreateInfo()
        gpu_clipping.shader(info, interface)
        info.vertex_in(0, 'VEC3', 'position'); info.vertex_in(1, 'VEC2', 'tileOrigin')
        info.vertex_out(interface); info.fragment_out(0, 'VEC4', 'fragColor')
        info.typedef_source('struct FrelledClip {vec4 planes[12];}; struct MaximumSampling {mat4 viewProjection;vec4 uMap;vec4 vMap;vec4 spec;};')
        info.uniform_buf(1,'MaximumSampling','sampling')
        info.push_constant('VEC2', 'tileSize')
        info.push_constant('VEC2', 'occlusion')
        info.sampler(0, 'FLOAT_2D', 'scalarMap'); info.sampler(1, 'FLOAT_2D', 'opaqueDepth')
        info.depth_write('ANY')
        info.vertex_source('void main(){slice=position[int(sampling.spec.x)];origin=tileOrigin;clipPosition=position;gl_Position=sampling.viewProjection*vec4(position,1);}')
        info.fragment_source('''void main(){
          vec2 ndc=gl_FragCoord.xy/sampling.spec.yz*2.0-1.0;
          mat4 rows=transpose(sampling.viewProjection);
          vec4 horizontal=rows[0]-ndc.x*rows[3],vertical=rows[1]-ndc.y*rows[3];
          int axis=int(sampling.spec.x),u=(axis+1)%3,v=(axis+2)%3;
          float determinant=horizontal[u]*vertical[v]-horizontal[v]*vertical[u];
          if(abs(determinant)<1e-20) discard;
          vec3 point=vec3(0);point[axis]=slice;
          // Use screen-plane equations rather than subpixel-quantised varying UVs.
          float h=horizontal.w+horizontal[axis]*slice,b=vertical.w+vertical[axis]*slice;
          point[u]=(horizontal[v]*b-h*vertical[v])/determinant;
          point[v]=(h*vertical[u]-horizontal[u]*b)/determinant;
          vec2 uv=vec2(dot(sampling.uMap,vec4(point,1)),dot(sampling.vMap,vec4(point,1)));
          if(any(lessThan(uv,vec2(0))) || any(greaterThanEqual(uv,vec2(1)))) discard;
        '''+gpu_clipping.FRAGMENT.replace('clipPosition','point')+'''
          if(occlusion.x>0.0){
            float surface=texelFetch(opaqueDepth,ivec2(gl_FragCoord.xy),0).r;
            if(occlusion.y>0.0 ? occlusion.y*gl_FragCoord.w<surface : gl_FragCoord.z>surface) discard;
          }
          ivec2 p=ivec2(origin+clamp(floor(uv*tileSize),vec2(0),tileSize-vec2(1)));
          float s=texelFetch(scalarMap,p,0).r;
          if(s<0.0 || isnan(s) || isinf(s)) discard;
          gl_FragDepth=s;fragColor=vec4(s,1,0,0);
        }''')
        self.shader = gpu.shader.create_from_info(info)
        self.pages = []
        for texture, start, count, cols in pages:
            positions, origins, indices = [], [], []
            for i in range(count):
                positions.extend(points[start+i])
                origins.extend([(i%cols*size[0], i//cols*size[1])]*4)
                indices.extend(((4*i,4*i+1,4*i+2),(4*i,4*i+2,4*i+3)))
            batch = batch_for_shader(self.shader, 'TRIS', dict(position=positions, tileOrigin=origins), indices=indices)
            self.pages.append((texture, batch))
        info = gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0, 'VEC2', 'position'); info.fragment_out(0, 'VEC4', 'fragColor')
        for i, name in enumerate(('winner', 'parameters', 'transferMap')):
            info.sampler(i, 'FLOAT_2D', name)
        info.push_constant('VEC4', 'encoding'); info.push_constant('INT', 'diagnostic')
        info.vertex_source('void main(){gl_Position=vec4(position,0,1);}')
        appearance = slice_gpu.FLOAT_TRANSFER.replace('alpha *= scalar > 0.0 ? style.x : 0.0;', 'alpha *= style.x;')
        info.fragment_source('const vec2 decode=vec2(0);\n'+appearance+'''
        void main(){
          vec2 value=texelFetch(winner,ivec2(gl_FragCoord.xy),0).rg;
          if(value.g==0.0){fragColor=vec4(0);return;}
          float s=value.r;
          if(encoding.z>0.0 && s>0.0 && s<1.0)
            s=exp((s-1.0)*encoding.z)*(-expMinusOne(-s*encoding.z))/encoding.w;
          float result=encoding.x+s*encoding.y;
          if(diagnostic!=0){fragColor=vec4(result,0,1,1);return;}
          fragColor=appearance((result-encoding.x)/encoding.y);fragColor.rgb*=fragColor.a;
        }''')
        self.map_shader = gpu.shader.create_from_info(info)
        self.batch = batch_for_shader(self.map_shader, 'TRI_FAN', {'position': [(-1,-1),(1,-1),(1,1),(-1,1)]})
        span = transfer.log_span(settings) if settings['log'] else 0.
        self.encoding = (settings['low'], settings['high']-settings['low'], span, -math.expm1(-span))
        self.clipping = gpu_clipping.Buffer()
        self.target = self.target_size = None

    def offscreen(self, width, height, matrix, parameters, lookup, *, format='RGBA16F', diagnostic=False,
                  depth_pass=None, clip_planes=(), world=None):
        import gpu
        key = (width, height, format, depth_pass is not None)
        if self.target_size != key:
            self.winner = gpu.types.GPUTexture((width,height), format='RG32F')
            self.depth = gpu.types.GPUTexture((width,height), format='DEPTH_COMPONENT32F')
            self.first = gpu.types.GPUFrameBuffer(color_slots=(self.winner,), depth_slot=self.depth)
            self.opaque = gpu.types.GPUTexture((width,height), format='DEPTH_COMPONENT32F') if depth_pass else None
            self.opaque_target = gpu.types.GPUFrameBuffer(depth_slot=self.opaque) if depth_pass else None
            colour = gpu.types.GPUTexture((width,height), format=format)
            self.target = (colour, gpu.types.GPUFrameBuffer(color_slots=(colour,)))
            self.target_size = key
        old = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
        try:
            if depth_pass:
                with self.opaque_target.bind():
                    gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                    depth_pass()
            with self.first.bind():
                gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_mask_set(True); self.first.clear(color=(0,0,0,0), depth=0)
                gpu.state.depth_test_set('GREATER_EQUAL'); gpu.state.blend_set('NONE')
                shader = self.shader; shader.bind()
                values=np.asarray([*matrix.transposed()[0],*matrix.transposed()[1],*matrix.transposed()[2],*matrix.transposed()[3],
                    *self.u_map,*self.v_map,self.axis,width,height,0],np.float32)
                if self.sampling is None:self.sampling=gpu.types.GPUUniformBuf(values)
                else:self.sampling.update(values)
                shader.uniform_block('sampling',self.sampling);shader.uniform_float('tileSize',self.size)
                shader.uniform_block('clip',self.clipping.set(clip_planes,world if world is not None else Matrix.Identity(4)))
                shader.uniform_int('clipCount',len(clip_planes))
                shader.uniform_float('occlusion',(int(depth_pass is not None),getattr(depth_pass,'depth_scale',0.)))
                shader.uniform_sampler('opaqueDepth',self.opaque if self.opaque is not None else self.pages[0][0])
                for texture, batch in self.pages:
                    shader.uniform_sampler('scalarMap',texture); batch.draw(shader)
            with self.target[1].bind():
                gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_mask_set(False); gpu.state.depth_test_set('NONE')
                shader = self.map_shader; shader.bind()
                shader.uniform_float('encoding',self.encoding); shader.uniform_int('diagnostic',int(diagnostic))
                shader.uniform_sampler('winner',self.winner)
                shader.uniform_sampler('parameters',parameters); shader.uniform_sampler('transferMap',lookup)
                self.batch.draw(shader)
        finally:
            gpu.state.depth_test_set(old[0]); gpu.state.depth_mask_set(old[1]); gpu.state.blend_set(old[2])
            gpu.state.viewport_set(*viewport); gpu.state.scissor_set(*scissor)
        return self.target[0]

    def close(self):
        self.pages.clear()
        self.shader = self.map_shader = self.batch = self.clipping = self.sampling = None
        self.target = self.first = self.winner = self.depth = self.opaque = self.opaque_target = None
