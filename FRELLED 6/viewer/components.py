"""3D colour/opacity pairing without changing either scalar cache."""
import bpy
from . import modes


def enabled(scene, mode=None):
    return (mode or modes.current(scene)) == '3D' and bool(scene.get('frelled_components', False))


def main(scene, items):
    return next((v for v in items if v['id'] == scene.get('frelled_main_volume')), items[0] if items else None)


def expose(group):
    """Expose existing transfer results; keep the ordinary shader unchanged."""
    for name, kind in [('Component colour', 'NodeSocketColor'), ('Component alpha', 'NodeSocketFloat'),
                       ('Use component', 'NodeSocketFloat')]:
        if name not in [s.name for s in group.interface.items_tree]:
            group.interface.new_socket(name=name, in_out='OUTPUT', socket_type=kind)
    nodes, links = group.nodes, group.links
    out = next(n for n in nodes if n.type == 'GROUP_OUTPUT')
    emission = next(n for n in nodes if n.type == 'EMISSION')
    mix = next(n for n in nodes if n.type == 'MIX_SHADER')
    links.new(emission.inputs['Color'].links[0].from_socket, out.inputs['Component colour'])
    links.new(mix.inputs[0].links[0].from_socket, out.inputs['Component alpha'])
    # The unused final control channel supplies a live companion enable flag.
    links.new(nodes['Display parameters 3'].outputs['Alpha'], out.inputs['Use component'])


def material(mat, main_group, colour_group, image):
    expose(main_group); expose(colour_group)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    primary = next(n for n in nodes if n.type == 'GROUP')
    primary.name = 'Opacity component'
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Colour component image'; tex.image = image
    tex.interpolation = 'Closest'; tex.extension = 'CLIP'
    colour = nodes.new('ShaderNodeGroup'); colour.node_tree = colour_group; colour.name = 'Colour component'
    links.new(tex.outputs['Color'], colour.inputs['Scalar'])
    choose = nodes.new('ShaderNodeMixRGB')
    links.new(primary.outputs['Use component'], choose.inputs[0])
    links.new(primary.outputs['Component colour'], choose.inputs[1])
    links.new(colour.outputs['Component colour'], choose.inputs[2])
    emission = nodes.new('ShaderNodeEmission'); links.new(choose.outputs[0], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent'); mix = nodes.new('ShaderNodeMixShader')
    links.new(primary.outputs['Component alpha'], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1]); links.new(emission.outputs[0], mix.inputs[2])
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    links.new(mix.outputs[0], output.inputs['Surface'])
