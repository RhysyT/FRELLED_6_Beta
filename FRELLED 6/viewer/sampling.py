"""Projection coverage and original voxel indices, shared outside/inside Blender."""
import copy
try:
    from . import scalar_encoding
except ImportError:
    import scalar_encoding

AXIS = {'XY': 0, 'XZ': 1, 'ZY': 2}  # FITS array shape is (z, y, x).
ENCODING = 'frelled-uint16-normalized-v1'


def indices(shape, factor=0, projections=None):
    if len(shape) != 3 or any(type(n) is not int or n < 1 for n in shape):
        raise ValueError('Invalid cube dimensions.')
    if type(factor) is not int or factor < 0:
        raise ValueError('Sparse factor must be a non-negative integer.')
    chosen = tuple(AXIS if projections is None else projections)
    if len(set(chosen)) != len(chosen) or any(p not in AXIS for p in chosen):
        raise ValueError('Unknown or repeated projection.')
    shortest = min(shape)
    return {p: list(range(0, shape[AXIS[p]],
                         1 if factor == 0 else factor * max(1, shape[AXIS[p]] // shortest)))
            for p in chosen}


def normalize(manifest):
    """Read old contiguous manifests without modifying the original record."""
    result = copy.deepcopy(manifest)
    if result.get('version') not in (1, 2) or not result.get('success'):
        raise ValueError('Unsupported or unsuccessful image manifest.')
    indices(result['shape'])
    if result['version'] == 1:
        result['indices'] = indices(result['shape'], projections=result['projections'])
        result['encoding'] = ENCODING
        result['sparse_factor'] = 0
    scalar_encoding.format_for(result)
    if set(result['indices']) != set(result['projections']) or not result['projections']:
        raise ValueError('Incomplete projection indices.')
    for p, paths in result['projections'].items():
        if p not in AXIS:
            raise ValueError('Unknown projection.')
        ix = result['indices'][p]
        if (not ix or len(ix) != len(paths) or any(type(i) is not int for i in ix)
                or ix != sorted(set(ix)) or ix[0] < 0 or ix[-1] >= result['shape'][AXIS[p]]):
            raise ValueError('Invalid original slice indices.')
    result['version'] = 2
    return result


def requested_indices(shape, request, projections=None):
    """Resolve ordinary sampling or an explicit subset of original slices."""
    chosen = request.get('projections') if projections is None else projections
    result = indices(shape, request.get('sparse_factor', 0), chosen)
    explicit = request.get('indices')
    if explicit is None:
        return result
    if not isinstance(explicit, dict) or any(p not in AXIS for p in explicit):
        raise ValueError('Invalid requested slice indices.')
    for projection in result:
        values = explicit.get(projection)
        if (not isinstance(values, list) or not values or
                any(type(i) is not int for i in values) or values != sorted(set(values)) or
                values[0] < 0 or values[-1] >= shape[AXIS[projection]]):
            raise ValueError('Invalid requested slice indices.')
        result[projection] = list(values)
    return result


def subset(manifest, projections):
    result = normalize(manifest)
    result['projections'] = {p: result['projections'][p] for p in projections if p in result['projections']}
    result['indices'] = {p: result['indices'][p] for p in result['projections']}
    return result
