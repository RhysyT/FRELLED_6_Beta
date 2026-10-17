"""Compact display/import panels and saved viewer settings."""
import json
import bpy
import blf
from bpy.props import StringProperty, FloatProperty, BoolProperty, FloatVectorProperty, EnumProperty, IntProperty
from bpy_extras.io_utils import ImportHelper
from . import geometry, jobs, palettes, modes, progress, spectral


def stretch_changed(self, context):
    import math
    if not math.isfinite(self.spectral_stretch):
        self['spectral_stretch'] = self.get('frelled_valid_stretch', 1.)
    self['frelled_valid_stretch'] = self.spectral_stretch
    if context.scene:
        spectral.apply(context.scene)


def appearance_changed(self, context):
    if context.scene:
        from . import runtime
        runtime.request_appearance(context.scene)


def visibility_changed(self, context):
    if context.scene:
        scene = context.scene
        geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative', False)))


def independence_changed(self, context):
    if modes.updating:
        return
    if self.independent_colours and not self.colours_initialized:
        modes.updating = True
        try:
            self['colour_low'] = self.get('live_low', self.data_min)
            self['colour_high'] = self.get('live_high', self.data_max)
            self.colour_log = self.log_scale
            self.colours_initialized = True
        finally:
            modes.updating = False
    appearance_changed(self, context)


def wrapped_label(layout, context, text):
    # Measure proportional text rather than estimating a fixed character width.
    scale = context.preferences.system.ui_scale
    blf.size(0, context.preferences.ui_styles[0].widget.points * scale)
    width = max(80, context.region.width - 50 * scale)
    column = layout.column(align=True)
    line = ''
    for word in text.split():
        candidate = f'{line} {word}' if line else word
        if line and blf.dimensions(0, candidate)[0] > width:
            column.label(text=line)
            line = word
        else:
            line = candidate
    if line:
        column.label(text=line)


class FRELLED_Settings(bpy.types.PropertyGroup):
    spectral_stretch: FloatProperty(name='Spectral stretch', default=1, min=0, soft_min=0, soft_max=10,
        update=stretch_changed, description='Scale the spectral axis about the origin; 1 restores its original size')
    velocity_enabled: BoolProperty(name='Enable', default=False, update=appearance_changed,
        description='Colour the data by original spectral channel, independent of stretching')
    velocity_scheme: EnumProperty(name='Velocity palette', default='jet', update=appearance_changed,
        items=[(key, 'Basic rainbow' if key == 'jet' else label, 'Change the channel colour scheme', number)
               for key, label, description, number in palettes.ITEMS])
    filepath: StringProperty(name='', description='Select the FITS file to view. Use "Load data" to actually load the file')
    log_scale: BoolProperty(name='Log opacity', default=False, update=appearance_changed,
                            description='Change linear/logarithmic display live within the exported range; the log offset stays fixed')
    independent_colours: BoolProperty(name='Independent colours', default=False, update=independence_changed,
                                      description='Use a separate range and linear/log choice for colours')
    colours_initialized: BoolProperty(default=False, options={'HIDDEN'})
    colour_log: BoolProperty(name='Log colours', default=False, update=appearance_changed)
    export_xy: BoolProperty(name='XY', default=True)
    export_xz: BoolProperty(name='XZ', default=True)
    export_zy: BoolProperty(name='ZY', default=True)
    import_xy: BoolProperty(name='XY', default=True)
    import_xz: BoolProperty(name='XZ', default=True)
    import_zy: BoolProperty(name='ZY', default=True)
    sparse_factor: IntProperty(name='Sparse factor', default=0, min=0,
        description=('Control how much of the data to display.\n'
                     '"0" means display every slice.\n'
                     '"1" means to balance the number of slices to approximately equal the number in the shortest projection.\n'
                     'Higher values multiply all calculated strides by this factor.'))
    show_fits: BoolProperty(name='Show FITS', default=True,
        description='Show or hide the FITS data in the viewport and renders', update=visibility_changed)
    lower_cut: FloatProperty(name='Lower', default=50, min=0, max=100, precision=0,
                             description='Lowest percentile used by "Get data levels"')
    upper_cut: FloatProperty(name='Upper', default=95, min=0, max=100, precision=0,
                             description='Highest percentile used by "Get data levels"')
    data_min: FloatProperty(name='', default=0, precision=6, description='Lowest data value: below this the data will typically be black and transparent')
    data_max: FloatProperty(name='', default=100, precision=6, description='Highest data value: above this the data will reach the maximum colour and opacity values (e.g. white and opaque)')
    scheme: EnumProperty(name='Colour scheme', default='GREY', update=appearance_changed,
                         description='Change the data colour scheme', items=palettes.ITEMS)
    opacity: FloatProperty(name='Opacity', default=.1, min=0, max=1, precision=3, update=appearance_changed,
                           description='Maximum opacity level of the data (0 = transparent, 1 = opaque)')
    clip_alpha: FloatProperty(name='Clip Alpha', default=0, min=0, max=1, precision=3, update=appearance_changed,
                              description='Hide all values below this opacity level')
    base_colour: FloatVectorProperty(name='Base colour', subtype='COLOR', size=3, default=(1,1,1),
                                     min=0, max=1, update=appearance_changed,
                                     description='Base colour of the data')
    brightness: FloatProperty(name='Brightness', default=0, min=-1, max=1, precision=3,
                              update=appearance_changed, description='Adjust the displayed brightness of the data')
    contrast: FloatProperty(name='Contrast', default=1, min=0, max=4, precision=3,
                            update=appearance_changed, description='Adjust the displayed contrast of the data')
    affect_transparency: BoolProperty(name='Affect transparency', default=True, update=appearance_changed,
                                      description='Apply brightness and contrast to opacity as well as colour')
    status: StringProperty(default='Ready', options={'SKIP_SAVE'})


