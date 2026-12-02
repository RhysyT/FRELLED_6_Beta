"""Historical Maximum timing prototype with interpolated UVs.

Production uses viewer.projection_raster's screen-plane sampling instead.
"""
import math
import gpu
from gpu_extras.batch import batch_for_shader
from viewer import slice_gpu, transfer


class RasterMaximum:
    def __init__(self, source, appearance, settings):
        self.source, self.appearance = source, appearance
        interface = gpu.types.GPUStageInterfaceInfo('maximum_probe_uv')
        interface.smooth('VEC2', 'uv'); interface.flat('VEC2', 'origin')
        info = gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0, 'VEC3', 'position'); info.vertex_in(1, 'VEC2', 'texCoord'); info.vertex_in(2, 'VEC2', 'tileOrigin')
        info.vertex_out(interface); info.fragment_out(0, 'VEC4', 'fragColor')
        info.push_constant('MAT4', 'viewProjection'); info.push_constant('VEC2', 'tileSize')
        info.sampler(0, 'FLOAT_2D', 'scalarMap'); info.depth_write('ANY')
        info.vertex_source('void main(){uv=texCoord;origin=tileOrigin;gl_Position=viewProjection*vec4(position,1);}')
        info.fragment_source('''void main(){
          ivec2 p=ivec2(origin+clamp(floor(uv*tileSize),vec2(0),tileSize-vec2(1)));
          float s=texelFetch(scalarMap,p,0).r;
          if(s<0.0) discard;
          gl_FragDepth=s;fragColor=vec4(s,0,0,1);
        }''')
        self.shader = gpu.shader.create_from_info(info)
        info = gpu.types.GPUShaderCreateInfo()
        info.vertex_in(0, 'VEC2', 'position'); info.fragment_out(0, 'VEC4', 'fragColor')
        for i, name in enumerate(('winner', 'parameters', 'transferMap')):
            info.sampler(i, 'FLOAT_2D', name)
        info.push_constant('VEC4', 'encoding')
        info.vertex_source('void main(){gl_Position=vec4(position,0,1);}')
        info.fragment_source('const vec2 decode=vec2(0);\n'+slice_gpu.FLOAT_TRANSFER+'''
        void main(){
          vec4 value=texelFetch(winner,ivec2(gl_FragCoord.xy),0);
          if(value.a==0.0){fragColor=vec4(0);return;}
          float s=value.r;
          if(encoding.z>0.0 && s>0.0 && s<1.0)
            s=exp((s-1.0)*encoding.z)*(-expMinusOne(-s*encoding.z))/encoding.w;
          fragColor=appearance(s);fragColor.rgb*=fragColor.a;
        }''')
        self.map_shader = gpu.shader.create_from_info(info)
        self.batch = batch_for_shader(self.map_shader, 'TRI_FAN', {'position': [(-1,-1),(1,-1),(1,1),(-1,1)]})
        span = transfer.log_span(settings) if settings['log'] else 0.
        self.encoding = (settings['low'], settings['high']-settings['low'], span, -math.expm1(-span))
        self.size = None

    def offscreen(self, width, height, matrix):
        if self.size != (width, height):
            self.winner = gpu.types.GPUTexture((width, height), format='RGBA32F')
            self.depth = gpu.types.GPUTexture((width, height), format='DEPTH_COMPONENT32F')
            self.first = gpu.types.GPUFrameBuffer(color_slots=(self.winner,), depth_slot=self.depth)
            colour = gpu.types.GPUTexture((width, height), format='RGBA16F')
            self.target = (colour, gpu.types.GPUFrameBuffer(color_slots=(colour,)))
            self.size = (width, height)
        old = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
        try:
            with self.first.bind():
                gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_mask_set(True); self.first.clear(color=(0,0,0,0), depth=0)
                gpu.state.depth_test_set('GREATER_EQUAL'); gpu.state.blend_set('NONE')
                shader = self.shader; shader.bind()
                shader.uniform_float('viewProjection', matrix); shader.uniform_float('tileSize', self.source.size)
                for texture, batches in self.source.pages:
                    shader.uniform_sampler('scalarMap', texture); batches[0].draw(shader)
            with self.target[1].bind():
                gpu.state.viewport_set(0,0,width,height); gpu.state.scissor_set(0,0,width,height)
                gpu.state.depth_mask_set(False); gpu.state.depth_test_set('NONE')
                shader = self.map_shader; shader.bind()
                shader.uniform_float('encoding', self.encoding)
                shader.uniform_sampler('winner', self.winner)
                shader.uniform_sampler('parameters', self.appearance.parameters)
                shader.uniform_sampler('transferMap', self.appearance.lookup)
                self.batch.draw(shader)
        finally:
            gpu.state.depth_test_set(old[0]); gpu.state.depth_mask_set(old[1]); gpu.state.blend_set(old[2])
            gpu.state.viewport_set(*viewport); gpu.state.scissor_set(*scissor)
        return self.target[0]

    def close(self):
        self.source = self.appearance = self.shader = self.map_shader = self.batch = None
        self.target = self.first = self.winner = self.depth = None
