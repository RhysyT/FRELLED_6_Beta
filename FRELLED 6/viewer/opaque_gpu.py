"""Cached depth-only drawing for bounded opaque materials in Direct GPU views."""
import bpy
import numpy as np

_contexts = {}


def opaque_source(mat):
    """Recognise known opaque output graphs; unknown transparency is skipped."""
    if mat is None or not mat.use_nodes:
        return False if mat is None or mat.diffuse_color[3] >= 1 else None
    nodes = mat.node_tree.nodes
    output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if not output or not output.inputs['Surface'].links:
        return None
    source = output.inputs['Surface'].links[0].from_node
    while source.type == 'GROUP' and source.node_tree and source.node_tree.get('frelled_view_clip'):
        incoming = source.inputs.get('Surface')
        if not incoming or not incoming.links: return None
        source = incoming.links[0].from_node
    if source.type in {'EMISSION', 'BSDF_DIFFUSE', 'BSDF_GLOSSY'}:
        return False
    if source.type == 'BSDF_PRINCIPLED':
        alpha = source.inputs['Alpha']
        return False if not alpha.is_linked and alpha.default_value >= 1 else None
    if mat.get('frelled_map_owner') and source.name == 'Surface mix':
        factor = source.inputs[0]
        if not factor.is_linked and factor.default_value >= 1:
            return False
        # Opaque scientific maps retain invalid-pixel holes through image alpha.
        if factor.links and factor.links[0].from_node == nodes.get('Map') and factor.links[0].from_socket.name == 'Alpha':
            tex = nodes['Map']
            if tex.image and not tex.inputs['Vector'].is_linked:
                return tex.image
    return None


def context(window):
    import gpu
    if window not in _contexts:
        info = gpu.types.GPUShaderCreateInfo()
        interface = gpu.types.GPUStageInterfaceInfo('frelled_opaque_uv')
        from . import gpu_clipping
        gpu_clipping.shader(info, interface)
        interface.smooth('VEC2', 'uv')
        info.vertex_in(0, 'VEC3', 'position'); info.vertex_in(1, 'VEC2', 'texCoord')
        info.vertex_out(interface); info.push_constant('MAT4', 'matrix')
        info.push_constant('FLOAT', 'depthScale')
        info.push_constant('INT', 'masked'); info.sampler(0, 'FLOAT_2D', 'image')
        info.fragment_out(0, 'VEC4', 'fragColor')
        info.depth_write('ANY')
        info.vertex_source('void main(){uv=texCoord;clipPosition=position;gl_Position=matrix*vec4(position,1);}')
        info.fragment_source('''void main(){''' + gpu_clipping.FRAGMENT + '''
          if(masked==1 && (any(lessThan(uv,vec2(0))) || any(greaterThan(uv,vec2(1))) || texture(image,uv).a<0.999)) discard;
          gl_FragDepth=depthScale>0.0 ? depthScale*gl_FragCoord.w : gl_FragCoord.z;
          fragColor=vec4(0);
        }''')
        dummy = gpu.types.GPUTexture((1, 1), format='RGBA8')
        _contexts[window] = dict(shader=gpu.shader.create_from_info(info), meshes={}, dummy=dummy, builds=0, clips={})
    return _contexts[window]


def batches(state, ob, depsgraph):
    from gpu_extras.batch import batch_for_shader
    key = ob.as_pointer()
    if key in state['meshes'] and state['meshes'][key][0] != ob.data.as_pointer():
        del state['meshes'][key]
    if key not in state['meshes']:
        evaluated = ob.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            positions = np.array([v.co[:] for v in mesh.vertices], np.float32)
            result = []
            uv = mesh.uv_layers.active
            for index in sorted({t.material_index for t in mesh.loop_triangles}):
                triangles = [t for t in mesh.loop_triangles if t.material_index == index]
                verts = [positions[v] for t in triangles for v in t.vertices]
                coords = [tuple(uv.data[l].uv) if uv else (0, 0) for t in triangles for l in t.loops]
                result.append((index, batch_for_shader(state['shader'], 'TRIS', dict(position=verts, texCoord=coords)), bool(uv)))
            state['meshes'][key] = (ob.data.as_pointer(), result)
            state['builds'] += 1
        finally:
            evaluated.to_mesh_clear()
    return state['meshes'][key][1]


