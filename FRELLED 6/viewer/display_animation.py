"""Stage 16 snapshot controls and the owned external render job."""
import json
from functools import lru_cache
from pathlib import Path
import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ImportHelper
from .animation_modules import recipe, client
from . import animation_setup, figure_export, camera_animation, project_folder

active = None
last_result = None


@lru_cache(maxsize=1)
def _preview_record(path, modified, size):
    """Read only output metadata. Full frame validation belongs to Prepare/Run."""
    path = Path(path)
    raw = json.loads(path.read_text(encoding='utf-8'))
    root = (path.parent/raw.get('project_root', '../..')).resolve()
    return dict(end=dict(region=raw['end']['region']), output=recipe.resolve(raw['output'], root))


def preview_record(package):
    path = Path(bpy.path.abspath(package))
    if path.is_dir(): path /= 'animation.json'
    stat = path.stat()
    return _preview_record(str(path), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=2)
def endpoint_frame(raw):
    return json.loads(raw)['frame']


def short_path(scene, path):
    """Show project subdirectories without expanding them into absolute paths."""
    from . import project_folder
    path = Path(path)
    try: return path.relative_to(project_folder.directory(scene)).as_posix()
    except (ValueError, OSError): return (Path(path.parent.name)/path.name).as_posix()


def invalidate(self, context):
    self.dirty = True


class FRELLED_DisplayAnimationSettings(bpy.types.PropertyGroup):
    frame: IntProperty(name='Frame', default=1, min=1,
        description='Animation frame assigned by "Set start display" or "Set end display". The displayed 2D slice is recorded separately')
    animate_fits: BoolProperty(name='Animate FITS', default=False, update=invalidate,
        description='Use numbered FITS files for the volume active in both displays, for example cube_001.fits')
    animate_camera: BoolProperty(name='Animate camera', default=True, update=invalidate,
        description='Interpolate camera controls, or use the rotation configured in "Advanced camera/animation control"')
    start_display: StringProperty(options={'HIDDEN'})
    end_display: StringProperty(options={'HIDDEN'})
    package: StringProperty(name='Prepared animation', options={'PATH_SUPPORTS_BLEND_RELATIVE'},
        description='Prepared animation.json file to render with "Run animation"')
    dirty: BoolProperty(default=False, options={'HIDDEN'})
    status: StringProperty(default='', options={'SKIP_SAVE'})


