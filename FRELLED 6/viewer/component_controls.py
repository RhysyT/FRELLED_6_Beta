"""Scene-wide component gates, independent of individual scientific display choices."""
import math
import bpy
from bpy.props import BoolProperty, StringProperty
from mathutils import Vector
from . import panel_help
from .ui import ViewerPanel

from .component_visibility import (GROUPS, PREFIX, category, group_visible, gated,
                                   selection_lock, sync, changed, loaded)


def refresh(scene):
    sync(scene)
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()


def set_group_visible(scene, group, value):
    if group == 'fits':
        scene.frelled.show_fits = value
    elif group == 'axes':
        scene.frelled_analysis.hide = not value
    else:
        scene[PREFIX + 'visible_' + group] = bool(value)
    refresh(scene)
    if group == 'maps':
        from . import axes
        axes.update(scene, force=True)


def group_selectable(scene, group):
    saved = scene.get(PREFIX + 'select_' + group)
    if saved is not None:
        return bool(saved)
    objects = [ob for ob in scene.objects if category(ob) == group]
    return all(not ob.hide_select for ob in objects) if objects else group not in {'fits', 'axes', 'maps'}


def set_group_selectable(scene, group, value):
    scene[PREFIX + 'select_' + group] = bool(value)
    # A new group choice supersedes earlier per-object selection choices.
    for ob in scene.objects:
        if category(ob) == group and PREFIX + 'selectable' in ob:
            del ob[PREFIX + 'selectable']
    refresh(scene)


def target(settings):
    return settings.id_data.objects.get(settings.object_name)


def object_visible(settings):
    ob = target(settings)
    return ob is not None and ob.name in bpy.context.view_layer.objects and not (ob.hide_viewport or ob.hide_get())


def set_object_visible(settings, value):
    ob = target(settings)
    if ob:
        ob[PREFIX + 'hidden'] = not value
        if value:
            for key in (PREFIX + 'viewport_base', PREFIX + 'render_base'):
                if key in ob:
                    del ob[key]
            ob.hide_viewport = False
            ob.hide_render = False
            for layer in settings.id_data.view_layers:
                if ob.name in layer.objects:
                    ob.hide_set(False, view_layer=layer)
        refresh(settings.id_data)


def object_selectable(settings):
    ob = target(settings)
    return ob is not None and not ob.hide_select


def set_object_selectable(settings, value):
    ob = target(settings)
    if ob:
        ob[PREFIX + 'selectable'] = bool(value)
        refresh(settings.id_data)


class FRELLED_ComponentControls(bpy.types.PropertyGroup):
    object_name: StringProperty(name='Object', description='Exact, case-sensitive name of an object in this scene')
    object_visible: BoolProperty(name='Visible', get=object_visible, set=set_object_visible,
        description='Show this object in the viewport and rendered outputs. Its component type must also be visible')
    object_selectable: BoolProperty(name='Selectable', get=object_selectable, set=set_object_selectable,
        description='Allow this object to be selected with the mouse. Its component type must also be selectable')


def group_callbacks(group, selection=False):
    def get(self):
        return group_selectable(self.id_data, group) if selection else group_visible(self.id_data, group)

    def set(self, value):
        if selection:
            set_group_selectable(self.id_data, group, value)
        else:
            set_group_visible(self.id_data, group, value)
    return get, set


for _group, _label in GROUPS:
    _description_label = _label.lower().replace('fits', 'FITS')
    _get, _set = group_callbacks(_group)
    FRELLED_ComponentControls.__annotations__['visible_' + _group] = BoolProperty(
        name='Visible', get=_get, set=_set,
        description='Allow ' + _description_label + ' in the viewport and rendered outputs. Individual display settings also apply')
    _get, _set = group_callbacks(_group, selection=True)
    FRELLED_ComponentControls.__annotations__['select_' + _group] = BoolProperty(
        name='Selectable', get=_get, set=_set,
        description=('Allow particle objects to be selected with the mouse. GPU particle displays have no selectable object'
                     if _group == 'particles' else 'Allow all ' + _description_label + ' to be selected with the mouse'))


def draw_groups(layout, settings, groups):
    columns = layout.split(factor=.52)
    names = columns.column(align=True)
    options = columns.split(factor=.5)
    visible, selectable = options.column(align=True), options.column(align=True)
    names.label(text='Component')
    for column, title in ((visible, 'Visible'), (selectable, 'Selectable')):
        row = column.row()
        row.alignment = 'CENTER'
        row.label(text=title)
    for group, label in groups:
        names.label(text=label)
        for column, prefix in ((visible, 'visible_'), (selectable, 'select_')):
            row = column.row()
            row.alignment = 'CENTER'
            row.prop(settings, prefix + group, text='')


