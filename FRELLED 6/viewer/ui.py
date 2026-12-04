"""Compact display/import panels and saved viewer settings."""
import json
import bpy
import blf
from bpy.props import StringProperty, FloatProperty, BoolProperty, FloatVectorProperty, EnumProperty, IntProperty, CollectionProperty
from bpy_extras.io_utils import ImportHelper
from . import geometry, jobs, palettes, modes, progress, spectral, volumes, components, analysis, axes, operations
from .encoding_controls import EeveeConfirmation
from . import projection_gpu, auto_data_levels

_sparse_limits = {}
_clip_alpha_ui = {}
CLIP_ALPHA_DESCRIPTION = 'Hide data and isosurfaces below this opacity level'


def sync_clip_alpha(scene, notify=True):
    """Use an ID-property number field for a per-scene mouse range."""
    props = scene.frelled
    signature = (float(props.opacity), float(props.clip_alpha))
    previous = _clip_alpha_ui.get(scene.as_pointer())
    if previous == signature and 'clip_alpha' in props:
        return
    _clip_alpha_ui[scene.as_pointer()] = signature
    if 'clip_alpha' not in props:
        props['clip_alpha'] = signature[1]
    props.id_properties_ui('clip_alpha').update(min=0., max=1., soft_min=0.,
        soft_max=signature[0], step=max(1e-6, signature[0]), precision=3,
        description=CLIP_ALPHA_DESCRIPTION)
    # Bracket-path UI edits share the canonical value but bypass its RNA update.
    if notify and previous is not None and previous[1] != signature[1]:
        from . import runtime, isosurfaces
        runtime.request_appearance(scene)
        isosurfaces.clip_changed(scene)


def opacity_changed(self, context):
    sync_clip_alpha(self.id_data, notify=False)
    appearance_changed(self, context)


def sparse_limit(props):
    """Bound sampling by the selected display file, including before loading it."""
    from pathlib import Path
    from . import coordinates
    try:
        path = Path(bpy.path.abspath(props.filepath)).resolve()
        stat = path.stat()
        identity = (str(path), stat.st_size, stat.st_mtime_ns)
        if identity not in _sparse_limits:
            _, meta, _ = coordinates.read_header(path, use_edits=False)
            _sparse_limits.clear()
            _sparse_limits[identity] = max(meta['shape'])
        return _sparse_limits[identity]
    except (OSError, ValueError):
        # Packed projects can still display a cube whose FITS source is offline.
        scene = props.id_data
        if scene.get('frelled_manifest'):
            return max(modes.manifest(scene)['shape'])
        return 0


def sparse_get(props):
    return min(max(0, props.get('sparse_factor', 0)), sparse_limit(props))


def sparse_set(props, value):
    props['sparse_factor'] = min(max(0, value), sparse_limit(props))


def volume_selected(self, context):
    if context.scene:volumes.select(context.scene,self.volume_index)


def region_clip_changed(self, context):
    if context.scene:
        from . import figure_preview, regions
        if self.region_clip:
            selected = regions.selected(context)
            active = context.view_layer.objects.active
            if len(selected) == 1 and selected[0] == active:
                regions.display(active, 'WIRE')
        figure_preview.resume(context.scene)


def volume_visible(self, context):
    volumes.visibility(self.id_data,self.volume_id,self.visible)


def volume_renamed(self,context):
    if volumes.updating or not context.scene:return
    for item in volumes.entries(context.scene):
        if item['id']==self.volume_id:
            item['name']=self.name
            volumes.write(context.scene,volumes.entries(context.scene))
            break


class FRELLED_VolumeRow(bpy.types.PropertyGroup):
    name: StringProperty(update=volume_renamed,description='Volume name; select its row to edit its display settings')
    volume_id: StringProperty()
    visible: BoolProperty(default=True,update=volume_visible,description='Show this volume, keeping its display settings')


