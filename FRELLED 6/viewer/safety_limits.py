"""Saved developer limits and interactive resource choices."""
from uuid import uuid4
import textwrap
import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from .ui import ViewerPanel

pending = {}


@bpy.app.handlers.persistent
def before_load(_):
    pending.clear()
OBJECT_MODES = [('COMBINED', 'One object', 'Combine the imported maps or markers'),
                ('SEPARATE', 'Separate objects', 'Create an object for every mask or marker')]


def limit(scene, name):
    p = scene.frelled_safety
    return getattr(p, name) if getattr(p, name + '_apply') else 0


class ObjectLimit(ValueError):
    def __init__(self, count, maximum):
        self.count, self.maximum = count, maximum
        super().__init__(f'{count:,} objects exceed the {maximum:,} object limit. Choose separate objects or one object.')


def check_objects(scene, name, count, mode=None):
    maximum = limit(scene, name)
    if maximum and count > maximum and mode is None:
        raise ObjectLimit(count, maximum)


def choose(scene, message, callback, *, objects=False, cancel=None):
    """Run the retry inside an undoable operator after an explicit GUI choice."""
    if bpy.app.background:
        return False
    token = uuid4().hex
    pending[token] = (scene, callback, cancel)
    with bpy.context.temp_override(scene=scene):
        bpy.ops.frelled.safety_choice('INVOKE_DEFAULT', token=token, message=message, objects=objects)
    return True


class FRELLED_SafetySettings(bpy.types.PropertyGroup):
    __annotations__ = {}


for key, title, default, minimum, maximum, description in (
    ('mesh_vertices', 'Contour / surface vertices', 1_000_000, 4, 10_000_000,
     'Maximum total vertices across all levels of a contour or surface map'),
    ('point_cloud_voxels', 'Point cloud voxels', 1_000_000, 1, 10_000_000,
     'Maximum number of voxels in a newly generated editable point cloud map. Applies to "Arbitrary" and the "Flux voxel map" product.'),
    ('segmentation_objects', 'Segmentation objects', 1_000, 1, 10_000,
     'Above this limit, prompt a choice whether to import all segmentation objects separately (carries a performance penalty) or as one object (smaller performance issue).'),
    ('survey_pixels', 'Survey image pixels per side', 4_096, 1, 8_192,
     'Maximum pixel dimensions along either side of an external survey map'),
    ('marker_objects', 'Query marker objects', 1_000, 1, 10_000,
     'Above this limit, prompt a choice whether to import all query marker objects separately (carries a performance penalty) or as one object (smaller performance issue).'),
    ('particle_count', 'Particles / vectors', 50_000_000, 1, 1_000_000_000,
     'If reading a file with more than the specified number of particles, check whether you really want to load the particles or not.'),
):
    FRELLED_SafetySettings.__annotations__[key] = IntProperty(
        name=title, default=default, min=minimum, soft_max=maximum, description=description)
    FRELLED_SafetySettings.__annotations__[key + '_apply'] = BoolProperty(
        name='Apply', default=True, description='Restrict this component using the specified limit.')


class FRELLED_OT_safety_choice(bpy.types.Operator):
    bl_idname = 'frelled.safety_choice'
    bl_label = 'Safety limit exceeded'
    bl_options = {'UNDO', 'INTERNAL'}
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    message: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    objects: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})
    mode: EnumProperty(items=OBJECT_MODES, default='COMBINED')

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=480,
            confirm_text='Import' if self.objects else 'Proceed anyway')

    def draw(self, context):
        # Worker timers have no region, even while Blender draws their dialog.
        for line in textwrap.wrap(self.message, width=64):
            self.layout.label(text=line)
        if self.objects:
            self.layout.prop(self, 'mode', expand=True)

    def execute(self, context):
        item = pending.pop(self.token, None)
        if item is None:
            return {'CANCELLED'}
        scene, callback, _ = item
        try:
            with bpy.context.temp_override(scene=scene):
                callback(self.mode if self.objects else True)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    def cancel(self, context):
        item = pending.pop(self.token, None)
        if item and item[2]:
            item[2]()


class FRELLED_PT_safety_limits(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Safety limits'
    bl_order = 12
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        from . import panel_help
        layout = self.layout
        panel_help.heading(layout, 'Safety first ! Set limits for memory usage', 'safety_limits')
        # Split the complete table, keeping every checkbox and value aligned.
        split = layout.split(factor=.40)
        labels = split.column()
        controls = split.split(factor=.26)
        applies, values = controls.column(), controls.column()
        applies.alignment = 'RIGHT'
        labels.label(text='')
        apply_heading = applies.row()
        apply_heading.alignment = 'RIGHT'
        apply_heading.label(text='Apply')
        values.label(text='Limit')
        rows = [(context.scene.frelled, 'height_limit', 'height_vertices', 'Heightfields')]
        p = context.scene.frelled_safety
        rows += [(p, key + '_apply', key, label) for key, label in (
            ('mesh_vertices', 'Contours/surfaces'),
            ('point_cloud_voxels', 'Point cloud voxels'),
            ('segmentation_objects', 'Segmentation'),
            ('survey_pixels', 'Survey pixels/side'),
            ('marker_objects', 'Query markers'),
            ('particle_count', 'Particles/vectors'))]
        rows.append((context.scene.frelled_management, 'warning_enabled', 'warning_mb', 'Central images (MB)'))
        for props, toggle, value, label in rows:
            labels.label(text=label)
            checkbox = applies.split(factor=.5, align=True)
            checkbox.label(text='')
            checkbox.prop(props, toggle, text=' ')
            row = values.row()
            row.enabled = getattr(props, toggle)
            row.prop(props, value, text=' ', slider=True)


CLASSES = (FRELLED_SafetySettings, FRELLED_OT_safety_choice, FRELLED_PT_safety_limits)
