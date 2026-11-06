"""Particle component controls, N-body and fuzzy particle loading."""
from pathlib import Path
import os

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty,
                       FloatVectorProperty, IntProperty, PointerProperty, StringProperty)
from .ui import ViewerPanel
from .catalogue_help import wrapped_label
from . import palettes, particle_runtime, particle_tracking, particle_precision, region_vectors

COMPONENT_TOOLTIP = 'Name of the particle component. Click to change.'
COLOUR_SCHEMES = [(key, label, description.rstrip('.') + '.', number)
                 for key, label, description, number in palettes.ITEMS]

# Blender retains references to dynamic enum strings. Keep each header's items
# alive, including across component removal and file changes.
_column_items = {}


def column_items(self, context):
    header = tuple(column.name for column in self.columns)
    if header not in _column_items:
        _column_items[header] = [('CUSTOM', 'Custom', 'Use the fixed value.', 0)] + [
            (f'COLUMN_{index}', name or f'Column {index}',
             f'Use values from column {index}.', index)
            for index, name in enumerate(header, 1)]
    return _column_items[header]


def set_columns(component, names, *, image=False):
    """Reader handoff: supply one label per column, including unnamed columns."""
    for prefix in ('live', 'colour'):
        for suffix in ('source', 'low', 'high'):
            component.pop(f'display_{prefix}_{suffix}', None)
    component.colour_source = 'CUSTOM'
    component.opacity_source = 'CUSTOM'
    component.size_source = 'CUSTOM'
    component.columns.clear()
    for index, name in enumerate(names, 1):
        component.columns.add().name = str(name or f'Column {index}')
    if image:
        component.size = 1.
        component.colour_source = component.opacity_source = 'COLUMN_4'
    else:
        size_column = next((index for index, name in enumerate(names, 1)
                            if str(name).strip().casefold() in
                            {'smoothingkernel', 'smoothinglength', 'kernelsize'}), None)
        if size_column is None and len(names) == 4:
            size_column = 4
        if size_column is not None:
            component.size_source = f'COLUMN_{size_column}'


def active(scene):
    settings = scene.frelled_particles
    if 0 <= settings.index < len(settings.components):
        return settings.components[settings.index]
    return None


def display_target(scene):
    component = active(scene)
    return component if component and component.enable_display_controls else None


def levels_target(scene):
    component = active(scene)
    if (component and scene.get('frelled_dataset') and
            not any(c.visible for c in scene.frelled_particles.components)):
        return None
    return component


def levels_column(component):
    for source in (component.opacity_source, component.colour_source):
        if source != 'CUSTOM':
            return int(source.split('_')[1])
    if len(component.columns) >= 4:
        return 4
    raise ValueError('Choose an opacity or colour column. This table has no fourth column.')


def source_changed(self, context):
    if particle_runtime.busy:
        return
    particle_runtime.unload(self)
    set_columns(self, [])
    self.sequence_start = self.sequence_end = 0
    self.status = ''
    if self.filepath:
        particle_runtime.request_load(self, reset_columns=True)


def mode_changed(self, context):
    if not particle_runtime.busy:
        if self.loaded:
            particle_runtime.update(self)
        elif self.filepath:
            particle_runtime.request_load(self)


def vectors_changed(self, context):
    if particle_runtime.busy:
        return
    if self.loaded:
        particle_runtime.update(self)
    elif self.filepath:
        particle_runtime.request_load(self)


def reader_changed(self, context):
    if not particle_runtime.busy and self.filepath:
        particle_runtime.request_load(self)


def size_source_changed(self, context):
    if self.size_source != 'CUSTOM':
        self.size_multiplier = 1.
    particle_runtime.changed(self, context)


def opacity_source_changed(self, context):
    if self.opacity_source != 'CUSTOM':
        self.opacity_multiplier = 1.
    particle_runtime.changed(self, context)


def animation_changed(self, context):
    if particle_runtime.busy:
        return
    if self.animation_source == 'SINGLE':
        # Reset metadata detection once, without a second load from the count callback.
        particle_runtime.busy = True
        try:
            self.particles_per_frame = 0
        finally:
            particle_runtime.busy = False
    range_changed(self, context)


