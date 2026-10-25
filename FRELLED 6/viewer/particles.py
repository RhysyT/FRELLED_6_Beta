"""Stage 19 particle settings and panel. Source reading/rendering follow later."""
from pathlib import Path

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty,
                       FloatVectorProperty, IntProperty, PointerProperty, StringProperty)
from .ui import ViewerPanel
from .catalogue_help import wrapped_label

# Blender retains references to dynamic enum strings. Keep each header's items
# alive, including across component removal and file changes.
_column_items = {}


def column_items(self, context):
    header = tuple(column.name for column in self.columns)
    if header not in _column_items:
        _column_items[header] = [('CUSTOM', 'Custom', 'Use the fixed value', 0)] + [
            (f'COLUMN_{index}', name or f'Column {index}',
             f'PLACEHOLDER: Use values from column {index}', index)
            for index, name in enumerate(header, 1)]
    return _column_items[header]


def set_columns(component, names):
    """Reader handoff: supply one label per column, including unnamed columns."""
    component.colour_source = 'CUSTOM'
    component.size_source = 'CUSTOM'
    component.columns.clear()
    for index, name in enumerate(names, 1):
        component.columns.add().name = str(name or f'Column {index}')
    if len(component.columns) >= 4:
        component.size_source = 'COLUMN_4'


def active(scene):
    settings = scene.frelled_particles
    if 0 <= settings.index < len(settings.components):
        return settings.components[settings.index]
    return None


def source_changed(self, context):
    set_columns(self, [])
    self.sequence_start = self.sequence_end = 0


def range_changed(self, context):
    """Manual single-file bounds already drive Blender's ordinary playback."""
    if self.animation_source != 'SINGLE' or not (0 < self.start_frame <= self.end_frame):
        return
    scene = self.id_data
    if not isinstance(scene, bpy.types.Scene):
        return
    scene.frame_start = self.start_frame
    scene.frame_end = self.end_frame
    if scene.use_preview_range:
        scene.frame_preview_start = self.start_frame
        scene.frame_preview_end = self.end_frame
    scene.frame_set(min(max(scene.frame_current, self.start_frame), self.end_frame))
    from .navigation import frame_timeline
    frame_timeline(scene, self.end_frame, start=0)


class FRELLED_ParticleColumn(bpy.types.PropertyGroup):
    name: StringProperty()


class FRELLED_ParticleComponent(bpy.types.PropertyGroup):
    name: StringProperty(name='Component', default='Particle component',
        description='Rename this particle component')
    filepath: StringProperty(name='Source file', update=source_changed,
        description='PLACEHOLDER: Source for this component. Particle files are not read yet')
    visible: BoolProperty(name='Visible', default=True,
        description='PLACEHOLDER: Show this component in the 3D viewport')
    mode: EnumProperty(name='Particles', default='NBODY', items=[
        ('NBODY', 'N-body', 'PLACEHOLDER: Display particles as solid circles'),
        ('SPH', 'SPH', 'PLACEHOLDER: Display particles as diffuse halos')])
    display_method: EnumProperty(name='Display', default='GPU', items=[
        ('GPU', 'GPU rectangles', 'PLACEHOLDER: Draw circles using GPU rectangles'),
        ('NATIVE', 'Native', 'PLACEHOLDER: Draw native particles for use with FITS volumes')])
    colour: FloatVectorProperty(name='Colour', subtype='COLOR', size=3,
        min=0, max=1, default=(0.3, 0.65, 1.0),
        description='PLACEHOLDER: Fixed particle colour when "Custom" is selected')
    size: FloatProperty(name='Size', default=1, min=0.0001, soft_max=100, precision=3,
        description='PLACEHOLDER: Fixed particle size when "Custom" is selected')
    opacity: FloatProperty(name='Base opacity', default=1, min=0, max=1,
        description='PLACEHOLDER: Overall opacity of this component')
    columns: CollectionProperty(type=FRELLED_ParticleColumn)
    colour_source: EnumProperty(name='Colour column', items=column_items,
        description='PLACEHOLDER: Use "Custom" or a column from the source file for particle colour')
    size_source: EnumProperty(name='Size column', items=column_items,
        description='PLACEHOLDER: Use "Custom" or a column from the source file for particle size')
    animation_source: EnumProperty(name='Animation', default='SINGLE', update=range_changed, items=[
        ('SINGLE', 'Single file', 'PLACEHOLDER: Read all frames from one file'),
        ('SEQUENCE', 'File sequence', 'PLACEHOLDER: Read frames from numbered files in the same folder')])
    particles_per_frame: IntProperty(name='Particles per frame', default=0, min=0,
        description='PLACEHOLDER: Number of particles in each frame. Zero uses "NPARTICLES" metadata when available')
    start_frame: IntProperty(name='Start', default=0, min=0, max=1048574, update=range_changed,
        description='First frame in the file. Positive "Start" and "End" values set the playback range')
    end_frame: IntProperty(name='End', default=0, min=0, max=1048574, update=range_changed,
        description='Last playback frame. Zero leaves the playback range unchanged')
    sequence_start: IntProperty(name='Start', default=0, min=0,
        description='PLACEHOLDER: First frame found in the file sequence')
    sequence_end: IntProperty(name='End', default=0, min=0,
        description='PLACEHOLDER: Last frame found in the file sequence')


