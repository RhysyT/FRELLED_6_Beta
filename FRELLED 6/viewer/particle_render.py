"""Sharp and fuzzy particle rectangles adapted from the Stage 18 QuadRenderer."""
import math

import bpy
import numpy as np


def shader():
    import gpu
    info = gpu.types.GPUShaderCreateInfo()
    interface = gpu.types.GPUStageInterfaceInfo('frelled_particles')
    interface.smooth('VEC2', 'uv')
    interface.flat('VEC4', 'particleColor')
    info.vertex_in(0, 'VEC2', 'corner')
    info.vertex_out(interface)
    info.push_constant('MAT4', 'viewProjection')
    info.push_constant('VEC4', 'viewRight')
    info.push_constant('VEC4', 'viewUp')
    info.sampler(0, 'FLOAT_2D', 'positionRadius')
    info.sampler(1, 'FLOAT_2D', 'colors')
    info.fragment_out(0, 'VEC4', 'fragColor')
    info.vertex_source('''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec4 pr=texelFetch(positionRadius,at,0);
      particleColor=texelFetch(colors,at,0); uv=corner;
      vec3 offset=(viewRight.xyz*corner.x+viewUp.xyz*corner.y)*pr.w;
      gl_Position=viewProjection*vec4(pr.xyz+offset,1.0);
    }''')
    info.fragment_source('''
    float halo_profile(float radius) {
      return 1.0-smoothstep(0.0,1.0,radius);
    }
    void main() {
      float r=length(uv);
      if(r>1.0 || particleColor.a<=0.0) discard;
      if(viewRight.w>0.5) {
        float a=particleColor.a*halo_profile(r);
        fragColor=vec4(particleColor.rgb*a,a);
      } else {
        fragColor=particleColor;
      }
    }''')
    return gpu.shader.create_from_info(info)


class QuadRenderer:
    """Defer all GPU resource creation to a real viewport draw context."""
    def __init__(self, scene):
        self.scene = scene
        self.shader = None
        self.textures = []
        self.counts = []
        self.dirty = True
        self.soft = False

    def update(self, data):
        self.data = data
        self.dirty = True

    def draw(self, *, view=None, projection=None):
        import gpu
        from gpu_extras.batch import batch_for_shader
        if self.shader is None:
            self.shader = shader()
            self.batch = batch_for_shader(self.shader, 'TRIS',
                {'corner': ((-1, -1), (1, -1), (1, 1), (-1, 1))},
                indices=((0, 1, 2), (0, 2, 3)))
        if self.dirty:
            # Split only at the hardware texture limit, keeping every particle.
            capacity = 1024 * gpu.capabilities.max_texture_size_get()
            self.textures = []
            self.counts = []
            for start in range(0, len(self.data), capacity):
                chunk = self.data[start:start+capacity]
                height = max(1, math.ceil(len(chunk)/1024))
                padded = np.zeros((height*1024, 8), 'f4')
                padded[:len(chunk)] = chunk
                self.textures.extend(gpu.types.GPUTexture((1024, height), format='RGBA32F',
                    data=gpu.types.Buffer('FLOAT', height*1024*4, padded[:, cols].copy().ravel()))
                    for cols in (slice(0, 4), slice(4, 8)))
                self.counts.append(len(chunk))
            self.dirty = False
        rv = bpy.context.region_data
        view = view if view is not None else rv.view_matrix
        projection = projection if projection is not None else rv.perspective_matrix
        depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        try:
            gpu.state.depth_test_set('LESS_EQUAL')
            # Halos add premultiplied light, respecting opaque scene depth without
            # writing depth against one another. Sharp N-body behaviour is unchanged.
            opaque = not self.soft and bool(np.all(self.data[:, 7] >= 1))
            gpu.state.depth_mask_set(opaque)
            gpu.state.blend_set('ADDITIVE_PREMULT' if self.soft else 'NONE' if opaque else 'ALPHA')
            inv = view.inverted()
            sh = self.shader
            sh.bind()
            sh.uniform_float('viewProjection', projection)
            sh.uniform_float('viewRight', (*inv.col[0].to_3d(), float(self.soft)))
            sh.uniform_float('viewUp', (*inv.col[1].to_3d(), 0))
            for index, count in enumerate(self.counts):
                sh.uniform_sampler('positionRadius', self.textures[2*index])
                sh.uniform_sampler('colors', self.textures[2*index+1])
                self.batch.draw_instanced(sh, instance_count=count)
        finally:
            gpu.state.depth_test_set(depth)
            gpu.state.depth_mask_set(mask)
            gpu.state.blend_set(blend)

    def close(self):
        self.textures = []
        self.counts = []
        self.shader = None


class NativeRenderer:
    def __init__(self, scene, token):
        pc = bpy.data.pointclouds.new('N-body frame buffer')
        pc.attributes.new('radius', 'FLOAT', 'POINT')
        pc.attributes.new('color', 'FLOAT_COLOR', 'POINT')
        self.ob = bpy.data.objects.new('N-body particles', pc)
        self.ob['frelled_nbody_runtime'] = token
        scene.collection.objects.link(self.ob)
        mat = bpy.data.materials.new('N-body colour and opacity')
        mat.use_nodes = True
        mat.surface_render_method = 'BLENDED'
        mat.use_transparency_overlap = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        output = nodes.new('ShaderNodeOutputMaterial')
        attr = nodes.new('ShaderNodeAttribute')
        attr.attribute_name = 'color'
        emission = nodes.new('ShaderNodeEmission')
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mix = nodes.new('ShaderNodeMixShader')
        links.new(attr.outputs['Color'], emission.inputs['Color'])
        links.new(attr.outputs['Alpha'], mix.inputs[0])
        links.new(transparent.outputs[0], mix.inputs[1])
        links.new(emission.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs['Surface'])
        pc.materials.append(mat)

    def update(self, data):
        pc = self.ob.data
        if len(pc.points) != len(data):
            pc.resize(len(data))
        pc.attributes['position'].data.foreach_set('vector', data[:, :3].copy().ravel())
        pc.attributes['radius'].data.foreach_set('value', data[:, 3].copy())
        pc.attributes['color'].data.foreach_set('color', data[:, 4:8].copy().ravel())
        pc.update_tag()

    def close(self):
        remove_native(self.ob)


def remove_native(ob):
    pc = ob.data
    mats = list(pc.materials)
    bpy.data.objects.remove(ob, do_unlink=True)
    if pc.users == 0:
        bpy.data.pointclouds.remove(pc)
    for mat in mats:
        if mat.users == 0:
            bpy.data.materials.remove(mat)
