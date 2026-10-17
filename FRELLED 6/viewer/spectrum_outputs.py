"""Region output identity and renaming, independent of Blender."""
import json
import os
from pathlib import Path
from uuid import uuid4
from .spectrum_ages import product_name


def hidden_key(root, target):
    root = Path(root)
    keys = list(root.glob('.*.region.json'))
    path = root/f'.{product_name(target["name"])}_{target["id"]}.region.json'
    if not path.exists():
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(dict(id=target['id'], name=target['name']), indent=2)+'\n', encoding='utf-8')
        temporary.replace(path)
    hide(path)
    # The user requested replacement by current region name, including a region
    # recreated in another viewer. The lookup follows the latest region using it.
    for key in keys:
        if key != path:
            key.unlink()


def hide(path):
    if os.name == 'nt':
        import ctypes
        attributes = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        if attributes == -1 or not ctypes.windll.kernel32.SetFileAttributesW(str(path), attributes | 2):
            raise ctypes.WinError()


def relocated(value, paths, names):
    if isinstance(value, dict):
        return {k: v if k in ('id', 'comment') else relocated(v, paths, names) for k, v in value.items()}
    if isinstance(value, list):
        return [relocated(v, paths, names) for v in value]
    if isinstance(value, str):
        if value in names:
            return names[value]
        # One pass also permits two regions to exchange names.
        for old, new in sorted(paths.items(), key=lambda pair: -len(pair[0])):
            if value == old or value.startswith(old+os.sep):
                return new+value[len(old):]
    return value


def rename_outputs(root, plan):
    """Preflight all destinations, then rename folders, products and path records.

    Returns path/name maps for the caller's saved UI records. Native object
    renaming is deliberately outside this contract.
    """
    root = Path(root).resolve()
    moves = []
    names = {old: new for identity, old, new in plan if old != new}
    for identity, old, new in plan:
        if old == new:
            continue
        source = root/product_name(old)
        if identity is not None:
            matches = [key.parent for key in root.glob('*/.*.region.json')
                       if json.loads(key.read_text(encoding='utf-8'))['id'] == identity]
            if len(matches) > 1:
                raise ValueError('More than one output folder has this region identity.')
            if matches:
                source = matches[0]
        if not source.is_dir():
            continue
        if source.resolve().parent != root or source.is_symlink() or source.is_junction():
            raise ValueError('The region output folder must be a direct folder inside Mbspect.')
        keys = list(source.glob('.*.region.json'))
        if keys and any(json.loads(k.read_text(encoding='utf-8'))['id'] != identity for k in keys):
            continue  # This region has no outputs of its own to rename.
        if source == root/product_name(new):
            continue
        moves.append((source, root/product_name(new), source.name, new))
    sources = {m[0] for m in moves}
    if any(destination.exists() and destination not in sources for _, destination, _, _ in moves):
        raise ValueError('A renamed region would overwrite an existing output folder. Choose another name.')
    paths = {str(source): str(destination) for source, destination, _, _ in moves}
    for identity, old, new in plan:
        if old != new:
            paths.setdefault(str(root/old), str(root/new))
    operations = []; originals = []
    try:
        staged = []
        for source, destination, old, new in moves:
            temporary = root/('.rename-'+uuid4().hex)
            source.rename(temporary); operations.append((source, temporary))
            staged.append((temporary, destination, old, new))
        for temporary, destination, old, new in staged:
            temporary.rename(destination); operations.append((temporary, destination))
        for source, destination, old, new in moves:
            for path in destination.rglob('*'):
                if not path.is_file():
                    continue
                if not path.resolve().is_relative_to(destination.resolve()):
                    raise ValueError('An output file links outside the region folder.')
                if path.name.startswith(old+'_') or path.name.startswith(old+'.') or path.name.startswith('.'+old+'_'):
                    prefix = '.' if path.name.startswith('.') else ''
                    renamed = path.with_name(prefix+new+path.name[len(prefix+old):])
                    if renamed.exists():
                        raise ValueError('A renamed product would overwrite an existing file.')
                    relative = path.relative_to(destination)
                    paths[str(source/relative)] = str(renamed)
                    names[path.name] = renamed.name
                    path.rename(renamed); operations.append((path, renamed))
        records = {}
        for source, destination, old, new in moves:
            for path in destination.rglob('*'):
                if path.suffix != '.json' and not path.name.endswith('_mbspect.txt'):
                    continue
                records[path] = old
        # A batch's shared records live under its first region, which may not be
        # among the renamed regions. Reopening must recover the same result paths.
        if moves:
            for pattern in ('*/Diagnostics/*/job-request.json', '*/Diagnostics/*/job-status.json'):
                records.update((path, '') for path in root.glob(pattern))
        for path, old in records.items():
            text = path.read_text(encoding='utf-8')
            if path.suffix == '.json':
                updated = json.dumps(relocated(json.loads(text), paths, names), indent=2, allow_nan=False)+'\n'
            else:
                updated = text
                for filename, renamed in names.items():
                    if filename.startswith(old+'_') and filename.endswith('.txt'):
                        updated = updated.replace(filename, renamed)
            if updated != text:
                originals.append((path, text))
                with path.open('r+', encoding='utf-8') as stream:
                    stream.write(updated); stream.truncate()
        return paths, names
    except Exception:
        for path, text in reversed(originals):
            with path.open('r+', encoding='utf-8') as stream:
                stream.write(text); stream.truncate()
        for source, destination in reversed(operations):
            destination.rename(source)
        raise
