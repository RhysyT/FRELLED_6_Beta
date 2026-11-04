"""Immutable export bundles and shared registry discovery. No Blender dependency."""
import copy
import json
import os
from pathlib import Path
from uuid import uuid4
from . import cache

BUNDLE = 'bundle.json'


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name('.'+uuid4().hex[:8]+'.tmp')
    try:
        with temporary.open('w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_bundle(directory):
    directory = Path(directory).resolve()
    record = json.loads((directory / BUNDLE).read_text(encoding='utf-8'))
    if record.get('version') != 1:
        raise ValueError('Unsupported asset bundle.')
    request, result = copy.deepcopy(record['request']), copy.deepcopy(record['result'])
    request['directory'] = str(directory)
    for projection, names in result['projections'].items():
        if any(Path(name).name != name or '/' in name or '\\' in name for name in names):
            raise ValueError('Invalid asset filename.')
        result['projections'][projection] = [str(directory / name) for name in names]
    result['cache_directories'] = [str(directory)]
    return request, result


def register(directory):
    from . import image_repository
    return image_repository.register(directory)


def publish(directory, request, result, *, identifier=None):
    """Publish only a fully checked export. Existing bundles are immutable."""
    directory = Path(directory).resolve()
    if (directory / BUNDLE).exists():
        raise ValueError('An existing export bundle cannot be overwritten.')
    cache.validate(directory, result, request)
    record = copy.deepcopy(result)
    record.pop('cache_directories', None)
    record['projections'] = {p: [Path(path).name for path in paths]
                             for p, paths in record['projections'].items()}
    write_json(directory / BUNDLE, {'version': 1, 'id': identifier or uuid4().hex, 'request': request, 'result': record})
    register(directory)


def candidates(root):
    from . import image_repository
    root = Path(root)
    local = [p.resolve() for p in root.iterdir() if p.is_dir() and (p / BUNDLE).is_file()] if root.is_dir() else []
    central = image_repository.root()
    local += [p.resolve() for p in central.iterdir() if p.is_dir() and (p / BUNDLE).is_file()]
    for directory in local:
        register(directory)
    return list(dict.fromkeys(local + [Path(p) for p in image_repository.locations().values()]))


def resolve(root, request, projections=None, *, exact_log=False):
    """Reuse compatible images in place, without making a project copy."""
    return cache.resolve(Path(root), request, projections, exact_log=exact_log,
                         directories=candidates(root))