def range_changed(self, context):
    if particle_runtime.busy:
        return
    if self.filepath:
        particle_runtime.request_load(self)
        return
    if self.animation_source != 'SINGLE' or not (0 < self.start_frame <= self.end_frame):
        return
    apply_range(self, self.start_frame, self.end_frame)


def apply_range(component, start, end):
    scene = component.id_data
    if not isinstance(scene, bpy.types.Scene):
        return
    scene.frame_start = start
    scene.frame_end = end
    if scene.use_preview_range:
        scene.frame_preview_start = start
        scene.frame_preview_end = end
    scene.frame_set(min(max(scene.frame_current, start), end))
    from .navigation import frame_timeline
    frame_timeline(scene, end, start=0)


class FRELLED_ParticleColumn(bpy.types.PropertyGroup):
    name: StringProperty()


class FRELLED_ParticleVectors(bpy.types.PropertyGroup):
    line_colour: FloatVectorProperty(name='Line colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1, update=region_vectors.appearance_changed,
        description='Set the line colour of every vector in this component.')
    arrow_colour: FloatVectorProperty(name='Arrow colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1, update=region_vectors.appearance_changed,
        description='Set the arrowhead colour of every vector in this component.')
    length: FloatProperty(name='Line length', default=1, min=0, soft_max=10, precision=3,
        update=region_vectors.appearance_changed,
        description='Multiply the line length (determined from dx, dy, dz) by this value, for every vector in this component.')
    thickness: FloatProperty(name='Line thickness', default=1, min=.001, soft_max=10, precision=3,
        update=region_vectors.appearance_changed,
        description='Multiply the line thickness of every vector in this component.')
    arrow_size: FloatProperty(name='Arrow size', default=1, min=0, soft_max=10, precision=3,
        update=region_vectors.appearance_changed,
        description='Multiply every arrowhead size in this component. Zero hides the arrowheads.')


