"""Original spectral coordinates and dataset-wide display transforms."""
from array import array
import math
from . import sampling

UV_NAME = 'FrelledSpectral'


def position(projection, index, shape, stretch=1.):
    axis = sampling.AXIS[projection]
    value = .01 * (index - (shape[axis]-1)/2)
    return value * stretch if projection == 'XY' else value


def extent(shape, stretch):
    nz, ny, nx = shape
    return max(nx, ny, nz * stretch) * .01


def transform(ob, projection, mode, manifest, stretch):
    if not math.isfinite(stretch) or stretch < 0:
        raise ValueError('Spectral stretch must be finite and non-negative')
    if ob.scale.z != stretch:
        ob.scale.z = stretch
    if mode == '2D':
        frame = int(ob.get('frelled_frame', max(1, (len(manifest['indices'][projection])+1)//2)))
        index = manifest['indices'][projection][frame-1]
        axis = {'XY':2, 'XZ':1, 'ZY':0}[projection]
        value = position(projection, index, manifest['shape'], stretch)
        if ob.location[axis] != value:
            ob.location[axis] = value


def apply(scene):
    from . import modes
    token = scene.get('frelled_dataset')
    if not token or modes.updating:
        return
    manifest = modes.manifest(scene)
    for coll in scene.collection.children:
        if coll.get('frelled_owner') == token:
            for ob in coll.objects:
                transform(ob, coll['projection'], coll.get('frelled_mode', '3D'), manifest, scene.frelled.spectral_stretch)


def coordinates(ob, projection, mode, manifest, force=False):
    """Independent UVs encode channel centres; scalar-image UVs stay active."""
    mesh = ob.data
    nz = manifest['shape'][0]
    index = None
    if mode == '2D' and projection == 'XY':
        frame = int(ob.get('frelled_frame', max(1, (len(manifest['indices'][projection])+1)//2)))
        index = manifest['indices'][projection][frame-1]
    key = f'{nz}:{index}'
    if not force and UV_NAME in mesh.uv_layers and mesh.get('frelled_spectral_uv') == key:
        return
    uv = mesh.uv_layers.get(UV_NAME) or mesh.uv_layers.new(name=UV_NAME)
    values = array('f')
    for loop in mesh.loops:
        q = (index+.5)/nz if index is not None else (mesh.vertices[loop.vertex_index].co.z/.01+nz/2)/nz
        values.extend((q, .5))
    uv.data.foreach_set('uv', values)
    scalar = mesh.uv_layers.get('SliceUV')
    if scalar:
        scalar.active_render = True
        mesh.uv_layers.active_index = list(mesh.uv_layers).index(scalar)
    mesh['frelled_spectral_uv'] = key
    mesh.update()


def connect(material):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    group = next(n for n in nodes if n.type == 'GROUP')
    if 'Spectral' not in group.inputs:
        return
    if 'Spectral coordinates' not in nodes:
        uv = nodes.new('ShaderNodeUVMap'); uv.name = 'Spectral coordinates'; uv.uv_map = UV_NAME
        separate = nodes.new('ShaderNodeSeparateXYZ'); separate.name = 'Spectral coordinate X'
        links.new(uv.outputs['UV'], separate.inputs[0])
        links.new(separate.outputs['X'], group.inputs['Spectral'])
        scalar = nodes.new('ShaderNodeUVMap'); scalar.name = 'Scalar coordinates'; scalar.uv_map = 'SliceUV'
        image = next(n for n in nodes if n.type == 'TEX_IMAGE')
        links.new(scalar.outputs['UV'], image.inputs['Vector'])


def upgrade(scene):
    from . import modes
    token = scene.get('frelled_dataset')
    if not token:
        return
    manifest = modes.manifest(scene)
    for coll in scene.collection.children:
        if coll.get('frelled_owner') == token:
            for ob in coll.objects:
                coordinates(ob, coll['projection'], coll.get('frelled_mode', '3D'), manifest)
                for material in ob.data.materials:
                    connect(material)
    apply(scene)
