"""Tiny float texture for live uniforms, avoiding material graph invalidation."""
from array import array
import bpy


def build(group, token):
    image = bpy.data.images.get(group.get('frelled_parameters', ''))
    if image is None:
        image = bpy.data.images.new('FRELLED display parameters', width=6, height=1,
                                    alpha=True, float_buffer=True)
        image['frelled_owner'] = token
        image['frelled_controls'] = True
        image.colorspace_settings.name = 'Non-Color'
        image.alpha_mode = 'CHANNEL_PACKED'
        image.use_half_precision = False
        group['frelled_parameters'] = image.name
    if tuple(image.size)!=(6,1):image.scale(6,1)
    nodes, links = group.nodes, group.links
    channels = []
    for i in range(6):
        uv = nodes.new('ShaderNodeCombineXYZ')
        uv.inputs['X'].default_value = (i+.5)/6
        uv.inputs['Y'].default_value = .5
        texture = nodes.new('ShaderNodeTexImage')
        texture.name = 'Display parameters ' + str(i)
        texture.image = image
        texture.interpolation = 'Closest'
        texture.extension = 'EXTEND'
        links.new(uv.outputs[0], texture.inputs['Vector'])
        separate = nodes.new('ShaderNodeSeparateXYZ')
        links.new(texture.outputs['Color'], separate.inputs[0])
        channels.extend([*separate.outputs, texture.outputs['Alpha']])
    return channels, nodes['Display parameters 2'].outputs['Color']


def update(group, values):
    image = group.nodes['Display parameters 0'].image
    data = array('f', list(values)+[0.]*(24-len(values)))
    if tuple(image.pixels[:]) != tuple(data):
        image.pixels.foreach_set(data)
        image.update()
        image.pack()
        return True
    return False


def pack(scene):
    token = scene.get('frelled_dataset')
    for image in bpy.data.images:
        if token and image.get('frelled_owner') == token and (image.get('frelled_controls') or image.get('frelled_velocity_palette')):
            image.pack()
