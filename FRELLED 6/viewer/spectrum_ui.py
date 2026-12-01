"""Saved spectral controls, immutable job snapshots and Blender lifecycle bridge."""
from . import runtime_locations
import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime
import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy_extras.io_utils import ImportHelper
from . import regions, region_axes, project_folder
from .analysis import AnalysisPanel, FILTER
from .process_tree import ProcessTree
from . import spectrum_job

active = None


def busy():
    return active is not None and not active.get('analysis_complete', False)


def source_changed(props, context):
    project_folder.source_changed(props.id_data)


def source_path(scene):
    value = scene.frelled_spectrum.filepath.strip()
    if not value:
        raise ValueError('Select a spectral analysis FITS file first.')
    path = Path(bpy.path.abspath(value)).resolve(strict=True)
    if not path.is_file():
        raise ValueError('The spectral analysis FITS file is unavailable.')
    return path


def reference_path(scene):
    from . import modes
    if scene.get('frelled_dataset'):
        value = modes.manifest(scene)['source']
    else:
        value = scene.frelled_analysis.filepath
    return Path(bpy.path.abspath(value)).resolve(strict=True)


def rename_outputs(context, plan):
    from . import spectrum_outputs
    if active is not None:
        raise ValueError('Close the current plot window or cancel the spectral job before renaming regions.')
    if context.scene.frelled_project.directory and any(ob.get('frelled_spectrum_id') for ob, name in plan):
        paths, names = spectrum_outputs.rename_outputs(project_folder.directory(context.scene)/'Mbspect',
            [(ob.get('frelled_spectrum_id'), ob.name, name) for ob, name in plan])
    else:
        paths, names = {}, {ob.name: name for ob, name in plan}
    p = context.scene.frelled_spectrum
    p.directory = spectrum_outputs.relocated(p.directory, paths, names)
    for item in p.results:
        item.name = names.get(item.name, item.name)
        item.details = json.dumps(spectrum_outputs.relocated(json.loads(item.details), paths, names))


def x_auto_changed(self, context):
    if self.x_auto:
        self.symmetric = False


def range_changed(self, context):
    if self.symmetric:
        self.x_auto = False


def pre_hanning_changed(self, context):
    previous = self.get('_pre_hanning_previous', 0)
    if self.pre_hanning > 1 and self.pre_hanning % 2 == 0:
        self.pre_hanning += -1 if self.pre_hanning < previous else 1
    self['_pre_hanning_previous'] = self.pre_hanning


def baseline_selection_changed(self, context):
    order = '' if self.baseline_selection == 'NONE' else self.baseline_selection
    if self.baseline_order != order:
        self.baseline_order = order


def baseline_order_changed(self, context):
    from .spectrum_baseline import baseline_settings
    try:
        settings = baseline_settings(self.baseline_order)
    except ValueError:
        return  # Preserve invalid legacy text for the normal request validation.
    choice = ('-' if settings['subtract_for_display'] else '')+str(settings['degree']) if settings['enabled'] else 'NONE'
    if self.baseline_selection != choice:
        self.baseline_selection = choice


class FRELLED_SpectrumResult(bpy.types.PropertyGroup):
    status: StringProperty()
    details: StringProperty()


