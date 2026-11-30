"""Saved Analysis properties, explicit file synchronisation and redraw operations."""
from pathlib import Path
import json
import time
import webbrowser

import bpy
from bpy.props import StringProperty, EnumProperty, FloatProperty, BoolProperty
from bpy_extras.io_utils import ImportHelper

from . import axes, coordinates, fits_headers

_updating = False
PRESETS = {'HI': '1420.40575 MHz', 'CO10': '115.27120180 GHz', 'CO21': '230.53800000 GHz'}
FILTER = '*.fits;*.FITS;*.fit;*.FIT;*.fts;*.fits.gz'


def scene_for(props, context):
    return props.id_data if isinstance(props.id_data, bpy.types.Scene) else context.scene


def pending(props, context):
    if _updating:return
    props.pending = True
    props.status = 'Settings changed; press Redraw.'
    from . import navigation
    navigation.refresh_spectral(scene_for(props, context))


def source_changed(props, context):
    scene = scene_for(props, context)
    if hasattr(scene, 'frelled_spectrum'):
        scene.frelled_spectrum.filepath = props.filepath
    refresh_source(props, context)


def refresh_source(props, context, update_rest=True):
    global _updating
    if _updating:return
    scene = scene_for(props, context)
    props.initialized = True
    pending(props, context)
    try:
        header, meta, identity = coordinates.read_header(bpy.path.abspath(props.filepath))
        rest = coordinates.header_rest(header)
        _updating = True
        if rest and update_rest:props.rest_frequency = coordinates.rest_text(rest)
        props.source_shape = ','.join(str(n) for n in meta['shape'])
        props.status = 'Analysis file selected; press Redraw.'
    except Exception as exc:
        props.source_shape = ''
        props.status = 'Analysis file unavailable: '+str(exc)
    finally:
        _updating = False
    from . import navigation
    navigation.refresh_spectral(scene)
    from . import project_folder
    project_folder.source_changed(scene)


def preset_changed(props, context):
    global _updating
    if _updating:return
    if props.preset == 'SPLAT':
        previous = props.get('previous_preset', 'HI')
        try:webbrowser.open('https://splatalogue.online/')
        finally:
            _updating = True
            try:props.preset = previous
            finally:_updating = False
        return
    props['previous_preset'] = props.preset
    props.rest_frequency = PRESETS[props.preset]


def display_changed(props, context):
    from . import project_folder
    project_folder.source_changed(scene_for(props, context))
    from . import modes
    if modes.updating:return
    scene = scene_for(props, context)
    if not hasattr(scene, 'frelled_analysis'):return
    scene.frelled_analysis.filepath = props.filepath


def extra_display_changed(props, context):
    from . import project_folder
    project_folder.source_changed(scene_for(props, context))


def set_display_path(scene, path):
    """Internal display restoration must never masquerade as a new user selection."""
    from . import modes
    previous = modes.updating; modes.updating = True
    try:scene.frelled.filepath = path
    finally:modes.updating = previous


def live(props, context):
    axes.update(scene_for(props, context))
    from . import renzogram_legend
    renzogram_legend.update(scene_for(props,context))