class FRELLED_OT_animation_display(bpy.types.Operator):
    bl_idname = 'frelled.animation_display'
    bl_label = 'Set animation display'
    bl_description = 'Record the current display settings and animation frame'
    endpoint: EnumProperty(items=[('start','Start',''),('end','End','')])

    def execute(self, context):
        p = context.scene.frelled_display_animation
        try:
            state = animation_setup.snapshot(context,p.frame)
            setattr(p,self.endpoint+'_display',json.dumps(state,allow_nan=False))
            p.dirty = True
            p.status = self.endpoint.capitalize()+f' display recorded at frame {p.frame}'
        except Exception as exc:
            self.report({'ERROR'},str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_prepare_display_animation(bpy.types.Operator):
    bl_idname = 'frelled.prepare_display_animation'
    bl_label = 'Prepare animation'
    bl_description = 'Save a reusable animation setup from the recorded start and end displays'

    @project_folder.output_operation()
    def execute(self, context):
        p = context.scene.frelled_display_animation
        try:
            if not p.start_display or not p.end_display:
                raise ValueError('Use "Set start display" and "Set end display" first.')
            record = animation_setup.make_recipe(json.loads(p.start_display),json.loads(p.end_display),
                animate_camera=p.animate_camera,animate_fits=p.animate_fits)
            p.package = str(animation_setup.prepare(context,record))
            p.dirty = False
            p.status = 'Animation ready. To render, use "Run animation" or see the instructions in "Animations".'
            self.report({'INFO'},p.status)
        except Exception as exc:
            self.report({'ERROR'},str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_choose_display_animation(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.choose_display_animation'
    bl_label = 'Open prepared animation'
    bl_description = 'Select an earlier prepared animation.json file'
    filter_glob: StringProperty(default='*.json',options={'HIDDEN'})

    def execute(self, context):
        try:
            record,path,_ = recipe.read(self.filepath)
            p = context.scene.frelled_display_animation
            p.package, p.dirty = str(path), False
            p.status = f'Prepared frames {record["start"]["frame"]}–{record["end"]["frame"]}'
        except Exception as exc:
            self.report({'ERROR'},str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


def output(context, record):
    cam = figure_export.selected_camera(context)
    if cam is None:
        owner = next((ob for ob in context.scene.objects if ob.get('frelled_animation_id')==record['end']['region']),None)
        cam = figure_export.camera_for(context.scene,owner) if owner else None
    if cam:
        return dict(path=str(camera_animation.output_path(context.scene,cam)),format=cam.data.frelled_animation.format)
    return record['output']


def start(context, package, *, overwrite=False, destination=None):
    global active
    from . import operations
    if operations.busy(): raise ValueError('Finish or cancel the current operation first.')
    record,path,_ = recipe.read(package)
    destination = destination or output(context,record)
    active = client.run(path,overwrite=overwrite,output=destination)
    scene = context.scene
    printed = 0
    def tick():
        global active,last_result
        nonlocal printed
        if active is None: return None
        result = active.poll()
        p = scene.frelled_display_animation
        progress = active.progress
        timings = (result if result is not None else progress).get('timings', [])
        for timing in timings[printed:]:
            if timing.get('message'): print('FRELLED: '+timing['message'],flush=True)
        printed = max(printed,len(timings))
        p.status = progress.get('status','Rendering')
        if result is not None:
            last_result = result
            active = None
            p.status = result['status']+f'. {result.get("frames",0)} frames written.'
            if result.get('error'):
                p.status += ' '+result['error']
                print('FRELLED: '+p.status,flush=True)
        for window in bpy.context.window_manager.windows:
            if window.scene == scene:
                for area in window.screen.areas: area.tag_redraw()
        return None if active is None else .1
    bpy.app.timers.register(tick,first_interval=.1)
    return active


class FRELLED_OT_run_display_animation(bpy.types.Operator):
    bl_idname = 'frelled.run_display_animation'
    bl_label = 'Run animation'
    bl_description = 'Render the prepared animation as numbered images using "Movie location"'
    overwrite: BoolProperty(default=False,options={'HIDDEN','SKIP_SAVE'})

    def invoke(self, context, event):
        try:
            p = context.scene.frelled_display_animation
            if p.dirty: raise ValueError('Use "Prepare animation" after changing the displays or animation options.')
            record,_,_ = recipe.read(bpy.path.abspath(p.package))
            collisions = [path for path in recipe.frame_paths(record,output(context,record)) if path.exists()]
            if collisions:
                self.overwrite = True
                return context.window_manager.invoke_confirm(self,event,title='Replace animation images?',
                    message=f'{len(collisions)} existing images would be replaced.',confirm_text='Replace images',icon='WARNING')
        except Exception as exc:
            self.report({'ERROR'},str(exc)); return {'CANCELLED'}
        return self.execute(context)

    def execute(self, context):
        p = context.scene.frelled_display_animation
        try:
            if not p.package: raise ValueError('Prepare or open an animation first.')
            if p.dirty: raise ValueError('Use "Prepare animation" after changing the displays or animation options.')
            start(context,bpy.path.abspath(p.package),overwrite=self.overwrite)
            p.status = 'Starting animation'
        except Exception as exc:
            self.report({'ERROR'},str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


def cancel():
    global active,last_result
    if active:
        last_result = active.cancel()
        active = None


class FRELLED_OT_cancel_display_animation(bpy.types.Operator):
    bl_idname = 'frelled.cancel_display_animation'
    bl_label = 'Cancel'
    bl_description = 'Stop the animation and keep images already completed'

    def execute(self, context):
        cancel()
        context.scene.frelled_display_animation.status = 'Cancelled. Completed images retained.'
        return {'FINISHED'}


class FRELLED_PT_display_animation(bpy.types.Panel):
    bl_label = 'Animate ALL THE THINGS!'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 5
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from . import panel_help
        p = context.scene.frelled_display_animation
        layout = self.layout
        help_row = layout.row()
        help_row.alignment = 'RIGHT'
        panel_help.button(help_row, 'figures_display_animation')
        row = layout.row(align=True)
        row.prop(p,'animate_fits'); row.prop(p,'animate_camera'); row.prop(p,'frame')
        row = layout.row(align=True)
        for endpoint in ('start','end'):
            row.operator('frelled.animation_display',text='Set '+endpoint+' display').endpoint=endpoint
        if p.start_display or p.end_display:
            labels = []
            for name in ('start','end'):
                raw = getattr(p,name+'_display')
                if raw: labels.append(name.capitalize()+': '+str(endpoint_frame(raw)))
            layout.label(text='   '.join(labels))
        row = layout.row(align=True)
        row.operator('frelled.prepare_display_animation')
        row.operator('frelled.run_display_animation')
        row = layout.row(align=True)
        row.prop(p,'package',text='',placeholder='Load a prepared animation setup here')
        row.operator('frelled.choose_display_animation',text='',icon='FILE_FOLDER')
        if p.package:
            try:
                record = preview_record(p.package)
                path,fmt = recipe.output_path(record,output(context,record))
                from .ui import wrapped_label
                wrapped_label(layout,context,f'{fmt} sequence: {short_path(context.scene,path)}')
            except (ValueError,OSError,KeyError): pass
        if p.status:
            from .ui import wrapped_label
            wrapped_label(layout,context,p.status)
        if active: layout.operator('frelled.cancel_display_animation',text='Cancel')


@persistent
def before_load(_):
    cancel()
    _preview_record.cache_clear()
    endpoint_frame.cache_clear()


CLASSES = (FRELLED_DisplayAnimationSettings,FRELLED_OT_animation_display,FRELLED_OT_prepare_display_animation,
           FRELLED_OT_choose_display_animation,FRELLED_OT_run_display_animation,
           FRELLED_OT_cancel_display_animation,FRELLED_PT_display_animation)