class FRELLED_SpectrumSettings(bpy.types.PropertyGroup):
    filepath: StringProperty(name='FITS file', update=source_changed,
        description='FITS cube used for spectral analysis. Choosing a file in "Files" replaces this choice. A file chosen here is used only for spectra')
    x_axis: EnumProperty(name='X axis', default='DEFAULT', description='Set the spectral axis type used in the plot', items=[
        ('DEFAULT', 'Default', 'Follow the Analysis spectral convention and units'),
        ('CHANNEL', 'Channel', 'Raw spectral channel numbers'),
        ('VELO', 'Radio velocity', 'Radio velocity in km/s'),
        ('FELO', 'Optical velocity', 'Optical velocity in km/s'),
        ('FREQ', 'Frequency', 'Frequency in the Analysis rest-frequency units')])
    weighting: EnumProperty(name='Beam weighting', default='point', description='Sets the weighting used for flux reconstruction', items=[
        ('point', 'Point', 'Reconstruct the flux according to the beam shape'),
        ('sum', 'Sum', 'Sum the flux within each channel and apply beam normalisation where applicable'),
        ('average', 'Average', 'Average the flux within each channel')])
    x_auto: BoolProperty(name='Auto', default=True, update=x_auto_changed, description='Plot the region spectral centre +/- the equivalent of 2,000 km/s')
    symmetric: BoolProperty(name='Range', default=False, update=range_changed, description='Show the region spectral centre plus or minus the entered value, in the selected X-axis units. Press again to manually specify the exact range.')
    x_min: FloatProperty(name='Minimum', default=0)
    x_max: FloatProperty(name='Maximum', default=1000)
    x_centre: FloatProperty(name='Centre', default=0)
    x_half: FloatProperty(name='Half-width', default=2000, min=.000001)
    y_auto: BoolProperty(name='Auto', default=True, description='Set the minimum and maximum data values in the plot\nUse an automatic range that should generally give nice results')
    y_min: FloatProperty(name='Minimum', default=-.01, description='Set the minimum and maximum data values in the plot\nMinimum data value in the native intensity units')
    y_max: FloatProperty(name='Maximum', default=.1, description='Set the minimum and maximum data values in the plot\nMaximum data value in the native intensity units')
    mask_auto: BoolProperty(name='Auto', default=True, description="Exclude the spectral bounds of other analysis regions whose projected footprints overlap this region's extraction box by at least three pixels in both spatial directions")
    manual_masks: StringProperty(name='Manual masks', description='Add additional pairs of spectral baseline segments to mask as e.g. "[500, 700], [1500, 1723]". These use the selected x-axis units and apply in addition to the auto-generated masks.')
    exclude_profile: BoolProperty(name='Mask target profile', default=True, description='Exclude the target profile and margin from baseline fitting, independently of the "Auto" option in "Mask"')
    margin: FloatProperty(name='Margin (km/s)', default=50, min=0, description='Pad the masked profile range by this amount')
    profile_auto: BoolProperty(name='Auto', default=True, description='Use the selected region spectral bounds for profile measurements')
    profile_min: FloatProperty(name='Minimum', default=0)
    profile_max: FloatProperty(name='Maximum', default=1000)
    hanning: EnumProperty(name='Hanning', default='0', items=[('0', 'Off', 'No spectral smoothing')]+[(str(n), str(n), f'Apply spectral smoothing using {"an" if n == 11 else "a"} {n}-channel Hanning smoothing kernel') for n in range(3, 16, 2)])
    pre_hanning: IntProperty(name='Pre-Hanning', default=0, min=0, soft_max=15, update=pre_hanning_changed,
        description='Optionally, provide the Hanning smoothing level already applied to the cube. This is used only for the integrated S/N value shown in the plotted spectra.')
    baseline_enabled: BoolProperty(name='Fit baseline', default=True, description='Fit a robust polynomial outside the baseline masks')
    baseline_degree: IntProperty(name='Degree', default=1, min=0, max=10)
    subtract: BoolProperty(name='Subtract for display', default=True, description='Plot baseline-subtracted values. Measurements and saved spectra always use baseline-subtracted values')
    baseline_order: StringProperty(name='Baseline', default='-1', update=baseline_order_changed, description='Spectral baseline fitting / subtraction')
    baseline_selection: EnumProperty(name='Baseline', default='-1', update=baseline_selection_changed,
        description='Spectral baseline fitting / subtraction', items=[('NONE', 'Off', 'No baseline fitting or subtraction')]+
        [(str(n), str(n), f'Fit a polynomial baseline of order {abs(n)} and subtract it from the plot') for n in range(-10, 0)]+
        [('-0', '-0', 'Fit a constant baseline and subtract it from the plot'), ('0', '0', 'Fit a constant baseline without subtracting it from the plot')]+
        [(str(n), str(n), f'Fit a polynomial baseline of order {n} without subtracting it from the plot') for n in range(1, 11)])
    width: IntProperty(name='Width', default=0, min=0, description='Width of the box used for flux reconstruction and position fitting, in pixels of the spectral analysis cube. Use 0 for the region size, rounded down to odd values. Explicit widths must be positive odd integers')
    position_fit: BoolProperty(name='Fit position', default=False, description='Fit a 2D Gaussian to the source to determine the coordinates')
    position_tolerance: FloatProperty(name='Tolerance (pixels)', default=3, min=.0001, description='Maximum accepted radial displacement in original spatial pixels')
    plot_mode: EnumProperty(name='Plot', default='graphical', items=[
        ('graphical', 'Graphical', 'Show the spectrum only in an interactive plotting window'),
        ('graphical_png', 'Graphical + PNG', 'Open live previews and also save PNG spectra in each region Results folder'),
        ('graphical_postscript', 'Graphical + Postscript', 'Open live previews and also save Postscript spectra in each region Results folder'),
        ('png', 'PNG', 'Save PNG spectra in each region Results folder'),
        ('postscript', 'Postscript', 'Save Postscript spectra in each region Results folder'),
        ('none', 'Run', "Don't do any plotting")])
    comment: StringProperty(name='Comment', description='Blank uses the region name as the plot title')
    status: StringProperty()
    directory: StringProperty(subtype='DIR_PATH', options={'PATH_SUPPORTS_BLEND_RELATIVE'})
    results: CollectionProperty(type=FRELLED_SpectrumResult)
    result_index: IntProperty(default=0, min=0)


