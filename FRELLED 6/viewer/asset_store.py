"""Immutable project export bundles and an expendable index of their locations.

No Blender dependency. Bundle manifests use local filenames so whole projects
can move. The index never owns images and is never needed to reopen a project.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
from uuid import uuid4
from . import cache, work_paths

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
    directory = Path(directory).resolve()
    key = hashlib.sha256(str(directory).encode('utf-8')).hexdigest()
    try:
        write_json(work_paths.directory('Export index') / (key+'.json'), {'directory': str(directory)})
    except OSError as exc:
        # An unavailable index must not prevent saving/using a complete project.
        print('FRELLED: Export index could not be updated:', exc)


def publish(directory, request, result):
    """Publish only a fully checked export. Existing bundles are immutable."""
    directory = Path(directory).resolve()
    if (directory / BUNDLE).exists():
        raise ValueError('An existing export bundle cannot be overwritten.')
    cache.validate(directory, result, request)
    record = copy.deepcopy(result)
    record.pop('cache_directories', None)
    record['projections'] = {p: [Path(path).name for path in paths]
                             for p, paths in record['projections'].items()}
    write_json(directory / BUNDLE, {'version': 1, 'request': request, 'result': record})
    register(directory)


def candidates(root):
    root = Path(root)
    local = sorted((p.resolve() for p in root.iterdir() if p.is_dir()), reverse=True) if root.is_dir() else []
    result = list(local)
    index = work_paths.root() / 'Export index'
    for path in sorted(index.glob('*.json')):
        try:
            directory = Path(json.loads(path.read_text(encoding='utf-8'))['directory']).resolve()
            if directory not in result and (directory / BUNDLE).is_file():
                result.append(directory)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return result


def adopt(directory, root, *, selected=None):
    """Copy a complete bundle into the receiving project, never borrow it."""
    directory, root = Path(directory).resolve(), Path(root).resolve()
    if directory.parent == root:
        register(directory)
        return directory
    request, result = read_bundle(directory)
    subset = selected is not None and (selected['projections'] != result['projections'] or selected['indices'] != result['indices'])
    if subset:
        result = copy.deepcopy(selected)
        result['cache_directories'] = [str(directory)]
        request = dict(request, projections=list(result['projections']),
                       sparse_factor=result.get('sparse_factor', 0))
    for projection in result['projections']:
        cache.validate_projection(directory, result, projection)
    root.mkdir(parents=True, exist_ok=True)
    target = root / (directory.name.rsplit('__', 1)[0]+'__'+uuid4().hex if subset else directory.name)
    if target.exists():
        if (target / BUNDLE).read_bytes() != (directory / BUNDLE).read_bytes():
            raise ValueError('A different export already uses this asset name.')
        _, existing = read_bundle(target)
        for projection in existing['projections']:
            cache.validate_projection(target, existing, projection)
        register(target)
        return target
    staging = root / ('.copy-'+uuid4().hex)
    staging.mkdir()
    try:
        for paths in result['projections'].values():
            for path in paths:
                shutil.copy2(path, staging / Path(path).name)
        if subset:
            record = copy.deepcopy(result)
            record.pop('cache_directories', None)
            record['projections'] = {p: [Path(path).name for path in paths] for p,paths in record['projections'].items()}
            write_json(staging/BUNDLE, {'version': 1, 'request': request, 'result': record})
        else:
            shutil.copy2(directory / BUNDLE, staging / BUNDLE)
        # Verify the copied files before making the new bundle discoverable.
        _, staged = read_bundle(staging)
        for projection in staged['projections']:
            cache.validate_projection(staging, staged, projection)
        staging.rename(target)
    finally:
        if staging.exists():
            if staging.resolve().parent != root:
                raise ValueError('Temporary asset directory is outside the receiving project.')
            shutil.rmtree(staging)
    register(target)
    return target


def resolve(root, request, projections=None, *, exact_log=False):
    root = Path(root).resolve()
    result = cache.resolve(root, request, projections, exact_log=exact_log, directories=candidates(root))
    if not result:
        return None
    replacements = {}
    for name in result['cache_directories']:
        original = Path(name).resolve()
        selected = copy.deepcopy(result)
        selected['projections'] = {p: paths for p,paths in result['projections'].items() if Path(paths[0]).parent == original}
        selected['indices'] = {p: result['indices'][p] for p in selected['projections']}
        target = adopt(original, root, selected=selected)
        replacements[str(original)] = str(target)
    for projection, paths in result['projections'].items():
        result['projections'][projection] = [str(Path(replacements[str(Path(path).parent)]) / Path(path).name)
                                              for path in paths]
    result['cache_directories'] = list(dict.fromkeys(replacements.values()))
    return result
