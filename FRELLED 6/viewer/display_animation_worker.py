"""Explicit entry point for a contained, unattended graphics-capable Blender worker."""
import json
from contextlib import ExitStack
from importlib import import_module
from pathlib import Path
import sys
import time
import traceback

import bpy

sys.dont_write_bytecode = True
INSTALLATION = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(INSTALLATION))
args = sys.argv[sys.argv.index('--')+1:]
if '--contained' not in args or sys.stdin.readline().strip() != 'FRELLED_START':
    raise RuntimeError('Animation worker requires process-tree ownership.')
request = json.loads(Path(args[0]).read_text(encoding='utf-8'))
job = Path(request['job']).resolve()
extension = request.get('extension_module')
VIEWER = extension + '.viewer' if extension else 'viewer'
ANIMATION = extension + '.frelled_animation' if extension else 'frelled_animation'
recipe = import_module(ANIMATION + '.recipe')


def modules(*names):
    return tuple(import_module(VIEWER + '.' + name) for name in names)

state = dict(runner=None,frame=None,initialized=False)
preview = ExitStack()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(job/'transient')
if Path(bpy.utils.user_resource('CONFIG')).resolve() != job/'config':
    raise RuntimeError('Animation worker preferences are not isolated.')


def progress(message, stats=None):
    recipe.write_json(job/'progress.json',dict(stats or {},status=message))
    print('FRELLED: '+message,flush=True)


def finish(result):
    runner = state['runner']
    if runner: runner.close()
    preview.close()
    viewer = sys.modules.get(VIEWER)
    result['runtime'] = dict(viewer_module=VIEWER, viewer_file=getattr(viewer, '__file__', None),
                             worker=str(Path(__file__).resolve()))
    recipe.write_json(job/'result.json',result)
    bpy.ops.wm.quit_blender()


def stop_runtime():
    runtime, = modules('runtime')
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn): bpy.app.timers.unregister(fn)


def view_context():
    window = bpy.context.window or next(iter(bpy.context.window_manager.windows),None)
    if window is None: raise RuntimeError('Blender did not create a rendering window.')
    area = next((a for a in window.screen.areas if a.type=='VIEW_3D'),None)
    if area is None:
        area = window.screen.areas[0]; area.type='VIEW_3D'
    region = next(r for r in area.regions if r.type=='WINDOW')
    return dict(window=window,area=area,region=region)


def load_scene(path):
    viewer = import_module(VIEWER)
    viewer.register()
    # Prepared snapshots and user-selected FRELLED viewers are trusted projects, as in the maintained launcher.
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=True)
    bpy.context.preferences.use_preferences_save = False
    project_assets, runtime = modules('project_assets', 'runtime')
    project_assets.restore_all()
    with bpy.context.temp_override(**view_context()):
        runtime.setup()
    stop_runtime()