SETTING_KEYS = ('x_axis', 'weighting', 'x_auto', 'symmetric', 'x_min', 'x_max', 'x_centre', 'x_half',
    'y_auto', 'y_min', 'y_max', 'mask_auto', 'manual_masks', 'exclude_profile', 'margin',
    'profile_auto', 'profile_min', 'profile_max', 'hanning', 'pre_hanning', 'baseline_enabled', 'baseline_degree',
    'subtract', 'width', 'position_fit', 'position_tolerance', 'plot_mode', 'comment')


def snapshot(context, save_mode):
    from .spectrum_controls import validate
    from .spectrum_ages import product_name
    from .spectrum_baseline import baseline_settings
    scene = context.scene; p = scene.frelled_spectrum
    owners = regions.selected(context)
    if not owners:
        raise ValueError('Select one or more analysis regions first.')
    source = source_path(scene); identity = source.stat()
    reference = reference_path(scene)
    from .spectrum_coordinates import CubeTransform
    transform = CubeTransform(reference, source, scene.frelled_analysis.rest_frequency)
    settings = {k: getattr(p, k) for k in SETTING_KEYS}
    baseline = baseline_settings(p.baseline_order)
    settings.update(baseline_enabled=baseline['enabled'], baseline_degree=baseline['degree'], subtract=baseline['subtract_for_display'])
    settings['hanning'] = int(settings['hanning']); validate(settings)
    context.view_layer.update()
    stretch = regions.positive_stretch(scene)
    records = []; seen = set()
    for ob in regions.regions(scene):
        identity = ob.get('frelled_spectrum_id')
        if not identity or identity in seen:
            identity = uuid4().hex; ob['frelled_spectrum_id'] = identity
        seen.add(identity)
        if ob not in owners and (not settings['mask_auto'] or ob.get('frelled_region') == 'WHOLE_CUBE'):
            continue
        bounds = region_axes.bounds(scene, ob)
        centre = transform.geometry([np.mean(bounds, axis=0)])[0]
        matrix = np.array(ob.matrix_world)
        points = regions.vertices(ob.data) @ matrix[:3, :3].T+matrix[:3, 3]
        points = points[:, [0, 2, 1]]; points[:, 2] /= stretch
        points = transform.geometry(points)
        bounds = [points.min(axis=0).tolist(), points.max(axis=0).tolist()]
        ob.data.calc_loop_triangles()
        triangles = [[points[v, :2].tolist() for v in face.vertices] for face in ob.data.loop_triangles]
        records.append(dict(id=identity, name=ob.name, product_name=product_name(ob.name), shape=ob['frelled_region'], bounds=bounds, centre=centre.tolist(), triangles=triangles))
    targets = [next(r for r in records if r['id'] == ob['frelled_spectrum_id']) for ob in owners]
    if len({r['product_name'].casefold() for r in targets}) != len(targets):
        raise ValueError('Selected region names produce colliding filenames.')
    identity = source.stat()
    from . import fits_headers
    return dict(source=str(source), source_size=identity.st_size, source_mtime_ns=identity.st_mtime_ns,
        header_override=fits_headers.current(source),
        coordinate_reference=dict(identity=fits_headers.identity(reference), header_override=fits_headers.current(reference)),
        convention=scene.frelled_analysis.convention, rest=scene.frelled_analysis.rest_frequency,
        settings=settings, all_regions=records, targets=targets, save_mode=save_mode,
        plot_directory=str(project_folder.directory(scene)), output_root=str(project_folder.directory(scene)/'Mbspect'))


