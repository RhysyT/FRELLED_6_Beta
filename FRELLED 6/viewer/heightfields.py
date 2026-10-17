"""Bounded, vectorised 2D meshes driven by original FITS slices."""
import json
import math
import bpy
import numpy as np
from astropy.io import fits
from . import spectral, geometry, fits_metadata, cache

_samples = {}


def grid_size(width, height, limit):
    width, height = max(2, width), max(2, height)
    if limit and width * height > limit:
        factor = math.sqrt(limit / (width * height))
        width, height = max(2, int(width * factor)), max(2, int(height * factor))
        if width * height > limit:
            if width >= height: width = max(2, limit // height)
            else: height = max(2, limit // width)
    return width, height


def read_slice(manifest, projection, frame):
    """Map ordinary images; retain section scaling/decompression when needed."""
    index = manifest['indices'][projection][frame - 1]
    with fits.open(manifest['source'], mode='readonly', memmap=True) as hdus:
        meta = fits_metadata._cube_metadata(hdus)
        axis = {'XY': 0, 'XZ': 1, 'ZY': 2}[projection]
        selection = []
        cube_axis = 0
        for length in meta['original_shape']:
            if len(meta['original_shape']) > 3 and length == 1:
                selection.append(0)
            else:
                selection.append(index if cube_axis == axis else slice(None))
                cube_axis += 1
        hdu = hdus[meta['hdu']]
        header = hdu.header
        # Section recursively reads individual pixels for ZY. A mapped array
        # lets NumPy gather that strided slice without thousands of FITS reads.
        # Copy only the slice so no mapping survives the file's context.
        if (not isinstance(hdu, fits.CompImageHDU)
                and hdu.fileinfo()['file'].compression is None
                and header.get('BSCALE', 1) == 1
                and header.get('BZERO', 0) == 0
                and 'BLANK' not in header):
            return np.array(hdu.data[tuple(selection)], dtype=np.float64)
    # Astropy applies BSCALE/BZERO/BLANK and compressed-tile handling here;
    # strict memory mapping cannot handle all of those physical-value reads.
    with fits.open(manifest['source'], mode='readonly', memmap=False) as hdus:
        return np.array(hdus[meta['hdu']].section[tuple(selection)], dtype=np.float64)


def noise_units(values):
    from astropy.stats import sigma_clip
    finite = np.isfinite(values)
    if not finite.any(): return np.zeros_like(values)
    clipped = sigma_clip(values[finite], sigma=2, maxiters=5)
    noise = float(np.ma.std(clipped))
    # Constant slices still have a meaningful offset; never divide by zero.
    if not math.isfinite(noise) or noise <= 0: noise = 1.
    return np.where(finite, values, 0.) / noise


def heights(values, function, scale, normalized=False):
    q = values if normalized else noise_units(values)
    if function == 'LOG': q = np.sign(q) * np.log1p(np.abs(q))
    elif function == 'SQRT': q = np.sign(q) * np.sqrt(np.abs(q))
    result = q * scale
    if not np.isfinite(result).all() or np.max(np.abs(result), initial=0) > 1e30:
        raise ValueError('Height displacement is too large; reduce the scale factor.')
    return result


def mesh_grid(projection, shape, width, height, count, owner):
    """Bulk RNA writes avoid Python objects per vertex/face."""
    nz, ny, nx = shape
    extent_u, extent_v = {'XY': (nx, ny), 'XZ': (nx, nz), 'ZY': (ny, nz)}[projection]
    u, v = np.meshgrid(np.linspace(0, 1, width, dtype=np.float32),
                       np.linspace(0, 1, height, dtype=np.float32))
    uv = np.column_stack((u.ravel(), v.ravel()))
    points = np.zeros((width * height, 3), dtype=np.float32)
    axes = {'XY': (0, 2), 'XZ': (0, 1), 'ZY': (2, 1)}[projection]
    points[:, axes[0]] = uv[:, 0] * extent_u
    points[:, axes[1]] = uv[:, 1] * extent_v
    start = (np.arange(height-1)[:, None] * width + np.arange(width-1)).ravel()
    faces = np.column_stack((start, start+1, start+width+1, start+width)).astype(np.int32)
    loops = np.concatenate([faces.ravel() + i*len(points) for i in range(count)])
    mesh = geometry.owned(bpy.data.meshes.new('FRELLED 2D heightfield'), owner)
    try:
        mesh.vertices.add(len(points)*count)
        mesh.vertices.foreach_set('co', np.tile(points, (count, 1)).ravel())
        mesh.loops.add(len(loops)); mesh.loops.foreach_set('vertex_index', loops)
        mesh.polygons.add(len(faces)*count)
        mesh.polygons.foreach_set('loop_start', np.arange(0, len(loops), 4, dtype=np.int32))
        mesh.polygons.foreach_set('loop_total', np.full(len(faces)*count, 4, dtype=np.int32))
        mesh.polygons.foreach_set('material_index', np.repeat(np.arange(count, dtype=np.int32), len(faces)))
        mesh.uv_layers.new(name='SliceUV').data.foreach_set('uv', np.tile(uv[faces.ravel()], (count, 1)).ravel())
        mesh['frelled_coordinates'] = 3
        mesh.update(calc_edges=True)
        return mesh
    except BaseException:
        bpy.data.meshes.remove(mesh)
        raise


def flat(ob, projection, manifest):
    if not ob.data.get('frelled_heightfield'): return
    old = ob.data
    mesh = mesh_grid(projection, manifest['shape'], 2, 2, len(old.materials), old['frelled_owner'])
    for mat in old.materials: mesh.materials.append(mat)
    ob.data = mesh
    spectral.coordinates(ob, projection, '2D', manifest, force=True)
    bpy.data.meshes.remove(old)


def update(scene, ob, projection, manifest):
    from . import volumes
    p = scene.frelled
    items = volumes.entries(scene)
    enabled = p.height_enabled and len(items) <= 1
    # Release other detailed projections, including when the feature is disabled.
    for coll in scene.collection.children:
        if coll.get('frelled_owner') == scene.get('frelled_dataset') and coll.get('frelled_mode') == '2D':
            for other in coll.objects:
                if other != ob or not enabled: flat(other, coll['projection'], manifest)
    if not enabled:
        _samples.pop(scene.as_pointer(), None)
        return
    if not math.isfinite(p.height_scale): raise ValueError('Height scale must be finite.')
    mats = list(ob.data.materials)
    nz, ny, nx = manifest['shape']
    w, h = {'XY': (nx, ny), 'XZ': (nx, nz), 'ZY': (ny, nz)}[projection]
    width, height = grid_size(w, h, p.height_vertices if p.height_limit else 0)
    identity = cache.identity(manifest['source'])
    if any(v.get('source_identity') and v['source_identity'] != cache.identity(v['manifest']['source']) for v in items):
        raise ValueError('FITS source changed; reload the data before using heightfields.')
    frame = int(ob['frelled_frame'])
    sample_key = json.dumps([identity, projection, manifest['indices'][projection][frame-1], width, height])
    key = json.dumps([sample_key, p.height_function, p.height_scale])
    if ob.data.get('frelled_heightfield') == key: return
    saved = _samples.get(scene.as_pointer())
    if saved is None or saved[0] != sample_key:
        values = noise_units(read_slice(manifest, projection, frame))
        # Nearest samples cover the full rectangular slice, including its edges.
        rows = np.minimum((np.linspace(0, 1, height)*h).astype(int), h-1)
        cols = np.minimum((np.linspace(0, 1, width)*w).astype(int), w-1)
        samples = values[np.ix_(rows, cols)]
        _samples[scene.as_pointer()] = (sample_key, samples)
    else: samples = saved[1]
    displacement = heights(samples, p.height_function, p.height_scale, normalized=True).ravel()
    topology = json.dumps([width, height])
    old = ob.data
    fresh = old.get('frelled_height_topology') != topology
    mesh = mesh_grid(projection, manifest['shape'], width, height, 1, old['frelled_owner']) if fresh else old
    if fresh:
        for mat in mats: mesh.materials.append(mat)
    points = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', points)
    points = points.reshape(-1, 3)
    points[:, spectral.AXES[projection]] = displacement * (-1 if projection == 'XY' else 1)
    mesh.vertices.foreach_set('co', points.ravel())
    mesh['frelled_heightfield'] = key
    mesh['frelled_height_topology'] = topology
    if fresh:
        ob.data = mesh
        spectral.coordinates(ob, projection, '2D', manifest, force=True)
        bpy.data.meshes.remove(old)
    mesh.update()
