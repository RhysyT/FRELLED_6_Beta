"""Particle endpoint appearance and frame application for display animations."""
from pathlib import Path

import bpy

from . import particle_runtime as runtime, particles

READER = ('filepath', 'animation_source', 'particles_per_frame', 'start_frame', 'end_frame')
FIXED = ('name', 'visible', 'mode', 'display_method', 'opacity_source', 'colour_source',
         'size_source', 'colour_scheme', 'opacity_log', 'colour_log',
         'enable_display_controls', 'display_independent_colours', 'vector_enabled')


def snapshot(scene):
    from .animation_setup import properties
    from . import cache
    result = {}
    for component in scene.frelled_particles.components:
        if not component.loaded:
            continue
        uid = runtime.key(component)[1]
        fixed = properties(component, READER + FIXED)
        fixed['filepath'] = str(Path(bpy.path.abspath(component.filepath)).resolve())
        source = runtime.entries[runtime.key(component)]['source']
        paths = source.files.values() if source.files is not None else [source.path]
        result[uid] = dict(fixed=fixed, sources={str(path): cache.identity(path) for path in paths},
            cuts={k: v for k, v in component.items() if k.startswith(('display_live_', 'display_colour_'))},
            opacity=component.opacity if component.opacity_source == 'CUSTOM' else component.opacity_multiplier,
            colour=list(component.colour),
            size=component.size if component.size_source == 'CUSTOM' else component.size_multiplier)
    selected = particles.active(scene)
    active = selected.uid if selected and selected.uid in result else next(iter(result), None)
    return result, active


def apply(scene, state):
    expected = state.get('particles')
    if expected is None:
        return  # Earlier animation packages retain their saved-scene behaviour.
    for component in scene.frelled_particles.components:
        if component.uid not in expected:
            runtime.unload(component)
            continue
        item = expected[component.uid]
        fixed = item['fixed']
        entry = runtime.entries.get(runtime.key(component))
        changed = not entry or any(getattr(component, k) != fixed[k] for k in READER)
        previous, runtime.busy = runtime.busy, True
        try:
            for key in READER:
                setattr(component, key, fixed[key])
        finally:
            runtime.busy = previous
        if changed and not runtime.load(component, apply_timeline=False):
            raise ValueError('Could not load particle component "'+fixed['name']+'": '+component.status)
        previous, runtime.busy = runtime.busy, True
        try:
            for key in FIXED:
                setattr(component, key, fixed[key])
            for key, value in item.get('cuts', {}).items():
                component[key] = value
            setattr(component, 'opacity' if component.opacity_source == 'CUSTOM' else 'opacity_multiplier', item['opacity'])
            component.colour = item['colour']
            setattr(component, 'size' if component.size_source == 'CUSTOM' else 'size_multiplier', item['size'])
        finally:
            runtime.busy = previous
        runtime.entries[runtime.key(component)]['animation_frame'] = state['frame']
        runtime.update(component)
        if component.visible and not component.particle_count:
            raise ValueError('Could not display particle component "'+fixed['name']+'": '+component.status)
    missing = set(expected) - {c.uid for c in scene.frelled_particles.components}
    if missing:
        raise ValueError('The prepared scene is missing particle components: '+', '.join(sorted(missing)))


def capture(context, cam):
    """Include the GPU particle passes omitted by Blender's viewport-render operator.

    The native scene is drawn first. Blender copies its colour, but not its
    depth, into this offscreen target. GPU particles share their own depth pass,
    retaining sharp-before-fuzzy ordering. FITS/particle occlusion remains the
    existing unsupported case.
    """
    from .particle_render import QuadRenderer
    renderers = []
    for c in sorted(context.scene.frelled_particles.components, key=lambda c: c.mode == 'SPH'):
        entry = runtime.entries.get(runtime.key(c))
        renderer = entry.get('renderer') if entry and c.visible else None
        if isinstance(renderer, QuadRenderer): renderers.append(renderer)
    if not renderers:
        return None
    import gpu
    scene = context.scene
    p = cam.data.frelled_image
    view = cam.matrix_world.normalized().inverted()
    projection = cam.calc_matrix_camera(context.evaluated_depsgraph_get(), x=p.width, y=p.height,
                                       scale_x=1., scale_y=1.)
    offscreen = gpu.types.GPUOffScreen(p.width, p.height, format='RGBA16F')
    image = None
    try:
        offscreen.draw_view3d(scene, context.view_layer, context.space_data, context.region,
                             view, projection, do_color_management=False, draw_background=True)
        with offscreen.bind():
            gpu.state.viewport_set(0, 0, p.width, p.height)
            gpu.state.scissor_test_set(False)
            gpu.state.face_culling_set('NONE')
            gpu.state.active_framebuffer_get().clear(depth=1.)
            for renderer in renderers:
                renderer.draw(view=view, projection=projection @ view)
            pixels = gpu.state.active_framebuffer_get().read_color(0, 0, p.width, p.height, 4, 0, 'FLOAT')
            pixels.dimensions = p.width*p.height*4
        image = bpy.data.images.new('FRELLED particle animation frame', width=p.width, height=p.height,
                                    alpha=True, float_buffer=True)
        image.pixels.foreach_set(pixels)
        return image
    except Exception:
        if image is not None: bpy.data.images.remove(image)
        raise
    finally:
        offscreen.free()