class FRELLED_OT_component_controls_popup(bpy.types.Operator):
    bl_idname = 'frelled.component_controls_popup'
    bl_label = 'Component visibility and selection'
    bl_description = 'Control the visibility and mouse selection of the main FRELLED components'
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=440)

    def execute(self, context):
        return {'FINISHED'}

    def draw(self, context):
        draw_groups(self.layout, context.scene.frelled_component_controls, GROUPS)
        self.layout.label(text='Individual display settings still apply.')


class FRELLED_OT_component_centre(bpy.types.Operator):
    bl_idname = 'frelled.component_centre'
    bl_label = 'Centre view on object'
    bl_description = 'Centre and frame the named object, including hidden objects, keeping the viewing direction'
    bl_options = {'INTERNAL'}
    cursor: BoolProperty(default=False, options={'HIDDEN'})

    def execute(self, context):
        area = context.area
        if not area or area.type != 'VIEW_3D':
            self.report({'WARNING'}, 'Open these controls in a 3D view.')
            return {'CANCELLED'}
        rv3d = area.spaces.active.region_3d
        if self.cursor:
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with context.temp_override(region=region):
                bpy.ops.view3d.view_center_cursor()
        else:
            ob = target(context.scene.frelled_component_controls)
            if ob is None:
                self.report({'WARNING'}, 'No object in this scene has that exact name.')
                return {'CANCELLED'}
            if ob.name not in context.view_layer.objects:
                self.report({'WARNING'}, 'Enable the object\'s collection in this view layer before centring.')
                return {'CANCELLED'}
            from . import component_visibility
            # Disabled objects can retain an unevaluated identity transform.
            # Evaluate briefly without letting the master gate disable them again.
            hidden, syncing = ob.hide_viewport, component_visibility._syncing
            component_visibility._syncing = True
            try:
                ob.hide_viewport = False
                context.view_layer.update()
                evaluated = ob.evaluated_get(context.evaluated_depsgraph_get())
                corners = [evaluated.matrix_world @ Vector(v) for v in evaluated.bound_box]
                if not corners or all(tuple(v) == (-1., -1., -1.) for v in evaluated.bound_box):
                    corners = [evaluated.matrix_world.translation.copy()]
            finally:
                ob.hide_viewport = hidden
                component_visibility._syncing = syncing
            centre = sum(corners, Vector()) / len(corners)
            radius = max((v - centre).length for v in corners)
            if rv3d.view_perspective == 'CAMERA':
                rv3d.view_perspective = 'PERSP'
            rv3d.view_location = centre
            if radius > 1e-8:
                region = next(r for r in area.regions if r.type == 'WINDOW')
                # Blender's viewport sensor is 32 mm. Allow for the narrower side.
                tangent = 16. / area.spaces.active.lens * min(1., region.height / max(1, region.width))
                rv3d.view_distance = 1.2 * radius / math.sin(math.atan(tangent))
        area.tag_redraw()
        return {'FINISHED'}


class FRELLED_PT_components(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Visibility and selection'
    bl_order = 15
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout, p = self.layout, context.scene.frelled_component_controls
        panel_help.heading(layout, 'Control scene components', 'components')
        draw_groups(layout, p, GROUPS[:2])
        components = layout.split(factor=.52)
        components.label(text='Individual components')
        components.operator('frelled.component_controls_popup', text='Open controls...')
        layout.separator()
        layout.prop_search(p, 'object_name', context.scene, 'objects', text='Object')
        ob = target(p)
        row = layout.row()
        row.enabled = ob is not None
        row.prop(p, 'object_visible')
        row.prop(p, 'object_selectable')
        row = layout.row(align=True)
        object_centre = row.row(align=True)
        object_centre.enabled = ob is not None
        object_centre.operator('frelled.component_centre')
        row.operator('frelled.component_centre', text='Centre view on cursor').cursor = True
        if p.object_name and ob is None:
            layout.label(text='No object with that exact name.', icon='INFO')
        elif ob is not None and not group_visible(context.scene, category(ob)):
            layout.label(text='The component is hidden.', icon='INFO')


CLASSES = (FRELLED_ComponentControls, FRELLED_OT_component_controls_popup,
           FRELLED_OT_component_centre, FRELLED_PT_components)


def register():
    bpy.types.Scene.frelled_component_controls = bpy.props.PointerProperty(type=FRELLED_ComponentControls)
    for handlers, callback in ((bpy.app.handlers.depsgraph_update_post, changed),
                               (bpy.app.handlers.render_pre, changed),
                               (bpy.app.handlers.load_post, loaded)):
        handlers.append(callback)


def unregister():
    for handlers, callback in ((bpy.app.handlers.depsgraph_update_post, changed),
                               (bpy.app.handlers.render_pre, changed),
                               (bpy.app.handlers.load_post, loaded)):
        if callback in handlers:
            handlers.remove(callback)
    del bpy.types.Scene.frelled_component_controls
