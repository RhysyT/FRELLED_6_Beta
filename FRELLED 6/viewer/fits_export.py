"""Two Analysis buttons for native FITS products, with explicit overwrite review."""
from pathlib import Path
import json

import bpy
import numpy as np
from bpy.props import StringProperty, BoolProperty
from bpy_extras.io_utils import ExportHelper
from . import fits_operations as science, regions, region_axes, operations
from .analysis import AnalysisPanel


def source_path(scene):
    value = scene.frelled_analysis.filepath.strip()
    if not value:
        raise ValueError('Select an Analysis FITS file first.')
    path = Path(bpy.path.abspath(value)).resolve(strict=True)
    if not path.is_file():
        raise ValueError('The Analysis FITS file is unavailable.')
    return path


def records(context, masking):
    owners = regions.selected(context)
    if not owners:
        raise ValueError('Select one or more regions first.')
    context.view_layer.update()
    stretch = regions.positive_stretch(context.scene)
    output = []
    for owner in owners:
        record = dict(name=owner.name, bounds=region_axes.bounds(context.scene, owner))
        if masking:
            try:
                centre, basis = regions.geometry(owner)
                if owner['frelled_region'] not in science.PRIMITIVES:
                    raise ValueError('Use closed mesh geometry.')
                centre = centre[[0, 2, 1]]; centre[2] /= stretch
                basis = basis[[0, 2, 1], :]; basis[2, :] /= stretch
                record.update(shape=owner['frelled_region'], centre=centre.tolist(), basis=basis.tolist())
            except ValueError:
                # Applied edits are supported when they still enclose a closed mesh.
                matrix = np.array(owner.matrix_world)
                vertices = regions.vertices(owner.data) @ matrix[:3, :3].T + matrix[:3, 3]
                vertices = vertices[:, [0, 2, 1]]; vertices[:, 2] /= stretch
                owner.data.calc_loop_triangles()
                triangles = [list(face.vertices) for face in owner.data.loop_triangles]
                record.update(shape='MESH', vertices=vertices.tolist(), triangles=triangles)
            science.prepare_region(record)
        output.append(record)
    return output


def output_paths(request):
    if request['operation'] == 'MASK':
        return [Path(request['destination'])]
    return science.cubelet_paths(request['source'], request['regions'], request['destination'])


@operations.blocking('Writing FITS maps…', context_index=0)
def execute_request(context, request, overwrite=False):
    manager = context.window_manager
    manager.progress_begin(0, 1)
    if context.window:
        context.window.cursor_set('WAIT')
    try:
        if request['operation'] == 'MASK':
            result = science.mask_fits(request['source'], request['regions'],
                                       request['destination'], overwrite)
            message = 'Created '+Path(result['path']).name
        else:
            result = science.make_fits(request['source'], request['regions'],
                                       request['destination'], overwrite)
            message = f'Created {len(result["completed"])} FITS cubelet(s).'
            if result['failed']:
                message += ' Failed: '+'. '.join(item['region']+': '+item['error'] for item in result['failed'])
        # This status does not touch either input path, selection or region geometry.
        context.scene['frelled_fits_export_status'] = message
        context.scene['frelled_fits_export_result'] = json.dumps(result)
        print('FRELLED FITS export:', json.dumps(result))
        manager.progress_update(1)
        return result, message
    finally:
        manager.progress_end()
        if context.window:
            context.window.cursor_set('DEFAULT')