def stretch_changed(self, context):
    import math
    if not math.isfinite(self.spectral_stretch):
        self['spectral_stretch'] = self.get('frelled_valid_stretch', 1.)
    self['frelled_valid_stretch'] = self.spectral_stretch
    if context.scene:
        from . import regions
        regions.apply_stretch(context.scene)
        from . import map_layers
        map_layers.apply_stretch(context.scene)
        from . import region_axes
        region_axes.update(context.scene)
        from . import surveys
        surveys.update(context.scene)
        from . import maps
        maps.update(context.scene)
        from . import flux_contours
        flux_contours.update(context.scene)
        from . import renzograms
        renzograms.update(context.scene)
        from . import isosurfaces
        isosurfaces.update(context.scene)
        from . import segmentation
        segmentation.update(context.scene)
        from . import query_markers
        query_markers.update_all(context.scene)
        from . import spectrum_ui
        spectrum_ui.update_markers(context.scene)
        spectral.apply(context.scene)
        from . import particle_runtime
        particle_runtime.update_scene(context.scene)
        from . import vector_runtime
        vector_runtime.update(context.scene)
        analysis.axes.update(context.scene)
        from . import navigation
        navigation.lock_cursor_to_slice(context.scene)
        regions.update_visibility(context.scene)


def appearance_changed(self, context):
    if context.scene:
        from . import runtime
        runtime.request_appearance(context.scene)


def intensity_changed(self,context):
    from . import direct_gpu
    direct_gpu.intensity_changed(self,context)


def clip_alpha_changed(self, context):
    appearance_changed(self, context)
    if context.scene:
        from . import isosurfaces
        isosurfaces.clip_changed(context.scene)
        sync_clip_alpha(context.scene, notify=False)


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


def wrapped_label(layout, context, text, margin=50):
    # Measure proportional text rather than estimating a fixed character width.
    scale = context.preferences.system.ui_scale
    blf.size(0, context.preferences.ui_styles[0].widget.points * scale)
    width = max(80, context.region.width - margin * scale)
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


def height_changed(self, context):
    if context.scene and not modes.updating:
        modes.sync_slice(context.scene)


def request_velocity(props, value):
    if value and not props.velocity_enabled and not modes.updating and props.id_data.frelled_encoding.renderer == 'GPU':
        bpy.ops.frelled.gpu_setting('INVOKE_DEFAULT', setting='velocity_enabled')
    else:
        props.velocity_enabled = value


