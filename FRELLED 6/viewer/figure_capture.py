"""Temporary FITS-only clipping and region isolation for a viewport capture."""
from contextlib import contextmanager
from array import array

import bpy

from . import regions, region_figures


def fits_materials(scene, view_layer, all_projections=False):
    token = scene.get('frelled_dataset')
    if not token:
        return set()
    return {mat for ob in scene.objects if ob.get('frelled_owner') == token and
            (all_projections or ob.visible_get(view_layer=view_layer)) and
            hasattr(ob.data, 'materials') for mat in ob.data.materials
            if mat and mat.use_nodes and mat.get('frelled_owner') == token and 'slice_index' in mat}


def box_parameters(target, depsgraph):
    """World-space plane coefficients for the evaluated local bounding box."""
    evaluated = target.evaluated_get(depsgraph)
    inverse = evaluated.matrix_world.inverted()
    bounds = list(evaluated.bound_box)
    low = [min(v[i] for v in bounds) for i in range(3)]
    high = [max(v[i] for v in bounds) for i in range(3)]
    tolerance = max(max(b-a for a, b in zip(low, high))*1e-6, 1e-7)
    return tuple((tuple(inverse[i][:3]), low[i]-tolerance-inverse[i][3],
                  high[i]+tolerance-inverse[i][3]) for i in range(3))


def update_group(group, parameters):
    image_name = group.get('frelled_clip_parameters')
    if image_name:
        image = bpy.data.images[image_name]
        values = [value for normal, low, _ in parameters for value in (*normal, low)]
        values.extend([*(high for _, _, high in parameters), 1.])
        data = array('f', values)
        if tuple(image.pixels[:]) != tuple(data):
            image.pixels.foreach_set(data)
            image.update()
        return
    for axis, (normal, low, high) in enumerate(parameters):
        group.nodes[f'Local {axis}'].inputs[1].default_value = normal
        group.nodes[f'Minimum {axis}'].inputs[1].default_value = low
        group.nodes[f'Maximum {axis}'].inputs[1].default_value = high


def clip_group(target, depsgraph, *, live=False):
    """Clip world positions to the evaluated region's local bounding box."""
    parameters = box_parameters(target, depsgraph)
    group = bpy.data.node_groups.new('FRELLED temporary figure clipping', 'ShaderNodeTree')
    image = None
    try:
        group['frelled_capture_clip'] = True
        group.interface.new_socket(name='Surface', in_out='INPUT', socket_type='NodeSocketShader')
        group.interface.new_socket(name='Surface', in_out='OUTPUT', socket_type='NodeSocketShader')
        nodes, links = group.nodes, group.links
        incoming = nodes.new('NodeGroupInput')
        outgoing = nodes.new('NodeGroupOutput')
        position = nodes.new('ShaderNodeNewGeometry').outputs['Position']
        textures = []
        if live:
            image = bpy.data.images.new('FRELLED region clipping parameters', width=4, height=1,
                                       alpha=True, float_buffer=True)
            image['frelled_clip_parameters'] = True
            image.colorspace_settings.name = 'Non-Color'
            image.alpha_mode = 'CHANNEL_PACKED'
            image.use_half_precision = False
            image.file_format = 'OPEN_EXR'
            group['frelled_clip_parameters'] = image.name
            for index in range(4):
                texture = nodes.new('ShaderNodeTexImage')
                texture.image = image
                texture.interpolation = 'Closest'
                texture.extension = 'EXTEND'
                uv = nodes.new('ShaderNodeCombineXYZ')
                uv.inputs['X'].default_value = (index+.5)/4
                uv.inputs['Y'].default_value = .5
                links.new(uv.outputs[0], texture.inputs['Vector'])
                textures.append(texture)
            upper = nodes.new('ShaderNodeSeparateXYZ')
            links.new(textures[3].outputs['Color'], upper.inputs[0])
        outside = None
        for axis in range(3):
            dot = nodes.new('ShaderNodeVectorMath')
            dot.name = f'Local {axis}'
            dot.operation = 'DOT_PRODUCT'
            links.new(position, dot.inputs[0])
            if live:
                links.new(textures[axis].outputs['Color'], dot.inputs[1])
            for operation, name in (('LESS_THAN', 'Minimum'), ('GREATER_THAN', 'Maximum')):
                test = nodes.new('ShaderNodeMath')
                test.name = f'{name} {axis}'
                test.operation = operation
                links.new(dot.outputs['Value'], test.inputs[0])
                if live:
                    links.new(textures[axis].outputs['Alpha'] if name == 'Minimum' else upper.outputs[axis],
                              test.inputs[1])
                if outside is None:
                    outside = test.outputs[0]
                else:
                    union = nodes.new('ShaderNodeMath')
                    union.operation = 'MAXIMUM'
                    links.new(outside, union.inputs[0])
                    links.new(test.outputs[0], union.inputs[1])
                    outside = union.outputs[0]
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mix = nodes.new('ShaderNodeMixShader')
        links.new(outside, mix.inputs[0])
        links.new(incoming.outputs['Surface'], mix.inputs[1])
        links.new(transparent.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], outgoing.inputs['Surface'])
        update_group(group, parameters)
        return group
    except Exception:
        bpy.data.node_groups.remove(group)
        if image is not None and not image.users:
            bpy.data.images.remove(image)
        raise


