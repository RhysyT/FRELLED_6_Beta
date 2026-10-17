"""Scoped input guards; the user's saved keymap remains intact."""
import bpy

_keymaps = []


class FRELLED_OT_ignore_region_drag(bpy.types.Operator):
    bl_idname = 'frelled.ignore_region_drag'
    bl_label = 'Keep region position'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and context.mode == 'OBJECT')

    def execute(self, context):
        return {'FINISHED'}


def register():
    bpy.utils.register_class(FRELLED_OT_ignore_region_drag)
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        for name in ('Object Mode','3D View','3D View Tool: Select','3D View Tool: Select Box'):
            km = config.keymaps.new(name=name, space_type='EMPTY' if name=='Object Mode' else 'VIEW_3D')
            item = km.keymap_items.new('frelled.ignore_region_drag','RIGHTMOUSE','CLICK_DRAG',head=True)
            _keymaps.append((km,item))


def unregister():
    for km,item in _keymaps: km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_ignore_region_drag)
