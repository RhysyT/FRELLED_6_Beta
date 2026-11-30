"""Scene-owned output folders and one-time setup before writing analysis files."""
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from uuid import uuid4
from types import SimpleNamespace
import os
import json
import tempfile

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

_pending = {}


def readme_identity(content):
    prefix = b'FRELLED project ID: '
    return next((line[len(prefix):].decode('ascii') for line in content.splitlines()
                 if line.startswith(prefix) and len(line[len(prefix):]) == 32
                 and all(char in b'0123456789abcdef' for char in line[len(prefix):])), '')


def directory(scene):
    p = scene.frelled_project
    value = p.directory
    if not value:
        raise ValueError('Choose a folder in "Project management" first.')
    path = Path(bpy.path.abspath(value)).resolve()
    # The first Save As serializes before Blender exposes its new filename.
    # A README identity lets that first saved viewer also follow its project
    # when the whole folder is copied or moved, even if the old folder remains.
    if p.project_id and bpy.data.filepath and bpy.data.filepath != p.origin_blend:
        for parent in Path(bpy.data.filepath).resolve().parents:
            try:
                readme = parent/'README.txt'
                if readme.is_file() and readme_identity(readme.read_bytes()) == p.project_id:
                    return parent
            except OSError:
                continue
    if not path.is_dir():
        raise ValueError('The project folder is unavailable. Choose an existing folder in "Project management".')
    return path


def sources(scene):
    """Only existing FITS sources count, rather than partial path-field edits."""
    found = {}
    candidates = [('Display', scene.frelled.filepath), ('Analysis', scene.frelled_analysis.filepath),
                  ('Additional display', scene.frelled.additional_filepath)]
    if hasattr(scene, 'frelled_spectrum'):
        candidates.append(('Spectral analysis', scene.frelled_spectrum.filepath))
    for item in json.loads(scene.get('frelled_volumes', '[]')):
        candidates.append(('Display', item.get('manifest', {}).get('source', '')))
    for role, value in candidates:
        if value:
            path = Path(bpy.path.abspath(value)).resolve()
            if path.is_file():
                roles = found.setdefault(str(path), [])
                if role not in roles:
                    roles.append(role)
    return found


def fits_directory(scene):
    for value in (scene.frelled_analysis.filepath, scene.frelled.filepath):
        if value:
            path = Path(bpy.path.abspath(value)).resolve()
            if path.is_file():
                return path.parent
    raise ValueError('Select an existing FITS file first.')


def update_readme(scene, root=None, project_id=None):
    """Append new sources atomically. Preserve every byte of existing user text."""
    root = root or directory(scene)
    path = root/'README.txt'
    content = path.read_bytes() if path.exists() else b''
    previous_id = readme_identity(content)
    project_id = project_id or previous_id or scene.frelled_project.project_id or uuid4().hex
    recorded = {line[len(b'FITS file: '):].decode('utf-8', errors='replace').casefold()
                for line in content.splitlines() if line.startswith(b'FITS file: ')}
    additional = [(name, roles) for name, roles in sources(scene).items() if name.casefold() not in recorded]
    if content and not additional and previous_id:
        return
    when = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    if not content:
        content = (f'FRELLED project: {root.name}\nCreated (UTC): {when}\n'
                   'FRELLED version: 6.0.0 development\n'
                   'Blender version: '+bpy.app.version_string+'\n\n'
                   'Regions/ contains region exports, flux reports and operation histories.\n'
                   'Mbspect/ contains spectral inputs, measurements, spectra and diagnostics.\n'
                   'Assets/ contains generated images and tables required by this project.\n'
                   'Movies/ contains camera animations and numbered image sequences.\n'
                   'Keep the whole project folder when copying or moving a saved viewer.\n'
                   'FITS files stay at the locations listed below.\n'
                   'Save your Blender viewer in this folder to keep the project together.\n'
                   'Add your notes here or in a separate file. FRELLED appends new FITS files\n'
                   'without replacing your existing text.\n\nNotes:\n\n').encode('utf-8')
    if not previous_id:
        content += ('\nFRELLED project ID: '+project_id+'\n').encode('ascii')
    if additional:
        addition = '\nFITS files recorded (UTC): '+when+'\n'
        for name, roles in additional:
            addition += 'FITS file: '+name+'\nUsed for: '+' and '.join(roles)+'\n'
        content += addition.encode('utf-8')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=root, prefix='.readme-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def source_changed(scene):
    if not hasattr(scene, 'frelled_project') or not scene.frelled_project.directory:
        return
    try:
        update_readme(scene)
        scene.frelled_project.status = ''
    except (OSError, ValueError) as exc:
        scene.frelled_project.status = 'Project README could not be updated: '+str(exc)


