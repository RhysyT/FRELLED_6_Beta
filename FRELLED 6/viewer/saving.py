"""Session-only Save routing; native Blender still performs the actual save."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy.app.handlers import persistent
from bpy_extras.io_utils import ExportHelper
from .naming import blend_name

_original_draw = None
_keymaps = []
LAUNCHER_MARKER = 'rem FRELLED generated trusted-file launcher'


def write_launcher(filepath):
    """Give saved viewers an explicit trusted reopen route, independent of associations."""
    path = Path(filepath).resolve()
    launcher = Path(__file__).resolve().parents[1]/'Open_FRELLED_v6.0.0_dev.cmd'
    target = path.with_name('Open_'+path.stem+'.cmd')
    # The master already has its maintained launcher; never overwrite it.
    if target == launcher: return launcher
    if target.exists() and LAUNCHER_MARKER not in target.read_text(encoding='utf-8', errors='replace'):
        target = path.with_name('Open_'+path.stem+'_FRELLED.cmd')
        if target.exists() and LAUNCHER_MARKER not in target.read_text(encoding='utf-8', errors='replace'):
            raise ValueError('A custom launch file already exists; it was not overwritten.')
    quote = lambda value: str(value).replace('%','%%')
    try:
        relative = '%~dp0'+quote(os.path.relpath(launcher,path.parent))
    except ValueError:  # Saved file and code can reside on different drives.
        relative = quote(launcher)
    content = ('@echo off\n'+LAUNCHER_MARKER+'\nsetlocal DisableDelayedExpansion\nchcp 65001 >nul\n'
               +'set "FRELLED_LAUNCHER='+relative+'"\n'
               +'if not exist "%FRELLED_LAUNCHER%" set "FRELLED_LAUNCHER='+quote(launcher)+'"\n'
               +'"%FRELLED_LAUNCHER%" "%~dp0'+quote(path.name)+'"\n')
    if not target.exists() or target.read_text(encoding='utf-8') != content:
        target.write_text(content,encoding='utf-8',newline='\n')
    return target


@persistent
def after_save(_):
    if bpy.data.filepath and any(s.get('frelled_viewer') for s in bpy.data.scenes):
        try: write_launcher(bpy.data.filepath)
        except (OSError,ValueError) as exc:
            print('FRELLED: Saved blend; reopen launcher could not be written:',exc)


def loaded_source(scene):
    if not scene or not scene.get('frelled_viewer'):
        return None
    if scene.get('frelled_dataset'):
        return json.loads(scene['frelled_manifest'])['source']
    if scene.get('frelled_axes_token'):
        return json.loads(scene['frelled_axes_model'])['source']
    return None


def source_identity(scene):
    if scene.get('frelled_dataset'): return scene['frelled_dataset']
    return 'axes:'+json.dumps(json.loads(scene['frelled_axes_model'])['identity'])


def prepare_images():
    """Store generated FRELLED assets in the blend, keeping external image prompts."""
    for image in bpy.data.images:
        if image.get('frelled_image_set') and image.packed_file:
            continue  # Immutable packed slices already contain their saved PNG bytes.
        if (image.source == 'GENERATED' or image.packed_file) and (image.is_dirty or not image.packed_file) and any(str(k).startswith('frelled_') for k in image.keys()):
            image.pack()
    return any(image.is_dirty and image.type not in {'RENDER_RESULT', 'COMPOSITING'}
               for image in bpy.data.images)


def suggested_path(scene):
    from . import project_folder
    if scene.frelled_project.directory:
        return str(project_folder.directory(scene) / blend_name(loaded_source(scene)))
    source = loaded_source(scene)
    directory = Path(bpy.path.abspath(source)).parent if source else Path.home()
    return str(directory / blend_name(source))


def save_project(filepath, *, copy=False, incremental=False, show_save_modified_images_dialog=True):
    from . import camera_animation, display_animation, image_recovery
    if camera_animation._recording is not None or display_animation.active is not None or image_recovery.active:
        raise ValueError('Finish or cancel animation recording and image recovery before saving the project.')
    from . import project_assets, jobs, catalogue_queries, query_import, surveys, spectrum_ui, modes
    if any((jobs.active, catalogue_queries.active, query_import.active, surveys.active, spectrum_ui.active, modes.active_build)):
        raise ValueError('Close spectral plot windows and finish or cancel active jobs before saving the project.')
    state = project_assets.snapshot()
    succeeded = False
    try:
        from . import shared_images
        for scene in bpy.data.scenes:
            if scene.get('frelled_viewer'):
                shared_images.capture(scene)
        project_assets.prepare_file(filepath)
        modified = prepare_images()
        if not copy and Path(bpy.data.filepath).resolve() == Path(filepath).resolve():
            result = bpy.ops.wm.save_mainfile(incremental=incremental,
                show_save_modified_images_dialog=show_save_modified_images_dialog and modified)
        else:
            result = bpy.ops.wm.save_as_mainfile(filepath=filepath, copy=copy, relative_remap=False,
                show_save_modified_images_dialog=show_save_modified_images_dialog and modified)
        succeeded = result == {'FINISHED'}
        if succeeded:
            shared_images.saved(filepath)
            for scene in bpy.data.scenes:
                if scene.get('frelled_viewer'):
                    scene.frelled_management.status = 'Viewer saved.'
        return result
    finally:
        if copy or not succeeded:
            project_assets.rollback(state)
            for scene in bpy.data.scenes:
                if scene.get('frelled_viewer'):
                    shared_images.resolve(scene)


class FRELLED_OT_save_project_as(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.save_project_as'
    bl_label = 'Save FRELLED project'
    bl_description = 'Save the Blender viewer and the generated assets needed by its project. Exported FITS images remain shared between projects'
    filename_ext = '.blend'
    filter_glob: bpy.props.StringProperty(default='*.blend', options={'HIDDEN'})
    copy: bpy.props.BoolProperty(default=False, options={'HIDDEN'})
    show_save_modified_images_dialog: bpy.props.BoolProperty(default=True, options={'HIDDEN'})

    def execute(self, context):
        try:
            return save_project(bpy.path.ensure_ext(self.filepath, '.blend'), copy=self.copy,
                                show_save_modified_images_dialog=self.show_save_modified_images_dialog)
        except (OSError, RuntimeError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class FRELLED_OT_save(bpy.types.Operator):
    bl_idname = 'frelled.save'
    bl_label = 'Save FRELLED'
    save_as: bpy.props.BoolProperty(default=False)
    copy: bpy.props.BoolProperty(default=False)
    incremental: bpy.props.BoolProperty(default=False)
    show_save_modified_images_dialog: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(cls, context):
        return bool(loaded_source(context.scene))

    def execute(self, context):
        scene = context.scene
        from . import camera_animation
        if camera_animation._recording is not None:
            self.report({'ERROR'}, 'Finish or cancel animation recording before saving the project.')
            return {'CANCELLED'}
        new_data = (scene.get('frelled_saved_dataset') != source_identity(scene)
                    or Path(bpy.data.filepath).name == 'FRELLED_v6.0.0_dev.blend')
        if self.save_as or self.copy or new_data:
            return bpy.ops.frelled.save_project_as(
                'INVOKE_DEFAULT', filepath=suggested_path(scene), copy=self.copy,
                check_existing=True, show_save_modified_images_dialog=self.show_save_modified_images_dialog)
        try:
            return save_project(bpy.data.filepath, incremental=self.incremental,
                                show_save_modified_images_dialog=self.show_save_modified_images_dialog)
        except (OSError, RuntimeError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class _SaveLayout:
    """Forward Blender's own File menu, replacing only its save operators."""
    def __init__(self, layout):
        object.__setattr__(self, '_layout', layout)

    def __getattr__(self, name):
        if name in {'row', 'column', 'split', 'box'}:
            return lambda *args, **kwargs: _SaveLayout(getattr(self._layout, name)(*args, **kwargs))
        return getattr(self._layout, name)

    def __setattr__(self, name, value):
        setattr(self._layout, name, value)

    def operator(self, identifier, **kwargs):
        if identifier in {'wm.save_mainfile', 'wm.save_as_mainfile'}:
            props = self._layout.operator('frelled.save', **kwargs)
            props.save_as = identifier == 'wm.save_as_mainfile'
            return props
        return self._layout.operator(identifier, **kwargs)


