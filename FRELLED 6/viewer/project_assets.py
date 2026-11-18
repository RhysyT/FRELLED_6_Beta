"""Project ownership, companion-file saving and relocation of saved viewers."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from uuid import uuid4

import bpy
from bpy.app.handlers import persistent
from . import asset_store

_target = None


def ensure_project(scene):
    """Require a declared project. UI callers must offer the folder chooser first."""
    from . import project_folder
    return project_folder.directory(scene)


def cubes(scene):
    from . import image_repository, project_folder
    root = (project_folder.directory(scene) / 'Assets/Cubes' if scene.frelled_project.directory
            else image_repository.root())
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


def copy_tree(source, target, *, copy_item=None):
    if not source.is_dir():
        return
    for path in source.rglob('*'):
        if path.is_symlink():
            raise ValueError('Project assets must be ordinary files: '+str(path))
        if path.is_file():
            (copy_item or copy_file)(path, target/path.relative_to(source))


def copy_animation_file(source, target, project, mappings):
    """Rebase copied products while retaining references to shared cube images."""
    from .animation_modules import recipe
    if source.suffix.lower() != '.json':
        return copy_file(source, target)
    try:
        raw = json.loads(source.read_text(encoding='utf-8'))
    except ValueError:
        return copy_file(source, target)
    if (not isinstance(raw, dict) or raw.get('version') not in (1, recipe.VERSION)
            or not all(isinstance(raw.get(key), dict) and 'volumes' in raw[key]
                       for key in ('start', 'end'))):
        return copy_file(source, target)
    original_root = (source.parent/raw.get('project_root', '../..')).resolve()

    def remap(value):
        if isinstance(value, dict): return {remap(key): remap(item) for key, item in value.items()}
        if isinstance(value, list): return [remap(item) for item in value]
        return _replace(value, mappings) if isinstance(value, str) else value

    copied = recipe.relativize(remap(recipe.resolve(raw, original_root)), project)
    copied['project_root'] = os.path.relpath(project, target.parent).replace('\\', '/')
    if copied == raw:
        return copy_file(source, target)
    content = json.dumps(copied, indent=2, allow_nan=False)+'\n'
    if target.exists():
        if target.read_text(encoding='utf-8') != content:
            raise ValueError('A different project file already exists: '+str(target))
        return
    recipe.write_json(target, copied)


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


def preserve(scene, root, *, capture_references=True):
    """Make current external resources project-owned, including older viewers."""
    root = Path(root).resolve()
    mappings = {}
    from . import shared_images
    if capture_references:
        shared_images.capture(scene)
    cube_directories = {Path(bpy.path.abspath(ref['directory'])).resolve()
                        for ref in shared_images.references(scene).values()}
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
    # Cube images are shared or packed. Other external generated maps remain project-owned.
    for image in owned_images():
        source = Path(bpy.path.abspath(image.filepath)).resolve()
        if source.parent in cube_directories or image.packed_file or source.is_relative_to(root/'Assets') or _replace(str(source), mappings) != str(source):
            continue
        if not source.is_file():
            raise ValueError('A required project image is missing: '+str(source))
        key = hashlib.sha256(str(source).encode()).hexdigest()[:20]
        target = root/'Assets/Images'/key/source.name
        copy_file(source, target)
        mappings[str(source)] = str(target)
    if mappings:
        for image in owned_images():
            if image.packed_file:
                continue
            path = str(Path(bpy.path.abspath(image.filepath)).resolve())
            replacement = _replace(path, mappings)
            if replacement != path:
                image.filepath = replacement
        rewrite(scene, lambda value: _replace(value, mappings))
    return mappings


def prepare_file(filepath, *, capture_references=True):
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
        original = project_folder.directory(scene) if scene.frelled_project.directory else filepath.parent
        target = original if filepath.is_relative_to(original) else filepath.parent
        if not scene.frelled_project.directory:
            project_folder.set_directory(scene, str(target), adopt=False)
        if target != original:
            target.mkdir(parents=True, exist_ok=True)
            mappings = {str(original/name): str(target/name) for name in ('Regions', 'Mbspect', 'Movies', 'Animations')}
            if (original/'Assets').is_dir():
                mappings.update({str(p): str(target/'Assets'/p.name) for p in (original/'Assets').iterdir() if p.name != 'Cubes'})
            for name in ('Regions', 'Mbspect', 'Movies', 'Animations'):
                copy_tree(original/name, target/name,
                          copy_item=(lambda source, destination: copy_animation_file(source, destination, target, mappings))
                          if name == 'Animations' else None)
            if (original/'Assets').is_dir():
                for child in (original/'Assets').iterdir():
                    if child.name != 'Cubes':
                        copy_tree(child, target/'Assets'/child.name)
            if not (target/'README.txt').exists() and (original/'README.txt').is_file():
                content = (original/'README.txt').read_text(encoding='utf-8')
                content = content.replace('FRELLED project ID: '+scene.frelled_project.project_id,
                                          'FRELLED project ID: '+uuid4().hex)
                (target/'README.txt').write_text(content, encoding='utf-8')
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
                if image.packed_file:
                    continue
                value = str(Path(bpy.path.abspath(image.filepath)).resolve())
                image.filepath = _replace(value, mappings)
            rewrite(scene, lambda value: _replace(value, mappings))
            project_folder.set_directory(scene, str(target), adopt=False)
        preserve(scene, target, capture_references=capture_references)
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
        if image.packed_file:
            continue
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
        if not image.packed_file and image.filepath.startswith('//'):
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
        if not image.packed_file and image.filepath != value:
            image.filepath = value


def unregister():
    for handlers, callback in ((bpy.app.handlers.save_pre, before_save),
                               (bpy.app.handlers.save_post, restore_all),
                               (bpy.app.handlers.load_post, restore_all)):
        if callback in handlers:
            handlers.remove(callback)
