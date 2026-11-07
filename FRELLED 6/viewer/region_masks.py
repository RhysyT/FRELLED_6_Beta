"""Plain-text region geometry and local, non-curved WCS conversion.

Current rows carry their coordinate system. Legacy rows use the filename prefix.
The three full-width vectors are columns of a 3x3 matrix, not half-widths.
"""
import re
import shlex
from pathlib import Path
import numpy as np
from astropy import units as u
from . import coordinates, navigation_coordinates

SHAPES = ('CUBOID', 'SPHERE', 'CONE', 'CYLINDER', 'MONKEY', 'WHOLE_CUBE')
WORLD_SPACES = tuple('ICRS_HZ_'+p for p in coordinates.OFFSETS)
NAME = re.compile(r'(.+)_([0-9]+)$')


def prefix(value):
    value = value.strip()
    if not value or any(c.isspace() or c in '#\\/\"\'\x00' or ord(c) < 32 for c in value):
        raise ValueError('Use a nonempty prefix without spaces, quotes, # or path separators.')
    if value.casefold().startswith(('frelled', 'axes')):
        raise ValueError('FRELLED and Axes prefixes are reserved for viewer objects.')
    if len(value.encode('utf-8')) > 48:
        raise ValueError('Region prefixes must be at most 48 UTF-8 bytes.')
    return value


def split_name(name):
    match = NAME.fullmatch(name)
    if not match or int(match[2]) < 1:
        raise ValueError(f'{name}: expected Prefix_001 (numbers start at 1).')
    return prefix(match[1]), int(match[2])


def free_name(value, count, occupied):
    value = prefix(value)
    count = max(1, count)
    while f'{value}_{count:03}' in occupied:
        count += 1
    name = f'{value}_{count:03}'
    if len(name.encode('utf-8')) > 63:
        raise ValueError('Region name is too long for Blender.')
    return name


def validate(record):
    name, shape, space, centre, basis = record
    p, _ = split_name(name)
    if shape not in SHAPES or space not in ('PIXEL', *WORLD_SPACES):
        raise ValueError('Unknown region shape or coordinate system.')
    if (shape == 'WHOLE_CUBE') != (p == 'WholeCube'):
        raise ValueError('Whole Cube regions must use WholeCube, which is reserved for that shape.')
    centre, basis = np.asarray(centre, dtype=float), np.asarray(basis, dtype=float)
    if centre.shape != (3,) or basis.shape != (3,3) or not np.isfinite(centre).all() or not np.isfinite(basis).all():
        raise ValueError('Region positions and size/orientation vectors must be finite.')
    # Row equilibration avoids comparing angular degrees with much larger Hz values.
    scales = np.max(np.abs(basis), axis=1)
    scaled = basis / np.maximum(scales[:,None], np.finfo(float).tiny)
    lengths = np.linalg.norm(scaled, axis=0)
    if np.any(lengths <= 0) or abs(np.linalg.det(scaled / np.maximum(lengths, np.finfo(float).tiny))) < 1e-10:
        raise ValueError('Region size/orientation vectors must enclose a nonzero volume.')
    return name, shape, space, centre, basis


def legacy_name(name):
    """Drop the display-object suffix and use the current counter convention."""
    name = name.removesuffix('_RegionWire')
    match = NAME.fullmatch(name)
    if not match:
        raise ValueError(f'{name}: expected Prefix_001, optionally followed by _RegionWire.')
    return free_name(match[1], int(match[2]), set())


def legacy_shape(name):
    return 'WHOLE_CUBE' if split_name(name)[0] == 'WholeCube' else 'CUBOID'