def prepare():
    animation_setup, analysis, regions, figure_export, project_folder, jobs, modes, volumes = modules('animation_setup', 'analysis', 'regions', 'figure_export', 'project_folder', 'jobs', 'modes', 'volumes')
    config = request['config']
    scene = bpy.context.scene
    destination = Path(request['destination']).resolve()
    # Existing viewers retain their project. A new config explicitly chooses one, or destination's project ancestor.
    if config.get('project'):
        project_folder.set_directory(scene,str(Path(config['project']).resolve()))
    elif not scene.frelled_project.directory:
        root = next((p.parent for p in destination.parents if p.name=='Animations'),destination.parent)
        project_folder.set_directory(scene,str(root))
    if config.get('fits'):
        scene.frelled.filepath = str(Path(config['fits']).resolve())
        # This graphics worker is unattended. Borrow immutable image sets in
        # place rather than opening a location dialog or relocating user assets.
        jobs.start_job(scene,'auto',reuse_location='KEEP')
        while jobs.active:
            jobs.poll_job()
            time.sleep(.01)
        if not scene.get('frelled_dataset'): raise RuntimeError(scene.frelled.status)
    particle = None
    if config.get('particle'):
        particle_setup, = modules('particle_setup')
        particle = particle_setup.create(scene, config['particle'], config.get('start', {}).get('frame', 1))
    if not scene.get('frelled_dataset') and not any(c.loaded for c in scene.frelled_particles.components):
        raise ValueError('Supply a viewer with loaded data or particles, or a FITS file.')
    if config.get('mode') and config['mode'] != modes.current(scene):
        modes.request_mode(scene,config['mode'])
        while modes.active_build:
            modes.poll(); time.sleep(.01)
    target = scene.objects.get(config.get('region',''))
    if target is None:
        if not scene.get('frelled_dataset'):
            if particle is None:
                raise ValueError('Choose an existing region for a particle-only animation.')
            target = particle_setup.region(bpy.context, particle)
        figure_export, = modules('figure_export')
        if target is None:
            try: target = figure_export.owner(bpy.context)
            except ValueError: target = None
    if target is None:
        scene.frelled_regions.shape = 'WHOLE_CUBE'
        target = regions.add(bpy.context)
    for ob in bpy.context.selected_objects: ob.select_set(False)
    target.hide_set(False); target.select_set(True)
    bpy.context.view_layer.objects.active = target
    cam = figure_export.create(bpy.context,target)
    if 'image' in config: assign(cam.data.frelled_image,config['image'])
    # FOV zero retains the ordinary region fit. Explicit camera configuration is applied in each rendered frame.
    record = animation_setup.configure_endpoints(bpy.context,config)
    progress('Validating animation')
    path = animation_setup.prepare(bpy.context,record,destination)
    finish(dict(success=True,status='Prepared',package=str(path),summary=record['summary']))


def assign(group, values):
    apply = import_module(VIEWER + '.animation_frames').assign
    apply(group,values)


def tick():
    try:
        if not state['initialized']:
            state['initialized'] = True
            if request['operation']=='prepare':
                config = request['config']
                load_scene(Path(config.get('viewer',INSTALLATION/'FRELLED_v6.0.0_dev.blend')).resolve())
                with bpy.context.temp_override(**view_context()): prepare()
                return None
            record,package,root = recipe.read(request['package'])
            progress('Checking prepared sources')
            animation_setup, = modules('animation_setup')
            animation_setup.preflight(record,progress,verify_saved=True)
            if request['operation']=='validate':
                if not (package.parent/record['scene']).is_file(): raise ValueError('Prepared scene snapshot is missing.')
                finish(dict(success=True,status='Validated',summary=record['summary']))
                return None
            load_scene(package.parent/record['scene'])
            if request['operation']=='prepare_displays':
                display_files = import_module(ANIMATION + '.display_files')
                write_display_file, schema = display_files.write_display_file, display_files.schema
                record = request['record']
                with bpy.context.temp_override(**view_context()):
                    path = animation_setup.prepare(bpy.context,record,request['destination'])
                for values in request['displays']:
                    write_display_file(path.parent/'DisplayFiles'/f'display_{values["FRAME"]:04d}.txt',
                                       values,descriptions=schema(record))
                finish(dict(success=True,status='Prepared',package=str(path),summary=record['summary']))
                return None
            Frames = import_module(VIEWER + '.animation_frames').Frames
            with bpy.context.temp_override(**view_context()):
                state['runner'] = Frames(bpy.context,record,job/'transient',progress,
                    output=request.get('output'),interval=request.get('interval'),overwrite=request.get('overwrite',False))
            # Frame preparation removes transient images between timer calls.
            # Explicit captures bypass this pause. The idle preview must not
            # request an interactive fallback while those images are absent.
            direct_gpu, = modules('direct_gpu')
            preview.enter_context(direct_gpu.suspended(bpy.context.scene))
            state['frame'] = state['runner'].first
            return .2
        runner = state['runner']
        if state['frame'] > runner.last:
            finish(dict(runner.stats,success=True,status='Complete',output=str(runner.output)))
            return None
        with bpy.context.temp_override(**view_context()):
            # bpy.context is a live proxy. Store it only while the view override is active.
            runner.context = bpy.context
            runner.frame(state['frame'])
        state['frame'] += 1
        return .001
    except Exception as exc:
        traceback.print_exc()
        stats = state['runner'].stats if state['runner'] else {}
        finish(dict(stats,success=False,status='Failed',error=str(exc),traceback=traceback.format_exc()))
        return None


bpy.app.timers.register(tick,first_interval=.5,persistent=True)