class FRELLED_ParticleComponent(bpy.types.PropertyGroup):
    tooltip: StringProperty(get=lambda self: COMPONENT_TOOLTIP, options={'HIDDEN'})
    uid: StringProperty(options={'HIDDEN'})
    loaded: BoolProperty(default=False, options={'HIDDEN'})
    particle_count: IntProperty(default=0, options={'HIDDEN'})
    status: StringProperty(options={'HIDDEN'})
    vector_status: StringProperty(options={'HIDDEN'})
    name: StringProperty(name='Component', default='Particle component', update=particle_runtime.changed,
        description=COMPONENT_TOOLTIP)
    filepath: StringProperty(name='Source file', update=source_changed,
        description='Load a text or FITS table with x, y, z in the first three columns, or a 3D FITS image using pixel positions and "Data value".')
    visible: BoolProperty(name='Visible', default=True, update=particle_runtime.changed,
        description='Show this component in the 3D viewport.')
    track: BoolProperty(name='Track', default=False, update=particle_tracking.changed,
        description='Follow the component median in the current frame. Initially frame the nearest 90% of particles. If one selected region has a camera, also track its target. Turning this off restores its previous target offsets.')
    enable_display_controls: BoolProperty(name='Enable display controls', default=False,
        update=particle_runtime.changed,
        description='Use the "Display controls" panel to adjust this component\'s opacity and colour ranges. Select this component to edit its saved settings. Only applies when data values are used to control colour/opacity.')
    display_independent_colours: BoolProperty(name='Independent', default=True,
        update=particle_runtime.changed,
        description='Set a separate colour range and logarithmic scaling in "Display controls". Disable to use the opacity range and its logarithmic scaling for colour.')
    tracking_camera: PointerProperty(type=bpy.types.Object, options={'HIDDEN'})
    vector_enabled: BoolProperty(name='Vectors', default=False, update=vectors_changed,
        description='Show vectors alongside this component\'s particles. The first six source columns must be x, y, z, dx, dy, dz. The visibility button hides both displays.')
    vector_settings: PointerProperty(type=FRELLED_ParticleVectors)
    mode: EnumProperty(name='Particles', default='NBODY', update=mode_changed, items=[
        ('NBODY', 'N-body', 'Display particles as solid circles.'),
        ('SPH', 'SPH', 'Display particles as diffuse halos that fade smoothly to zero at their outer radius.')])
    display_method: EnumProperty(name='Display', default='GPU', update=particle_runtime.changed, items=[
        ('GPU', 'GPU', 'Display the particles as diffuse GPU halos.'),
        ('NATIVE', 'Native', 'Draw native particles for use with FITS volumes.')])
    sph_display_method: EnumProperty(name='Display', get=lambda self: 0, options={'HIDDEN'}, items=[
        ('GPU', 'GPU', 'Display the particles as diffuse GPU halos.', 0),
        ('NATIVE', 'Native', 'Native display is available for N-body particles only.', 1)])
    colour: FloatVectorProperty(name='Colour', subtype='COLOR', size=3,
        min=0, max=1, default=(0.3, 0.65, 1.0),
        update=particle_runtime.changed, description='Fixed particle colour when "Custom" is selected.')
    colour_scheme: EnumProperty(name='Colour scheme', default='jet', items=COLOUR_SCHEMES,
        update=particle_runtime.changed, description='Colour scheme for values from the selected colour column.')
    size: FloatProperty(name='Size', default=1, min=0.0001, soft_max=100, precision=3,
        update=particle_runtime.changed, description='Particle radius in input pixels when "Custom" is selected.')
    size_multiplier: FloatProperty(name='Size', default=1, min=0.0001, soft_max=100, precision=3,
        update=particle_runtime.changed, description='Multiply particle radii from the selected size column by this factor.')
    opacity: FloatProperty(name='Base opacity', default=1, min=0, max=1,
        update=particle_runtime.changed, description='Overall opacity of this component. Overlapping SPH halos add their light together.')
    opacity_multiplier: FloatProperty(name='Opacity', default=1, min=0, soft_max=1,
        update=particle_runtime.changed, description='Multiply column opacities after mapping the current frame to 0 to 1. The result is limited to 0 to 1. A constant column uses this value for every particle.')
    opacity_log: BoolProperty(name='Log', default=False, update=particle_runtime.changed,
        description='Use logarithmic scaling for values from the selected opacity column.')
    colour_log: BoolProperty(name='Log', default=False, update=particle_runtime.changed,
        description='Use logarithmic scaling for values from the selected colour column.')
    columns: CollectionProperty(type=FRELLED_ParticleColumn)
    opacity_source: EnumProperty(name='Opacity column', items=column_items, update=opacity_source_changed,
        description='Use the "Custom" opacity, or determine opacity from a selected column.')
    colour_source: EnumProperty(name='Colour column', items=column_items, update=particle_runtime.changed,
        description='Set a single custom colour value, or choose a column to use for determining the colour mapping (provides an option to select a colour scheme).')
    size_source: EnumProperty(name='Size column', items=column_items, update=size_source_changed,
        description='Use a single value for particle size, or determine size values using a specified column.')
    animation_source: EnumProperty(name='Animation', default='SINGLE', update=animation_changed, items=[
        ('SINGLE', 'Single', 'Read all the frames from one file. Requires a constant number of particles per frame.'),
        ('SEQUENCE', 'Sequence', 'Read from a sequence of files named according to the frame, e.g. "Particles_001.txt, Particles_002.txt..." etc.')])
    particles_per_frame: IntProperty(name='Particles', default=0, min=0, update=reader_changed,
        description='Constant number of particles in each frame. Zero uses "NPARTICLES" metadata, or treats the table as one frame.')
    start_frame: IntProperty(name='Start', default=0, min=0, max=1048574, update=range_changed,
        description='First playback frame. A single-frame file sets this from the filename or to 1.')
    end_frame: IntProperty(name='End', default=0, min=0, max=1048574, update=range_changed,
        description='Last playback frame. Zero determines it from the file.')
    sequence_start: IntProperty(name='Start', default=0, min=0,
        description='First frame found in the file sequence.')
    sequence_end: IntProperty(name='End', default=0, min=0,
        description='Last frame found in the file sequence.')


class FRELLED_ParticleSettings(bpy.types.PropertyGroup):
    components: CollectionProperty(type=FRELLED_ParticleComponent)
    source_directory: StringProperty(subtype='DIR_PATH', options={'HIDDEN'})
    index: IntProperty(name='Particle component', default=0, min=0, description=COMPONENT_TOOLTIP)
    high_precision: BoolProperty(name='High precision', default=False,
        update=particle_precision.changed, description='Display particles with high-precision colours.')


