"""Ordered full-precision scalar pages and floating-point slice accumulation."""
import math
import numpy as np


def layout(width, height, count, limit, budget=None):
    """Full resolution scalar pages, each within the device dimension limit."""
    if min(width, height, count, limit) < 1 or max(width, height) > limit:
        raise ValueError('A scalar slice exceeds the texture limit')
    columns = min(limit // width, max(1, math.ceil(math.sqrt(count * height / width))))
    capacity = columns * (limit // height)
    result = []
    for start in range(0, count, capacity):
        length = min(count - start, capacity)
        cols = min(columns, length)
        rows = math.ceil(length / cols)
        result.append((start, length, cols, rows))
    if budget is not None and sum(cols * rows * width * height * 4 for _, _, cols, rows in result) > budget:
        raise ValueError('Scalar pages exceed the requested memory budget')
    return result


def pack(scalars, limit, budget=None):
    height, width = scalars[0].shape
    if any(s.shape != (height, width) for s in scalars):
        raise ValueError('All slices in a projection must have matching dimensions')
    pages = []
    for start, length, cols, rows in layout(width, height, len(scalars), limit, budget):
        data = np.zeros((rows * height, cols * width), dtype=np.float32)
        for local in range(length):
            x, y = local % cols * width, local // cols * height
            data[y:y + height, x:x + width] = scalars[start + local]
        pages.append(dict(start=start, count=length, columns=cols, data=data))
    return pages


def production_slices(ob, *, world=True, volume_id=None):
    """Read physical polygons and current image associations, including packed data."""
    from . import slice_mesh
    with slice_mesh.source(ob) as mesh:
        return mesh_slices(ob, mesh, world=world, volume_id=volume_id)


def mesh_slices(ob, mesh, *, world=True, volume_id=None):
    scalars, points, uvs = [], [], []
    uv = mesh.uv_layers['SliceUV']
    for polygon in mesh.polygons:
        material = mesh.materials[polygon.material_index]
        if volume_id is not None and material.get('frelled_volume_id') != volume_id:
            continue
        if len(polygon.vertices) != 4:
            raise ValueError('Expected production slice quads')
        image = next(n.image for n in material.node_tree.nodes if n.type == 'TEX_IMAGE')
        width, height = image.size
        rgba = np.empty(width * height * image.channels, dtype=np.float32)
        image.pixels.foreach_get(rgba)
        scalars.append(rgba.reshape(height, width, image.channels)[:, :, 0].copy())
        points.append([tuple(ob.matrix_world @ mesh.vertices[v].co if world else mesh.vertices[v].co)
                       for v in polygon.vertices])
        uvs.append([tuple(uv.data[loop].uv) for loop in polygon.loop_indices])
    return scalars, points, uvs


def production_spectral(ob):
    from . import spectral, slice_mesh
    with slice_mesh.source(ob) as mesh:
        uv = mesh.uv_layers[spectral.UV_NAME]
        return [[uv.data[loop].uv.x for loop in face.loop_indices] for face in mesh.polygons]


# Floating-point sources need a continuous transfer. The six parameter texels
# are the same ones read by the native appearance group (display_parameters).
FLOAT_TRANSFER = '''
float expMinusOne(float x) {
    return abs(x) < 0.01 ? x*(1.0+x*(0.5+x/6.0)) : exp(x)-1.0;
}
float remap(float s, vec2 limits, vec4 curve) {
    if (limits.x == limits.y) return 0.0;
    float q = clamp((s-limits.x)/(limits.y-limits.x), 0.0, 1.0);
    if (curve.x == 0.0 || q == 0.0 || q == 1.0) return q;
    float u = curve.w > 0.5 ? 1.0-q : q;
    float x = u*curve.z;
    float y = curve.x <= 1.0
        ? (x < 0.01 ? x*(1.0+x*(-0.5+x/3.0)) : log(1.0+x))/curve.x
        : (log(exp(-curve.x)+u*curve.y)+curve.x)/curve.x;
    return curve.w > 0.5 ? 1.0-y : y;
}
vec4 appearance(float scalar) {
    vec4 ranges = texelFetch(parameters, ivec2(0,0), 0);
    vec4 style = texelFetch(parameters, ivec2(1,0), 0);
    vec4 tint = texelFetch(parameters, ivec2(2,0), 0);
    float s = scalar;
    if (decode.x > 0.0 && s > 0.0 && s < 1.0)
        s = exp((s-1.0)*decode.x)*(-expMinusOne(-s*decode.x))/decode.y;
    float alpha = remap(s, ranges.xy, texelFetch(parameters, ivec2(4,0), 0));
    float colour = remap(s, ranges.zw, texelFetch(parameters, ivec2(5,0), 0));
    colour = clamp((colour-0.5)*style.z+style.w, 0.0, 1.0);
    if (tint.a > 0.5) alpha = clamp((alpha-0.5)*style.z+style.w, 0.0, 1.0);
    alpha *= scalar > 0.0 ? style.x : 0.0;
    vec3 rgb = texelFetch(parameters, ivec2(3,0), 0).r > 0.5
        ? texelFetch(transferMap, ivec2(min(int(colour*256.0),255),0), 0).rgb
        : vec3(colour);
    return vec4(rgb*tint.rgb, alpha < style.y ? 0.0 : alpha);
}
'''


class Renderer:
    def __init__(self, scalars, points, uvs, *, limit=None, budget=None, continuous=False, opaque=False,
                 spectral_coords=None):
        import gpu
        from gpu_extras.batch import batch_for_shader
        self.size = (scalars[0].shape[1], scalars[0].shape[0])
        self.pages = []
        self.lookup = None
        self.continuous = continuous
        self.velocity = spectral_coords is not None
        self.velocity_lookup = self.velocity_key = None
        self.parameters = None
        self.parameter_values = self.palette_key = None
        self.target = None
        self.target_size = None
        self.uploads = 0
        self.limit = min(gpu.capabilities.max_texture_size_get(), limit or max(4096,*self.size))
        packed = pack(scalars, self.limit, budget)
        interface = gpu.types.GPUStageInterfaceInfo('stage39a_slice')
        interface.smooth('VEC2', 'uv')
        interface.flat('VEC2', 'origin')
        info = gpu.types.GPUShaderCreateInfo()
        from . import gpu_clipping
        gpu_clipping.shader(info, interface)
        self.clipping = gpu_clipping.Buffer()
        info.vertex_in(0, 'VEC3', 'position')
        info.vertex_in(1, 'VEC2', 'texCoord')
        info.vertex_in(2, 'VEC2', 'tileOrigin')
        if self.velocity:
            interface.smooth('FLOAT', 'spectralCoordinate')
            info.vertex_in(3, 'FLOAT', 'channelCoordinate')
            info.sampler(4, 'FLOAT_2D', 'velocityMap')
        info.vertex_out(interface)
        info.push_constant('MAT4', 'viewProjection')
        info.push_constant('VEC2', 'tileSize')
        info.push_constant('INT', 'diagnostic')
        info.sampler(0, 'FLOAT_2D', 'scalarMap')
        info.sampler(1, 'FLOAT_2D', 'transferMap')
        info.sampler(3, 'FLOAT_2D', 'opaqueDepth')
        info.push_constant('FLOAT', 'depthScale')
        if continuous:
            info.sampler(2, 'FLOAT_2D', 'parameters')
            info.push_constant('VEC2', 'decode')
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.vertex_source('''
        void main() {
          uv=texCoord; origin=tileOrigin; clipPosition=position;
          gl_Position=viewProjection*vec4(position,1.0);
        ''' + ('spectralCoordinate=channelCoordinate;' if self.velocity else '') + '}')
        transfer = FLOAT_TRANSFER if continuous else '''
        vec4 appearance(float s) {
            int index=int(floor(clamp(s,0.0,1.0)*65535.0+0.5));
            return texelFetch(transferMap,ivec2(index%256,index/256),0);
        }'''
        if opaque:
            if not continuous:
                raise ValueError('Opaque slices require the continuous colour transfer')
            # Match the native 2D emission: encoded zero uses the colour-scale
            # minimum, and all samples are opaque regardless of opacity controls.
            transfer = transfer.replace('colour = clamp((colour-0.5)*style.z+style.w, 0.0, 1.0);',
                'colour = scalar > 0.0 ? clamp((colour-0.5)*style.z+style.w, 0.0, 1.0) : 0.0;')
            transfer = transfer.replace('alpha < style.y ? 0.0 : alpha', '1.0')
        info.fragment_source(transfer + '''
        void main() {''' + gpu_clipping.FRAGMENT + '''
          if(depthScale>0.0 && depthScale*gl_FragCoord.w<texelFetch(opaqueDepth,ivec2(gl_FragCoord.xy),0).r) discard;
          ivec2 pixel=ivec2(origin+clamp(floor(uv*tileSize),vec2(0),tileSize-vec2(1)));
          float s=texelFetch(scalarMap,pixel,0).r;
          fragColor=diagnostic==1 ? vec4(s,s,s,1.0) : appearance(s);
        ''' + ('''
          if(diagnostic==0) {
            float count=texelFetch(parameters,ivec2(3,0),0).b;
            float channel=clamp(floor(spectralCoordinate*count),0.0,count-1.0);
            int index=min(int(floor(channel/count*256.0)),255);
            fragColor.rgb=texelFetch(velocityMap,ivec2(index,0),0).rgb;
          }
        ''' if self.velocity else '') + '}')
        self.shader = gpu.shader.create_from_info(info)
        for page in packed:
            start, count, cols, data = (page[k] for k in ('start', 'count', 'columns', 'data'))
            positions, coords, origins, channels = [], [], [], []
            for local in range(count):
                positions.extend(points[start + local])
                coords.extend(uvs[start + local])
                origins.extend([(local % cols * self.size[0], local // cols * self.size[1])] * 4)
                if self.velocity:
                    channels.extend(spectral_coords[start + local])
            batches = []
            for order in (range(count), reversed(range(count))):
                indices = [tri for i in order for tri in ((4*i, 4*i+1, 4*i+2), (4*i, 4*i+2, 4*i+3))]
                attributes = dict(position=positions, texCoord=coords, tileOrigin=origins)
                if self.velocity:
                    attributes['channelCoordinate'] = channels
                batches.append(batch_for_shader(self.shader, 'TRIS', attributes, indices=indices))
            texture = gpu.types.GPUTexture((data.shape[1], data.shape[0]), format='R32F',
                data=gpu.types.Buffer('FLOAT', data.size, data.ravel()))
            texture.filter_mode(False)
            self.pages.append((texture, batches))
        self.scalar_bytes = sum(page['data'].nbytes for page in packed)

    def transfer(self, rgba):
        import gpu
        rgba = np.ascontiguousarray(rgba, dtype=np.float32).reshape(256, 256, 4)
        # GPUTexture has no in-place update API here. Replace only on appearance changes.
        self.lookup = gpu.types.GPUTexture((256, 256), format='RGBA32F',
            data=gpu.types.Buffer('FLOAT', rgba.size, rgba.ravel()))
        self.lookup.filter_mode(False)
        self.uploads += 1

    def float_transfer(self, group):
        import gpu
        nodes = group.nodes
        # Own the textures in this viewport's GPU context. Blender may replace
        # native image textures when the live controls change.
        values = tuple(nodes['Display parameters 0'].image.pixels[:])
        if values != self.parameter_values:
            self.parameters = gpu.types.GPUTexture((6, 1), format='RGBA32F',
                data=gpu.types.Buffer('FLOAT', len(values), values))
            self.parameter_values = values
        image = nodes['Palette'].image
        if image is None:
            self.lookup = self.parameters  # Greyscale never samples a palette.
            self.palette_key = None
        elif self.palette_key != image.as_pointer():
            self.lookup = gpu.types.GPUTexture((256, 1), format='RGBA32F',
                data=gpu.types.Buffer('FLOAT', 256*4, image.pixels[:]))
            self.palette_key = image.as_pointer()
        encoded = nodes['Live range'].inputs['Value'].links[0].from_node == nodes['Decoded linear']
        self.decode = (nodes['Transfer span'].outputs[0].default_value if encoded else 0.0,
                       nodes['Transfer denominator'].outputs[0].default_value)
        if getattr(self, 'velocity', False):
            image = nodes['Velocity palette'].image
            key = (image.as_pointer(), image.get('frelled_velocity_scheme'))
            if self.velocity_key != key:
                self.velocity_lookup = gpu.types.GPUTexture((256, 1), format='RGBA32F',
                    data=gpu.types.Buffer('FLOAT', 256*4, image.pixels[:]))
                self.velocity_lookup.filter_mode(False)
                self.velocity_key = key

    def update_plane(self, scalar):
        """Replace one channel without rebuilding its shader, quad or targets."""
        import gpu
        if len(self.pages) != 1 or scalar.shape != self.size[::-1]:
            raise ValueError('Replacement plane dimensions changed')
        texture = gpu.types.GPUTexture(self.size, format='R32F',
            data=gpu.types.Buffer('FLOAT', scalar.size, scalar.ravel()))
        texture.filter_mode(False)
        self.pages[0] = (texture, self.pages[0][1])
        self.uploads += 1

    def draw(self, matrix, reverse=False, *, diagnostic=0, depth='NONE', blend='ALPHA', clip_planes=(), world=None,
             opaque_depth=None, depth_scale=0.):
        import gpu
        old = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        try:
            gpu.state.depth_test_set(depth)
            gpu.state.depth_mask_set(False)
            gpu.state.blend_set(blend)
            self.shader.bind()
            from mathutils import Matrix
            self.shader.uniform_block('clip', self.clipping.set(clip_planes, world if world is not None else Matrix.Identity(4)))
            self.shader.uniform_int('clipCount', len(clip_planes))
            self.shader.uniform_float('viewProjection', matrix)
            self.shader.uniform_float('tileSize', self.size)
            self.shader.uniform_int('diagnostic', diagnostic)
            self.shader.uniform_sampler('transferMap', self.lookup)
            self.shader.uniform_sampler('opaqueDepth', opaque_depth if opaque_depth is not None else self.lookup)
            self.shader.uniform_float('depthScale',depth_scale)
            if self.continuous:
                self.shader.uniform_sampler('parameters', self.parameters)
                self.shader.uniform_float('decode', self.decode)
            if self.velocity:
                self.shader.uniform_sampler('velocityMap', self.velocity_lookup)
            for texture, batches in reversed(self.pages) if reverse else self.pages:
                self.shader.uniform_sampler('scalarMap', texture)
                batches[int(reverse)].draw(self.shader)
        finally:
            gpu.state.depth_test_set(old[0])
            gpu.state.depth_mask_set(old[1])
            gpu.state.blend_set(old[2])

    def offscreen(self, width, height, matrix, reverse=False, *, format='RGBA16F',
                  background=(0, 0, 0, 0), diagnostic=0, blend='ALPHA', depth_pass=None, clip_planes=(), world=None):
        import gpu
        depth_scale=getattr(depth_pass,'depth_scale',0.)
        key = (width, height, format, depth_pass is not None, depth_scale>0)
        if max(width,height)>gpu.capabilities.max_texture_size_get() or width*height*8>128*1024**2:
            raise ValueError('Viewport accumulation exceeds the GPU target budget')
        if self.target_size != key:
            # GPUOffScreen creation can disturb Blender's current overlay target.
            # Explicit texture/framebuffer ownership also avoids an unused depth buffer.
            texture = gpu.types.GPUTexture((width, height), format=format)
            depth = gpu.types.GPUTexture((width, height), format='DEPTH_COMPONENT32F') if depth_pass else None
            self.target = (texture, gpu.types.GPUFrameBuffer(color_slots=(texture,), depth_slot=None if depth_scale else depth), depth,
                           gpu.types.GPUFrameBuffer(depth_slot=depth) if depth_scale else None)
            self.target_size = key
        viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
        try:
            if depth_scale:
                with self.target[3].bind():
                    gpu.state.viewport_set(0,0,width,height)
                    gpu.state.scissor_set(0,0,width,height)
                    depth_pass()
            with self.target[1].bind():
                gpu.state.viewport_set(0, 0, width, height)
                gpu.state.scissor_set(0, 0, width, height)
                gpu.state.active_framebuffer_get().clear(color=background)
                if depth_pass and not depth_scale:
                    depth_pass()
                self.draw(matrix, reverse, diagnostic=diagnostic, blend=blend,
                          depth='LESS_EQUAL' if depth_pass and not depth_scale else 'NONE', clip_planes=clip_planes, world=world,
                          opaque_depth=self.target[2] if depth_scale else None,depth_scale=depth_scale)
        finally:
            gpu.state.viewport_set(*viewport)
            gpu.state.scissor_set(*scissor)
        return self.target[0]

    def close(self):
        self.target = None
        self.target_size = None
        self.pages.clear()
        self.parameters = self.lookup = self.shader = None
        self.velocity_lookup = self.velocity_key = None
        self.clipping = None


def pixels(texture):
    """Synchronous readback for test assertions only, never called by draw()."""
    data = np.array(texture.read())
    result = data.astype(np.float32).reshape(texture.height, texture.width, 4)
    return result/255 if data.dtype==np.uint8 else result