class FRELLED_Settings(bpy.types.PropertyGroup):
    blink_mode: BoolProperty(name='Blink mode', default=False, update=volumes.blink_changed,
        description='Only show one volume at a time. Overlaying multiple regions requires Eevee.')
    height_enabled: BoolProperty(name='Generate / enable', default=False, update=height_changed,
        description='Displace the 2D slice using the original FITS values; disable to restore a four-vertex plane')
    height_function: EnumProperty(name='Height mapping', default='LINEAR', update=height_changed,
        items=[('LINEAR', 'Linear', 'Data divided by the slice noise estimate'),
               ('LOG', 'Logarithmic', 'Signed log(1 + absolute noise-scaled data)'),
               ('SQRT', 'Square root', 'Signed square root of absolute noise-scaled data')])
    height_scale: FloatProperty(name='Scale factor', default=1, soft_min=0, soft_max=10,
        update=height_changed, description='Multiply the height displacement; negative values invert the surface')
    height_lock: BoolProperty(name='Lock projection', default=False,
        description='Keep the current 2D projection while rotating the view')
    height_limit: BoolProperty(name='Apply', default=True, update=height_changed,
        description='Restrict this component using the specified limit.')
    height_vertices: IntProperty(name='Vertices', default=1000000, min=4, soft_min=1000, soft_max=10000000,
        update=height_changed, description='Restrict the number of vertices in the heightfield, giving reduced resolution when the pixel number exceeds this value.')
    additional_filepath: StringProperty(name='', update=analysis.extra_display_changed,
        description='Full path to the additional FITS file to load.')
    volume_items: CollectionProperty(type=FRELLED_VolumeRow)
    volume_index: IntProperty(default=0,min=0,update=volume_selected)
    spectral_stretch: FloatProperty(name='Spectral stretch', default=1, min=0, soft_min=0, soft_max=10,
        update=stretch_changed, description='Scale the spectral axis about the origin; 1 restores its original size')
    velocity_enabled: BoolProperty(name='Enable', default=False, update=appearance_changed,
        description='Colour the data by original spectral channel, independent of stretching')
    velocity_ui: BoolProperty(name='Enable', get=lambda props: props.velocity_enabled, set=request_velocity,
        description='Colour the data by original spectral channel, independent of stretching', options={'SKIP_SAVE'})
    velocity_scheme: EnumProperty(name='Velocity palette', default='jet', update=appearance_changed,
        items=[(key, 'Basic rainbow' if key == 'jet' else label, 'Change the channel colour scheme', number)
               for key, label, description, number in palettes.ITEMS])
    filepath: StringProperty(name='', update=analysis.display_changed,
        description='Select the FITS file to view. Use "Load data" to actually load the file')
    log_scale: BoolProperty(name='Log opacity', default=False, update=appearance_changed,
                            description='Change linear/logarithmic display within the exported range; the log offset follows the lower display endpoint')
    independent_colours: BoolProperty(name='Different', default=False, update=independence_changed,
                                      description='Use a separate range and linear/log choice for colours')
    colours_initialized: BoolProperty(default=False, options={'HIDDEN'})
    colour_log: BoolProperty(name='Log colours', default=False, update=appearance_changed)
    export_xy: BoolProperty(name='XY', default=True)
    export_xz: BoolProperty(name='XZ', default=True)
    export_zy: BoolProperty(name='ZY', default=True)
    import_xy: BoolProperty(name='XY', default=True)
    import_xz: BoolProperty(name='XZ', default=True)
    import_zy: BoolProperty(name='ZY', default=True)
    sparse_factor: IntProperty(name='Sparse factor', default=0, min=0, get=sparse_get, set=sparse_set,
        description=('Control how much of the data to display.\n'
                     '"0" means display every slice.\n'
                     '"1" means to balance the number of slices to approximately equal the number in the shortest projection.\n'
                     'Higher values multiply all calculated strides by this factor.'))
    show_fits: BoolProperty(name='Show FITS', default=True,
        description='Show or hide the FITS data in the viewport and renders', update=visibility_changed)
    region_clip: BoolProperty(name='Region clip', default=False, update=region_clip_changed,
        description=('Clip the visibility to show only the data inside the single active region. '
                     'Enabling this switches the region to "Wire". Its display can be changed afterwards.'))
    lower_cut: FloatProperty(name='Lower', default=50, min=0, max=100, precision=0,
                             description='Lowest percentile used by "Get data levels"')
    upper_cut: FloatProperty(name='Upper', default=95, min=0, max=100, precision=0,
                             description='Highest percentile used by "Get data levels"')
    data_min: FloatProperty(name='', default=0, precision=6, description='Lowest data value: below this the data will typically be black and transparent')
    data_max: FloatProperty(name='', default=100, precision=6, description='Highest data value: above this the data will reach the maximum colour and opacity values (e.g. white and opaque)')
    scheme: EnumProperty(name='Colour scheme', default='GREY', update=appearance_changed,
                         description='Change the data colour scheme', items=palettes.ITEMS)
    intensity_shading: EnumProperty(name='Intensity shading',default='ACCUMULATION',items=projection_gpu.ITEMS,
        description=projection_gpu.HEADER,update=intensity_changed)
    opacity: FloatProperty(name='Opacity', default=.1, min=0, max=1, precision=3, step=1, update=opacity_changed,
                           description='Maximum opacity level of the data (0 = transparent, 1 = opaque)')
    clip_alpha: FloatProperty(name='Clip Alpha', default=0, min=0, max=1, precision=3, step=1, update=clip_alpha_changed,
                              description=CLIP_ALPHA_DESCRIPTION)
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