class FRELLED_OT_particle_add(bpy.types.Operator):
    bl_idname = 'frelled.particle_add'
    bl_label = 'Add particle component'
    bl_description = 'Add an empty particle component.'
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
    bl_description = 'Remove the selected component and its settings.'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and active(context.scene))

    def execute(self, context):
        settings = context.scene.frelled_particles
        particle_tracking.stop(active(context.scene))
        particle_runtime.unload(active(context.scene))
        settings.components.remove(settings.index)
        settings.index = max(0, min(settings.index, len(settings.components) - 1))
        return {'FINISHED'}


class FRELLED_OT_particle_source(bpy.types.Operator):
    bl_idname = 'frelled.particle_source'
    bl_label = 'Choose particle source'
    bl_description = 'Load a particle table or 3D FITS image for this component.'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: StringProperty(subtype='FILE_PATH')
    target_uid: StringProperty(options={'HIDDEN'})
    filter_glob: StringProperty(default='*.txt;*.csv;*.dat;*.tsv;*.asc;*.fits;*.fit;*.fts', options={'HIDDEN'})

    def invoke(self, context, event):
        component = active(context.scene)
        self.target_uid = ''
        self.filepath = context.scene.frelled_particles.source_directory
        if component:
            if not self.filepath:
                self.filepath = component.filepath
            particle_runtime.key(component)
            self.target_uid = component.uid
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        if not self.filepath:
            return {'CANCELLED'}
        component = active(context.scene)
        if self.target_uid:
            component = next((c for c in context.scene.frelled_particles.components if c.uid == self.target_uid), None)
            if component is None:
                self.report({'WARNING'}, 'The selected component was removed.')
                return {'CANCELLED'}
        if component is None:
            bpy.ops.frelled.particle_add()
            component = active(context.scene)
        if not component.filepath and component.name.startswith('Component '):
            component.name = Path(self.filepath).stem
        path = str(Path(bpy.path.abspath(self.filepath)).resolve())
        context.scene.frelled_particles.source_directory = str(Path(path).parent) + os.sep
        particle_runtime.busy = True
        try:
            component.filepath = path
        finally:
            particle_runtime.busy = False
        if self.options.is_invoke and not bpy.app.background:
            from . import particle_jobs
            particle_jobs.start(component, reset_columns=True,
                                frame=not context.scene.get('frelled_dataset'))
            return {'FINISHED'}
        if not particle_runtime.load(component, reset_columns=True):
            self.report({'ERROR'}, component.status)
            return {'CANCELLED'}
        if not context.scene.get('frelled_dataset'):
            frame_component(context.scene, component)
        self.report({'INFO'}, f'Loaded {component.particle_count:,} {"SPH" if component.mode == "SPH" else "N-body"} particles')
        return {'FINISHED'}


def frame_component(scene, component):
    import numpy as np
    from mathutils import Vector
    entry = particle_runtime.entries.get(particle_runtime.key(component))
    if not entry or 'data' not in entry:
        return
    points = entry['data'][:, :3]
    centre = (points.min(axis=0) + points.max(axis=0)) / 2
    extent = max(float(np.ptp(points, axis=0).max()), 1.)
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces.active.region_3d.view_location = Vector(centre)
                    area.spaces.active.region_3d.view_distance = extent * 1.75


class FRELLED_OT_particle_reload(bpy.types.Operator):
    bl_idname = 'frelled.particle_reload'
    bl_label = 'Reload particle source'
    bl_description = 'Read the source and discover its frames again after changing the file or animation settings.'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        component = active(context.scene) if context.scene else None
        return bool(component and component.filepath)

    def execute(self, context):
        component = active(context.scene)
        if particle_runtime.request_load(component):
            return {'FINISHED'}
        self.report({'ERROR'}, component.status)
        return {'CANCELLED'}


