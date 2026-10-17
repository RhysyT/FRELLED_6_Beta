"""Viewport-only wire highlights for selected and active analysis regions."""
import bpy
import numpy as np

_handle = None
_shader = None
_cache = {}


def clipped_segments(segments, planes):
    """Clip whole edges to Alt+B's half-spaces, retaining crossing segments."""
    segments = np.asarray(segments, dtype=np.float32).reshape(-1, 2, 3).copy()
    for plane in planes:
        distances = segments @ np.asarray(plane[:3]) + plane[3]
        keep = (distances >= 0).any(axis=1)
        segments, distances = segments[keep], distances[keep]
        crossing = (distances[:, 0] < 0) != (distances[:, 1] < 0)
        if crossing.any():
            edges, d = segments[crossing], distances[crossing]
            intersection = edges[:, 0] + (edges[:, 1]-edges[:, 0]) * (d[:, 0]/(d[:, 0]-d[:, 1]))[:, None]
            edges[d[:, 0] < 0, 0] = intersection[d[:, 0] < 0]
            edges[d[:, 1] < 0, 1] = intersection[d[:, 1] < 0]
            segments[crossing] = edges
    return segments


def highlighted(context):
    if (not context.scene or not context.scene.get('frelled_viewer') or
            context.mode != 'OBJECT' or context.region_data is None or
            not context.space_data.overlay.show_overlays or
            not context.space_data.overlay.show_outline_selected):
        return []
    return [ob for ob in context.selected_objects if ob.type == 'MESH' and
            ob.get('frelled_region') and ob.display_type == 'WIRE' and
            ob.visible_get(view_layer=context.view_layer, viewport=context.space_data)]


def batch(ob, context, shader):
    from gpu_extras.batch import batch_for_shader
    planes = tuple(tuple(p) for p in context.region_data.clip_planes) if context.region_data.use_clip_planes else ()
    matrix = np.asarray(ob.matrix_world)
    key = (ob.as_pointer(), context.view_layer.as_pointer())
    signature = (tuple(matrix.ravel()), planes)
    entry = _cache.get(key)
    if entry is None or entry[0] != signature:
        evaluated = ob.evaluated_get(context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            points = np.empty(len(mesh.vertices)*3, dtype=np.float32)
            mesh.vertices.foreach_get('co', points)
            points = points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
            edges = np.empty(len(mesh.edges)*2, dtype=np.int32)
            mesh.edges.foreach_get('vertices', edges)
            segments = clipped_segments(points[edges.reshape(-1, 2)], planes)
            result = batch_for_shader(shader, 'LINES', {'pos': segments.reshape(-1, 3)}) if len(segments) else None
        finally:
            evaluated.to_mesh_clear()
        entry = (signature, result)
        _cache[key] = entry
    return entry[1]


def draw():
    global _shader
    import gpu
    context = bpy.context
    objects = highlighted(context)
    if not objects:
        return
    if _shader is None:
        _shader = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    theme = context.preferences.themes[0].view_3d
    active = context.view_layer.objects.active
    depth, blend = gpu.state.depth_test_get(), gpu.state.blend_get()
    depth_mask = gpu.state.depth_mask_get()
    try:
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_mask_set(False)
        for ob in objects:
            lines = batch(ob, context, _shader)
            if lines is None:
                continue
            gpu.state.depth_test_set('NONE' if ob.show_in_front else 'LESS_EQUAL')
            _shader.bind()
            _shader.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
            _shader.uniform_float('lineWidth', (3. if ob == active else 2.) * context.preferences.system.ui_scale)
            _shader.uniform_float('color', (*getattr(theme, 'object_active' if ob == active else 'object_selected'), 1.))
            lines.draw(_shader)
    finally:
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(depth_mask)
        gpu.state.blend_set(blend)


@bpy.app.handlers.persistent
def changed(scene, depsgraph):
    if not _cache or not scene.get('frelled_viewer'):
        return
    if any(update.is_updated_geometry for update in depsgraph.updates):
        _cache.clear()
    else:
        # Drop removed or deselected objects without retaining mesh/GPU resources.
        selected = {ob.as_pointer() for ob in scene.objects if ob.get('frelled_region') and
                    any(ob.select_get(view_layer=layer) for layer in scene.view_layers if ob.name in layer.objects)}
        for key in list(_cache):
            if key[0] not in selected:
                del _cache[key]


@bpy.app.handlers.persistent
def clear(_=None):
    global _shader
    _cache.clear()
    _shader = None


def register():
    global _handle
    bpy.app.handlers.depsgraph_update_post.append(changed)
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        handlers.append(clear)
    if not bpy.app.background:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
    for handlers, callback in ((bpy.app.handlers.depsgraph_update_post, changed),
            (bpy.app.handlers.load_pre, clear), (bpy.app.handlers.undo_post, clear),
            (bpy.app.handlers.redo_post, clear)):
        if callback in handlers:
            handlers.remove(callback)
    clear()