SHADING_ITEMS = (
    ('WIREFRAME', 'Wireframe', 'Very basic wireframe outline of the data'),
    ('SOLID', 'Plain surface', 'Show only plain-coloured surfaces to represent the data'),
    ('MATERIAL', 'Full data', 'Show the full data'),
    ('RENDERED', 'Fully rendered', 'Show the data using a full rendering engine, allowing for advanced lighting effects for expert users'),
)


class FRELLED_OT_shading(bpy.types.Operator):
    bl_idname = 'frelled.shading'
    bl_label = 'Viewport shading'
    mode: EnumProperty(items=SHADING_ITEMS)

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    @classmethod
    def description(cls, context, properties):
        return next(item[2] for item in SHADING_ITEMS if item[0] == properties.mode)

    def execute(self, context):
        context.space_data.shading.type = self.mode
        return {'FINISHED'}


class FRELLED_OT_stretch(bpy.types.Operator):
    bl_idname = 'frelled.stretch_cube'
    bl_label = 'Stretch to cube'
    bl_description = 'Make the spectral extent equal to the original X extent'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_dataset') and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        nz, ny, nx = modes.manifest(context.scene)['shape']
        context.scene.frelled.spectral_stretch = nx / nz
        return {'FINISHED'}


class FRELLED_OT_file(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.choose_file'
    bl_label = 'Select FITS file'
    bl_description = 'Select the FITS file to view. Use "Load data" to actually load the file'
    filename_ext = '.fits'
    filter_glob: StringProperty(default='*.fits;*.FITS;*.fit;*.FIT;*.fts;*.fits.gz', options={'HIDDEN'})

    def execute(self, context):
        context.scene.frelled.filepath = self.filepath
        return {'FINISHED'}


class FRELLED_OT_job(bpy.types.Operator):
    bl_idname = 'frelled.job'
    bl_label = 'FITS operation'
    operation: EnumProperty(items=[('levels','Get data levels',''), ('export','Load data','')])

    @classmethod
    def description(cls, context, properties):
        if properties.operation == 'levels':
            return 'Determine the data range from the Lower and Upper percentile cuts'
        return 'Load the selected FITS cube'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and jobs.active is None
                    and modes.active_build is None and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        try:
            jobs.start_job(context.scene, self.operation)
        except Exception as exc:
            progress.status(context.scene, 'Operation failed', str(exc))
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_cancel(bpy.types.Operator):
    bl_idname = 'frelled.cancel'
    bl_label = 'Cancel import'
    bl_description = 'Cancel the current operation and keep the previously displayed data'

    def execute(self, context):
        modes.cancel()
        jobs.cancel_job()
        return {'FINISHED'}


class FRELLED_OT_toggle(bpy.types.Operator):
    bl_idname = 'frelled.toggle_panel'
    bl_label = 'Toggle FITS Display'
    bl_description = 'Show or hide the FRELLED sidebar (T)'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and context.area and context.area.type == 'VIEW_3D')

    def execute(self, context):
        context.space_data.show_region_ui = not context.space_data.show_region_ui
        return {'FINISHED'}