def apply_status(scene, status):
    p = scene.frelled_spectrum
    rows = status.get('regions', [])
    previous = p.results[p.result_index].name if p.result_index < len(p.results) else None
    p.results.clear()
    for result in rows:
        item = p.results.add(); item.name = result['name']; item.status = result['status']
        item.details = json.dumps(result)
    if previous:
        p.result_index = next((i for i, r in enumerate(p.results) if r.name == previous), 0)
    else:
        p.result_index = 0
    phase = status['status']
    if phase == 'running':
        p.status = f'{status.get("completed", 0)}/{status["total"]} regions. Analysing {status.get("current", "")}...'
    else:
        successes = sum(r['status'] == 'complete' for r in rows)
        p.status = f'{phase.replace("_", " ").capitalize()}: {successes}/{status.get("total", len(rows))} successful regions.'
        if status.get('error'):
            p.status += ' '+status['error']


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def poll_job():
    global active
    if active is None:
        return None
    job = active
    try:
        scene = job['scene']; p = scene.frelled_spectrum
        status = spectrum_job.read_status(job['directory'])
        if status:
            apply_status(scene, status)
            spectrum_job.print_reports(status, job.setdefault('reported_regions', set()))
            job['analysis_complete'] = status['status'] in ('complete', 'partial_failure')
        code = job['process'].poll()
        if code is None:
            if status and status['status'] in ('complete', 'partial_failure'):
                p.status += ' Plot window open or opening.'
            redraw(); return .25
        if not status or status['status'] == 'running':
            status = spectrum_job.reconcile(job['directory'], status, 'failed')
            status['error'] = f'Worker exited unexpectedly ({code}). See worker.log.'
            spectrum_job.write_json(job['directory']/'job-status.json', status)
            apply_status(scene, status)
        preview = job['directory']/'plot-preview-status.json'
        if preview.exists():
            info = json.loads(preview.read_text(encoding='utf-8'))
            if info['status'] == 'failed':
                p.status += ' Preview failed: '+info.get('error', '')
        job['tree'].close(); job['log'].close(); active = None
        redraw(); return None
    except ReferenceError:
        cancel(); return None
    except Exception as exc:
        # A removed output folder or unreadable status must not leave a dead
        # timer with a permanently occupied job slot.
        try:
            cancel()
        finally:
            try:
                job['scene'].frelled_spectrum.status = 'Spectral job failed: '+str(exc)
            except ReferenceError:
                pass
        return None


def start(context, save_mode):
    global active
    if active is not None:
        raise ValueError('Close the current plot window or cancel the current job first.')
    payload = snapshot(context, save_mode)
    run_id = datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:8]
    directory = Path(payload['output_root'])/payload['targets'][0]['product_name']/'Diagnostics'/run_id
    payload['run_id'] = run_id
    directory.mkdir(parents=True)
    spectrum_job.write_json(directory/'job-request.json', payload)
    log = (directory/'worker.log').open('w', encoding='utf-8')
    tree = None
    try:
        tree = ProcessTree(1)
        process = tree.start(runtime_locations.worker_command('spectrum_job.py',
                              '--directory', directory, unbuffered=True), log,
                             env=runtime_locations.spectrum_environment())
        active = dict(tree=tree, process=process, log=log, scene=context.scene, directory=directory)
        p = context.scene.frelled_spectrum; p.directory = str(directory); p.results.clear()
        p.status = 'Starting spectral analysis...'
        if not bpy.app.timers.is_registered(poll_job):
            bpy.app.timers.register(poll_job, first_interval=.25)
    except Exception:
        if tree:
            tree.close()
        log.close(); raise


