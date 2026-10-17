"""Discrete channel palette, independent of scalar intensity and object scale."""
import bpy
from . import palettes


def palette(group, token, scheme):
    node = group.nodes['Velocity palette']
    image = node.image
    if image is None:
        image = bpy.data.images.new('FRELLED velocity palette', width=256, height=1, alpha=True, float_buffer=True)
        image['frelled_owner'] = token
        image['frelled_velocity_palette'] = True
        image.colorspace_settings.name = 'Non-Color'
        image.use_half_precision = False
        node.image = image
    if image.get('frelled_velocity_scheme') != scheme:
        image.pixels.foreach_set(palettes.table(scheme).ravel())
        image.update()
        image['frelled_velocity_scheme'] = scheme
        image.pack()


def build(group, normal_colour, intensity, enable, count, opaque):
    nodes, links = group.nodes, group.links
    def op(kind, *args):
        node = nodes.new('ShaderNodeMath'); node.operation = kind
        for i, value in enumerate(args):
            if isinstance(value, (float, int)): node.inputs[i].default_value = value
            else: links.new(value, node.inputs[i])
        return node.outputs[0]
    q = nodes['Scalar input'].outputs['Spectral']
    index = op('MINIMUM', op('MAXIMUM', op('FLOOR', op('MULTIPLY', q, count)), 0), op('SUBTRACT', count, 1))
    fraction = op('DIVIDE', index, count)
    lut_index = op('MINIMUM', op('FLOOR', op('MULTIPLY', fraction, 256)), 255)
    uv = nodes.new('ShaderNodeCombineXYZ'); uv.inputs['Y'].default_value = .5
    links.new(op('DIVIDE', op('ADD', lut_index, .5), 256), uv.inputs['X'])
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Velocity palette'; tex.interpolation = 'Closest'; tex.extension = 'EXTEND'
    links.new(uv.outputs[0], tex.inputs['Vector'])
    colour = tex.outputs['Color']
    if opaque:
        multiply = nodes.new('ShaderNodeMixRGB'); multiply.blend_type = 'MULTIPLY'; multiply.inputs[0].default_value = 1
        links.new(colour, multiply.inputs[1]); links.new(intensity, multiply.inputs[2]); colour = multiply.outputs[0]
    choose = nodes.new('ShaderNodeMixRGB'); choose.name = 'Velocity colour'
    links.new(enable, choose.inputs[0]); links.new(normal_colour, choose.inputs[1]); links.new(colour, choose.inputs[2])
    return choose.outputs[0]
