"""Native FITS exports. No Blender imports and no writes to the input file.

Geometry uses display-data coordinates (x, y, channel): voxel centres are
(x + .5, y + .5, channel), as in maps_science.extent. Primitive bases contain
full-width column vectors, with the primitive axis along local z.
"""
from pathlib import Path
from collections import Counter
import os
import re
import uuid

import numpy as np
from astropy.io import fits
from .fits_headers import open_analysis
from .fits_metadata import _cube_metadata
from .maps_science import extent

PRIMITIVES = {'CUBOID', 'WHOLE_CUBE', 'SPHERE', 'CYLINDER', 'CONE'}
EPS = 1e-6


def mesh_intersections(vertices, faces):
    """Reject crossings/touching shells. Shared vertices and edges are permitted."""
    triangles = vertices[faces]
    low, high = triangles.min(axis=1), triangles.max(axis=1)
    for i, a in enumerate(triangles):
        candidates = np.flatnonzero(np.all(high[i] >= low-EPS, axis=1) &
                                    np.all(high >= low[i]-EPS, axis=1))
        for j in candidates[candidates > i]:
            b = triangles[j]
            common = set(faces[i]) & set(faces[j])
            shared = vertices[list(common)]
            for first, second in ((a, b), (b, a)):
                e1, e2 = second[1]-second[0], second[2]-second[0]
                for start, end in zip(first, np.roll(first, -1, axis=0)):
                    direction = end-start
                    cross = np.cross(direction, e2)
                    determinant = e1@cross
                    if abs(determinant) < 1e-12:
                        continue
                    delta = start-second[0]
                    u = (delta@cross)/determinant
                    q = np.cross(delta, e1)
                    v, t = (direction@q)/determinant, (e2@q)/determinant
                    if u >= -EPS and v >= -EPS and u+v <= 1+EPS and -EPS <= t <= 1+EPS:
                        hit = start+t*direction
                        if len(shared) and np.min(np.linalg.norm(shared-hit, axis=1)) <= EPS:
                            continue
                        if len(shared) == 2:
                            edge = shared[1]-shared[0]
                            if np.linalg.norm(np.cross(hit-shared[0], edge)) <= EPS*np.linalg.norm(edge):
                                continue
                        raise ValueError('The mesh intersects or touches itself.')
            # Coplanar triangles can overlap without a segment crossing a plane.
            normal = np.cross(a[1]-a[0], a[2]-a[0])
            if np.all(np.abs((b-a[0])@normal) <= EPS*np.linalg.norm(normal)):
                axis = int(np.argmax(np.abs(normal)))
                aa, bb = np.delete(a, axis, 1), np.delete(b, axis, 1)
                # Strict separating-axis overlap excludes legitimate shared edges.
                overlap = True
                for triangle in (aa, bb):
                    for p, q in zip(triangle, np.roll(triangle, -1, axis=0)):
                        edge = q-p; perpendicular = np.array([-edge[1], edge[0]])
                        va, vb = aa@perpendicular, bb@perpendicular
                        if min(va.max(), vb.max())-max(va.min(), vb.min()) <= EPS*np.linalg.norm(edge):
                            overlap = False
                if overlap:
                    raise ValueError('The mesh contains overlapping coplanar faces.')


def source_stem(path):
    name = Path(path).name
    if name.lower().endswith('.gz'):
        name = name[:-3]
    return Path(name).stem


def safe_name(name):
    name = str(name)
    if (not name or name in ('.', '..') or name[-1:] in (' ', '.') or
            re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or
            name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL',
                *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}):
        raise ValueError('Invalid output name: '+repr(name))
    return name