def prepare(ctx, *, legacy=False, matrix=None, perspective=None, clip_start=None):
    """Return an optional depth-pass callback. Never read back GPU buffers."""
    import gpu
    candidates = [o for o in ctx.view_layer.objects if o.type == 'MESH'
        and o.display_type not in {'WIRE', 'BOUNDS'} and not o.show_in_front
        and o.visible_get(view_layer=ctx.view_layer, viewport=ctx.space_data)
        and ((not legacy and not o.material_slots) or any(opaque_source(s.material) is not None for s in o.material_slots))]
    if not candidates:
        return None
    state = context(ctx.window.as_pointer())
    depsgraph = ctx.evaluated_depsgraph_get()
    commands = []
    from . import gpu_clipping
    planes = gpu_clipping.viewport(ctx.space_data)
    for ob in candidates:
        for index, batch, has_uv in batches(state, ob, depsgraph):
            if legacy and index >= len(ob.material_slots):
                continue
            mat = ob.material_slots[index].material if index < len(ob.material_slots) else None
            source = opaque_source(mat)
            if source is None or source is not False and not has_uv:
                continue
            texture = gpu.texture.from_image(source) if source is not False else state['dummy']
            if source is not False:
                texture.filter_mode(False)
            world = ob.evaluated_get(depsgraph).matrix_world
            if ob.as_pointer() not in state['clips']:
                state['clips'][ob.as_pointer()] = gpu_clipping.Buffer()
            clip = state['clips'][ob.as_pointer()].set(planes, world)
            commands.append((batch, (matrix if matrix is not None else ctx.region_data.perspective_matrix) @ world,
                             texture, source is not False, bool(mat and mat.use_backface_culling), clip))
    if not commands:
        return None
    # Reciprocal camera distance retains float32 precision at distant surfaces.
    # Ordinary window depth clusters at 1 with production's .001 near plane.
    perspective = getattr(ctx.region_data,'is_perspective',False) if perspective is None else perspective
    near = ctx.space_data.clip_start if clip_start is None else clip_start
    depth_scale=min(near,1.) if perspective else 0.
    def draw():
        old = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
        try:
            gpu.state.depth_mask_set(True)
            gpu.state.active_framebuffer_get().clear(depth=0 if depth_scale else 1)
            gpu.state.depth_test_set('GREATER_EQUAL' if depth_scale else 'LESS_EQUAL'); gpu.state.blend_set('NONE')
            shader = state['shader']; shader.bind()
            shader.uniform_float('depthScale',depth_scale)
            shader.uniform_int('clipCount', len(planes))
            for batch, matrix, texture, masked, cull, clip in commands:
                gpu.state.face_culling_set('BACK' if cull else 'NONE')
                shader.uniform_float('matrix', matrix); shader.uniform_int('masked', int(masked))
                shader.uniform_block('clip', clip)
                shader.uniform_sampler('image', texture); batch.draw(shader)
        finally:
            gpu.state.face_culling_set('NONE')
            gpu.state.depth_test_set(old[0]); gpu.state.depth_mask_set(old[1]); gpu.state.blend_set(old[2])
    draw.depth_scale=depth_scale
    return draw


def invalidate(depsgraph):
    changed = {u.id.original.as_pointer() for u in depsgraph.updates if u.is_updated_geometry}
    for state in _contexts.values():
        for key, (mesh, _) in list(state['meshes'].items()):
            if key in changed or mesh in changed:
                del state['meshes'][key]


def prune():
    windows = {w.as_pointer() for w in bpy.context.window_manager.windows}
    objects = {o.as_pointer() for o in bpy.data.objects}
    for key, state in list(_contexts.items()):
        if key not in windows:
            del _contexts[key]
        else:
            for ob in list(state['meshes']):
                if ob not in objects:
                    del state['meshes'][ob]
            for ob in list(state['clips']):
                if ob not in objects:
                    del state['clips'][ob]


def reset():
    _contexts.clear()
