"""One editable edge mesh per renzogram, with evaluated channel filtering."""
import bpy
import numpy as np
from . import palettes

CHANNEL = 'frelled_renzogram_channel'
COLOUR = 'frelled_renzogram_colour'


def build(scene, owner, channels, staged):
    vertices, edges, values = [], [], []
    for channel, paths in channels:
        for xy, closed in paths:
            start = len(vertices)
            vertices.extend((x, channel, y) for x, y in xy)
            values.extend([channel]*len(xy))
            edges.extend((i, i+1) for i in range(start, len(vertices)-1))
            if closed: edges.append((len(vertices)-1, start))
    mesh = bpy.data.meshes.new(owner.name+' Renzo')
    ob = bpy.data.objects.new(owner.name+' Renzo', mesh)
    staged.append(ob)
    scene.collection.objects.link(ob)
    ob['frelled_renzogram_combined'] = True
    mesh.from_pydata(vertices, edges, [])
    mesh.attributes.new(CHANNEL, 'INT', 'POINT').data.foreach_set('value', values)
    mesh.color_attributes.new(name=COLOUR, type='FLOAT_COLOR', domain='POINT')
    mat = bpy.data.materials.new(owner.name+' Renzo')
    mesh.materials.append(mat)
    mat.use_nodes = True
    mat.surface_render_method = 'DITHERED'
    nodes = mat.node_tree.nodes; links = mat.node_tree.links; nodes.clear()
    attribute = nodes.new('ShaderNodeAttribute'); attribute.attribute_name = COLOUR
    emission = nodes.new('ShaderNodeEmission'); emission.name = 'Colour'
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(attribute.outputs['Color'], emission.inputs['Color'])
    links.new(emission.outputs[0], output.inputs['Surface'])

    group = bpy.data.node_groups.new(owner.name+' Renzo channels', 'GeometryNodeTree')
    modifier = ob.modifiers.new('Renzogram channels', 'NODES'); modifier.node_group = group
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes = group.nodes; links = group.links
    source = nodes.new('NodeGroupInput'); output = nodes.new('NodeGroupOutput')
    attribute = nodes.new('GeometryNodeInputNamedAttribute'); attribute.data_type = 'INT'
    attribute.inputs['Name'].default_value = CHANNEL
    compare = nodes.new('FunctionNodeCompare'); compare.data_type = 'FLOAT'; compare.operation = 'NOT_EQUAL'
    compare.name = 'Visible channel'
    links.new(attribute.outputs['Attribute'], compare.inputs['A'])
    enabled = nodes.new('FunctionNodeBooleanMath'); enabled.operation = 'AND'; enabled.name = 'Filter channel'
    links.new(compare.outputs[0], enabled.inputs[0])
    delete = nodes.new('GeometryNodeDeleteGeometry'); delete.domain = 'POINT'; delete.mode = 'ALL'
    links.new(enabled.outputs[0], delete.inputs['Selection'])
    links.new(source.outputs['Geometry'], delete.inputs['Geometry'])
    stretch = nodes.new('GeometryNodeTransform'); stretch.name = 'Spectral stretch'
    links.new(delete.outputs['Geometry'], stretch.inputs['Geometry'])
    curves = nodes.new('GeometryNodeMeshToCurve')
    links.new(stretch.outputs['Geometry'], curves.inputs['Mesh'])
    circle = nodes.new('GeometryNodeCurvePrimitiveCircle'); circle.name = 'Thickness'
    circle.inputs['Resolution'].default_value = 4
    tubes = nodes.new('GeometryNodeCurveToMesh')
    links.new(curves.outputs['Curve'], tubes.inputs['Curve'])
    links.new(circle.outputs['Curve'], tubes.inputs['Profile Curve'])
    material = nodes.new('GeometryNodeSetMaterial'); material.inputs['Material'].default_value = mat
    links.new(tubes.outputs['Mesh'], material.inputs['Geometry'])
    links.new(material.outputs['Geometry'], output.inputs['Geometry'])
    return ob


def nodes(ob):
    return ob.modifiers['Renzogram channels'].node_group.nodes


def assign(socket, value):
    """Avoid tagging the dependency graph on every idle viewer tick."""
    stored = tuple(socket.default_value) if isinstance(value, tuple) else socket.default_value
    rounded = tuple(float(np.float32(v)) for v in value) if isinstance(value, tuple) else value
    if stored != rounded: socket.default_value = value


def update(ob, stretch, channel):
    graph = nodes(ob)
    assign(graph['Spectral stretch'].inputs['Scale'], (1., stretch, 1.))
    assign(graph['Filter channel'].inputs[1], channel is not None)
    if channel is not None: assign(graph['Visible channel'].inputs['B'], channel)


def apply(ob, p):
    assign(nodes(ob)['Thickness'].inputs['Radius'], float(np.float32(p.thickness)))
    channels = np.empty(len(ob.data.vertices), dtype=np.int32)
    ob.data.attributes[CHANNEL].data.foreach_get('value', channels)
    limits = ob['frelled_renzogram_ranges'][p.colour_range]
    if p.palette == 'SINGLE':
        colours = np.tile((*p.colour, 1.), (len(channels), 1))
    else:
        lo, hi = limits
        fractions = np.clip((channels-lo)/(hi-lo), 0, 1) if hi > lo else np.full(len(channels), .5)
        colours = palettes.table(p.palette)[np.rint(fractions*255).astype(int)]
    ob.data.color_attributes[COLOUR].data.foreach_set('color', colours.ravel())
    ob.data.update()
    ob.data.materials[0].diffuse_color = (*p.colour, 1.) if p.palette == 'SINGLE' else palettes.table(p.palette)[128]