def draw_file(self, context):
    if loaded_source(context.scene):
        return _original_draw(SimpleNamespace(layout=_SaveLayout(self.layout)), context)
    return _original_draw(self, context)


@persistent
def before_save(_):
    prepare_images()
    for scene in bpy.data.scenes:
        if loaded_source(scene):
            scene['frelled_saved_dataset'] = source_identity(scene)


def register():
    global _original_draw
    bpy.utils.register_class(FRELLED_OT_save)
    bpy.utils.register_class(FRELLED_OT_save_project_as)
    _original_draw = bpy.types.TOPBAR_MT_file.draw
    bpy.types.TOPBAR_MT_file.draw = draw_file
    bpy.app.handlers.save_pre.append(before_save)
    bpy.app.handlers.save_post.append(after_save)
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        km = config.keymaps.new(name='Window', space_type='EMPTY')
        for shift in (False, True):
            item = km.keymap_items.new('frelled.save', 'S', 'PRESS', ctrl=True, shift=shift, head=True)
            item.properties.save_as = shift
            _keymaps.append((km, item))


def unregister():
    bpy.types.TOPBAR_MT_file.draw = _original_draw
    if before_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(before_save)
    if after_save in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.remove(after_save)
    for km, item in _keymaps:
        km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_save)
    bpy.utils.unregister_class(FRELLED_OT_save_project_as)