class FRELLED_OT_particle_cancel(bpy.types.Operator):
    bl_idname = 'frelled.particle_cancel'
    bl_label = 'Cancel particle loading'
    bl_description = 'Cancel loading the source file and remove this particle component.'
    bl_options = {'UNDO'}

    def execute(self, context):
        from . import particle_jobs
        particle_jobs.cancel(remove_component=True)
        return {'FINISHED'}


class FRELLED_UL_particles(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, 'visible', text='', emboss=False,
                 icon='RADIOBUT_ON' if item.visible else 'RADIOBUT_OFF')
        row.prop(item, 'name', text='', emboss=False)
        row.prop(item, 'vector_enabled', text='', emboss=False,
                 icon='RADIOBUT_ON' if item.vector_enabled else 'RADIOBUT_OFF')


class FRELLED_PT_particles(ViewerPanel, bpy.types.Panel):
    bl_label = 'Particle display'
    bl_order = 1
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        settings = context.scene.frelled_particles
        component = active(context.scene)
        from . import panel_help, particle_jobs
        heading = layout.row()
        loading = particle_jobs.active is not None or particle_runtime.busy
        heading.label(text='Loading particles...' if loading else (
            f'{component.particle_count:,} particles' if component and component.loaded else 'Particle components'), icon='INFO')
        if particle_jobs.active is not None:
            heading.operator('frelled.particle_cancel', text='Cancel')
        precision = heading.row()
        precision.alignment = 'RIGHT'
        precision.prop(settings, 'high_precision', toggle=True)
        panel_help.button(precision, 'particles')
        row = layout.row()
        # Native UIList appends its own "Select List Item" hint after this text.
        row.template_list('FRELLED_UL_particles', '', settings, 'components', settings, 'index',
                          item_dyntip_propname='tooltip',
                          rows=max(1, min(4, len(settings.components))))
        buttons = row.column(align=True)
        buttons.operator('frelled.particle_add', text='', icon='ADD')
        buttons.operator('frelled.particle_remove', text='', icon='REMOVE')
        if component:
            box = layout.box()
            methods = box.split(factor=.5)
            methods.row(align=True).prop(component, 'mode', expand=True)
            method = methods.row(align=True)
            method.enabled = component.mode == 'NBODY'
            method.prop(component, 'display_method' if component.mode == 'NBODY' else 'sph_display_method', expand=True)
            for value, source, label, log in (
                    ('opacity' if component.opacity_source == 'CUSTOM' else 'opacity_multiplier',
                     'opacity_source', 'Opacity', 'opacity_log'),
                    ('colour' if component.colour_source == 'CUSTOM' else 'colour_scheme',
                     'colour_source', 'Colour', 'colour_log'),
                    ('size' if component.size_source == 'CUSTOM' else 'size_multiplier',
                     'size_source', 'Size', None)):
                row = box.split(factor=.78, align=True) if log else box.row(align=True)
                controls = row.split(factor=.6 if log else .52, align=True)
                fixed = controls.row(align=True)
                if source == 'opacity_source':
                    fixed.label(text=label)
                    fixed.prop(component, value, text='', slider=True)
                else:
                    fixed.prop(component, value, text=label)
                controls.prop(component, source, text='')
                if log:
                    toggle = row.row(align=True)
                    toggle.enabled = (getattr(component, source) != 'CUSTOM' and
                        not (source == 'colour_source' and component.enable_display_controls and
                             not component.display_independent_colours))
                    toggle.prop(component, log, text='Log')
            if component.vector_enabled:
                vectors = box.box()
                vectors.label(text='Vectors')
                region_vectors.draw_appearance(vectors, component.vector_settings)
                if component.vector_status:
                    wrapped_label(vectors, context, component.vector_status)
            if component.status:
                wrapped_label(box, context, component.status)
            box = layout.box()
            animation = box.row(align=True)
            animation.prop(component, 'animation_source', expand=True)
            if component.animation_source == 'SINGLE':
                frames = box.row(align=True)
                frames.prop(component, 'particles_per_frame')
                frames.prop(component, 'start_frame')
                frames.prop(component, 'end_frame')
                if component.start_frame > component.end_frame and component.end_frame:
                    wrapped_label(box, context, '"End" must be at least "Start".')
                elif not component.loaded and (not component.start_frame or not component.end_frame):
                    wrapped_label(box, context, 'Set both frame numbers to change the timeline.')
            else:
                frames = animation.row(align=True)
                frames.enabled = False
                frames.prop(component, 'sequence_start')
                frames.prop(component, 'sequence_end')
        else:
            wrapped_label(layout, context, 'Add a component or choose a source file.')
        layout.separator(factor=.5)
        row = layout.row(align=True)
        if component:
            row.prop(component, 'filepath', text='', placeholder='Particle source file')
        row.operator('frelled.particle_source', text='' if component else 'Choose source file', icon='FILE_FOLDER')
        if component:
            row.operator('frelled.particle_reload', text='', icon='FILE_REFRESH')
            row = layout.row(align=True)
            tracking = row.row(align=True)
            tracking.enabled = component.loaded or component.track
            tracking.prop(component, 'track', text='Track', toggle=True)
            row.prop(component, 'enable_display_controls', toggle=True)


