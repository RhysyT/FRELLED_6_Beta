"""Linear camera composition for Direct GPU FITS and GPU particle exports."""
import bpy
from mathutils import Matrix, Vector


def capture(context, cam):
    from . import direct_gpu
    # Recording keeps its live GPU preview between frames. Suppress draw handlers
    # only while the explicit offscreen pass owns native FITS visibility.
    scene = context.scene
    resume = any(direct_gpu.MARKER in ob for _, ob in direct_gpu.projection_objects(scene))
    with direct_gpu.suspended(scene):
        try:
            return _capture(context, cam)
        finally:
            if resume and scene.frelled_encoding.renderer == 'GPU':
                direct_gpu.suppress(scene)  # Avoid a native accumulation flash between frames.


def _capture(context, cam):
    """Return an owned image, or None when Blender's native operator suffices.

    Called inside figure_export.capture_state, which applies axes, material
    clipping, region visibility and background state. The wrapper pauses drawing.
    The native scene supplies colour. FITS uses the existing bounded opaque-depth
    pass, followed by the particles' separate depth pass (accepted limited occlusion).
    Colour management is applied once, by Image.save_render.
    """
    from . import direct_gpu, geometry, gpu_clipping, opaque_gpu, figure_capture
    from . import particle_runtime, particle_render
    scene = context.scene
    renderers = []
    for component in sorted(scene.frelled_particles.components, key=lambda c: c.mode == 'SPH'):
        entry = particle_runtime.entries.get(particle_runtime.key(component))
        renderer = entry.get('renderer') if entry and component.visible else None
        if isinstance(renderer, particle_render.QuadRenderer):
            renderers.append(renderer)
    source = group = None
    if scene.frelled_encoding.renderer == 'GPU' and scene.get('frelled_dataset'):
        source, group, reason = direct_gpu.eligible(scene, capture=True)
        if reason not in ('', 'All volumes are hidden', 'FITS display is hidden', 'FITS geometry is hidden'):
            raise RuntimeError('Direct GPU export is unavailable: '+reason)
    if source is None and not renderers:
        return None
    import gpu
    from gpu_extras.batch import batch_for_shader
    p = cam.data.frelled_image
    if source is not None and max(p.width, p.height) > 4096:
        raise ValueError('Direct GPU export supports up to 4096 pixels on each side.')
    view = cam.matrix_world.normalized().inverted()
    projection = cam.calc_matrix_camera(context.evaluated_depsgraph_get(), x=p.width, y=p.height,
                                       scale_x=1., scale_y=1.)
    matrix = projection @ view
    display = []
    offscreen = image = None
    old = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
    viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
    try:
        if source is not None:
            # Keep native FITS out of both the colour and opaque-depth passes.
            display = [(ob, ob.display_type) for _, ob in direct_gpu.projection_objects(scene)]
            for ob, _ in display:
                ob.display_type = 'BOUNDS'
            context.view_layer.update()
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            offscreen = gpu.types.GPUOffScreen(p.width, p.height, format='RGBA16F')
            offscreen.draw_view3d(scene, context.view_layer, context.space_data, context.region,
                                 view, projection, do_color_management=False, draw_background=True)
            texture = None
            if source is not None:
                entry = direct_gpu.prepare(context, source, scene['frelled_projection'], group)
                depth = opaque_gpu.prepare(context, legacy=not entry['reduction'], matrix=matrix,
                    perspective=cam.data.type=='PERSP', clip_start=cam.data.clip_start)
                planes = gpu_clipping.viewport(context.space_data)
                if p.clip_fits:
                    target = cam['frelled_camera_region']
                    for normal, low, high in figure_capture.box_parameters(target, context.evaluated_depsgraph_get()):
                        planes.extend([(*normal, -low), (*(-v for v in normal), high)])
                direction = source.matrix_world.to_3x3().transposed() @ (cam.matrix_world.to_quaternion() @ Vector((0,0,1)))
                reverse = direction[geometry.AXES[scene['frelled_projection']]] < 0
                texture = entry['renderer'].offscreen(p.width, p.height, matrix @ source.matrix_world,
                    reverse, depth_pass=depth, clip_planes=planes, world=source.matrix_world,
                    **({'mode': scene.frelled.intensity_shading} if entry['reduction'] else {}))
            with offscreen.bind():
                gpu.state.viewport_set(0, 0, p.width, p.height)
                gpu.state.scissor_set(0, 0, p.width, p.height)
                gpu.state.face_culling_set('NONE')
                if texture is not None:
                    # Export scene-linear values. The viewport compositor's display
                    # compensation belongs only to Blender's POST_VIEW draw stage.
                    shader = gpu.shader.from_builtin('IMAGE')
                    quad = batch_for_shader(shader, 'TRI_FAN',
                        dict(pos=((-1,-1),(1,-1),(1,1),(-1,1)),
                             texCoord=((0,0),(1,0),(1,1),(0,1))))
                    gpu.matrix.load_matrix(Matrix.Identity(4))
                    gpu.matrix.load_projection_matrix(Matrix.Identity(4))
                    gpu.state.depth_test_set('NONE')
                    gpu.state.depth_mask_set(False)
                    gpu.state.blend_set('ALPHA_PREMULT')
                    texture.filter_mode(False)
                    shader.bind()
                    shader.uniform_sampler('image', texture)
                    quad.draw(shader)
                gpu.state.depth_mask_set(True)
                gpu.state.active_framebuffer_get().clear(depth=1.)
                for renderer in renderers:
                    renderer.draw(view=view, projection=matrix)
                pixels = gpu.state.active_framebuffer_get().read_color(0,0,p.width,p.height,4,0,'FLOAT')
                pixels.dimensions = p.width*p.height*4
            image = bpy.data.images.new('FRELLED offscreen frame', width=p.width, height=p.height,
                                        alpha=True, float_buffer=True)
            image.pixels.foreach_set(pixels)
        return image
    except Exception:
        if image is not None:
            bpy.data.images.remove(image)
        raise
    finally:
        if offscreen is not None:
            offscreen.free()
        gpu.state.depth_test_set(old[0])
        gpu.state.depth_mask_set(old[1])
        gpu.state.blend_set(old[2])
        gpu.state.viewport_set(*viewport)
        gpu.state.scissor_set(*scissor)
        for ob, value in display:
            ob.display_type = value