def set_directory(scene, value, *, adopt=True):
    from . import spectrum_ui, jobs, catalogue_queries, query_import, surveys, modes, camera_animation, display_animation, image_recovery
    if any((spectrum_ui.active, image_recovery.active, jobs.active, catalogue_queries.active, query_import.active, surveys.active, modes.active_build,
            camera_animation._recording is not None, display_animation.active is not None)):
        raise ValueError('Close spectral plot windows and finish or cancel active jobs before changing the project folder.')
    if not value.strip():
        raise ValueError('Choose a project folder.')
    root = Path(bpy.path.abspath(value)).resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Choose a project folder outside the FRELLED development installation.')
    root.mkdir(parents=True, exist_ok=True)
    (root/'Movies').mkdir(exist_ok=True)
    readme = root/'README.txt'
    identity = readme_identity(readme.read_bytes()) if readme.exists() else ''
    identity = identity or uuid4().hex
    update_readme(scene, root, identity)
    stored = str(root)
    if bpy.data.filepath and Path(bpy.data.filepath).resolve().is_relative_to(root):
        stored = bpy.path.relpath(stored)
    from . import project_assets
    state = project_assets.snapshot() if adopt and scene.get('frelled_dataset') else None
    try:
        scene.frelled_project.directory = stored
        scene.frelled_project.project_id = identity
        scene.frelled_project.origin_blend = bpy.data.filepath
        scene.frelled_project.status = ''
        if state:
            project_assets.preserve(scene, root)
    except Exception:
        if state:
            project_assets.rollback(state)
            from . import shared_images
            shared_images.resolve(scene)
        raise
    return root


def output_directory(scene, name):
    root = directory(scene)
    update_readme(scene, root)
    path = root/name
    path.mkdir(exist_ok=True)
    return path


def define_and_save(scene, value, *, image_action='KEEP'):
    """Declare a user-selected project and leave a saved viewer in that folder."""
    from . import saving, project_assets, shared_images
    from .naming import blend_name
    root = Path(bpy.path.abspath(value)).resolve()
    current = Path(bpy.data.filepath).resolve() if bpy.data.filepath else None
    name = (current.name if current and current.name != 'FRELLED_v6.0.0_dev.blend'
            else blend_name(saving.loaded_source(scene) or 'project'))
    target = root/name
    number = 1
    while target.exists() and target != current:
        target = root/(Path(name).stem+f'_{number:03d}.blend')
        number += 1
    state = project_assets.snapshot()
    try:
        set_directory(scene, value, adopt=False)
        if image_action in {'MOVE', 'PROJECT'}:
            shared_images.move_loaded(scene, root/'Assets/Cubes')
            from . import image_repository
            image_repository.notice(root)
        elif image_action == 'CENTRAL':
            from . import image_repository
            shared_images.move_loaded(scene, image_repository.root())
        if saving.save_project(str(target)) != {'FINISHED'}:
            raise ValueError('The viewer could not be saved in the project folder.')
    except Exception:
        project_assets.rollback(state)
        shared_images.resolve(scene)
        raise
    from . import project_management
    project_management.stale()
    return target


def discard(token):
    _pending.pop(token, None)


