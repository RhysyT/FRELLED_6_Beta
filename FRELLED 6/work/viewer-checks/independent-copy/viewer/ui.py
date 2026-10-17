"""The two initial FITS Display panels and saved settings."""
import json
import bpy
from bpy.props import StringProperty, FloatProperty, BoolProperty, FloatVectorProperty, EnumProperty
from bpy_extras.io_utils import ImportHelper
from . import geometry, jobs


def appearance_changed(self, context):
    if context.scene:
        geometry.set_appearance(context.scene)


class FRELLED_Settings(bpy.types.PropertyGroup):
    filepath: StringProperty(name='', description='Select a FITS cube')
    log_scale: BoolProperty(name='Log scale', default=False, description='Apply logarithmic scaling on Load data; nonpositive lower bounds use the legacy offset')
    lower_cut: FloatProperty(name='Lower', default=50, min=0, max=100, precision=0)
    upper_cut: FloatProperty(name='Upper', default=95, min=0, max=100, precision=0)
    data_min: FloatProperty(name='', default=0, precision=6, description='Minimum data value; applied on Load data')
    data_max: FloatProperty(name='', default=100, precision=6, description='Maximum data value; applied on Load data')
    scheme: EnumProperty(name='', default='GREY', items=[('GREY', 'Grey', 'Greyscale; other schemes are deferred')])
    opacity: FloatProperty(name='Opacity', default=.1, min=0, max=1, precision=3, update=appearance_changed,
                           description='Maximum slice opacity before multiplication by the texture')
    clip_alpha: FloatProperty(name='Clip Alpha', default=0, min=0, max=1, precision=3, update=appearance_changed,
                              description='Make texture-scaled opacity below this threshold transparent')
    base_colour: FloatVectorProperty(name='Base colour', subtype='COLOR', size=3, default=(1,1,1),
                                     min=0, max=1, update=appearance_changed)
    brightness: FloatProperty(name='Brightness', default=0, min=-1, max=1, precision=3,
                              update=appearance_changed, description='Live brightness offset; zero is neutral')
    contrast: FloatProperty(name='Contrast', default=1, min=0, max=4, precision=3,
                            update=appearance_changed, description='Live contrast around mid-grey; one is neutral')
    affect_transparency: BoolProperty(name='Affect transparency', default=True, update=appearance_changed,
                                      description='Apply brightness and contrast to opacity as well as colour')
    status: StringProperty(default='Choose a FITS cube, set its range, then Load data.', options={'SKIP_SAVE'})


class FRELLED_OT_file(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.choose_file'
    bl_label = 'Select FITS file'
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
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and jobs.active is None)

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

    def execute(self, context):
        jobs.cancel_job()
        return {'FINISHED'}


class FRELLED_OT_toggle(bpy.types.Operator):
    bl_idname = 'frelled.toggle_panel'
    bl_label = 'Toggle FITS Display'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and context.area and context.area.type == 'VIEW_3D')

    def execute(self, context):
        context.space_data.show_region_ui = not context.space_data.show_region_ui
        return {'FINISHED'}


class ViewerPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Display'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))


class FRELLED_PT_main(ViewerPanel, bpy.types.Panel):
    bl_label = 'Main display settings'
    bl_order = 0

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.use_property_split = False
        row = layout.row(); row.label(text='Select FITS file to view')
        help_row = row.row(); help_row.enabled = False; help_row.label(text='', icon='QUESTION')
        row = layout.row(align=True); row.prop(p,'filepath',text=''); row.operator('frelled.choose_file',text='',icon='FILE_FOLDER')
        row = layout.row(align=True)
        disabled = row.row(align=True); disabled.enabled=False
        disabled.operator('frelled.toggle_panel',text='2D',depress=False)
        disabled.operator('frelled.toggle_panel',text='3D',depress=True)
        row.prop(p,'log_scale')
        split = layout.split(factor=.5)
        split.operator('frelled.job',text='Get data levels').operation='levels'
        row = split.row(align=True); row.prop(p,'lower_cut'); row.prop(p,'upper_cut')
        split = layout.split(factor=.5); split.prop(p,'scheme',text='')
        row = split.row(align=True); row.prop(p,'data_min'); row.prop(p,'data_max')


class FRELLED_PT_loading(ViewerPanel, bpy.types.Panel):
    bl_label = 'Loading and display controls'
    bl_order = 1

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        row = layout.row(); row.label(text='Load the file and set basic display options')
        help_row = row.row(); help_row.enabled=False; help_row.label(text='',icon='QUESTION')
        split = layout.split(factor=.5)
        left = split.column(align=True); left.operator('frelled.job',text='Load data').operation='export'
        disabled = left.column(align=True); disabled.enabled=False
        disabled.operator('frelled.job',text='Auto import'); disabled.operator('frelled.job',text='Quick preview')
        right = split.column(align=True); right.prop(p,'opacity'); right.prop(p,'clip_alpha'); right.prop(p,'base_colour',text='')
        # Wrap status without introducing technical details into the main controls.
        import textwrap
        for line in textwrap.wrap(p.status, max(24, int((context.region.width-70) / 8))) or ['']:
            layout.label(text=line)
        if jobs.active:
            layout.operator('frelled.cancel',text='Cancel')
        if context.scene.get('frelled_manifest'):
            applied = json.loads(context.scene['frelled_manifest'])
            s = applied['settings']
            if (s['low'],s['high'],s['log']) != (p.data_min,p.data_max,p.log_scale):
                layout.label(text='Range/log changed: press Load data.',icon='INFO')
        controls = layout.column(align=True)
        controls.enabled = bool(context.scene.get('frelled_dataset'))
        controls.prop(p, 'brightness', slider=True)
        controls.prop(p, 'contrast', slider=True)
        controls.prop(p, 'affect_transparency')
        if 'live_low' in p:
            controls.prop(p, '["live_low"]', text='Live minimum', slider=True)
            controls.prop(p, '["live_high"]', text='Live maximum', slider=True)


CLASSES = (FRELLED_Settings, FRELLED_OT_file, FRELLED_OT_job, FRELLED_OT_cancel,
           FRELLED_OT_toggle, FRELLED_PT_main, FRELLED_PT_loading)