def dispatch(operator, context, request):
    paths = output_paths(request)
    # Validate source protection, filenames and duplicate paths before any dialogue.
    science.destinations(request['source'], paths, overwrite=True)
    existing = [str(path) for path in paths if path.exists()]
    if existing:
        # A file selector's window is destroyed after execute returns. Opening
        # a popup there loses the popup, so defer it into the surviving viewer.
        scene = context.scene
        request_json, existing_json = json.dumps(request), json.dumps(existing)
        def confirm():
            candidates = [(window, area) for window in bpy.context.window_manager.windows
                          if window.scene == scene for area in window.screen.areas if area.type == 'VIEW_3D']
            if not candidates:
                scene['frelled_fits_export_status'] = 'Export cancelled. Reopen the viewer to confirm replacement.'
                return None
            window, area = candidates[0]
            region = next(item for item in area.regions if item.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.frelled.confirm_fits_export('INVOKE_DEFAULT',
                    request_json=request_json, existing_json=existing_json)
            return None
        bpy.app.timers.register(confirm, first_interval=.2)
        return {'FINISHED'}
    result, message = execute_request(context, request)
    operator.report({'WARNING'} if result.get('failed') else {'INFO'}, message)
    return {'FINISHED'} if not result.get('failed') or result.get('completed') else {'CANCELLED'}


class ExportPoll:
    @classmethod
    def poll(cls, context):
        from . import jobs, modes
        return bool(context.scene and context.scene.get('frelled_viewer') and
                    context.scene.frelled_analysis.filepath.strip() and regions.selected(context) and
                    not jobs.active and not modes.active_build and not bpy.app.is_job_running('RENDER'))


class FRELLED_OT_mask_fits(ExportPoll, bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.mask_fits'
    bl_label = 'Mask FITS'
    bl_description = 'Save a new FITS file with voxel centres inside the selected regions set to NaN'
    filename_ext = '.fits'
    filter_glob: StringProperty(default='*.fits', options={'HIDDEN'})
    # Our confirmation lists the exact destination and protects the input file.
    check_existing: BoolProperty(default=False, options={'HIDDEN'})

    def invoke(self, context, event):
        try:
            source = source_path(context.scene)
            records(context, True)
            self.filepath = str(source.with_name(science.source_stem(source)+'_masked.fits'))
            return ExportHelper.invoke(self, context, event)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}

    def execute(self, context):
        try:
            request = dict(operation='MASK', source=str(source_path(context.scene)),
                           regions=records(context, True), destination=self.filepath)
            return dispatch(self, context, request)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_OT_make_fits(ExportPoll, bpy.types.Operator):
    bl_idname = 'frelled.make_fits'
    bl_label = 'Make FITS'
    bl_description = 'Save one FITS cubelet per selected region, using its rectangular bounds and preserving world coordinates'
    directory: StringProperty(subtype='DIR_PATH')
    filter_folder: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        try:
            self.directory = str(source_path(context.scene).parent)
            records(context, False)
            context.window_manager.fileselect_add(self)
            return {'RUNNING_MODAL'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}

    def execute(self, context):
        try:
            request = dict(operation='CUBELETS', source=str(source_path(context.scene)),
                           regions=records(context, False), destination=self.directory)
            return dispatch(self, context, request)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_OT_confirm_fits_export(bpy.types.Operator):
    bl_idname = 'frelled.confirm_fits_export'
    bl_label = 'Replace existing FITS outputs?'
    bl_description = 'Replace only the listed output files'
    request_json: StringProperty(options={'HIDDEN'})
    existing_json: StringProperty(options={'HIDDEN'})

    def invoke(self, context, event):
        context.scene['frelled_fits_export_status'] = 'Confirm replacement of existing FITS outputs.'
        return context.window_manager.invoke_props_dialog(self, width=560, confirm_text='Replace files')

    def cancel(self, context):
        context.scene['frelled_fits_export_status'] = 'FITS export cancelled.'

    def draw(self, context):
        layout = self.layout
        layout.label(text='The following files already exist:')
        existing = json.loads(self.existing_json)
        for value in existing[:12]:
            layout.label(text=Path(value).name, icon='FILE')
        if len(existing) > 12:
            layout.label(text=f'And {len(existing)-12} more files in this export.')
        layout.label(text='Folder: '+str(Path(existing[0]).parent))

    def execute(self, context):
        try:
            request = json.loads(self.request_json)
            allowed = {str(Path(value).resolve()).casefold() for value in json.loads(self.existing_json)}
            if any(path.exists() and str(path.resolve()).casefold() not in allowed for path in output_paths(request)):
                raise ValueError('Additional output files now exist. Run the export again to review them.')
            result, message = execute_request(context, request, overwrite=True)
            self.report({'WARNING'} if result.get('failed') else {'INFO'}, message)
            return {'FINISHED'} if not result.get('failed') or result.get('completed') else {'CANCELLED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_PT_fits_operations(AnalysisPanel, bpy.types.Panel):
    bl_label = 'FITS operations'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 7

    def draw(self, context):
        from . import panel_help
        panel_help.heading(self.layout, 'Create FITS files from selected regions', 'fits_operations')
        row = self.layout.row(align=True)
        row.operator('frelled.mask_fits')
        row.operator('frelled.make_fits')
        status = context.scene.get('frelled_fits_export_status', '')
        if status:
            from .ui import wrapped_label
            wrapped_label(self.layout, context, status)


CLASSES = (FRELLED_OT_mask_fits, FRELLED_OT_make_fits,
           FRELLED_OT_confirm_fits_export, FRELLED_PT_fits_operations)