class FRELLED_OT_shading(EeveeConfirmation, bpy.types.Operator):
    bl_idname = 'frelled.shading'
    bl_label = 'Viewport shading'
    bl_description = 'Control how the data is shown in the 3D viewport.'
    mode: EnumProperty(items=SHADING_ITEMS)

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    @classmethod
    def description(cls, context, properties):
        return next(item[2] for item in SHADING_ITEMS if item[0] == properties.mode)

    def eevee_reason(self, context):
        if self.mode in {'SOLID', 'WIREFRAME'}:
            return 'Direct GPU needs "Full data" or "Fully rendered" viewport shading.'

    def gpu_return_reason(self, context):
        return 'shading'

    def apply(self, context):
        context.space_data.shading.type = self.mode
        if self.mode == 'SOLID':
            context.space_data.shading.color_type = 'MATERIAL'
            context.space_data.shading.light = 'STUDIO'
        if self.mode in {'MATERIAL', 'RENDERED'}:
            from . import renderer_return
            renderer_return.request(context.scene)
        return {'FINISHED'}


def stretch_shape(scene):
    """Use displayed data when present, otherwise the loaded main axes cube."""
    if scene.get('frelled_dataset'):
        return modes.manifest(scene)['shape']
    if axes.collection(scene):
        science = axes.model(scene)
        if science: return science['shape']
    return None


class FRELLED_OT_stretch(bpy.types.Operator):
    bl_idname = 'frelled.stretch_cube'
    bl_label = 'Stretch to cube'
    bl_description = 'Make the spectral extent equal to the original X extent'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and stretch_shape(context.scene) and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        context.scene.frelled.spectral_stretch = spectral.cube_factor(stretch_shape(context.scene))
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


class FRELLED_OT_add_volume(bpy.types.Operator, ImportHelper):
    bl_idname='frelled.add_volume'
    bl_label=''
    bl_description='Select a FITS file to load.'
    add_button: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    filename_ext='.fits'
    filter_glob: StringProperty(default='*.fits;*.FITS;*.fit;*.FIT;*.fts;*.fits.gz',options={'HIDDEN'})

    @classmethod
    def description(cls,context,properties):
        return 'Add an additional FITS file.' if properties.add_button else 'Select a FITS file to load.'

    @classmethod
    def poll(cls,context):
        return bool(context.scene and context.scene.get('frelled_dataset') and not jobs.active and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self,context):
        context.scene.frelled.additional_filepath=self.filepath
        return {'FINISHED'}