def cancel():
    global active
    if active is None:
        return
    job = active
    try:
        job['tree'].stop()
    finally:
        job['tree'].close(); job['log'].close(); active = None
    status = spectrum_job.read_status(job['directory'])
    finished = status and status['status'] in ('complete', 'partial_failure')
    if finished:
        spectrum_job.cleanup_pending(job['directory'])
        preview = job['directory']/'plot-preview-status.json'
        if preview.exists():
            spectrum_job.write_json(preview, dict(status='closed_by_blender'))
    else:
        try:
            status = spectrum_job.reconcile(job['directory'], status, 'cancelled')
        except (OSError, ValueError) as exc:
            status = dict(status='cancelled', regions=(status or {}).get('regions', []),
                          error='Could not recover output status: '+str(exc))
    try:
        apply_status(job['scene'], status)
    except ReferenceError:
        pass
    redraw()


@persistent
def before_load(_):
    cancel()


@persistent
def after_load(_):
    for scene in bpy.data.scenes:
        p = scene.frelled_spectrum
        if not p.is_property_set('filepath'):
            p.filepath = scene.frelled_analysis.filepath
        if not p.is_property_set('baseline_order'):
            p.baseline_order = (('-' if p.subtract else '')+str(p.baseline_degree)) if p.baseline_enabled else ''
        baseline_order_changed(p, None)
        if p.directory and (Path(p.directory)/'job-request.json').exists():
            status = spectrum_job.read_status(p.directory)
            if not status or status.get('status') == 'running':
                status = spectrum_job.reconcile(p.directory, status, 'interrupted')
            apply_status(scene, status)


def register():
    bpy.types.Scene.frelled_spectrum = PointerProperty(type=FRELLED_SpectrumSettings)
    bpy.app.handlers.load_pre.append(before_load)
    bpy.app.handlers.load_post.append(after_load)
    after_load(None)


def unregister():
    cancel()
    if bpy.app.timers.is_registered(poll_job):
        bpy.app.timers.unregister(poll_job)
    for handlers, callback in ((bpy.app.handlers.load_pre, before_load), (bpy.app.handlers.load_post, after_load)):
        if callback in handlers:
            handlers.remove(callback)
    del bpy.types.Scene.frelled_spectrum


class FRELLED_OT_spectrum_run(bpy.types.Operator):
    bl_idname = 'frelled.spectrum_run'
    bl_label = 'Analyse spectra'
    bl_description = 'Run the selected regions in a separate process. "Quick" saves inputs and provenance. "Full" also saves measurements and spectra'
    save_mode: EnumProperty(items=[('quick', 'Quick', ''), ('full', 'Full', '')])

    @classmethod
    def description(cls, context, properties):
        return ('Saves only the equivalent mbspect input parameters' if properties.save_mode == 'quick' else
                'Saves the combined input parameters, measured spectral properties, and the spectrum itself')

    @classmethod
    def poll(cls, context):
        return active is None and bool(context.scene and regions.selected(context) and context.scene.frelled_spectrum.filepath)

    @project_folder.output_operation()
    def execute(self, context):
        try:
            start(context, self.save_mode); return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_OT_spectrum_manual(bpy.types.Operator):
    bl_idname = 'frelled.spectrum_manual'
    bl_label = 'Manual'
    bl_description = 'Open the MIRIAD/mbspect reference manual in a web browser.'

    def execute(self, context):
        return bpy.ops.wm.url_open(url='https://www.atnf.csiro.au/computing/software/miriad/userguide/')


