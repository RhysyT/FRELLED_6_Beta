"""Saved export references, packed slices and registry-based path resolution."""
import json
from pathlib import Path
import bpy
from . import asset_store, image_repository as repository

KEY = 'frelled_image_sets'
_packed = None
_paths = None


def invalidate():
    global _packed, _paths
    _packed = _paths = None


def packed_index():
    global _packed
    if _packed is None:
        _packed = {(im.get('frelled_image_set'), im.get('frelled_image_name')): im
                   for im in bpy.data.images if im.packed_file and im.get('frelled_image_set')}
    return _packed


def references(scene):
    return json.loads(scene.get(KEY, '{}'))


def manifests(scene):
    result = []
    if scene.get('frelled_manifest'):
        result.append(json.loads(scene['frelled_manifest']))
    from . import image_variants
    for item in json.loads(scene.get('frelled_volumes', '[]')):
        result.extend(image_variants.manifests(item))
    return result


def capture(scene):
    old = references(scene)
    previous_by_directory = {Path(bpy.path.abspath(ref['directory'])).resolve(): (key, ref)
                             for key, ref in old.items()}
    found = {}
    seen_files = {}
    directories = {}
    for manifest in manifests(scene):
        for paths in manifest['projections'].values():
            for value in paths:
                path = Path(bpy.path.abspath(value)).resolve()
                directory = path.parent
                previous = previous_by_directory.get(directory)
                if directory in directories:
                    identifier, reference = directories[directory]
                elif previous:
                    identifier, reference = previous
                elif (directory / asset_store.BUNDLE).is_file():
                    identifier = asset_store.register(directory)
                    record = json.loads((directory / asset_store.BUNDLE).read_text(encoding='utf-8'))
                    reference = dict(directory=str(directory), record=record, files=[])
                else:
                    continue
                directories[directory] = (identifier, reference)
                if identifier not in found:
                    found[identifier] = dict(reference, directory=str(directory), files=[])
                    seen_files[identifier] = set()
                if path.name not in seen_files[identifier]:
                    found[identifier]['files'].append(path.name)
                    seen_files[identifier].add(path.name)
    scene[KEY] = json.dumps(found)
    tag_images(scene)
    invalidate()
    if hasattr(scene, 'frelled_management'):
        scene.frelled_management.packing = '%s / %s slices packed' % packing_state(scene)
    return found


def tag_images(scene):
    paths = {str((Path(bpy.path.abspath(ref['directory'])) / name).resolve()): (key, name)
             for key, ref in references(scene).items() for name in ref['files']}
    for image in bpy.data.images:
        if image.filepath:
            match = paths.get(str(Path(bpy.path.abspath(image.filepath)).resolve()))
            if match:
                image['frelled_image_set'], image['frelled_image_name'] = match


def packed(identifier, name):
    return packed_index().get((identifier, name))


def packed_path(path):
    global _paths
    if _paths is None:
        _paths = {}
        for scene in bpy.data.scenes:
            for key, ref in references(scene).items():
                directory = Path(bpy.path.abspath(ref['directory'])).resolve()
                _paths.update({str(directory / name): (key, name) for name in ref['files']})
    key = str(Path(bpy.path.abspath(str(path))).resolve())
    identity = _paths.get(key)
    return packed(*identity) if identity else None


def available(path):
    return packed_path(path) is not None or Path(bpy.path.abspath(str(path))).is_file()


def is_cube_image(scene, path):
    return any(Path(bpy.path.abspath(ref['directory'])).resolve() == Path(path).parent
               for ref in references(scene).values())


def remap(scene, mappings):
    from . import project_assets
    for image in project_assets.owned_images():
        if image.packed_file:
            continue
        value = str(Path(bpy.path.abspath(image.filepath)).resolve())
        image.filepath = project_assets._replace(value, mappings)
    project_assets.rewrite(scene, lambda value: project_assets._replace(value, mappings))
    invalidate()


def adopt_central(scene, project):
    mappings = {}
    central = repository.root()
    for ref in references(scene).values():
        source = Path(bpy.path.abspath(ref['directory'])).resolve()
        if source.parent == central and source.exists():
            target = repository.relocate(source, Path(project) / 'Assets/Cubes')
            mappings[str(source)] = str(target)
    if mappings:
        remap(scene, mappings)
        repository.notice(project)
        from . import project_management
        project_management.stale()
    return mappings


def resolve(scene):
    invalidate()
    refs = references(scene)
    if not refs:
        refs = capture(scene)
    locations = repository.locations()
    mappings = {}
    missing = []
    for identifier, ref in refs.items():
        if all(packed(identifier, name) is not None for name in ref['files']):
            continue
        original = Path(bpy.path.abspath(ref['directory'])).resolve()
        candidates = [original]
        if identifier in locations:
            candidates.append(Path(locations[identifier]))
        found = None
        for candidate in candidates:
            try:
                record = json.loads((candidate / asset_store.BUNDLE).read_text(encoding='utf-8'))
                if record.get('id') != identifier:
                    continue
                if all((candidate/name).is_file() or packed(identifier, name) is not None for name in ref['files']):
                    repository.register(candidate)
                    found = candidate
                    break
            except (OSError, ValueError):
                continue
        if found is None:
            missing.append(identifier)
        elif found != original:
            mappings[str(original)] = str(found)
    if mappings:
        remap(scene, mappings)
    scene['frelled_missing_image_sets'] = json.dumps(missing)
    bind_packed()
    return missing


