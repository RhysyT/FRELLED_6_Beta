"""Project ownership, companion-file saving and relocation of saved viewers."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
from uuid import uuid4

import bpy
from bpy.app.handlers import persistent
from . import asset_store, work_paths

_target = None


def ensure_project(scene):
    from . import project_folder
    if scene.frelled_project.directory:
        return project_folder.directory(scene)
    name = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    root = work_paths.directory('Projects') / name
    project_folder.set_directory(scene, str(root))
    return root


def cubes(scene):
    root = ensure_project(scene) / 'Assets/Cubes'
    root.mkdir(parents=True, exist_ok=True)
    return root


def _same(left, right):
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open('rb') as first, right.open('rb') as second:
        return hashlib.file_digest(first, 'sha256').digest() == hashlib.file_digest(second, 'sha256').digest()


def copy_file(source, target):
    """Preserve existing products and user files on collisions."""
    source, target = Path(source), Path(target)
    if target.exists():
        if not _same(source, target):
            raise ValueError('A different project file already exists: '+str(target))
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def copy_tree(source, target):
    if not source.is_dir():
        return
    for path in source.rglob('*'):
        if path.is_symlink():
            raise ValueError('Project assets must be ordinary files: '+str(path))
        if path.is_file():
            copy_file(path, target/path.relative_to(source))


def _replace(value, mappings):
    for old, new in sorted(mappings.items(), key=lambda item: len(item[0]), reverse=True):
        if value == old or value.startswith(old+'/') or value.startswith(old+'\\'):
            return new+value[len(old):]
    return value


def _walk(value, transform):
    if isinstance(value, str):
        return transform(value)
    if isinstance(value, list):
        return [_walk(item, transform) for item in value]
    if isinstance(value, dict):
        return {key: _walk(item, transform) for key, item in value.items()}
    return value


def _text(value, transform):
    try:
        decoded = json.loads(value)
    except (ValueError, TypeError):
        return transform(value)
    if not isinstance(decoded, (dict, list)):
        return transform(value)
    replacement = _walk(decoded, transform)
    return json.dumps(replacement) if replacement != decoded else value


def _properties(group, transform):
    for prop in group.bl_rna.properties:
        if prop.identifier == 'rna_type':
            continue
        value = getattr(group, prop.identifier)
        if prop.type == 'STRING' and not prop.is_readonly:
            replacement = _text(value, transform)
            if replacement != value:
                setattr(group, prop.identifier, replacement)
        elif prop.type == 'POINTER' and isinstance(value, bpy.types.PropertyGroup):
            _properties(value, transform)
        elif prop.type == 'COLLECTION':
            for item in value:
                _properties(item, transform)


def rewrite(scene, transform):
    for key in list(scene.keys()):
        value = scene[key]
        if not key.startswith('frelled_') or not isinstance(value, str):
            continue
        replacement = _text(value, transform)
        if replacement != value:
            scene[key] = replacement
    for prop in scene.bl_rna.properties:
        if prop.identifier.startswith('frelled') and prop.type == 'POINTER':
            group = getattr(scene, prop.identifier)
            if isinstance(group, bpy.types.PropertyGroup):
                _properties(group, transform)
    from . import figure_export
    for cam in figure_export.cameras(scene):
        _properties(cam.data.frelled_animation, transform)
    from . import volumes, modes, geometry
    volumes._cached.clear()
    modes._manifests.clear()
    geometry.clear_image_lookup()


def owned_images():
    return [image for image in bpy.data.images if image.source == 'FILE' and image.filepath
            and any(str(key).startswith('frelled_') for key in image.keys())]


def preserve(scene, root):
    """Make current external resources project-owned, including older viewers."""
    root = Path(root).resolve()
    mappings = {}
    # Complete old/new cube exports can be adopted as bundles for later reuse.
    manifests = []
    for key in ('frelled_manifest', 'frelled_volumes'):
        raw = scene.get(key)
        if raw:
            value = json.loads(raw)
            manifests.extend([value] if key == 'frelled_manifest' else [item['manifest'] for item in value])
    directories = {Path(path).parent.resolve() for item in manifests
                   for paths in item.get('projections', {}).values() for path in paths}
    for directory in directories:
        if (directory / asset_store.BUNDLE).is_file():
            selected = next(item for item in manifests if any(Path(paths[0]).parent == directory for paths in item.get('projections', {}).values()))
            import copy
            selected = copy.deepcopy(selected)
            selected['projections'] = {p: paths for p,paths in selected['projections'].items() if Path(paths[0]).parent == directory}
            selected['indices'] = {p: selected['indices'][p] for p in selected['projections']}
            target = asset_store.adopt(directory, root/'Assets/Cubes', selected=selected)
            mappings[str(directory)] = str(target)
        elif (directory/'request.json').is_file() and (directory/'result.json').is_file():
            # Legacy files are read only. Publish the adopted copy, never the original.
            request = json.loads((directory/'request.json').read_text(encoding='utf-8-sig'))
            result = json.loads((directory/'result.json').read_text(encoding='utf-8-sig'))
            target = root/'Assets/Cubes'/directory.name
            if not target.exists():
                target.mkdir(parents=True)
                for paths in result['projections'].values():
                    for path in paths:
                        copy_file(Path(path), target/Path(path).name)
                result['projections'] = {p: [str(target/Path(path).name) for path in paths]
                                         for p, paths in result['projections'].items()}
                asset_store.publish(target, request, result)
            mappings[str(directory)] = str(target)
    # Retain catalogue tables/manifests and their saved query UI state.
    if hasattr(scene, 'frelled_catalogues'):
        for session in scene.frelled_catalogues.sessions:
            if not session.manifest:
                continue
            source = Path(bpy.path.abspath(session.manifest)).resolve().parent
            if source.is_relative_to(root/'Assets'):
                continue
            key = hashlib.sha256(str(source).encode()).hexdigest()[:20]
            target = root/'Assets/Catalogues'/key
            copy_tree(source, target)
            mappings[str(source)] = str(target)
    # Packed generated maps need no external file. Cube PNGs must remain files.
    for image in owned_images():
        source = Path(bpy.path.abspath(image.filepath)).resolve()
        if image.packed_file or source.is_relative_to(root/'Assets') or _replace(str(source), mappings) != str(source):
            continue
        if not source.is_file():
            raise ValueError('A required project image is missing: '+str(source))
        key = hashlib.sha256(str(source).encode()).hexdigest()[:20]
        target = root/'Assets/Images'/key/source.name
        copy_file(source, target)
        mappings[str(source)] = str(target)
    for image in owned_images():
        path = str(Path(bpy.path.abspath(image.filepath)).resolve())
        replacement = _replace(path, mappings)
        if replacement != path:
            image.filepath = replacement
    rewrite(scene, lambda value: _replace(value, mappings))
    return mappings


def prepare_file(filepath):
    """Called before native Save/Save As. A new folder receives a project copy."""
    global _target
    from . import project_folder
    filepath = Path(filepath).resolve()
    installation = Path(__file__).resolve().parents[2]
    if filepath.is_relative_to(installation):
        raise ValueError('Save the project outside the FRELLED development installation.')
    for scene in bpy.data.scenes:
        if not scene.get('frelled_viewer'):
            continue
        original = ensure_project(scene)
        target = original if filepath.is_relative_to(original) else filepath.parent
        if target != original:
            target.mkdir(parents=True, exist_ok=True)
            for name in ('Assets', 'Regions', 'Mbspect', 'Movies', 'Animations'):
                copy_tree(original/name, target/name)
            if not (target/'README.txt').exists() and (original/'README.txt').is_file():
                content = (original/'README.txt').read_text(encoding='utf-8')
                content = content.replace('FRELLED project ID: '+scene.frelled_project.project_id,
                                          'FRELLED project ID: '+uuid4().hex)
                (target/'README.txt').write_text(content, encoding='utf-8')
            mappings = {str(original/name): str(target/name) for name in ('Assets', 'Regions', 'Mbspect', 'Movies', 'Animations')}
            # Standalone spectrum plots and saved output records also travel.
            for prop in ('frelled_spectrum',):
                if not hasattr(scene, prop):
                    continue
                def retain(value):
                    if value and Path(value).is_absolute():
                        path = Path(value)
                        if path.is_file() and path.is_relative_to(original) and path.suffix.lower() != '.fits':
                            destination = target/path.relative_to(original)
                            copy_file(path, destination)
                            mappings[str(path)] = str(destination)
                    return value
                _properties(getattr(scene, prop), retain)
            for image in owned_images():
                value = str(Path(bpy.path.abspath(image.filepath)).resolve())
                image.filepath = _replace(value, mappings)
            rewrite(scene, lambda value: _replace(value, mappings))
            project_folder.set_directory(scene, str(target), adopt=False)
        preserve(scene, target)
        (target/'Movies').mkdir(exist_ok=True)
        project_folder.update_readme(scene, target)
        for directory in (target/'Assets/Cubes').glob('*'):
            if (directory/asset_store.BUNDLE).is_file():
                asset_store.register(directory)
    _target = filepath


@persistent
def before_save(_):
    if _target is None:
        return  # Native scripting callers can use prepare_file explicitly.
    from . import project_folder
    roots = [project_folder.directory(scene) for scene in bpy.data.scenes
             if scene.get('frelled_viewer') and scene.frelled_project.directory]
    for scene in bpy.data.scenes:
        if not scene.get('frelled_viewer') or not scene.frelled_project.directory:
            continue
        root = project_folder.directory(scene)
        def relative(value):
            if value and Path(value).is_absolute() and Path(value).is_relative_to(root):
                import os
                return '//'+os.path.relpath(value, _target.parent).replace('\\', '/')
            return value
        rewrite(scene, relative)
        scene.frelled_project.origin_blend = str(_target)
    for image in owned_images():
        value = Path(bpy.path.abspath(image.filepath)).resolve()
        if any(value.is_relative_to(root) for root in roots):
            import os
            image.filepath = '//'+os.path.relpath(value, _target.parent).replace('\\', '/')


@persistent
def restore_all(_=None):
    global _target
    saved_target = _target
    _target = None
    base = saved_target or (Path(bpy.data.filepath) if bpy.data.filepath else None)
    if base is None:
        return
    def absolute(value):
        return str((base.parent/value[2:]).resolve()) if value.startswith('//') else value
    for scene in bpy.data.scenes:
        if scene.get('frelled_viewer'):
            rewrite(scene, absolute)
            if saved_target:
                scene.frelled_project.origin_blend = str(saved_target)
    for image in owned_images():
        if image.filepath.startswith('//'):
            image.filepath = absolute(image.filepath)


def register():
    bpy.app.handlers.save_pre.append(before_save)
    bpy.app.handlers.save_post.append(restore_all)
    bpy.app.handlers.load_post.append(restore_all)
    restore_all()


def snapshot():
    scenes = []
    for scene in bpy.data.scenes:
        groups = []
        for prop in scene.bl_rna.properties:
            if prop.identifier.startswith('frelled') and prop.type == 'POINTER':
                group = getattr(scene, prop.identifier)
                def visit(current):
                    for item in current.bl_rna.properties:
                        if item.identifier == 'rna_type':
                            continue
                        value = getattr(current, item.identifier)
                        if item.type == 'STRING' and not item.is_readonly:
                            groups.append((current, item.identifier, value))
                        elif item.type == 'COLLECTION':
                            for child in value:
                                visit(child)
                        elif item.type == 'POINTER' and isinstance(value, bpy.types.PropertyGroup):
                            visit(value)
                visit(group)
        from . import figure_export
        for cam in figure_export.cameras(scene):
            p = cam.data.frelled_animation
            groups.append((p, 'filepath', p.filepath))
        scenes.append((scene, {key: scene[key] for key in scene.keys()
                               if key.startswith('frelled_') and isinstance(scene[key], str)}, groups))
    return scenes, [(image, image.filepath) for image in owned_images()]


def rollback(state):
    global _target
    _target = None
    scenes, images = state
    for scene, values, groups in scenes:
        for key in list(scene.keys()):
            if key.startswith('frelled_') and isinstance(scene[key], str) and key not in values:
                del scene[key]
        for key, value in values.items():
            scene[key] = value
        for group, name, value in groups:
            if getattr(group, name) != value:
                setattr(group, name, value)
        rewrite(scene, lambda value: value)
    for image, value in images:
        image.filepath = value


def unregister():
    for handlers, callback in ((bpy.app.handlers.save_pre, before_save),
                               (bpy.app.handlers.save_post, restore_all),
                               (bpy.app.handlers.load_post, restore_all)):
        if callback in handlers:
            handlers.remove(callback)