class FRELLED_OT_spectrum_file(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.spectrum_file'
    bl_label = 'Select spectral analysis FITS file'
    bl_description = 'Choose a FITS cube for "Spectral analysis"'
    filename_ext = '.fits'
    filter_glob: StringProperty(default=FILTER, options={'HIDDEN'})

    def execute(self, context):
        context.scene.frelled_spectrum.filepath = self.filepath
        return {'FINISHED'}


class FRELLED_OT_spectrum_cancel(bpy.types.Operator):
    bl_idname = 'frelled.spectrum_cancel'
    bl_label = 'Cancel / close plot'
    bl_description = 'Stop this spectral job or close its plot window. Keep completed region results and remove unfinished products'

    @classmethod
    def poll(cls, context):
        return active is not None

    def execute(self, context):
        cancel(); return {'FINISHED'}


def selected_result(scene):
    p = scene.frelled_spectrum
    if p.result_index >= len(p.results):
        raise ValueError('Choose a completed result first.')
    return json.loads(p.results[p.result_index].details)


def update_markers(scene):
    for ob in scene.objects:
        if 'frelled_spectrum_position' in ob:
            x, y, z = ob['frelled_spectrum_position']
            ob.location = (x+.5, z*scene.frelled.spectral_stretch, y+.5)


class FRELLED_OT_spectrum_position(bpy.types.Operator):
    bl_idname = 'frelled.spectrum_position'
    bl_label = 'Use fitted position'
    bl_description = 'Use the accepted fitted sky position and maximised W50 line centre of the chosen saved result'
    bl_options = {'REGISTER', 'UNDO'}
    move_region: BoolProperty(default=False)

    def execute(self, context):
        try:
            result = selected_result(context.scene)
            if result['status'] != 'complete' or not result.get('position_fit', {}).get('accepted'):
                raise ValueError('This result has no accepted fitted position.')
            request = result['request']
            if Path(request['source']).resolve() != source_path(context.scene):
                raise ValueError('Choose the spectral analysis FITS file used by this result first.')
            saved = result if 'source_size' in result else json.loads((Path(context.scene.frelled_spectrum.directory)/'job-request.json').read_text(encoding='utf-8'))
            current = source_path(context.scene).stat()
            if (current.st_size, current.st_mtime_ns) != (saved['source_size'], saved['source_mtime_ns']):
                raise ValueError('The spectral analysis FITS file changed since this result. Run the analysis again.')
            from .spectrum_controls import fitted_location
            position = fitted_location(result)
            reference = result.get('coordinate_reference')
            if reference:
                from . import fits_headers
                path = reference_path(context.scene)
                if (fits_headers.identity(path) != reference['identity'] or
                        fits_headers.current(path) != reference['header_override'] or
                        fits_headers.current(request['source']) != request.get('header_override')):
                    raise ValueError('The region coordinate reference changed. Run the spectral analysis again.')
                from .spectrum_coordinates import CubeTransform
                position = CubeTransform(request['source'], path, request['analysis_coordinates']['rest']).pixels([position])[0]
            x, y, z = position
            point = (x+.5, z*regions.positive_stretch(context.scene), y+.5)
            if self.move_region:
                matches = [ob for ob in regions.regions(context.scene) if ob.get('frelled_spectrum_id') == result['id']]
                if len(matches) != 1:
                    raise ValueError('The original region is missing or its identity is ambiguous. Run the analysis again.')
                ob = matches[0]
                if ob.constraints:
                    raise ValueError('Remove region constraints before using "Move to fit".')
                context.view_layer.update()
                centre = np.mean(region_axes.bounds(context.scene, ob), axis=0)
                centre = [centre[0], centre[2]*context.scene.frelled.spectral_stretch, centre[1]]
                from mathutils import Vector
                matrix = ob.matrix_world.copy()
                matrix.translation += Vector(point)-Vector(centre)
                ob.matrix_world = matrix
                context.view_layer.update()
            else:
                context.scene.cursor.location = point
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_UL_spectrum_results(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row()
        row.label(text=item.name, icon='CHECKMARK' if item.status == 'complete' else 'ERROR')
        row.label(text=item.status.replace('_', ' '))


class FRELLED_PT_spectra(AnalysisPanel, bpy.types.Panel):
    bl_label = 'Spectral analysis'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 8

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_spectrum; layout = self.layout
        from . import panel_help
        row = layout.split(factor=.76, align=True)
        row.label(text='Analyse spectra within selected regions')
        links = row.row(align=True)
        links.operator('frelled.spectrum_manual', text='Manual')
        panel_help.button(links, 'spectra')
        controls = layout.column(); controls.enabled = active is None
        row = controls.row(align=True)
        row.prop(p, 'filepath', text='', placeholder='Choose a FITS cube for spectra')
        row.operator('frelled.spectrum_file', text='', icon='FILE_FOLDER').filepath = p.filepath
        def labelled(parent, label, key, fraction):
            split = parent.split(factor=fraction, align=True)
            split.label(text=label); split.prop(p, key, text='')
        def columns(label=None, label_width=.225):
            # Shared label/control columns. A row separator supplies the gutter
            # without Blender imposing an empty label's minimum width.
            split = controls.row(align=True).split(factor=.535, align=True)
            left = split.row(align=True); rest = split.row(align=True)
            rest.separator(factor=.35); right = rest.row(align=True)
            if label is None:
                return left, right
            split = left.split(factor=label_width/.535, align=True)
            split.label(text=label)
            return split.row(align=True), right
        field, right = columns('X axis'); field.prop(p, 'x_axis', text='')
        labelled(right, 'Weighting', 'weighting', .50)
        toggles, row = columns('Xrange')
        toggles.prop(p, 'x_auto', text='Auto', toggle=True); toggles.prop(p, 'symmetric', text='Range', toggle=True)
        if not p.x_auto:
            if p.symmetric:
                row.prop(p, 'x_half', text='±')
            else:
                row.prop(p, 'x_min', text=''); row.prop(p, 'x_max', text='')
        field, fields = columns('Yrange'); field.prop(p, 'y_auto', text='Auto', toggle=True)
        fields.enabled = not p.y_auto
        fields.prop(p, 'y_min', text=''); fields.prop(p, 'y_max', text='')
        field, row = columns('Mask'); field.prop(p, 'mask_auto', text='Auto', toggle=True); row.prop(p, 'manual_masks', text='', placeholder='Mask pairs e.g. [123, 456]')
        left, field = columns(); left.prop(p, 'exclude_profile')
        field.enabled = p.exclude_profile; field.prop(p, 'margin', text='km/s')
        field, fields = columns('Profile'); field.prop(p, 'profile_auto', text='Auto', toggle=True)
        fields.enabled = not p.profile_auto
        fields.prop(p, 'profile_min', text=''); fields.prop(p, 'profile_max', text='')
        field, row = columns('Hanning'); field.prop(p, 'hanning', text='')
        labelled(row, 'Baseline', 'baseline_selection', .50)
        field, row = columns('Width'); field.prop(p, 'width', text='')
        row.prop(p, 'position_fit', text='Posfit')
        if p.position_fit:
            row.prop(p, 'position_tolerance', text='px')
        field, row = columns('Pre-Hanning'); field.prop(p, 'pre_hanning', text='')
        labelled(row, 'Plot', 'plot_mode', .25)
        split = controls.row(align=True).split(factor=.21, align=True)
        split.label(text='Comment'); split.prop(p, 'comment', text='', placeholder='Leave insulting remarks here')
        row = controls.row(align=True)
        row.operator('frelled.spectrum_run', text='Quick').save_mode = 'quick'
        row.operator('frelled.spectrum_run', text='Full').save_mode = 'full'
        if active is not None:
            layout.operator('frelled.spectrum_cancel')
        if p.status and p.status != 'Select regions, then choose "Quick" or "Full".':
            wrapped_label(layout, context, p.status)
        if p.directory:
            layout.label(text='Run: '+Path(p.directory).name)
        if p.results:
            layout.template_list('FRELLED_UL_spectrum_results', '', p, 'results', p, 'result_index', rows=3)
            result = selected_result(context.scene)
            if result.get('error'):
                wrapped_label(layout, context, result['error'])
            request = result.get('request')
            if request:
                wrapped_label(layout, context, f'{result["name"]}: {request["weighting"].capitalize()}, width {request["widths"]}, {request["convention"]}.')
            if result.get('results_directory') and Path(result['results_directory']).is_dir():
                layout.operator('wm.path_open', text='Open results folder', icon='FILE_FOLDER').filepath = result['results_directory']
            row = layout.row(align=True)
            row.enabled = result['status'] == 'complete' and bool(result.get('position_fit', {}).get('accepted'))
            row.operator('frelled.spectrum_position', text='Cursor to fit').move_region = False
            row.operator('frelled.spectrum_position', text='Move to fit').move_region = True


CLASSES = (FRELLED_SpectrumResult, FRELLED_SpectrumSettings, FRELLED_OT_spectrum_manual, FRELLED_OT_spectrum_file, FRELLED_OT_spectrum_run,
           FRELLED_OT_spectrum_cancel, FRELLED_OT_spectrum_position, FRELLED_UL_spectrum_results, FRELLED_PT_spectra)
