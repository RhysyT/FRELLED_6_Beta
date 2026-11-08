"""Validate scalar exports and resolve compatible projection coverage."""
import hashlib
import json
import math
from pathlib import Path
import struct
from . import sampling
from . import scalar_encoding
from .naming import source_name

# Exact pre-advanced exporter, retained deliberately for version-1 cache reuse.
LEGACY_EXPORTERS = {
    '0434082a937031b1f90abf9ad86fa23bb92ae5cb7760882055fed5197368a7cd',
    # Before explicit single-slice previews. Scalar PNG encoding is unchanged.
    '5ea68ea8b23825aaa8a80a003e7043a6a00f8a3fdddff46f209664b7519f576e',
    # Before the auto-import levels-only extension; scalar exports are unchanged.
    '64b3f117d822d0bdcf51cb348009248f125d32ad9825757273920f23d957a7b7',
    '647ff3b10b02de31f3c50838413b73201c361f53bb2960d6a0d105389fd75240',
    'c5bacf5c588cbed3592c5e1132f20c8dafc781fa982cce1bcd50f380d5a08345',
}


def identity(source):
    stat = Path(source).stat()
    return dict(path=str(Path(source).resolve()), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def exporter_id():
    root = Path(__file__).parent
    digest = hashlib.sha256()
    for name in ('External_RenderImages.py', 'fits_data.py', 'sampling.py', 'scalar_encoding.py'):
        digest.update((root / name).read_bytes())
    return digest.hexdigest()


def validate_projection(directory, result, projection):
    storage = scalar_encoding.format_for(result)
    suffix = scalar_encoding.FORMATS[storage][1]
    nz, ny, nx = result['shape']
    width, height = {'XY': (nx, ny), 'XZ': (nx, nz), 'ZY': (ny, nz)}[projection]
    for i, filename in zip(result['indices'][projection], result['projections'][projection]):
        path = Path(filename).resolve()
        if path != directory.resolve() / f'{projection}_{i:05d}{suffix}':
            raise ValueError('Unexpected slice path.')
        if storage in ('TIFF32', 'EXR32'):
            import OpenImageIO as oiio
            image = oiio.ImageInput.open(str(path))
            if not image:
                raise ValueError('Cannot read scalar image.')
            try:
                spec = image.spec()
                if ((spec.width, spec.height, spec.nchannels) != (width, height, 1)
                        or spec.format != oiio.TypeDesc(oiio.FLOAT) or image.read_image() is None):
                    raise ValueError('Invalid or incomplete float32 scalar image.')
            finally:
                image.close()
            continue
        with path.open('rb') as stream:
            header = stream.read(29)
            stream.seek(-12, 2)
            tail = stream.read()
        if (header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR'
                or struct.unpack('>II', header[16:24]) != (width, height)
                or header[24:26] != (b'\x08\x00' if storage == 'PNG8' else b'\x10\x00')
                or tail != b'\x00\x00\x00\x00IEND\xaeB`\x82'):
            raise ValueError('Invalid or incomplete slice PNG.')


def validate(directory, result, request):
    result = sampling.normalize(result)
    if result.get('source') != request['source'] or result.get('settings') != request['settings']:
        raise ValueError('Export manifest does not match request.')
    if scalar_encoding.format_for(result) != request.get('storage', 'PNG16'):
        raise ValueError('Export precision does not match request.')
    settings = result['settings']
    if not math.isfinite(settings['low']) or not math.isfinite(settings['high']) or settings['low'] >= settings['high']:
        raise ValueError('Invalid export range.')
    expected = sampling.requested_indices(result['shape'], request)
    if result['indices'] != expected:
        raise ValueError('Export coverage does not match request.')
    for projection in result['projections']:
        validate_projection(directory, result, projection)


def resolve(root, request, projections=None, *, exact_log=False, directories=None):
    """Merge whole requested projections, never mixing source/shape/encoding.

    Damaged or insufficient projections are skipped independently. Only paths
    selected for this import are checked; missing unrelated slices are benign.
    """
    chosen = tuple(sampling.AXIS if projections is None else projections)
    if not chosen or (directories is None and not root.is_dir()):
        return None
    groups = {}
    prefix = source_name(request['source']) + '__export__'
    for directory in (sorted(root.iterdir(), reverse=True) if directories is None else directories):
        if not directory.is_dir() or not directory.name.startswith(prefix):
            continue
        try:
            if (directory / 'bundle.json').is_file():
                from .asset_store import read_bundle
                previous, raw = read_bundle(directory)
            else:
                previous = json.loads((directory / 'request.json').read_text(encoding='utf-8-sig'))
                raw = json.loads((directory / 'result.json').read_text(encoding='utf-8-sig'))
            if (previous.get('source_identity') != request['source_identity']
                    or previous.get('source') != request['source']
                    or previous.get('operation') != 'export'
                    or previous.get('exporter') not in ({request['exporter']} | LEGACY_EXPORTERS)):
                continue
            result = sampling.normalize(raw)
            if scalar_encoding.format_for(result) != request.get('storage', 'PNG16'):
                continue
            if result['settings'] != previous['settings'] or result['source'] != request['source']:
                continue
            settings = result['settings']
            if any(settings[k] != request['settings'][k] for k in ('low', 'high')):
                continue
            if (exact_log or request.get('explicit_encoding')) and settings['log'] != request['settings']['log']:
                continue
            key = (settings['log'], tuple(result['shape']), result.get('hdu'), result['encoding'])
            target = groups.setdefault(key, dict(result, projections={}, indices={}, cache_directories=[]))
            wanted = sampling.requested_indices(result['shape'], request, chosen)
            for projection in chosen:
                if projection in target['projections'] or projection not in result['projections']:
                    continue
                available = dict(zip(result['indices'][projection], result['projections'][projection]))
                if not set(wanted[projection]).issubset(available):
                    continue
                selected = dict(result, indices={projection: wanted[projection]},
                                projections={projection: [available[i] for i in wanted[projection]]})
                try:
                    validate_projection(directory, selected, projection)
                except (OSError, ValueError, struct.error) as exc:
                    try:
                        from . import progress
                    except ImportError:
                        print(f'Unavailable {projection} images in {directory}: {exc}')
                    else:
                        progress.console(f'Unavailable {projection} images in {directory}: {exc}')
                    continue
                target['projections'].update(selected['projections'])
                target['indices'].update(selected['indices'])
                if str(directory) not in target['cache_directories']:
                    target['cache_directories'].append(str(directory))
        except (OSError, ValueError, KeyError, TypeError, struct.error):
            continue
    usable = [m for m in groups.values() if m['projections']]
    if not usable:
        return None
    result = max(usable, key=lambda m: (m['settings']['log'] == request['settings']['log'], len(m['projections'])))
    result['sparse_factor'] = request.get('sparse_factor', 0)
    return sampling.subset(result, chosen)


def find(root, request):
    """Compatibility wrapper for callers requiring complete coverage."""
    wanted = request.get('projections', list(sampling.AXIS))
    result = resolve(root, request, wanted, exact_log=True)
    if result and set(result['projections']) == set(wanted):
        return Path(result['cache_directories'][0]), result
    return None
