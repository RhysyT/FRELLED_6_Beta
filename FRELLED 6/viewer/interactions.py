"""Scoped input guards; the user's saved keymap remains intact."""
import bpy

_keymaps = []


class FRELLED_OT_select_all(bpy.types.Operator):
    bl_idname = 'frelled.select_all'
    bl_label = 'Select or deselect all'
    bl_options = {'UNDO', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and
                    context.mode == 'OBJECT' and context.area and context.area.type == 'VIEW_3D')

    def execute(self, context):
        bpy.ops.object.select_all(action='TOGGLE')
        if not context.selected_objects:
            context.view_layer.objects.active = None
        return {'FINISHED'}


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
    bpy.utils.register_class(FRELLED_OT_select_all)
    bpy.utils.register_class(FRELLED_OT_ignore_region_drag)
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        for name in ('Object Mode','3D View','3D View Tool: Select','3D View Tool: Select Box'):
            km = config.keymaps.new(name=name, space_type='EMPTY' if name=='Object Mode' else 'VIEW_3D')
            item = km.keymap_items.new('frelled.ignore_region_drag','RIGHTMOUSE','CLICK_DRAG',head=True)
            _keymaps.append((km,item))
        km = config.keymaps.new(name='Object Mode', space_type='EMPTY')
        item = km.keymap_items.new('frelled.select_all', 'A', 'PRESS', head=True)
        _keymaps.append((km, item))


def unregister():
    for km,item in _keymaps: km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_ignore_region_drag)
    bpy.utils.unregister_class(FRELLED_OT_select_all)