class FRELLED_ParticleSettings(bpy.types.PropertyGroup):
    components: CollectionProperty(type=FRELLED_ParticleComponent)
    index: IntProperty(default=0, min=0)


class FRELLED_OT_particle_add(bpy.types.Operator):
    bl_idname = 'frelled.particle_add'
    bl_label = 'Add particle component'
    bl_description = 'Add an empty component to configure in the GUI preview'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.frelled_particles
        component = settings.components.add()
        names = {item.name for item in settings.components[:-1]}
        number = 1
        while f'Component {number}' in names:
            number += 1
        component.name = f'Component {number}'
        settings.index = len(settings.components) - 1
        return {'FINISHED'}


class FRELLED_OT_particle_remove(bpy.types.Operator):
    bl_idname = 'frelled.particle_remove'
    bl_label = 'Remove particle component'
    bl_description = 'Remove the selected component and its settings'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and active(context.scene))

    def execute(self, context):
        settings = context.scene.frelled_particles
        settings.components.remove(settings.index)
        settings.index = max(0, min(settings.index, len(settings.components) - 1))
        return {'FINISHED'}


class FRELLED_OT_particle_source(bpy.types.Operator):
    bl_idname = 'frelled.particle_source'
    bl_label = 'Choose particle source'
    bl_description = 'PLACEHOLDER: Record a source file for this component. No particles are loaded yet'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default='*.txt;*.csv;*.dat;*.tsv;*.asc;*.fits;*.fit;*.fts', options={'HIDDEN'})

    def invoke(self, context, event):
        component = active(context.scene)
        if component:
            self.filepath = component.filepath
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        if not self.filepath:
            return {'CANCELLED'}
        component = active(context.scene)
        if component is None:
            bpy.ops.frelled.particle_add()
            component = active(context.scene)
        if not component.filepath and component.name.startswith('Component '):
            component.name = Path(self.filepath).stem
        component.filepath = self.filepath
        self.report({'INFO'}, 'Source selected for GUI preview. Particle loading is not implemented yet')
        return {'FINISHED'}


class FRELLED_UL_particles(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, 'visible', text='', emboss=False,
                 icon='RADIOBUT_ON' if item.visible else 'RADIOBUT_OFF')
        row.prop(item, 'name', text='', emboss=False)


class FRELLED_PT_particles(ViewerPanel, bpy.types.Panel):
    bl_label = 'Particle display'
    bl_order = 1
    # Keep open throughout Phase 4 refinement.
    bl_options = set()

    def draw(self, context):
        layout = self.layout
        settings = context.scene.frelled_particles
        component = active(context.scene)
        from . import panel_help
        heading = layout.row()
        heading.label(text='GUI preview: no particles loaded', icon='INFO')
        panel_help.button(heading, 'particles')
        row = layout.row()
        row.template_list('FRELLED_UL_particles', '', settings, 'components', settings, 'index',
                          rows=max(1, min(4, len(settings.components))))
        buttons = row.column(align=True)
        buttons.operator('frelled.particle_add', text='', icon='ADD')
        buttons.operator('frelled.particle_remove', text='', icon='REMOVE')
        if component:
            box = layout.box()
            box.row(align=True).prop(component, 'mode', expand=True)
            if component.mode == 'NBODY':
                box.row(align=True).prop(component, 'display_method', expand=True)
            for value, source, label in (('colour', 'colour_source', 'Colour'),
                                          ('size', 'size_source', 'Size')):
                row = box.split(factor=.52, align=True)
                fixed = row.row(align=True)
                fixed.enabled = getattr(component, source) == 'CUSTOM'
                fixed.prop(component, value, text=label)
                row.prop(component, source, text='')
            box.prop(component, 'opacity', slider=True)
            box = layout.box()
            box.label(text='Animation')
            box.row(align=True).prop(component, 'animation_source', expand=True)
            if component.animation_source == 'SINGLE':
                box.prop(component, 'particles_per_frame')
                frames = box.row(align=True)
                frames.prop(component, 'start_frame')
                frames.prop(component, 'end_frame')
                if component.start_frame > component.end_frame and component.end_frame:
                    wrapped_label(box, context, '"End" must be at least "Start".')
                elif not component.start_frame or not component.end_frame:
                    wrapped_label(box, context, 'Set both frame numbers to change the timeline.')
            else:
                frames = box.row(align=True)
                frames.enabled = False
                frames.prop(component, 'sequence_start')
                frames.prop(component, 'sequence_end')
                wrapped_label(box, context, 'PLACEHOLDER: Find frames from files such as particles_001.txt.')
        else:
            wrapped_label(layout, context, 'Add a component or choose a source file.')
        layout.separator(factor=.5)
        row = layout.row(align=True)
        if component:
            row.prop(component, 'filepath', text='Source file')
        row.operator('frelled.particle_source', text='' if component else 'Choose source file', icon='FILE_FOLDER')


CLASSES = (FRELLED_ParticleColumn, FRELLED_ParticleComponent, FRELLED_ParticleSettings,
           FRELLED_OT_particle_add, FRELLED_OT_particle_remove, FRELLED_OT_particle_source,
           FRELLED_UL_particles, FRELLED_PT_particles)


def register():
    bpy.types.Scene.frelled_particles = PointerProperty(type=FRELLED_ParticleSettings)


def unregister():
    del bpy.types.Scene.frelled_particles