class FRELLED_OT_load_volume(bpy.types.Operator):
    bl_idname='frelled.load_volume'
    bl_label='Load selected file'
    bl_description='Overlay the selected FITS file using the current export range and projection settings'

    @classmethod
    def poll(cls,context):
        return FRELLED_OT_add_volume.poll(context) and bool(context.scene.frelled.additional_filepath.strip())

    def execute(self,context):
        action = 'component_reload' if components.enabled(context.scene) and volumes.multiple(context.scene) else 'add'
        try:jobs.start_job(context.scene,'export',volume_action=action,source=context.scene.frelled.additional_filepath)
        except Exception as exc:
            progress.status(context.scene,'Could not add volume',str(exc));self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_volume_list(EeveeConfirmation, bpy.types.Operator):
    bl_idname='frelled.volume_list'
    bl_label=''
    bl_description='Change the volume order.'
    action: EnumProperty(items=[('remove','Remove','Remove the selected FITS file.'),('up','Move up','Change the volume order.'),('down','Move down','Change the volume order.')])

    @classmethod
    def description(cls,context,properties):
        return 'Remove the selected FITS file.' if properties.action=='remove' else 'Change the volume order.'

    @classmethod
    def poll(cls,context):
        return bool(context.scene and context.scene.get('frelled_dataset') and not jobs.active and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def eevee_reason(self, context):
        scene = context.scene
        if self.action == 'remove' and len(volumes.entries(scene)) == 2:
            remaining = next(v for v in volumes.entries(scene) if v != volumes.active(scene))
            if remaining['banks']['3D'].get('velocity_enabled'):
                return 'The remaining volume uses velocity colouring, which requires Eevee.'

    def apply(self,context):
        try:volumes.structural(context.scene,self.action)
        except Exception as exc:
            progress.status(context.scene,'Could not change volumes',str(exc));self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_UL_volumes(bpy.types.UIList):
    def draw_item(self,context,layout,data,item,icon,active_data,active_propname,index):
        layout.prop(item,'name',text='',icon='FILE_VOLUME',emboss=False)
        layout.prop(item,'visible',text='',icon='HIDE_OFF' if item.visible else 'HIDE_ON',emboss=False)


class FRELLED_OT_components(bpy.types.Operator):
    bl_idname='frelled.components'
    bl_label=''
    enabled: BoolProperty()

    @classmethod
    def description(cls,context,properties):
        return ('Set the opacity with one FITS file and the colour using another (requires Eevee).' if properties.enabled else
                'Display multiple FITS files as fully independent volumes')

    @classmethod
    def poll(cls,context):
        return bool(context.scene and modes.current(context.scene)=='3D' and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self,context):
        if self.enabled and context.scene.frelled_encoding.renderer == 'GPU':
            self.report({'WARNING'}, 'Multi component requires Eevee.')
            return {'CANCELLED'}
        if self.enabled == components.enabled(context.scene):return {'FINISHED'}
        try:volumes.structural(context.scene,'component',component=self.enabled)
        except Exception as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_job(bpy.types.Operator):
    bl_idname = 'frelled.job'
    bl_label = 'FITS operation'
    operation: EnumProperty(items=[('levels','Get data levels',''), ('export','Manual load',''),
                                  ('auto','Load data',''), ('preview','Quick preview','')])

    @classmethod
    def description(cls, context, properties):
        if properties.operation == 'levels':
            return 'Determine the data range from the Lower and Upper percentile cuts'
        if properties.operation == 'auto':
            return ('Load the data using recommended automatic settings. '
                    'Usually gives better results when run in 3D mode.')
        if properties.operation == 'preview':
            return ('In "2D", load the central slice of the projection facing the view. '
                    'In "3D", load the shortest projection. Use the current display settings.')
        return 'Load the data using the selected export and display settings'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and jobs.active is None
                    and modes.active_build is None and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        return self.run(context)

    @operations.blocking('Finding data levels...', when=lambda self, context: self.operation == 'levels')
    def run(self, context):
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


class FRELLED_OT_toggle_navigation(bpy.types.Operator):
    bl_idname = 'frelled.toggle_navigation'
    bl_label = 'Toggle Navigation'
    bl_description = 'Show or hide "Coordinate configuration" and "Navigation" (N)'

    @classmethod
    def poll(cls, context):
        return FRELLED_OT_toggle.poll(context)

    def execute(self, context):
        context.space_data.show_region_toolbar = not context.space_data.show_region_toolbar
        return {'FINISHED'}


class FRELLED_OT_mode(bpy.types.Operator):
    bl_idname = 'frelled.mode'
    bl_label = 'Switch viewing mode'
    target: EnumProperty(items=[('2D','2D','Timeline-driven slices, with overlays for multiple volumes'), ('3D','3D','Transparent volumes')])

    @classmethod
    def description(cls, context, properties):
        return ('Display individual data slices' if properties.target == '2D'
                else 'Display data volumetrically')

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        try:
            previous_renderer = context.scene.frelled_encoding.renderer
            modes.request_mode(context.scene, self.target)
            if context.scene.frelled_encoding.renderer != previous_renderer:
                from .renderer_transition import guard
                guard(context)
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
        from . import panel_help
        panel_help.button(row, 'main')
        row = layout.row(align=True); row.prop(p,'filepath',text='',placeholder='Choose a FITS file to display'); row.operator('frelled.choose_file',text='',icon='FILE_FOLDER')
        row = layout.row(align=True)
        for mode in ('2D', '3D'):
            row.operator('frelled.mode', text=mode, depress=modes.current(context.scene) == mode).target = mode
        split = layout.split(factor=.5)
        split.operator('frelled.job',text='Get data levels').operation='levels'
        row = split.row(align=True); row.prop(p,'lower_cut'); row.prop(p,'upper_cut')
        split = layout.split(factor=.5); split.label(text='Manual data range')
        row = split.row(align=True); row.prop(p,'data_min'); row.prop(p,'data_max')
        layout.separator(factor=.5)
        narrow = context.region.width / max(context.preferences.system.ui_scale, .1) < 340
        split = layout.row() if narrow else layout.split(factor=2/3)
        row = split.row(align=True)
        row.operator('frelled.job',text='Manual load').operation='export'
        row.operator('frelled.job',text='Quick preview').operation='preview'
        row = layout.row() if narrow else split.row()
        if not narrow:
            row.separator(factor=.6)
        row.operator('frelled.job',text='Load data').operation='auto'
        wrapped_label(layout, context, p.status)
        if jobs.active or modes.active_build:
            layout.operator('frelled.cancel',text='Cancel')



class FRELLED_PT_volumes(ViewerPanel,bpy.types.Panel):
    bl_label='Multi-volume display'
    bl_order=2
    bl_options={'DEFAULT_CLOSED'}

    def draw(self,context):
        layout=self.layout;p=context.scene.frelled
        layout.enabled=not (jobs.active or modes.active_build or bpy.app.is_job_running('RENDER'))
        heading=layout.row()
        wrapped_label(heading.column(),context,'Add and manage additional FITS files for multi-volume display')
        from . import panel_help
        panel_help.button(heading, 'volumes')
        if modes.current(context.scene)=='3D':
            toggle=layout.row(align=True)
            component=toggle.row(align=True);component.enabled=len(p.volume_items)<=2 and context.scene.frelled_encoding.renderer!='GPU'
            component.operator('frelled.components',text='Multi component',depress=components.enabled(context.scene)).enabled=True
            toggle.operator('frelled.components',text='Multi volume',depress=not components.enabled(context.scene)).enabled=False
        row=layout.row()
        row.template_list('FRELLED_UL_volumes','',p,'volume_items',p,'volume_index',rows=max(1,min(4,len(p.volume_items))))
        buttons=row.column(align=True)
        add=buttons.row();add.enabled=not (components.enabled(context.scene) and len(p.volume_items)>=2)
        add.operator('frelled.add_volume',text='',icon='ADD').add_button=True
        remove=buttons.row();remove.enabled=bool(p.volume_items)
        remove.operator('frelled.volume_list',text='',icon='REMOVE').action='remove'
        buttons.separator()
        buttons.operator('frelled.volume_list',text='',icon='TRIA_UP').action='up'
        buttons.operator('frelled.volume_list',text='',icon='TRIA_DOWN').action='down'
        if modes.current(context.scene)=='3D':
            renderer_row=layout.row(align=True)
            blink=renderer_row.row(align=True)
            blink.enabled=context.scene.frelled_encoding.renderer!='GPU' and not components.enabled(context.scene)
            blink.use_property_split=False
            blink.prop(p,'blink_mode')
            renderer=renderer_row.row(align=True)
            renderer.enabled=not components.enabled(context.scene)
            renderer.operator_context='INVOKE_DEFAULT'
            renderer.operator_menu_enum('frelled.viewport_renderer','renderer',
                text='Direct GPU' if context.scene.frelled_encoding.renderer=='GPU' else 'Eevee')
        file_row=layout.row(align=True)
        file_row.prop(p,'additional_filepath',text='',placeholder='Choose a FITS file to display')
        file_row.operator('frelled.add_volume',text='',icon='FILE_FOLDER').filepath=p.additional_filepath
        layout.operator('frelled.load_volume')
        if volumes.multiple(context.scene) and not components.enabled(context.scene):
            layout.operator('frelled.job', text='Reload selected').operation = 'export'
        if components.enabled(context.scene) and volumes.entries(context.scene):
            primary=components.main(context.scene,volumes.entries(context.scene))
            wrapped_label(layout,context,'Opacity: '+primary['name'])
            companion=next((v for v in volumes.entries(context.scene) if v['id']!=primary['id'] and v['visible']),primary)
            wrapped_label(layout,context,'Colour: '+companion['name'])
        if context.scene.frelled_encoding.renderer == 'GPU':
            wrapped_label(layout,context,'Direct GPU supports only one volume at a time. Use Eevee to enable true multi-volume display.')


class FRELLED_PT_loading(ViewerPanel, bpy.types.Panel):
    bl_label = 'Display controls'
    bl_order = 3
    bl_options = set()

    def draw(self, context):
        from . import particles
        particle = particles.display_target(context.scene)
        if particle:
            particles.draw_display_controls(self.layout, context, particle)
            return
        p = context.scene.frelled
        multi = volumes.multiple(context.scene)
        component = components.enabled(context.scene) and multi
        colour_entry = component and volumes.active(context.scene)['id'] != components.main(context.scene,volumes.entries(context.scene))['id']
        velocity_on = p.velocity_enabled and not multi
        layout = self.layout
        layout.enabled = not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
        row = layout.row(); row.label(text='Adjust the displayed data in real time')
        from . import panel_help
        panel_help.button(row, 'loading')
        if context.scene.frelled_encoding.renderer=='GPU' and modes.current(context.scene)=='3D':
            split=layout.split(factor=.5)
            palette=split.column();palette.enabled=not velocity_on
            palette.label(text='Colour scheme');palette.prop(p,'scheme',text='')
            intensity=split.column();intensity.label(text='Intensity shading')
            intensity.operator_menu_enum('frelled.intensity_shading','mode',text=dict(zip(projection_gpu.MODES,projection_gpu.LABELS))[p.intensity_shading])
        else:
            palette = layout.row(); palette.enabled = not velocity_on
            palette.prop(p, 'scheme')
        row = layout.row(align=True)
        for label, prop in (('Colour picker', 'base_colour'), ('Clip alpha', 'clip_alpha'), ('Opacity', 'opacity')):
            col = row.column(align=True)
            col.enabled = multi or modes.current(context.scene) != '2D' or prop == 'base_colour'
            if colour_entry and prop != 'base_colour':col.enabled=False
            if prop == 'base_colour':
                col.enabled = not velocity_on
            col.label(text=label)
            if prop == 'clip_alpha' and prop in p:
                col.prop(p, '["clip_alpha"]', text=' ', slider=True)
            else:
                col.prop(p, prop, text='')
        row = layout.split(factor=.5)
        for prefix, title in (('live', 'Opacity'), ('colour', 'Colour')):
            col = row.column(align=True)
            enabled = ((multi or modes.current(context.scene) != '2D' or not p.independent_colours)
                       if prefix == 'live' else p.independent_colours)
            if colour_entry and prefix=='live':enabled=not p.independent_colours
            if prefix == 'colour' and modes.current(context.scene) == '3D' and velocity_on:
                enabled = False
            heading = col.row()
            heading.enabled = enabled
            heading.label(text='Colour (linked)' if colour_entry and prefix=='live' else title)
            options = col.row(align=True)
            if prefix == 'colour':
                options.prop(p, 'independent_colours')
            log = options.row(align=True)
            log.enabled = enabled
            log.prop(p, 'log_scale' if prefix == 'live' else 'colour_log', text='Log')
            pair = col.row(align=True)
            pair.enabled = enabled
            for suffix, label in (('low', 'Min'), ('high', 'Max')):
                field = pair.column(align=True)
                field.label(text=label)
                key = prefix + '_' + suffix
                if key in p:
                    # A blank label suppresses the internal-property tooltip heading.
                    field.prop(p, '["' + key + '"]', text=' ', slider=True)
                else:
                    placeholder(field, '0.0' if suffix == 'low' else '1.0', 'Available after loading data')
        row = layout.split(factor=.5)
        shading = row.split(factor=.34, align=True)
        shading.label(text='Shading:')
        shading.operator_menu_enum('frelled.shading', 'mode', text=dict((item[0], item[1]) for item in SHADING_ITEMS)[context.space_data.shading.type])
        visibility = row.row(align=True)
        visibility.prop(p, 'show_fits')
        visibility.prop(p, 'region_clip')
        if modes.current(context.scene) == '2D' and context.scene.get('frelled_dataset'):
            projection = context.scene.get('frelled_projection', 'XY')
            manifest = modes.manifest(context.scene)
            frame = min(max(1, context.scene.frame_current), len(manifest['indices'][projection]))
            original = manifest['indices'][projection][frame-1] + 1
            layout.label(text=f'{projection} slice {original} (image {frame} / {len(manifest["indices"][projection])})')


class FRELLED_PT_advanced(ViewerPanel, bpy.types.Panel):
    bl_label = 'Advanced import options'
    bl_order = 4
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        from . import panel_help
        panel_help.heading(layout, 'Optimise the file for maximum performance', 'advanced')
        controls = layout.column()
        controls.enabled = not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
        split = controls.split(factor=.5)
        for kind in ('export', 'import'):
            col = split.column()
            col.label(text=kind.title() + ' projections')
            row = col.row(align=True)
            for projection in ('xy', 'xz', 'zy'):
                row.prop(p, kind + '_' + projection, toggle=True)
        row = controls.split(factor=.5)
        row.label(text='Sparse factor')
        row.prop(p, 'sparse_factor', text='')


class FRELLED_PT_display_advanced(ViewerPanel, bpy.types.Panel):
    bl_label = 'Advanced display controls'
    bl_order = 5
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        from . import panel_help
        panel_help.heading(layout, 'Adjust advanced display settings', 'display_advanced')
        layout.enabled = not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
        row = layout.row(align=True)
        row.enabled = volumes.multiple(context.scene) or not p.velocity_enabled or modes.current(context.scene) == '2D' or p.affect_transparency
        row.prop(p, 'brightness', slider=True)
        row.prop(p, 'contrast', slider=True)
        row = layout.row()
        transparency=row.row()
        transparency.enabled = volumes.multiple(context.scene) or modes.current(context.scene) != '2D'
        if components.enabled(context.scene) and volumes.multiple(context.scene):
            transparency.enabled=volumes.active(context.scene)['id']==components.main(context.scene,volumes.entries(context.scene))['id']
        transparency.prop(p, 'affect_transparency')
        row.operator('frelled.auto_data_levels')
        row = layout.row(align=True)
        row.enabled = (bool(stretch_shape(context.scene)) or
                       any(c.loaded for c in context.scene.frelled_particles.components)) and not jobs.active
        row.prop(p, 'spectral_stretch', slider=True)
        row.operator('frelled.stretch_cube')


class FRELLED_PT_heightfields(ViewerPanel, bpy.types.Panel):
    bl_label = 'Heightfield display'
    bl_order = 7
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and modes.current(context.scene) == '2D' and not volumes.multiple(context.scene))

    def draw(self, context):
        p = context.scene.frelled
        layout = self.layout
        layout.enabled = bool(context.scene.get('frelled_dataset')) and not (jobs.active or modes.active_build)
        from . import panel_help
        panel_help.heading(layout, 'In 2D mode, display the data as a heightfield', 'heightfields')
        row = layout.row(align=True)
        row.prop(p, 'height_function', text='')
        row.prop(p, 'height_scale')
        row = layout.row(align=True)
        row.prop(p, 'height_lock')
        row.use_property_split = False
        row.prop(p, 'height_enabled')


