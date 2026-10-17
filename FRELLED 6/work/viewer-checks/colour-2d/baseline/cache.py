"""Reuse complete exports only when source identity and transfer settings match."""
import hashlib
import json
from pathlib import Path
import struct
from .naming import source_name


def identity(source):
    stat = Path(source).stat()
    return dict(path=str(Path(source).resolve()), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def exporter_id():
    root = Path(__file__).parent
    digest = hashlib.sha256()
    for name in ('External_RenderImages.py', 'fits_data.py'):
        digest.update((root / name).read_bytes())
    return digest.hexdigest()


def validate(directory, result, request):
    if (not isinstance(result, dict) or result.get('version') != 1 or not result.get('success')
            or result.get('source') != request['source']
            or result.get('settings') != request['settings']):
        raise ValueError('Export manifest does not match request.')
    shape = result['shape']
    if len(shape) != 3 or any(type(n) is not int or n < 1 for n in shape):
        raise ValueError('Invalid cube dimensions.')
    nz, ny, nx = shape
    expected = {'XY': (nz, nx, ny), 'XZ': (ny, nx, nz), 'ZY': (nx, ny, nz)}
    if set(result['projections']) != set(expected):
        raise ValueError('Incomplete projection manifest.')
    for projection, (count, width, height) in expected.items():
        paths = result['projections'][projection]
        if len(paths) != count:
            raise ValueError('Incomplete slice list.')
        for i, filename in enumerate(paths):
            path = Path(filename).resolve()
            if path != directory.resolve() / f'{projection}_{i:05d}.png':
                raise ValueError('Unexpected slice path.')
            with path.open('rb') as stream:
                header = stream.read(29)
                stream.seek(-12, 2)
                tail = stream.read()
            if (header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR'
                    or struct.unpack('>II', header[16:24]) != (width, height)
                    or header[24:26] != b'\x10\x00'
                    or tail != b'\x00\x00\x00\x00IEND\xaeB`\x82'):
                raise ValueError('Invalid or incomplete slice PNG.')


def find(root, request):
    prefix = source_name(request['source']) + '__export__'
    if not root.is_dir():
        return None
    for directory in sorted(root.iterdir()):
        if not directory.is_dir() or not directory.name.startswith(prefix):
            continue
        try:
            previous = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
            if not isinstance(previous, dict):
                continue
            if any(previous.get(k) != request[k] for k in
                   ('version', 'operation', 'source', 'source_identity', 'exporter', 'settings')):
                continue
            result = json.loads((directory / 'result.json').read_text(encoding='utf-8'))
            validate(directory, result, request)
            return directory, result
        except (OSError, ValueError, KeyError, TypeError, struct.error):
            continue
    return None