class FRELLED_AnalysisSettings(bpy.types.PropertyGroup):
    filepath: StringProperty(name='', update=source_changed,
        description='FITS file used for analysis tasks, can be different to that used for display')
    rest_frequency: StringProperty(name='', default=PRESETS['HI'], update=pending,
        description='Rest frequency and units, for example 1.4 GHz; overrides the output conversion rest value')
    preset: EnumProperty(name='', default='HI', update=preset_changed,
        description='Choose preset rest frequencies or open Splatalogue', items=[
        ('HI','HI','Neutral atomic hydrogen, 21 cm'), ('CO10','CO(1-0)','Carbon monoxide, J=1 to 0'),
        ('CO21','CO(2-1)','Carbon monoxide, J=2 to 1'), ('SPLAT','Splatalogue','Open Splatalogue in your default browser')])
    convention: EnumProperty(name='Spectral axis convention', default='DEFAULT', update=pending, items=[
        ('DEFAULT','Default','Use the native spectral quantity, rest frequency, and convention. Overrides the GUI value.'),
        ('FELO','FELO','Optical velocity in km/s'), ('VELO','VELO','Radio velocity in km/s'),
        ('FREQ','FREQ','Frequency, in the units of the rest-frequency field'),
        ('RELATIVISTIC','Relativistic','Relativistic Doppler velocity in km/s'),
        ('REDSHIFT','Redshift','Dimensionless redshift; no cosmological or reference-frame correction'),
        ('PIXELS','Pixels','Use zero-based pixel coordinates for all three axes')])
    sky: EnumProperty(name='Sky coordinates', default='NATIVE', update=pending,
        description='Set the coordinate system used for the sky (celestial) coordinates', items=[
        ('NATIVE','Native','Preserve the celestial frame and equinox used in the header'),
        ('ICRS','Equatorial (ICRS)','Transform sky coordinates to ICRS'),
        ('GALACTIC','Galactic','Transform sky coordinates to Galactic longitude and latitude'),
        ('PHYSICAL','Physical','Show physical offsets from the cube centre using the Analysis FITS file'),
        ('ANGULAR','Angular offset','Show angular offsets from the cube centre using the Analysis FITS file')])
    distance: FloatProperty(name='Distance', default=1., min=0., soft_max=1000., precision=4, update=pending,
        description='Distance to the cube for converting angular offsets into physical offsets')
    distance_unit: EnumProperty(name='Distance unit', default='Mpc', update=pending, items=[
        (unit, unit, 'Enter the distance in '+label) for unit, label in
        (('pc', 'parsecs'), ('kpc', 'kiloparsecs'), ('Mpc', 'megaparsecs'), ('Gpc', 'gigaparsecs'))],
        description='Units of the entered distance. Offset labels automatically use suitable physical units')
    use_systemic: BoolProperty(name='Systemic', default=False, update=pending,
        description='Calculate the distance as cz/H0 from the cube centre spectral coordinate. Requires a positive redshift. Turn this off to enter a distance')
    hubble: FloatProperty(name='H0', default=71., min=0., soft_max=150., precision=2, update=pending,
        description='Hubble constant in km/s/Mpc for "Systemic". This uses the low-redshift relation D = cz/H0')
    hide: BoolProperty(name='Hide', default=False, update=live, description='Hide axes in the viewport and renders')
    label_size: FloatProperty(name='Label size', default=1, min=.01, soft_max=3, update=live,
        description='Multiply the automatic label size without changing scientific tick positions')
    line_width: FloatProperty(name='Line width', default=.1, min=.001, soft_max=1, update=live,
        description='Set the thickness of the main axes and tick marks')
    pending: BoolProperty(default=False, options={'HIDDEN'})
    initialized: BoolProperty(default=False, options={'HIDDEN'})
    status: StringProperty(default='Load data or choose an Analysis FITS and press Redraw.')
    source_shape: StringProperty(options={'HIDDEN'})


def ensure(scene):
    p = scene.frelled_analysis
    if not p.initialized:
        p.initialized = True
        if scene.frelled.filepath:p.filepath = scene.frelled.filepath
    axes.update(scene, force=True)
    from . import region_axes
    region_axes.update(scene)
    from . import surveys
    surveys.update(scene)
    from . import maps
    maps.update(scene)
    from . import flux_contours
    flux_contours.update(scene)
    from . import renzograms
    renzograms.update(scene)
    from . import navigation
    navigation.refresh_spectral(scene)


def redraw(scene, check_new_source=True):
    p = scene.frelled_analysis
    before = time.perf_counter()
    try:
        if not p.filepath.strip():raise ValueError('Select an Analysis FITS file first.')
        path = Path(bpy.path.abspath(p.filepath)).resolve()
        stat = path.stat()
        science = axes.model(scene)
        from . import physical_axes
        physical = physical_axes.settings(p) if p.sky == 'PHYSICAL' else None
        saved_physical = science.get('physical', {}) if science else {}
        same_physical = (all(saved_physical.get(key) == value for key, value in physical.items())
                         if physical is not None else not saved_physical)
        # The first redraw of a newly selected file is usually an axes check.
        # Preserve the established sky layout once, before normal view-based redraws.
        preserve_layout = bool(check_new_source and science and axes.collection(scene) is not None and
            science['identity'][0] != str(path) and
            json.loads(scene.get('frelled_axes_layout', '[null]'))[0] == 'XY')
        reusable = (science is not None and science.get('version') == coordinates.VERSION and
                    science.get('header_token', '') == fits_headers.token(path) and
                    science['identity'] == [str(path), stat.st_size, stat.st_mtime_ns] and
                    (science['rest'], science['convention'], science['sky']) ==
                    (p.rest_frequency, p.convention, p.sky) and same_physical and axes.collection(scene) is not None)
        if not reusable:
            science = coordinates.build_model(str(path), p.rest_frequency, p.convention, p.sky,
                                              physical=physical, angular=p.sky == 'ANGULAR')
        previous = p.pending
        p.pending = False
        try:
            axes.capture_view(scene)
            if reusable:axes.update(scene, reorient=True)
            else:axes.commit(scene, science, preserve_layout=preserve_layout)
        except Exception:
            p.pending = previous
            raise
        p.source_shape = ','.join(str(n) for n in science['shape'])
        p.status = 'Axes: '+ '; '.join(science['titles'])
        fallbacks = [w for w in science['warnings'] if 'pixels' in w.lower()]
        if fallbacks:p.status += ' — '+' '.join(fallbacks)
        scene['frelled_axes_seconds'] = time.perf_counter()-before
        for warning in science['warnings']:print('FRELLED axes:', warning)
        return True
    except Exception as exc:
        p.pending = True
        p.status = 'Axes not updated; previous axes retained. '+str(exc)
        axes.update(scene)
        print('FRELLED axes:', p.status)
        return False


