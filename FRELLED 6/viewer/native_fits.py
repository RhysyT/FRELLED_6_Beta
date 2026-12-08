"""Suppress native FITS colour without disabling Blender's mesh picking."""
NODE = 'FRELLED Direct GPU native visibility'


def groups(ob):
    return {node.node_tree for mat in ob.data.materials if mat and mat.use_nodes
            for node in mat.node_tree.nodes if node.type == 'GROUP' and node.node_tree
            and node.node_tree.get('frelled_appearance_version') == 6}


def hidden(group):
    node = group.nodes.get(NODE)
    surface = output(group)
    return (node is not None and node.inputs[0].default_value == 1.
            and bool(surface.links) and surface.links[0].from_node == node)


def output(group):
    return next(n for n in group.nodes if n.type == 'GROUP_OUTPUT' and n.is_active_output).inputs['Shader']


def appearance_input(group):
    """Keep native appearance changes upstream of the GPU visibility switch."""
    surface = output(group)
    node = group.nodes.get(NODE)
    if node is None:
        return surface
    if not surface.links or surface.links[0].from_node != node:
        # Also recover a visibility switch bypassed by an earlier appearance
        # update. Retain the currently selected native appearance on restore.
        if surface.links:
            group.links.new(surface.links[0].from_socket, node.inputs[1])
        group.links.new(node.outputs[0], surface)
    return node.inputs[1]


def set_hidden(ob, value):
    for group in groups(ob):
        node = group.nodes.get(NODE)
        if node is None:
            if not value:
                continue
            surface = output(group)
            previous = surface.links[0].from_socket
            transparent = group.nodes.new('ShaderNodeBsdfTransparent')
            transparent.name = NODE+' transparent'
            node = group.nodes.new('ShaderNodeMixShader')
            node.name = NODE
            group.links.new(previous, node.inputs[1])
            group.links.new(transparent.outputs[0], node.inputs[2])
            group.links.new(node.outputs[0], surface)
        appearance_input(group)
        target = float(value)
        if node.inputs[0].default_value != target:
            node.inputs[0].default_value = target