def pack(scene):
    refs = capture(scene)
    missing = resolve(scene)
    if missing:
        raise ValueError('Recover missing image sets before packing.')
    packed_names = set(packed_index())
    images_by_path = {str(Path(bpy.path.abspath(im.filepath)).resolve()): im for im in bpy.data.images if im.filepath}
    for identifier, ref in references(scene).items():
        for name in ref['files']:
            if (identifier, name) in packed_names:
                continue
            path = str(Path(ref['directory']) / name)
            image = images_by_path.get(str(Path(path).resolve()))
            if image is None:
                image = bpy.data.images.load(path, check_existing=False)
                from . import volumes, image_variants
                owner = next((item['source_token'] for item in volumes.entries(scene)
                              if any(path == str(Path(bpy.path.abspath(p)).resolve())
                                     for manifest in image_variants.manifests(item)
                                     for paths in manifest['projections'].values() for p in paths)),
                             scene.get('frelled_dataset', 'packed'))
                image['frelled_owner'] = owner
                image.colorspace_settings.name = 'Non-Color'
                image.use_half_precision = scene.frelled_encoding.half
                image.alpha_mode = 'NONE'
            image['frelled_image_set'] = identifier
            image['frelled_image_name'] = name
            image.use_fake_user = True
            image.pack()
    invalidate()
    bind_packed()
    from . import geometry
    geometry.clear_image_lookup()


def bind_packed():
    """Redirect loaded duplicate texture bindings to the retained packed datablock."""
    for tree in [m.node_tree for m in bpy.data.materials if m.node_tree] + list(bpy.data.node_groups):
        for node in tree.nodes:
            image = getattr(node, 'image', None)
            if image is not None and image.filepath and not image.packed_file:
                replacement = packed(image.get('frelled_image_set'), image.get('frelled_image_name'))
                if replacement is not None and replacement.use_half_precision == image.use_half_precision:
                    node.image = replacement
                    image.use_fake_user = False


def packing_state(scene):
    refs = references(scene)
    lookup = packed_index()
    total = sum(len(ref['files']) for ref in refs.values())
    count = sum((key, name) in lookup for key, ref in refs.items() for name in ref['files'])
    return count, total


def saved(path, *, capture_references=True):
    dependencies = {}
    project = ''
    for scene in bpy.data.scenes:
        if not scene.get('frelled_viewer'):
            continue
        refs = capture(scene) if capture_references else references(scene)
        for key, ref in refs.items():
            protected = all(packed(key, name) is not None for name in ref['files'])
            dependencies[key] = dependencies.get(key, True) and protected
        if scene.frelled_project.directory:
            project = bpy.path.abspath(scene.frelled_project.directory)
    repository.save_viewer(path, project, dependencies)


def estimate(scene):
    capture(scene)
    return sum((Path(ref['directory']) / name).stat().st_size
               for ref in references(scene).values() for name in ref['files']
               if (Path(ref['directory']) / name).is_file())


def move_to_central(scene, rows=None):
    """Centralise explicitly selected sets, or every managed set in the project."""
    from . import project_folder
    parent = project_folder.directory(scene) / 'Assets/Cubes'
    if rows is None:
        rows = [row for row in repository.inspect(parent) if row and 'id' in row]
    for row in rows:
        source = Path(row['directory'])
        repository.checked_files(source, parent)
        record = json.loads((source / asset_store.BUNDLE).read_text(encoding='utf-8'))
        if record.get('id') != row['id']:
            raise ValueError('The selected image set has changed. Inspect it again.')
    mappings = {}
    try:
        for row in rows:
            target = repository.relocate(row['directory'], repository.root())
            mappings[row['directory']] = str(target)
    finally:
        if mappings:
            remap(scene, mappings)
        resolve(scene)


def move_to_project(scene, rows):
    """Move explicitly chosen central sets, including sets not used by this viewer."""
    from . import project_folder, project_management
    project = project_folder.directory(scene)
    central = repository.root()
    for row in rows:
        source = Path(row['directory'])
        repository.checked_files(source, central)
        record = json.loads((source / asset_store.BUNDLE).read_text(encoding='utf-8'))
        if record.get('id') != row['id']:
            raise ValueError('The selected image set has changed. Inspect it again.')
    mappings = {}
    try:
        for row in rows:
            target = repository.relocate(row['directory'], project/'Assets/Cubes')
            mappings[row['directory']] = str(target)
    finally:
        # Keep references usable even if a later set fails to move.
        if mappings:
            remap(scene, mappings)
            repository.notice(project)
        resolve(scene)
        project_management.stale()


def move_loaded(scene, destination):
    """Relocate the loaded sets only, including references to another project."""
    destination = Path(destination).resolve()
    rows = [(key, Path(bpy.path.abspath(ref['directory'])).resolve())
            for key, ref in references(scene).items()
            if Path(bpy.path.abspath(ref['directory'])).resolve().parent != destination
            and Path(bpy.path.abspath(ref['directory'])).is_dir()]
    for key, source in rows:
        repository.checked_files(source, source.parent)
        record = json.loads((source/asset_store.BUNDLE).read_text(encoding='utf-8'))
        if record.get('id') != key:
            raise ValueError('The referenced image set has changed. Inspect it again.')
    mappings = {}
    try:
        for key, source in rows:
            mappings[str(source)] = str(repository.relocate(source, destination))
    finally:
        if mappings:
            remap(scene, mappings)
        resolve(scene)


def locate(scene, identifier, directory):
    record = json.loads((Path(directory) / asset_store.BUNDLE).read_text(encoding='utf-8'))
    if record.get('id') != identifier:
        raise ValueError('This directory contains a different image set.')
    repository.validate(directory)
    repository.register(directory)
    resolve(scene)