def destinations(source, paths, overwrite=False):
    source = Path(source).resolve(strict=True)
    seen = set()
    result = []
    for value in paths:
        path = Path(value).expanduser().absolute()
        resolved = path.resolve()
        if resolved == source or (path.exists() and os.path.samefile(source, path)):
            raise ValueError('The output cannot overwrite the Analysis FITS file.')
        key = str(resolved).casefold()
        if key in seen:
            raise ValueError('Two outputs have the same filename: '+path.name)
        seen.add(key)
        safe_name(path.name)
        if path.suffix.lower() != '.fits':
            raise ValueError('Output filenames must end with .fits.')
        if not path.parent.is_dir():
            raise ValueError('The output folder does not exist: '+str(path.parent))
        if path.is_symlink():
            raise ValueError('Choose an output that is not a symbolic link: '+str(path))
        if path.exists() and not path.is_file():
            raise ValueError('The output is not a regular file: '+str(path))
        if path.exists() and not overwrite:
            raise FileExistsError('Output already exists: '+str(path))
        result.append(path)
    return result


def write_atomic(hdus, path, source, overwrite=False):
    """Stage beside the destination. Never silently replace an existing file."""
    path = destinations(source, [path], overwrite)[0]
    temporary = path.with_name('.'+path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        # Recompute checksums, including on HDUs copied unchanged.
        hdus.writeto(temporary, checksum=True, output_verify='exception')
        destinations(source, [path], overwrite)
        if overwrite:
            os.replace(temporary, path)
        else:
            # Atomic creation also rejects a file created since preflight.
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def prepare_region(record):
    region = dict(record)
    region['name'] = safe_name(region['name'])
    if region['shape'] in PRIMITIVES:
        centre = np.asarray(region['centre'], dtype=float)
        basis = np.asarray(region['basis'], dtype=float)
        if (centre.shape != (3,) or basis.shape != (3, 3) or
                not np.isfinite(centre).all() or not np.isfinite(basis).all()):
            raise ValueError(region['name']+': invalid region geometry.')
        if np.linalg.cond(basis) > 1e12:
            raise ValueError(region['name']+': the region has zero or ill-conditioned volume.')
        region.update(centre=centre, inverse=np.linalg.inv(basis))
        # Conservative bounds include the analytic surface between mesh vertices.
        radius = np.sum(np.abs(basis), axis=1)/2
        region['mask_bounds'] = np.array([centre-radius, centre+radius])
    elif region['shape'] == 'MESH':
        vertices = np.asarray(region['vertices'], dtype=float)
        faces = np.asarray(region['triangles'], dtype=int)
        if (vertices.ndim != 2 or vertices.shape[1:] != (3,) or
                not np.isfinite(vertices).all() or faces.ndim != 2 or
                faces.shape[1:] != (3,) or len(faces) < 4 or
                faces.min() < 0 or faces.max() >= len(vertices)):
            raise ValueError(region['name']+': invalid mesh geometry.')
        edges = Counter((int(a), int(b)) for face in faces
                        for a, b in zip(face, np.roll(face, -1)))
        if any(count != 1 or edges[(b, a)] != 1 for (a, b), count in edges.items()):
            raise ValueError(region['name']+': masking requires a closed, consistently oriented mesh.')
        for vertex in np.unique(faces):
            remaining = set(np.flatnonzero(np.any(faces == vertex, axis=1)))
            pending = [remaining.pop()]
            while pending:
                face = pending.pop()
                neighbours = {other for other in remaining if len(set(faces[face]) & set(faces[other])) == 2}
                remaining -= neighbours
                pending.extend(neighbours)
            if remaining:
                raise ValueError(region['name']+': the mesh has a non-manifold vertex.')
        triangles = vertices[faces]
        normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        if np.any(np.linalg.norm(normals, axis=1) < 1e-12):
            raise ValueError(region['name']+': the mesh contains degenerate triangles.')
        try:
            mesh_intersections(vertices, faces)
        except ValueError as exc:
            raise ValueError(region['name']+': '+str(exc)) from exc
        region.update(triangles=triangles, mask_bounds=np.array([vertices.min(0), vertices.max(0)]))
    else:
        raise ValueError(region['name']+': unsupported region shape.')
    return region


def contains(region, points):
    """Analytic primitives or solid-angle winding of a closed triangle mesh."""
    if region['shape'] != 'MESH':
        local = (points-region['centre']) @ region['inverse'].T
        if region['shape'] in {'CUBOID', 'WHOLE_CUBE'}:
            return np.all(np.abs(local) <= .5+EPS, axis=1)
        if region['shape'] == 'SPHERE':
            return np.sum(local**2, axis=1) <= (.5+EPS)**2
        radial = np.sum(local[:, :2]**2, axis=1)
        radius = .5 if region['shape'] == 'CYLINDER' else (.5-local[:, 2])/2
        return (np.abs(local[:, 2]) <= .5+EPS) & (radial <= (radius+EPS)**2)
    total = np.zeros(len(points))
    boundary = np.zeros(len(points), dtype=bool)
    for triangle in region['triangles']:
        a, b, c = (vertex-points for vertex in triangle)
        la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
        numerator = np.einsum('ij,ij->i', a, np.cross(b, c))
        denominator = (la*lb*lc + np.einsum('ij,ij->i', a, b)*lc +
                       np.einsum('ij,ij->i', b, c)*la + np.einsum('ij,ij->i', c, a)*lb)
        total += 2*np.arctan2(numerator, denominator)
        e0, e1 = triangle[1]-triangle[0], triangle[2]-triangle[0]
        normal = np.cross(e0, e1)
        delta = points-triangle[0]
        d00, d01, d11 = e0@e0, e0@e1, e1@e1
        d20, d21 = delta@e0, delta@e1
        determinant = d00*d11-d01*d01
        u = (d11*d20-d01*d21)/determinant
        v = (d00*d21-d01*d20)/determinant
        boundary |= ((np.abs(delta@normal) <= EPS*np.linalg.norm(normal)) &
                     (u >= -EPS) & (v >= -EPS) & (u+v <= 1+EPS))
    return boundary | (np.abs(total) > 2*np.pi)


def cube_view(data, original):
    return np.squeeze(data) if len(original) > 3 else data


def floating(data):
    if data.dtype.kind == 'f':
        return data
    if data.dtype.kind not in 'iu':
        raise ValueError('Masking requires a numeric image cube.')
    converted = data.astype(np.float64)
    if data.dtype.itemsize >= 8:
        with np.errstate(invalid='ignore'):
            if np.any(converted.astype(data.dtype) != data):
                raise ValueError('Integer values cannot be preserved exactly in a floating-point FITS image.')
    return converted


def clean_scaling(header):
    # The output array already contains physical values, including converted BLANKs.
    for key in ('BSCALE', 'BZERO', 'BLANK', 'DATAMIN', 'DATAMAX', 'CHECKSUM', 'DATASUM'):
        header.remove(key, ignore_missing=True, remove_all=True)


def physical_hdu(hdus, index, data, header):
    """Avoid reapplying integer scaling or requantising compressed image tiles."""
    header = header.copy()
    clean_scaling(header)
    cls = fits.PrimaryHDU if index == 0 else fits.ImageHDU
    hdus[index] = cls(data=data, header=header)
    if len(hdus) > 1:
        hdus[0].header['EXTEND'] = True
    return hdus[index]


def mask_fits(source, records, destination, overwrite=False):
    if not records:
        raise ValueError('Select one or more regions first.')
    destination = destinations(source, [destination], overwrite)[0]
    prepared = [prepare_region(record) for record in records]
    with open_analysis(source, mode='readonly', memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        physical = floating(hdu.data)
        hdu = physical_hdu(hdus, meta['hdu'], physical, hdu.header)
        cube = cube_view(hdu.data, meta['original_shape'])
        counts = {}
        for region in prepared:
            low, high = extent(region['mask_bounds'], meta['shape'])
            count = 0
            # Limit temporary coordinate/membership arrays even for WholeCube.
            for channel in range(low[2], high[2]):
                for y0 in range(low[1], high[1], 32):
                    y1 = min(y0+32, high[1])
                    yy, xx = np.mgrid[y0:y1, low[0]:high[0]]
                    points = np.column_stack((xx.ravel()+.5, yy.ravel()+.5,
                                              np.full(xx.size, channel)))
                    selected = contains(region, points).reshape(xx.shape)
                    count += int(selected.sum())
                    cube[channel, y0:y1, low[0]:high[0]][selected] = np.nan
            if count == 0:
                raise ValueError(region['name']+': the region contains no cube voxel centres.')
            counts[region['name']] = count
        hdu.header.add_history('FRELLED Mask FITS. Source: '+str(Path(source).resolve()))
        for name, count in counts.items():
            hdu.header.add_history(f'Masked region {name}: {count} voxel centres (regions may overlap).')
        write_atomic(hdus, destination, source, overwrite)
    return dict(path=str(destination), regions=counts)


def crop_slices(meta, low, high):
    kept = iter(slice(int(a), int(b)) for a, b in zip(low[::-1], high[::-1]))
    return tuple(slice(0, 1) if len(meta['original_shape']) > 3 and n == 1 else next(kept)
                 for n in meta['original_shape'])


def crop_header(header, slices):
    """Translation only: preserve CD/PC, spectral algorithms and alternate WCS."""
    for key in list(header):
        if key.startswith('CTYPE') and '-TAB' in str(header[key]):
            raise ValueError('Cubelet export does not yet support tabular FITS WCS.')
        if re.match(r'(?:CPDIS|CQDIS|D2IMDIS)\d', key):
            raise ValueError('Cubelet export does not yet support distortion-table FITS WCS.')
    suffixes = {match[1] for key in header
                if (match := re.fullmatch(r'(?:CTYPE|CRPIX|CRVAL)\d+([A-Z]?)', key))}
    for suffix in suffixes:
        for axis, selection in enumerate(reversed(slices), 1):
            key = f'CRPIX{axis}{suffix}'
            header[key] = (float(header.get(key, 0.))-selection.start,
                           'Reference pixel in exported cubelet')
    clean_scaling(header)


def cubelet_paths(source, records, directory):
    stem = safe_name(source_stem(source))
    return [Path(directory)/(stem+'_'+safe_name(record['name'])+'.fits') for record in records]


def make_fits(source, records, directory, overwrite=False):
    if not records:
        raise ValueError('Select one or more regions first.')
    paths = destinations(source, cubelet_paths(source, records, directory), overwrite)
    # Geometry/header errors are discovered for the whole batch before writing.
    with open_analysis(source, mode='readonly', memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        prepared = []
        for record, path in zip(records, paths):
            try:
                low, high = extent(record['bounds'], meta['shape'])
                slices = crop_slices(meta, low, high)
                header = hdus[meta['hdu']].header.copy()
                crop_header(header, slices)
                prepared.append((record, path, low, high, slices))
            except ValueError as exc:
                raise ValueError(record['name']+': '+str(exc)) from exc
    completed, failed = [], []
    for record, path, low, high, slices in prepared:
        try:
            with open_analysis(source, mode='readonly', memmap=False) as hdus:
                hdu = hdus[meta['hdu']]
                # Preserve original dimension order and singleton dimensions.
                data = hdu.data[slices].copy()
                header = hdu.header.copy()
                crop_header(header, slices)
                hdu = physical_hdu(hdus, meta['hdu'], data, header)
                hdu.header.add_history('FRELLED Make FITS. Source: '+str(Path(source).resolve()))
                hdu.header.add_history('Region: '+record['name'])
                hdu.header.add_history('Original zero-based xyz bounds, upper exclusive: '+
                                       str(low.tolist())+' to '+str(high.tolist()))
                write_atomic(hdus, path, source, overwrite)
            completed.append(str(path))
        except Exception as exc:
            failed.append(dict(region=record['name'], path=str(path), error=str(exc)))
    return dict(completed=completed, failed=failed)