def draw_display_controls(layout, context, component):
    """The existing panel edits the selected particle's saved transfers."""
    from . import jobs, modes, panel_help, ui
    layout.enabled = not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
    row = layout.row()
    row.label(text='Particle component: ' + component.name)
    panel_help.button(row, 'loading')
    row = layout.row()
    row.enabled = component.colour_source != 'CUSTOM'
    row.prop(component, 'colour_scheme')
    row = layout.row(align=True)
    row.enabled = False
    for label, prop in (('Colour picker', 'base_colour'), ('Clip alpha', 'clip_alpha'), ('Opacity', 'opacity')):
        col = row.column(align=True)
        col.label(text=label)
        col.prop(context.scene.frelled, prop, text='')
    row = layout.split(factor=.5)
    for prefix, title, source, log in (('live', 'Opacity', 'opacity_source', 'opacity_log'),
                                        ('colour', 'Colour', 'colour_source', 'colour_log')):
        col = row.column(align=True)
        linked_colour = (prefix == 'live' and component.opacity_source == 'CUSTOM' and
                         not component.display_independent_colours and component.colour_source != 'CUSTOM')
        enabled = (component.loaded and (getattr(component, source) != 'CUSTOM' or linked_colour) and
                   (prefix == 'live' or component.display_independent_colours))
        heading = col.row()
        heading.enabled = enabled
        heading.label(text='Colour (linked)' if linked_colour or (prefix == 'colour' and not component.display_independent_colours) else title)
        options = col.row(align=True)
        if prefix == 'colour':
            options.prop(component, 'display_independent_colours')
        toggle = options.row(align=True)
        toggle.enabled = enabled
        toggle.prop(component, log, text='Log')
        pair = col.row(align=True)
        pair.enabled = enabled
        for suffix, label in (('low', 'Min'), ('high', 'Max')):
            field = pair.column(align=True)
            field.label(text=label)
            key = f'display_{prefix}_{suffix}'
            if key in component:
                # A blank label suppresses the internal-property tooltip heading.
                field.prop(component, '["' + key + '"]', text=' ', slider=True)
            else:
                ui.placeholder(field, '', 'Select a data column')
    row = layout.split(factor=.5)
    shading = row.split(factor=.34, align=True)
    shading.label(text='Shading:')
    shading.operator_menu_enum('frelled.shading', 'mode', text=dict((item[0], item[1]) for item in ui.SHADING_ITEMS)[context.space_data.shading.type])
    visibility = row.row(align=True)
    visibility.enabled = False
    visibility.prop(context.scene.frelled, 'show_fits')
    visibility.prop(context.scene.frelled, 'region_clip')


CLASSES = (FRELLED_ParticleColumn, FRELLED_ParticleVectors, FRELLED_ParticleComponent, FRELLED_ParticleSettings,
           FRELLED_OT_particle_add, FRELLED_OT_particle_remove, FRELLED_OT_particle_source, FRELLED_OT_particle_reload, FRELLED_OT_particle_cancel,
           FRELLED_UL_particles, FRELLED_PT_particles)


def register():
    bpy.types.Scene.frelled_particles = PointerProperty(type=FRELLED_ParticleSettings)
    particle_runtime.register()


def unregister():
    particle_runtime.unregister()
    del bpy.types.Scene.frelled_particles
