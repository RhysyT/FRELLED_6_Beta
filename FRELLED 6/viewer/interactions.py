"""Scoped input guards; the user's saved keymap remains intact."""
import bpy

_keymaps = []
_cursor_keymaps = []
_cursor_signature = None
_cursor_config = None


class FRELLED_OT_place_cursor(bpy.types.Operator):
    bl_idname = 'frelled.place_cursor'
    bl_label = 'Set 3D cursor'
    bl_options = {'INTERNAL'}
    orientation: bpy.props.EnumProperty(items=[(key, key, '') for key in ('NONE', 'VIEW', 'XFORM', 'GEOM')], default='VIEW')

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and
                    context.window_manager.keyconfigs.active.name == _cursor_config and
                    context.mode == 'OBJECT' and context.area and context.area.type == 'VIEW_3D' and
                    context.region and context.region.type == 'WINDOW' and context.region_data)

    def invoke(self, context, event):
        from . import navigation
        try:
            location = navigation.clicked_location(context, (event.mouse_region_x, event.mouse_region_y))
        except ValueError:
            return {'CANCELLED'}
        # Retain Blender's cursor orientation and notifications, with surface
        # projection explicitly disabled. Only its imprecise position is replaced.
        bpy.ops.view3d.cursor3d('INVOKE_DEFAULT', use_depth=False, orientation=self.orientation)
        context.scene.cursor.location = location
        navigation.show_cursor(context.scene)
        navigation.sync_cursor(context.scene)
        return {'FINISHED'}


def configure_cursor_bindings():
    """Shadow only the current native cursor bindings in FRELLED object mode."""
    global _cursor_signature, _cursor_config
    manager = bpy.context.window_manager
    config = manager.keyconfigs.addon
    source = manager.keyconfigs.user
    if not config or not source:
        return
    _cursor_config = manager.keyconfigs.active.name
    bindings = []
    for name in ('3D View', '3D View Tool: Cursor'):
        keymap = source.keymaps.get(name)
        if keymap:
            for item in keymap.keymap_items:
                if item.idname == 'view3d.cursor3d' and item.active:
                    event = dict(any=item.any, shift=item.shift, ctrl=item.ctrl,
                                 alt=item.alt, oskey=item.oskey, key_modifier=item.key_modifier)
                    bindings.append((name, item.type, item.value, event, item.properties.orientation))
    signature = repr(bindings)
    if signature == _cursor_signature:
        return
    for keymap, item in _cursor_keymaps:
        keymap.keymap_items.remove(item)
    _cursor_keymaps.clear()
    for name, event_type, value, event, orientation in bindings:
        keymap = config.keymaps.new(name=name, space_type='VIEW_3D')
        item = keymap.keymap_items.new('frelled.place_cursor', event_type, value, head=True, **event)
        item.properties.orientation = orientation
        _cursor_keymaps.append((keymap, item))
    _cursor_signature = signature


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
    bpy.utils.register_class(FRELLED_OT_place_cursor)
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
    global _cursor_signature, _cursor_config
    for keymap, item in _cursor_keymaps: keymap.keymap_items.remove(item)
    _cursor_keymaps.clear()
    _cursor_signature = None
    _cursor_config = None
    for km,item in _keymaps: km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_ignore_region_drag)
    bpy.utils.unregister_class(FRELLED_OT_select_all)
    bpy.utils.unregister_class(FRELLED_OT_place_cursor)