class FRELLED_OT_mode(bpy.types.Operator):
    bl_idname = 'frelled.mode'
    bl_label = 'Switch viewing mode'
    target: EnumProperty(items=[('2D','2D','Timeline-driven opaque slices'), ('3D','3D','Transparent volume')])

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        try:
            modes.request_mode(context.scene, self.target)
        except Exception as exc:
            progress.status(context.scene, 'Operation failed', str(exc))
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_placeholder(bpy.types.Operator):
    bl_idname = 'frelled.placeholder'
    bl_label = 'Not available yet'
    tooltip: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        return properties.tooltip

    def execute(self, context):
        return {'CANCELLED'}


def placeholder(layout, text, tooltip, **kwargs):
    disabled = layout.row(align=True)
    disabled.enabled = False
    disabled.operator('frelled.placeholder', text=text, **kwargs).tooltip = tooltip


class ViewerPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Display'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))


class FRELLED_PT_main(ViewerPanel, bpy.types.Panel):
    bl_label = 'Main data controls'
    bl_order = 0

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.use_property_split = False
        row = layout.row(); row.label(text='Select FITS file to view')
        placeholder(row, '', 'Help for selecting and loading FITS data; not available in this development version', icon='QUESTION')
        row = layout.row(align=True); row.prop(p,'filepath',text=''); row.operator('frelled.choose_file',text='',icon='FILE_FOLDER')
        row = layout.row(align=True)
        for mode in ('2D', '3D'):
            row.operator('frelled.mode', text=mode, depress=modes.current(context.scene) == mode).target = mode
        split = layout.split(factor=.5)
        split.operator('frelled.job',text='Get data levels').operation='levels'
        row = split.row(align=True); row.prop(p,'lower_cut'); row.prop(p,'upper_cut')
        split = layout.split(factor=.5); split.label(text='Export data range')
        row = split.row(align=True); row.prop(p,'data_min'); row.prop(p,'data_max')
        layout.separator(factor=.5)
        split = layout.split(factor=2/3)
        row = split.row(align=True)
        placeholder(row, 'Auto import', 'Automatically choose sensible settings and load a single FITS cube in 3D; not implemented yet')
        placeholder(row, 'Quick preview', 'Load only the shortest projection to check the chosen settings; not implemented yet')
        row = split.row()
        row.separator(factor=.6)
        row.enabled = bool(jobs.selected(p, 'export') or jobs.selected(p, 'import'))
        row.operator('frelled.job',text='Load data').operation='export'
        wrapped_label(layout, context, p.status)
        if jobs.active or modes.active_build:
            layout.operator('frelled.cancel',text='Cancel')



