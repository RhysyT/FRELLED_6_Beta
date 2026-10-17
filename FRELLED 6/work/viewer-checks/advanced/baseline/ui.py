"""The two initial FITS Display panels and saved settings."""
import json
import bpy
import blf
from bpy.props import StringProperty, FloatProperty, BoolProperty, FloatVectorProperty, EnumProperty
from bpy_extras.io_utils import ImportHelper
from . import geometry, jobs, palettes, modes


def appearance_changed(self, context):
    if context.scene:
        geometry.set_appearance(context.scene)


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
    filepath: StringProperty(name='', description='Select the FITS file to view. Use "Load data" to actually load the file')
    log_scale: BoolProperty(name='Log scale', default=False, description='Use a logarithmic colour transfer function instead of linear scaling')
    lower_cut: FloatProperty(name='Lower', default=50, min=0, max=100, precision=0,
                             description='Lowest percentile used by "Get data levels"')
    upper_cut: FloatProperty(name='Upper', default=95, min=0, max=100, precision=0,
                             description='Highest percentile used by "Get data levels"')
    data_min: FloatProperty(name='', default=0, precision=6, description='Lowest data value: below this the data will typically be black and transparent')
    data_max: FloatProperty(name='', default=100, precision=6, description='Highest data value: above this the data will reach the maximum colour and opacity values (e.g. white and opaque)')
    scheme: EnumProperty(name='Colour scheme', default='GREY', update=appearance_changed,
                         description='Change the data colours immediately without reloading images', items=palettes.ITEMS)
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
    status: StringProperty(default='Choose a FITS cube, set its range, then press "Load data"', options={'SKIP_SAVE'})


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
        split = layout.split(factor=.5)
        row = split.row(align=True)
        for mode in ('2D', '3D'):
            row.operator('frelled.mode', text=mode, depress=modes.current(context.scene) == mode).target = mode
        split.prop(p,'log_scale')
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
        row.operator('frelled.job',text='Load data').operation='export'
        guidance = 'Reload after changing export settings; 2D/3D switches reuse the loaded images'
        wrapped_label(layout, context, p.status.rstrip('. ') + '. ' + guidance)
        if jobs.active or modes.active_build:
            layout.operator('frelled.cancel',text='Cancel')
        if context.scene.get('frelled_manifest'):
            s = json.loads(context.scene['frelled_manifest'])['settings']
            if (s['low'],s['high'],s['log']) != (p.data_min,p.data_max,p.log_scale):
                layout.label(text='Range/log changed: then press "Load data"',icon='INFO')


class FRELLED_PT_loading(ViewerPanel, bpy.types.Panel):
    bl_label = 'Display controls'
    bl_order = 1

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.enabled = not bool(modes.active_build) and not bpy.app.is_job_running('RENDER')
        row = layout.row(); row.label(text='Adjust the displayed data in real time')
        placeholder(row, '', 'Help for live display adjustments; not available in this development version', icon='QUESTION')
        layout.prop(p, 'scheme')
        row = layout.row(align=True)
        for label, prop in (('Colour picker', 'base_colour'), ('Clip alpha', 'clip_alpha'), ('Opacity', 'opacity')):
            col = row.column(align=True)
            col.enabled = modes.current(context.scene) != '2D' or prop == 'base_colour'
            col.label(text=label)
            col.prop(p, prop, text='')
        controls = layout.column()
        controls.enabled = bool(context.scene.get('frelled_dataset'))
        row = controls.row(align=True)
        for label, prop in (('Brightness', 'brightness'), ('Contrast', 'contrast'),
                            ('Data min', '["live_low"]'), ('Data max', '["live_high"]')):
            col = row.column(align=True)
            col.label(text=label)
            if not prop.startswith('[') or 'live_low' in p:
                col.prop(p, prop, text='', slider=True)
            else:
                placeholder(col, '\u2014', geometry.live_range_description(
                    'Minimum' if prop == '["live_low"]' else 'Maximum', modes.current(context.scene)))
        alpha_row = controls.row()
        alpha_row.enabled = modes.current(context.scene) != '2D'
        alpha_row.prop(p, 'affect_transparency')
        if modes.current(context.scene) == '2D' and context.scene.get('frelled_dataset'):
            layout.label(text=f"{context.scene.get('frelled_projection', 'XY')} slice: {context.scene.frame_current} / {context.scene.frame_end}")


CLASSES = (FRELLED_Settings, FRELLED_OT_file, FRELLED_OT_job, FRELLED_OT_cancel,
           FRELLED_OT_toggle, FRELLED_OT_mode, FRELLED_OT_placeholder, FRELLED_PT_main, FRELLED_PT_loading)
