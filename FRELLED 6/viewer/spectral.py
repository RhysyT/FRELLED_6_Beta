"""Original spectral coordinates and dataset-wide display transforms."""
from array import array
import math

UV_NAME = 'FrelledSpectral'
AXES = {'XY':1, 'XZ':2, 'ZY':0}


def cube_factor(shape):
    return shape[2] / shape[0]


def world(point):
    x, y, z = point
    return (x, z, y)


def position(projection, index, shape, stretch=1.):
    return float(index) * stretch if projection == 'XY' else float(index)


def centre(shape, stretch):
    nz, ny, nx = shape
    return (nx/2, nz/2*stretch, ny/2)


def extent(shape, stretch):
    nz, ny, nx = shape
    return max(nx, ny, nz * stretch)


def migrate(scene):
    """Move old owned meshes to unit voxels, corner origin and native sky front."""
    from . import modes
    manifest = modes.manifest(scene)
    nz, ny, nx = manifest['shape']
    changed = False
    versions = set()
    for coll in scene.collection.children:
        if coll.get('frelled_owner') != scene.get('frelled_dataset'):
            continue
        for ob in coll.objects:
            mesh = ob.data
            version = mesh.get('frelled_coordinates', 1)
            if version == 3:
                continue
            versions.add(version)
            offset = [nx/2, ny/2, nz/2] if version == 1 else [.5,.5,.5]
            perpendicular = {'XY':2,'XZ':1,'ZY':0}[coll['projection']]
            offset[perpendicular] -= .5
            if coll.get('frelled_mode', '3D') == '2D':
                offset[perpendicular] = 0
            factor = 100 if version == 1 else 1
            for vertex in mesh.vertices:
                # Old float32 centimetre coordinates carry round-off; restore the exact voxel grid.
                vertex.co = world(tuple(round(vertex.co[i]*factor+offset[i]) for i in range(3)))
            ob.location = (0,0,0)
            ob.scale = (1,scene.frelled.spectral_stretch,1)
            mesh['frelled_coordinates'] = 3
            mesh.update()
            changed = True
    if changed:
        import bpy
        from mathutils import Vector, Matrix
        # Preserve relative pan/zoom, rotating the sky's up direction to Z.
        shift = (nx/2, nz/2*scene.frelled.spectral_stretch, ny/2) if 1 in versions else (.5,.5*scene.frelled.spectral_stretch,.5)
        factor = 100 if 1 in versions else 1
        for window in bpy.context.window_manager.windows:
            if window.scene == scene:
                for area in window.screen.areas:
                    if area.type == 'VIEW_3D':
                        view = area.spaces.active.region_3d
                        mapped = world(view.view_location)
                        view.view_location = tuple(mapped[i]*factor+shift[i] for i in range(3))
                        right = Vector(world(view.view_rotation @ Vector((1,0,0))))
                        up = Vector(world(view.view_rotation @ Vector((0,1,0))))
                        view.view_rotation = Matrix((right,up,right.cross(up))).transposed().to_quaternion()
                        view.view_distance *= factor
    return changed


def transform(ob, projection, mode, manifest, stretch):
    if not math.isfinite(stretch) or stretch < 0:
        raise ValueError('Spectral stretch must be finite and non-negative')
    if ob.scale.y != stretch:
        ob.scale.y = stretch
    if mode == '2D':
        frame = int(ob.get('frelled_frame', max(1, (len(manifest['indices'][projection])+1)//2)))
        index = manifest['indices'][projection][frame-1]
        axis = AXES[projection]
        value = position(projection, index, manifest['shape'], stretch)
        if ob.location[axis] != value:
            ob.location[axis] = value


def apply(scene):
    from . import modes
    token = scene.get('frelled_dataset')
    if not token or modes.updating:
        return
    manifest = modes.manifest(scene)
    migrate(scene)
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
    key = f'v3:{nz}:{index}'
    if not force and UV_NAME in mesh.uv_layers and mesh.get('frelled_spectral_uv') == key:
        return
    uv = mesh.uv_layers.get(UV_NAME) or mesh.uv_layers.new(name=UV_NAME)
    if mesh.get('frelled_heightfield'):
        import numpy as np
        values = np.full((len(mesh.loops), 2), .5, dtype=np.float32)
        if index is not None:
            values[:, 0] = (index+.5)/nz
        else:
            points = np.empty(len(mesh.vertices)*3, dtype=np.float32)
            indices = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.vertices.foreach_get('co', points)
            mesh.loops.foreach_get('vertex_index', indices)
            values[:, 0] = points.reshape(-1, 3)[indices, 1]/nz
        values = values.ravel()
    else:
        values = array('f')
        for loop in mesh.loops:
            q = (index+.5)/nz if index is not None else (mesh.vertices[loop.vertex_index].co.y + (.5 if projection == 'XY' else 0))/nz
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
    migrate(scene)
    for coll in scene.collection.children:
        if coll.get('frelled_owner') == token:
            for ob in coll.objects:
                coordinates(ob, coll['projection'], coll.get('frelled_mode', '3D'), manifest)
                for material in ob.data.materials:
                    connect(material)
    apply(scene)
