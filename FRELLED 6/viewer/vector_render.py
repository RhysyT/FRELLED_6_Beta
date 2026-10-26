"""Instanced GPU line arrows, adapted from the accepted vector prototype."""
import math

import bpy
import numpy as np


def shader():
    import gpu
    info = gpu.types.GPUShaderCreateInfo()
    info.vertex_in(0, 'VEC2', 'glyph')
    info.push_constant('MAT4', 'viewProjection')
    info.push_constant('VEC4', 'scales')
    info.push_constant('VEC4', 'colour')
    info.sampler(0, 'FLOAT_2D', 'positions')
    info.sampler(1, 'FLOAT_2D', 'directions')
    info.fragment_out(0, 'VEC4', 'fragColour')
    info.vertex_source('''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec3 start=texelFetch(positions,at,0).xyz;
      vec3 v=texelFetch(directions,at,0).xyz*scales.x;
      vec3 direction=v/max(length(v),1e-20);
      vec3 side=cross(direction,vec3(0,0,1));
      if(length(side)<1e-6) side=cross(direction,vec3(0,1,0));
      side/=max(length(side),1e-20);
      vec3 tip=start+v;
      vec3 p=scales.z>0.5 ? tip+length(v)*scales.y*(glyph.x*direction+glyph.y*side)
                               : start+glyph.x*v;
      gl_Position=viewProjection*vec4(p,1.0);
    }''')
    info.fragment_source('void main(){fragColour=colour;}')
    return gpu.shader.create_from_info(info)


class GPUVectors:
    def __init__(self, data):
        self.data = data
        self.shader = None
        self.textures = []
        self.dirty = True

    def update(self, data):
        self.data = data
        self.dirty = True

    def draw(self, props):
        import gpu
        from gpu_extras.batch import batch_for_shader
        if not len(self.data) or props.length == 0:
            return
        if self.shader is None:
            self.shader = shader()
            self.shaft = batch_for_shader(self.shader, 'LINES', {'glyph': ((0, 0), (1, 0))})
            self.head = batch_for_shader(self.shader, 'LINES',
                {'glyph': ((0, 0), (-.25, .12), (0, 0), (-.25, -.12))})
        if self.dirty:
            height = max(1, math.ceil(len(self.data)/1024))
            textures = []
            for cols in (slice(0, 3), slice(3, 6)):
                padded = np.zeros((height*1024, 4), 'f4')
                padded[:len(self.data), :3] = self.data[:, cols]
                textures.append(gpu.types.GPUTexture((1024, height), format='RGBA32F',
                    data=gpu.types.Buffer('FLOAT', padded.size, padded.ravel())))
            self.textures = textures
            self.dirty = False
        depth, mask = gpu.state.depth_test_get(), gpu.state.depth_mask_get()
        blend, width = gpu.state.blend_get(), gpu.state.line_width_get()
        try:
            gpu.state.depth_test_set('LESS_EQUAL')
            gpu.state.depth_mask_set(False)
            gpu.state.blend_set('NONE')
            gpu.state.line_width_set(1.5*props.thickness)
            sh = self.shader
            sh.bind()
            sh.uniform_float('viewProjection', bpy.context.region_data.perspective_matrix)
            for name, texture in zip(('positions', 'directions'), self.textures):
                sh.uniform_sampler(name, texture)
            for batch, colour, head in ((self.shaft, props.line_colour, False),
                                        (self.head, props.arrow_colour, True)):
                if head and props.arrow_size == 0:
                    continue
                sh.uniform_float('scales', (props.length, props.arrow_size, float(head), 0))
                sh.uniform_float('colour', (*colour, 1))
                batch.draw_instanced(sh, instance_count=len(self.data))
        finally:
            gpu.state.depth_test_set(depth)
            gpu.state.depth_mask_set(mask)
            gpu.state.blend_set(blend)
            gpu.state.line_width_set(width)

    def close(self):
        self.textures = []
        self.shader = None
        self.dirty = True