def resume(token):
    task = _pending.get(token)
    if task is None:
        return
    task['owner'] = 'resume'
    def run():
        if _pending.get(token) is not task:
            return None
        try:
            window, scene = task['window'], task['scene']
            # Wait for the chooser's native browser to finish closing before
            # another operation is allowed to open a file browser.
            for current in bpy.context.window_manager.windows:
                if current == window or current not in task['windows']:
                    if any(a.type == 'FILE_BROWSER' for a in current.screen.areas):
                        return .1
            discard(token)
            if window.scene != scene or scene.frelled_analysis.filepath != task['source']:
                raise ValueError('The Analysis file or scene changed. Run the requested operation again.')
            with bpy.context.temp_override(window=window, area=task['area'], region=task['region']):
                for ob in bpy.context.selected_objects:
                    ob.select_set(False)
                for ob in task['selected']:
                    ob.select_set(True)
                bpy.context.view_layer.objects.active = task['active']
                category, name = task['operator'].split('.')
                getattr(getattr(bpy.ops, category), name)(task['mode'], **task['properties'])
        except (ReferenceError, RuntimeError, ValueError) as exc:
            discard(token)
            print('FRELLED: Could not resume project operation:', exc)
            try:
                task['scene'].frelled_project.status = 'Run the requested operation again: '+str(exc)
            except ReferenceError:
                pass
        return None
    # Run after Blender has closed the setup popup or file browser.
    bpy.app.timers.register(run, first_interval=.05)


def output_operation(*, when=None, invoke=False):
    """Gate UI operators before side effects, then replay them in their original view."""
    def decorate(function):
        @wraps(function)
        def guarded(self, context, *args):
            if when is not None and not when(self, context):
                return function(self, context, *args)
            try:
                directory(context.scene)
                update_readme(context.scene)
            except (OSError, ValueError) as exc:
                if bpy.app.background or not context.window:
                    self.report({'ERROR'}, str(exc))
                    return {'CANCELLED'}
                props = {}
                for prop in self.properties.bl_rna.properties:
                    if prop.identifier != 'rna_type' and prop.type in {'STRING', 'BOOLEAN', 'INT', 'FLOAT', 'ENUM'}:
                        value = getattr(self, prop.identifier)
                        props[prop.identifier] = list(value) if getattr(prop, 'is_array', False) else value
                token = uuid4().hex
                identifier = self.bl_idname
                if '_OT_' in identifier:
                    category, name = identifier.split('_OT_', 1)
                    identifier = category.lower()+'.'+name
                _pending[token] = dict(owner='setup', window=context.window, windows=list(context.window_manager.windows), scene=context.scene, area=context.area,
                    region=context.region, selected=list(context.selected_objects), active=context.view_layer.objects.active,
                    source=context.scene.frelled_analysis.filepath, operator=identifier,
                    properties=props, mode='INVOKE_DEFAULT' if invoke else 'EXEC_DEFAULT')
                try:
                    bpy.ops.frelled.project_setup('INVOKE_DEFAULT', token=token,
                        reason=str(exc) if context.scene.frelled_project.directory else '')
                except Exception:
                    discard(token)
                    raise
                return {'FINISHED'}
            return function(self, context, *args)
        if invoke:
            @wraps(function)
            def invoked(self, context, event):
                return guarded(self, context, event)
            return invoked
        return guarded
    return decorate


class FRELLED_ProjectSettings(bpy.types.PropertyGroup):
    directory: StringProperty(name='Project folder', subtype='DIR_PATH', options={'PATH_SUPPORTS_BLEND_RELATIVE'},
        description='Folder for the saved viewer, generated assets, region files and spectral outputs. Copy the whole folder to retain the project')
    status: StringProperty(options={'SKIP_SAVE'})
    project_id: StringProperty(options={'HIDDEN'})
    origin_blend: StringProperty(options={'HIDDEN'})


