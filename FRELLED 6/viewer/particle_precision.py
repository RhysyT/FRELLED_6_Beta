"""Optional floating-point accumulation for the live GPU particle pass.

Native-scene depth is unavailable through the public GPU API. This retains the
preview's separate depth pass and the existing mixed-scene occlusion limitation.
"""
import bpy

_targets = {}
_shader = None
_quad = None


def changed(self, context):
    from . import particle_runtime
    particle_runtime.redraw()


def clear():
    global _shader, _quad
    _targets.clear()
    _quad = _shader = None


def target(width, height):
    import gpu
    context = bpy.context
    key = (context.scene.as_pointer(), context.window.as_pointer(), context.region.as_pointer())
    existing = _targets.get(key)
    if existing is None or existing[0] != (width, height):
        color = gpu.types.GPUTexture((width, height), format='RGBA16F')
        depth = gpu.types.GPUTexture((width, height), format='DEPTH_COMPONENT32F')
        framebuffer = gpu.types.GPUFrameBuffer(color_slots=(color,), depth_slot=depth)
        existing = _targets[key] = ((width, height), color, depth, framebuffer)
    return existing[1], existing[3]


def compositor():
    global _shader, _quad
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _shader is None:
        info = gpu.types.GPUShaderCreateInfo()
        interface = gpu.types.GPUStageInterfaceInfo('frelled_precision_uv')
        interface.smooth('VEC2', 'uv')
        info.vertex_in(0, 'VEC2', 'pos')
        info.vertex_out(interface)
        info.sampler(0, 'FLOAT_2D', 'image')
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.vertex_source('void main() { uv=pos*0.5+0.5; gl_Position=vec4(pos,0.0,1.0); }')
        # The overlay target encodes linear shader output to sRGB on write.
        info.fragment_source('void main() { fragColor=texture(image,uv); }')
        _shader = gpu.shader.create_from_info(info)
        _quad = batch_for_shader(_shader, 'TRIS', {'pos': ((-1,-1), (1,-1), (1,1), (-1,1))},
                                 indices=((0,1,2), (0,2,3)))
    return _shader, _quad


def draw(renderers):
    """Draw sharp-over and SPH-additive groups, reusing one viewport allocation."""
    if not renderers:
        return
    import gpu
    view = bpy.context.region_data
    viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
    depth, mask, blend = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
    shader, quad = compositor()
    color, framebuffer = target(viewport[2], viewport[3])
    try:
        first = True
        for soft in (False, True):
            group = [renderer for renderer in renderers if renderer.soft == soft]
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
            shader.bind()
            shader.uniform_sampler('image', color)
            quad.draw(shader)
            first = False
    finally:
        gpu.state.viewport_set(*viewport)
        gpu.state.scissor_set(*scissor)
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(mask)
        gpu.state.blend_set(blend)
