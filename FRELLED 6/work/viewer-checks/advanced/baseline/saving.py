"""Session-only Save routing; native Blender still performs the actual save."""
import json
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy.app.handlers import persistent
from .naming import blend_name

_original_draw = None
_keymaps = []


def loaded_source(scene):
    if not scene or not scene.get('frelled_viewer') or not scene.get('frelled_dataset'):
        return None
    return json.loads(scene['frelled_manifest'])['source']


def suggested_path(scene):
    directory = Path(bpy.data.filepath).parent if bpy.data.filepath else Path(__file__).resolve().parents[1]
    return str(directory / blend_name(loaded_source(scene)))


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
        new_data = (scene.get('frelled_saved_dataset') != scene.get('frelled_dataset')
                    or Path(bpy.data.filepath).name == 'FRELLED_v6.0.0_dev.blend')
        if self.save_as or self.copy or new_data:
            return bpy.ops.wm.save_as_mainfile(
                'INVOKE_DEFAULT', filepath=suggested_path(scene), copy=self.copy,
                check_existing=True, show_save_modified_images_dialog=self.show_save_modified_images_dialog)
        return bpy.ops.wm.save_mainfile(
            'INVOKE_DEFAULT', incremental=self.incremental,
            show_save_modified_images_dialog=self.show_save_modified_images_dialog)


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
    for scene in bpy.data.scenes:
        if loaded_source(scene):
            scene['frelled_saved_dataset'] = scene['frelled_dataset']


def register():
    global _original_draw
    bpy.utils.register_class(FRELLED_OT_save)
    _original_draw = bpy.types.TOPBAR_MT_file.draw
    bpy.types.TOPBAR_MT_file.draw = draw_file
    bpy.app.handlers.save_pre.append(before_save)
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
    for km, item in _keymaps:
        km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_save)