class FRELLED_OT_project_setup(bpy.types.Operator):
    bl_idname = 'frelled.project_setup'
    bl_label = 'Choose project folder'
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    reason: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=540)
    def execute(self, context):
        return {'FINISHED'}
    def cancel(self, context):
        # Native confirmation dismisses this popup when it hands off to a
        # different operator. Only a genuine setup cancellation abandons work.
        task = _pending.get(self.token)
        if task is not None and task['owner'] == 'setup':
            discard(self.token)
    def draw(self, context):
        from .ui import wrapped_label
        scale = context.preferences.system.ui_scale
        popup = context.region_popup
        width = popup.width if popup and popup.width > 0 else 540*scale
        label_context = SimpleNamespace(preferences=context.preferences, region=SimpleNamespace(width=width))
        def label(text):
            wrapped_label(self.layout, label_context, text)
        label('Choose where to save this project, including generated assets, region files and spectral outputs. Your Blender viewer remembers this folder.')
        if self.reason:
            label(self.reason)
        try:
            label('FITS file location: '+str(fits_directory(context.scene)))
        except ValueError:
            label('Select an existing FITS file to use its location.')
        row = self.layout.row()
        choose = row.template_popup_confirm('frelled.project_choose', text='Choose / create folder', cancel_text='')
        choose.token = self.token
        right = row.row()
        use = right.template_popup_confirm('frelled.project_fits', text='Use FITS file location', cancel_text='Cancel')
        use.token = self.token


class FRELLED_OT_project_choose(bpy.types.Operator):
    bl_idname = 'frelled.project_choose'
    bl_label = 'Use project folder'
    bl_description = 'Choose an existing project folder or create one with the file browser. Existing project files stay in their current folder'
    directory: StringProperty(subtype='DIR_PATH')
    filter_folder: bpy.props.BoolProperty(default=True, options={'HIDDEN'})
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    def invoke(self, context, event):
        if self.token in _pending:
            _pending[self.token]['owner'] = 'chooser'
        try:
            self.directory = str(directory(context.scene))+'/'
        except ValueError:
            try:
                self.directory = str(fits_directory(context.scene))+'/'
            except ValueError:
                self.directory = str(Path(bpy.data.filepath).parent)+'/' if bpy.data.filepath else ''
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self, context):
        try:
            from . import project_management
            project_management.queue_path_change('PROJECT', self.directory, token=self.token)
        except (OSError, RuntimeError, ValueError) as exc:
            discard(self.token)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}
    def cancel(self, context):
        discard(self.token)


class FRELLED_OT_project_fits(bpy.types.Operator):
    bl_idname = 'frelled.project_fits'
    bl_label = 'Use FITS file location'
    bl_description = 'Save project outputs alongside the Analysis FITS file (or Display FITS if no Analysis file is available)'
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    @classmethod
    def poll(cls, context):
        if context.scene is None:
            return False
        try:
            fits_directory(context.scene)
            return True
        except ValueError:
            return False
    def execute(self, context):
        try:
            from . import project_management
            project_management.queue_path_change('PROJECT', str(fits_directory(context.scene)), token=self.token)
        except (OSError, RuntimeError, ValueError) as exc:
            discard(self.token)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


@persistent
def before_load(_):
    _pending.clear()


@persistent
def saved_or_loaded(_):
    for scene in bpy.data.scenes:
        if not scene.frelled_project.directory:
            continue
        try:
            root = directory(scene)
            if bpy.data.filepath and Path(bpy.data.filepath).resolve().is_relative_to(root):
                scene.frelled_project.directory = bpy.path.relpath(str(root))
            scene.frelled_project.origin_blend = bpy.data.filepath
        except (OSError, ValueError):
            pass  # Viewing remains possible if a project disk is unavailable.


CLASSES = (FRELLED_ProjectSettings, FRELLED_OT_project_setup, FRELLED_OT_project_choose, FRELLED_OT_project_fits)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.frelled_project = bpy.props.PointerProperty(type=FRELLED_ProjectSettings)
    bpy.app.handlers.load_pre.append(before_load)
    bpy.app.handlers.load_post.append(saved_or_loaded)
    bpy.app.handlers.save_post.append(saved_or_loaded)


def unregister():
    _pending.clear()
    bpy.app.handlers.load_pre.remove(before_load)
    bpy.app.handlers.load_post.remove(saved_or_loaded)
    bpy.app.handlers.save_post.remove(saved_or_loaded)
    del bpy.types.Scene.frelled_project
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