def after_import(scene):
    # Axes failures are isolated from the completed display transaction.
    try:
        ensure(scene)
        redraw(scene, check_new_source=False)
    except Exception as exc:
        scene.frelled_analysis.pending = True
        scene.frelled_analysis.status = 'Axes unavailable after import: '+str(exc)


class FRELLED_OT_analysis_file(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.analysis_file'
    bl_label = 'Select Analysis FITS file'
    bl_description = 'Choose the FITS file for analysis; the displayed file stays unchanged'
    filename_ext = '.fits'
    filter_glob: StringProperty(default=FILTER, options={'HIDDEN'})

    def execute(self, context):
        context.scene.frelled_analysis.filepath = self.filepath
        return {'FINISHED'}


class FRELLED_OT_redraw_axes(bpy.types.Operator):
    bl_idname = 'frelled.redraw_axes'
    bl_label = 'Redraw'
    bl_description = 'Redraw the axes using the current specifications, or if unaltered, position the labels at a position suitable for the current view'

    @classmethod
    def poll(cls, context):
        from . import jobs, modes
        return bool(context.scene and context.scene.get('frelled_viewer') and
                    not jobs.active and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        if not redraw(context.scene):
            self.report({'ERROR'}, context.scene.frelled_analysis.status)
            return {'CANCELLED'}
        from . import region_axes
        try:
            region_axes.redraw(context)
        except Exception as exc:
            self.report({'ERROR'}, 'Region axes not updated: '+str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class AnalysisPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Analysis'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))


class FRELLED_PT_analysis_files(AnalysisPanel, bpy.types.Panel):
    bl_label = 'Files'
    bl_order = 0

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_analysis
        from . import panel_help
        panel_help.heading(self.layout, 'Select FITS file to analyse', 'analysis_files')
        row = self.layout.row(align=True); row.prop(p, 'filepath', placeholder='Choose a FITS file to analyse')
        row.operator('frelled.analysis_file', text='', icon='FILE_FOLDER').filepath = p.filepath
        if p.source_shape and context.scene.get('frelled_dataset'):
            from . import modes
            if tuple(map(int,p.source_shape.split(','))) != tuple(modes.manifest(context.scene)['shape']):
                wrapped_label(self.layout, context, 'Analysis dimensions differ from Display; axes use the Analysis file bounds.')


class FRELLED_PT_analysis_coordinates(AnalysisPanel, bpy.types.Panel):
    bl_region_type = 'TOOLS'
    bl_category = ''
    bl_label = 'Coordinate configuration'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 1

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_analysis; layout = self.layout
        from . import panel_help
        panel_help.heading(layout, 'Setup coordinate system', 'analysis_coordinates')
        row = layout.row(align=True); row.prop(p, 'preset'); row.prop(p, 'rest_frequency')
        split = layout.split(factor=.5, align=True)
        split.prop(p, 'convention', text='')
        controls = split.split(factor=.5, align=True)
        controls.prop(p, 'hide', toggle=True)
        controls.prop(context.scene.frelled_figures, 'axes_colour', text='')
        row = layout.row(align=True)
        row.prop(p, 'label_size', slider=True); row.prop(p, 'line_width', slider=True)
        layout.label(text='Sky coordinates')
        row = layout.row(align=True)
        field = row.row(); field.enabled = p.convention != 'PIXELS'; field.prop(p, 'sky', text='')
        row.operator('frelled.redraw_axes')
        if p.sky == 'PHYSICAL':
            row = layout.row(align=True); row.enabled = not p.use_systemic
            row.prop(p, 'distance')
            row.prop(p, 'distance_unit', text='')
            row = layout.row(align=True)
            row.prop(p, 'use_systemic')
            field = row.row(align=True); field.enabled = p.use_systemic
            field.prop(p, 'hubble')
        row = layout.row(align=True)
        row.operator('frelled.header_open')
        row.operator('frelled.header_save')
        wrapped_label(layout, context, p.status, margin=95)


CLASSES = (FRELLED_AnalysisSettings, FRELLED_OT_analysis_file, FRELLED_OT_redraw_axes,
           FRELLED_PT_analysis_files, FRELLED_PT_analysis_coordinates)