def read(path, legacy_world=None):
    """Recognise legacy rows only in BlenderMask/WCSMask-prefixed files.

    A lazy callback converts old WCS rows with the scene's Analysis FITS file.
    Current self-describing rows remain valid regardless of the filename.
    """
    records = []
    filename = Path(path).name.casefold()
    legacy = 'PIXEL' if filename.startswith('blendermask') else 'WCS' if filename.startswith('wcsmask') else None
    with open(path, encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            try:
                fields = shlex.split(line, comments=True)
                if not fields: continue
                if len(fields) == 15:
                    values = np.array([float(v) for v in fields[3:]])
                    records.append(validate((*fields[:3], values[:3], values[3:].reshape(3,3).T)))
                    continue
                if legacy:
                    # The legacy exporter used spaces despite the WCS header's
                    # commas. Also accept comma-separated rows without altering
                    # the tokenisation of existing current-format names.
                    lexer = shlex.shlex(line, posix=True)
                    lexer.whitespace += ','; lexer.whitespace_split = True
                    fields = list(lexer)
                    header = tuple(value.casefold() for value in fields)
                    if header == (('name','xpixel','ypixel','zpixel','sizex','sizey','sizez') if legacy == 'PIXEL'
                                  else ('name','ra','dec','velocity','velwidth')):
                        continue
                    count = 7 if legacy == 'PIXEL' else 5
                    if len(fields) != count:
                        raise ValueError(f'Expected a current 15-column mask or a legacy {count}-column mask.')
                    name = legacy_name(fields[0])
                    values = np.array([float(v) for v in fields[1:]])
                    if not np.isfinite(values).all(): raise ValueError('Legacy region values must be finite.')
                    if legacy == 'PIXEL':
                        records.append(validate((name, legacy_shape(name), 'PIXEL', values[:3], np.diag(values[3:]))))
                    else:
                        if legacy_world is None:
                            raise ValueError('Legacy WCS masks require the Analysis FITS file for conversion.')
                        records.append(legacy_world(name, values))
                else:
                    raise ValueError('Expected name, shape, space, centre (3) and full-width vectors (9).')
            except ValueError as exc:
                raise ValueError(f'Line {number}: {exc}') from exc
    if not records: raise ValueError('This mask file has no regions.')
    return records


def text(records):
    lines = ['# FRELLED 6 region mask v1; comments may be freely added or removed.',
             '# Name Shape Space C1 C2 C3 U1 U2 U3 V1 V2 V3 W1 W2 W3',
             '# U,V,W are full-width vectors encoding size and orientation (mixed units in WCS).',
             '# PIXEL: unstretched Blender X,Y,Z; cube boundaries start at zero.',
             '# ICRS_HZ_XY/XZ/ZY: centre RA[deg],Dec[deg],frequency[Hz]; vectors east[deg],north[deg],frequency[Hz].',
             '# WCS suffix retains the export projection: slice indices are integers, in-plane texel centres have a half-pixel offset.',
             '# WCS vectors use the local linear transform at the centre; no curved meshes.']
    for record in records:
        name, shape, space, centre, basis = validate(record)
        values = np.concatenate((centre, basis.T.ravel()))
        lines.append(' '.join((name, shape, space, *(f'{v:.17g}' for v in values))))
    return '\n'.join(lines)+'\n'


class LegacyWorld:
    """Legacy decimal ICRS degrees and optical km/s, with a 5x5-pixel sky box."""
    def __init__(self, path, rest):
        self.source = coordinates.Source(path, rest, 'FELO', 'ICRS')
        if self.source.celestial is None or self.source.spec_wcs is None:
            raise ValueError('Legacy WCS masks require celestial and spectral WCS in the Analysis FITS file.')

    def restore(self, name, values):
        target = np.asarray(values[:3], dtype=float)
        source = self.source
        pixel = navigation_coordinates.inverse(source, target, (source.extent-1)/2)
        ends = [navigation_coordinates.inverse(source, target+[0.,0.,delta], pixel)
                for delta in (-values[3]/2, values[3]/2)]
        depth = abs(ends[1][2]-ends[0][2])
        centre = (pixel+coordinates.OFFSETS['XY'])[[0,2,1]]
        return validate((name, legacy_shape(name), 'PIXEL', centre, np.diag([5.,depth,5.])))


class World:
    def __init__(self, path, rest):
        self.source = coordinates.Source(path, rest, 'FREQ', 'ICRS')
        if self.source.celestial is None or self.source.spec_wcs is None:
            raise ValueError('WCS masks require celestial and spectral WCS in the Analysis FITS file.')
        self.hz = self.source.spec_unit.to(u.Hz)

    def evaluate(self, pixel):
        result = self.source.evaluate(pixel)
        result[:,2] *= self.hz
        return result

    def jacobian(self, pixel):
        centre = self.evaluate([pixel])[0]
        step = .01
        plus = self.evaluate(np.asarray(pixel)+np.eye(3)*step)
        minus = self.evaluate(np.asarray(pixel)-np.eye(3)*step)
        delta = plus-minus
        delta[:,0] = (delta[:,0]+180)%360-180
        delta[:,0] *= np.cos(np.deg2rad(centre[1]))
        jac = delta.T/(2*step)
        if not np.isfinite(jac).all(): raise ValueError('WCS is undefined at this region centre.')
        return jac

    def export(self, record, projection='XY'):
        name, shape, _, centre, basis = validate(record)
        # Match navigation's image-plane/texel convention. Retain it in the row,
        # so an import in another projection never moves the restored geometry.
        pixel = centre[[0,2,1]]-coordinates.OFFSETS[projection]
        return validate((name, shape, 'ICRS_HZ_'+projection, self.evaluate([pixel])[0],
                         self.jacobian(pixel) @ basis[[0,2,1],:]))

    def restore(self, record):
        name, shape, space, centre, basis = validate(record)
        if space == 'PIXEL': return record
        target = centre.copy(); target[2] /= self.hz
        pixel = navigation_coordinates.inverse(self.source, target, (self.source.extent-1)/2)
        try: axes = np.linalg.solve(self.jacobian(pixel), basis)
        except np.linalg.LinAlgError:
            raise ValueError('The local WCS transform is singular at this region.') from None
        offset = coordinates.OFFSETS[space.rsplit('_',1)[1]]
        return validate((name, shape, 'PIXEL', (pixel+offset)[[0,2,1]], axes[[0,2,1],:]))