@contextmanager
def effects(context, cam, all_projections=False):
    scene = context.scene
    target = cam.get('frelled_camera_region')
    p = cam.data.frelled_image
    hidden, shaders = [], []
    active = [(layer, layer.objects.active) for layer in scene.view_layers]
    group = None
    # Dependency-graph updates normally reconcile region visibility with slice
    # membership. Suspend that reconciliation while applying/restoring a capture.
    visibility_updating = regions._visibility_updating
    regions._visibility_updating = True
    try:
        if target is None or target.name not in scene.objects:
            raise ValueError('The figure camera has no region in this scene.')
        if p.hide_others:
            others = set(regions.regions(scene)) - {target}
            components, _ = region_figures.components(scene, others)
            for ob in components | others:
                layers = [(layer, ob.hide_get(view_layer=layer), ob.select_get(view_layer=layer))
                          for layer in scene.view_layers if ob.name in layer.objects]
                hidden.append((ob, ob.hide_render, layers))
                ob.hide_render = True
                for layer, _, _ in layers:
                    ob.hide_set(True, view_layer=layer)
        context.view_layer.update()
        materials = fits_materials(scene, context.view_layer, all_projections) if p.clip_fits else set()
        if materials:
            group = clip_group(target, context.evaluated_depsgraph_get())
            for mat in materials:
                nodes, links = mat.node_tree.nodes, mat.node_tree.links
                for output in [node for node in nodes if node.type == 'OUTPUT_MATERIAL']:
                    socket = output.inputs['Surface']
                    if not socket.is_linked:
                        continue
                    previous = socket.links[0].from_socket
                    node = nodes.new('ShaderNodeGroup')
                    shaders.append((mat, node, socket, previous))
                    node.node_tree = group
                    links.new(previous, node.inputs['Surface'])
                    links.new(node.outputs['Surface'], socket)
        context.view_layer.update()
        yield
    finally:
        try:
            restore(context, shaders, group, hidden, active)
        finally:
            regions._visibility_updating = visibility_updating


def restore(context, shaders, group, hidden, active):
    """Restore while the region visibility callback is still suspended."""
    for mat, node, socket, previous in reversed(shaders):
        mat.node_tree.links.new(previous, socket)
        mat.node_tree.nodes.remove(node)
    if group is not None:
        bpy.data.node_groups.remove(group)
    for ob, render_hidden, layers in hidden:
        ob.hide_render = render_hidden
        for layer, viewport_hidden, selected in layers:
            ob.hide_set(viewport_hidden, view_layer=layer)
            if ob.select_get(view_layer=layer) != selected:
                locked = ob.hide_select
                ob.hide_select = False
                ob.select_set(selected, view_layer=layer)
                ob.hide_select = locked
    for layer, ob in active:
        if layer.objects.active != ob:
            layer.objects.active = ob
    context.view_layer.update()