class FRELLED_PT_velocity(ViewerPanel, bpy.types.Panel):
    bl_label = 'Velocity colour map'
    bl_order = 6
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.enabled = not volumes.multiple(context.scene) and not bool(jobs.active or modes.active_build) and not bpy.app.is_job_running('RENDER')
        from . import panel_help
        panel_help.heading(layout, 'Add colours based on spectral axis', 'velocity')
        row = layout.split(factor=.5)
        row.prop(context.scene.frelled, 'velocity_scheme', text='')
        enable = row.row(align=True)
        enable.use_property_split = False
        enable.alignment = 'LEFT'
        enable.prop(context.scene.frelled, 'velocity_ui', text='Enable')



CLASSES = (FRELLED_VolumeRow, FRELLED_Settings, FRELLED_OT_components, FRELLED_OT_add_volume, FRELLED_OT_load_volume, FRELLED_OT_volume_list, FRELLED_UL_volumes, FRELLED_PT_volumes,
           FRELLED_OT_shading, FRELLED_OT_stretch, FRELLED_OT_file, FRELLED_OT_job, FRELLED_OT_cancel,
           FRELLED_OT_toggle, FRELLED_OT_toggle_navigation, FRELLED_OT_mode, FRELLED_OT_placeholder, FRELLED_PT_main, FRELLED_PT_loading,
           FRELLED_PT_advanced, FRELLED_PT_display_advanced, FRELLED_PT_velocity, FRELLED_PT_heightfields, *auto_data_levels.CLASSES)