class FRELLED_PT_loading(ViewerPanel, bpy.types.Panel):
    bl_label = 'Display controls'
    bl_order = 1

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.enabled = not bool(modes.active_build) and not bpy.app.is_job_running('RENDER')
        row = layout.row(); row.label(text='Adjust the displayed data in real time')
        placeholder(row, '', 'Help for live display adjustments; not available in this development version', icon='QUESTION')
        palette = layout.row(); palette.enabled = not p.velocity_enabled
        palette.prop(p, 'scheme')
        row = layout.row(align=True)
        for label, prop in (('Colour picker', 'base_colour'), ('Clip alpha', 'clip_alpha'), ('Opacity', 'opacity')):
            col = row.column(align=True)
            col.enabled = modes.current(context.scene) != '2D' or prop == 'base_colour'
            if prop == 'base_colour':
                col.enabled = not p.velocity_enabled
            col.label(text=label)
            col.prop(p, prop, text='')
        layout.prop(p, 'independent_colours')
        row = layout.split(factor=.5)
        for prefix, title in (('live', 'Opacity'), ('colour', 'Colour')):
            col = row.column(align=True)
            col.enabled = ((modes.current(context.scene) != '2D' or not p.independent_colours)
                           if prefix == 'live' else p.independent_colours)
            if prefix == 'colour' and modes.current(context.scene) == '3D' and p.velocity_enabled:
                col.enabled = False
            col.label(text=title)
            pair = col.row(align=True)
            for suffix, label in (('low', 'Min'), ('high', 'Max')):
                key = prefix + '_' + suffix
                if key in p:
                    pair.prop(p, '["' + key + '"]', text=label, slider=True)
                else:
                    placeholder(pair, label, 'Available after loading data')
        row = layout.row(align=True)
        opacity = row.row(align=True)
        opacity.enabled = modes.current(context.scene) != '2D' or not p.independent_colours
        opacity.prop(p, 'log_scale')
        colour = row.row(align=True)
        colour.enabled = p.independent_colours and not (p.velocity_enabled and modes.current(context.scene) == '3D')
        colour.prop(p, 'colour_log')
        row.prop(p, 'show_fits')
        row = layout.row()
        row.label(text='Shading:')
        row.operator_menu_enum('frelled.shading', 'mode', text=dict((item[0], item[1]) for item in SHADING_ITEMS)[context.space_data.shading.type])
        if modes.current(context.scene) == '2D' and context.scene.get('frelled_dataset'):
            projection = context.scene.get('frelled_projection', 'XY')
            manifest = modes.manifest(context.scene)
            frame = min(max(1, context.scene.frame_current), len(manifest['indices'][projection]))
            original = manifest['indices'][projection][frame-1] + 1
            layout.label(text=f'{projection} slice {original} (image {frame} / {len(manifest["indices"][projection])})')


class FRELLED_PT_advanced(ViewerPanel, bpy.types.Panel):
    bl_label = 'Advanced import options'
    bl_order = 2

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.label(text='Optimise the file for maximum performance')
        controls = layout.column()
        controls.enabled = not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
        split = controls.split(factor=.5)
        for kind in ('export', 'import'):
            col = split.column()
            col.label(text=kind.title() + ' projections')
            row = col.row(align=True)
            for projection in ('xy', 'xz', 'zy'):
                row.prop(p, kind + '_' + projection, toggle=True)
        controls.prop(p, 'sparse_factor')


class FRELLED_PT_display_advanced(ViewerPanel, bpy.types.Panel):
    bl_label = 'Advanced display controls'
    bl_order = 3
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.enabled = not bool(modes.active_build) and not bpy.app.is_job_running('RENDER')
        row = layout.row(align=True)
        row.enabled = not p.velocity_enabled or modes.current(context.scene) == '2D' or p.affect_transparency
        row.prop(p, 'brightness', slider=True)
        row.prop(p, 'contrast', slider=True)
        row = layout.row()
        row.enabled = modes.current(context.scene) != '2D'
        row.prop(p, 'affect_transparency')
        row = layout.row(align=True)
        row.enabled = bool(context.scene.get('frelled_dataset')) and not jobs.active
        row.prop(p, 'spectral_stretch', slider=True)
        row.operator('frelled.stretch_cube')


class FRELLED_PT_velocity(ViewerPanel, bpy.types.Panel):
    bl_label = 'Velocity colour map'
    bl_order = 4

    def draw(self, context):
        layout = self.layout
        layout.enabled = not bool(modes.active_build) and not bpy.app.is_job_running('RENDER')
        layout.label(text='Add colours based on spectral axis')
        row = layout.row(align=True)
        row.prop(context.scene.frelled, 'velocity_enabled')
        row.prop(context.scene.frelled, 'velocity_scheme', text='')



CLASSES = (FRELLED_Settings, FRELLED_OT_shading, FRELLED_OT_stretch, FRELLED_OT_file, FRELLED_OT_job, FRELLED_OT_cancel,
           FRELLED_OT_toggle, FRELLED_OT_mode, FRELLED_OT_placeholder, FRELLED_PT_main, FRELLED_PT_loading,
           FRELLED_PT_advanced, FRELLED_PT_display_advanced, FRELLED_PT_velocity)
