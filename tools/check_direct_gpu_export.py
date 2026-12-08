"""Camera composition oracle and real Direct GPU figure/animation exports."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import (animation_frames, animation_recording, animation_setup, camera_animation, display_animation,
    direct_gpu, figure_export, geometry, offscreen_capture, opaque_gpu, particle_animation,
    project_folder, projection_gpu, region_annotations, regions, runtime, slice_gpu, work_paths)

OUT = work_paths.directory('export')
checks, timings = [], []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def array(image):
    data = np.empty(image.size[0]*image.size[1]*4, np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(image.size[1], image.size[0], 4)


def state(context):
    scene, space = context.scene, context.space_data
    return (scene.camera, space.camera, space.region_3d.view_perspective,
        space.overlay.show_overlays, space.show_gizmo, space.shading.type,
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage,
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode,
        scene.eevee.taa_samples, scene.eevee.taa_render_samples,
        tuple(context.selected_objects), context.view_layer.objects.active,
        scene.get('frelled_projection'), scene.get('frelled_negative',False),
        tuple((ob.name,ob.hide_get(),ob.display_type) for _,ob in direct_gpu.projection_objects(scene)),
        len(bpy.data.images), len(bpy.data.node_groups))


def raw(context, cam):
    with figure_export.capture_state(context, cam):
        image = offscreen_capture.capture(context, cam)
        try:
            return array(image)
        finally:
            bpy.data.images.remove(image)


def native(context, cam):
    import gpu
    p = cam.data.frelled_image
    view = cam.matrix_world.normalized().inverted()
    projection = cam.calc_matrix_camera(context.evaluated_depsgraph_get(),x=p.width,y=p.height)
    target = gpu.types.GPUOffScreen(p.width,p.height,format='RGBA16F')
    display = [(ob,ob.display_type) for _,ob in direct_gpu.projection_objects(context.scene)]
    try:
        for ob,_ in display: ob.display_type='BOUNDS'
        context.view_layer.update()
        target.draw_view3d(context.scene,context.view_layer,context.space_data,context.region,
                           view,projection,do_color_management=False,draw_background=True)
        with target.bind():
            values = gpu.state.active_framebuffer_get().read_color(0,0,p.width,p.height,4,0,'FLOAT')
            values.dimensions=p.width*p.height*4
            return np.array(values).reshape(p.height,p.width,4)
    finally:
        for ob,value in display: ob.display_type=value
        target.free()


def composition_oracle(context, cam):
    """Known uniform radiance/alpha over a native scene, with no transfer formula reused."""
    import gpu
    p = cam.data.frelled_image
    source,group,reason=direct_gpu.eligible(context.scene)
    check('Composition fixture eligible',not reason)
    previous=direct_gpu.prepare
    renderer=None
    try:
        # A camera-facing quad spans the image for either camera projection.
        view=cam.matrix_world.normalized().inverted()
        matrix=cam.calc_matrix_camera(context.evaluated_depsgraph_get(),x=p.width,y=p.height) @ view
        inverse=(matrix @ source.matrix_world).inverted()
        points=[]
        for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)):
            v=inverse @ Vector((x,y,0,1))
            points.append(tuple(v[i]/v.w for i in range(3)))
        renderer=slice_gpu.Renderer([np.full((2,2),.5,np.float32)],[points],
                                    [[(0,0),(1,0),(1,1),(0,1)]])
        rgba=np.tile(np.array([.2,.4,.7,.4],np.float32),(65536,1))
        renderer.transfer(rgba)
        direct_gpu.prepare=lambda *args,**kwargs:dict(renderer=renderer,reduction=False)
        with figure_export.capture_state(context,cam):
            background=native(context,cam)
            old_depth=opaque_gpu.prepare
            opaque_gpu.prepare=lambda *args,**kwargs:None
            try:
                viewport=gpu.state.viewport_get()
                matrix_before=np.array(gpu.matrix.get_projection_matrix())
                image=offscreen_capture.capture(context,cam)
                try:
                    actual=array(image)
                    expected=background[...,:3]*.6+np.array([.2,.4,.7])*.4
                    error=float(np.max(np.abs(actual[2:-2,2:-2,:3]-expected[2:-2,2:-2])))
                    check(cam.data.type+' independent linear composition oracle',error<.002)
                    check(cam.data.type+' restores GPU viewport and projection',viewport==gpu.state.viewport_get()
                        and np.allclose(matrix_before,gpu.matrix.get_projection_matrix()))
                    context.scene.render.image_settings.file_format='PNG'
                    context.scene.render.image_settings.color_mode='RGB'
                    path=OUT/('oracle-'+cam.data.type+'.png')
                    image.save_render(str(path),scene=context.scene)
                    # Check one colour-management pass using an independent sRGB conversion.
                    linear=actual[...,:3]
                    srgb=np.where(linear<=.0031308,linear*12.92,1.055*np.maximum(linear,0)**(1/2.4)-.055)
                    saved=np.array(Image.open(path))/255.
                    check(cam.data.type+' saved PNG has one sRGB transform',np.max(np.abs(saved-np.clip(srgb[::-1],0,1)))<.009)
                finally:
                    bpy.data.images.remove(image)
            finally:
                opaque_gpu.prepare=old_depth
            # A known opaque patch in front of the synthetic FITS plane must win.
            blocker_points=[]
            for x,y in ((-.2,-.2),(.2,-.2),(.2,.2),(-.2,.2)):
                v=matrix.inverted() @ Vector((x,y,-.5,1))
                blocker_points.append(tuple(v[i]/v.w for i in range(3)))
            mesh=bpy.data.meshes.new('Export depth oracle')
            mesh.from_pydata(blocker_points,[],[(0,1,2,3)])
            blocker=bpy.data.objects.new(mesh.name,mesh)
            context.scene.collection.objects.link(blocker)
            mat=bpy.data.materials.new(mesh.name)
            mat.use_nodes=True
            nodes=mat.node_tree.nodes
            nodes.clear()
            emission=nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value=(.05,.8,.05,1)
            output=nodes.new('ShaderNodeOutputMaterial')
            mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
            mesh.materials.append(mat)
            context.view_layer.update()
            try:
                background=native(context,cam)
                captured=offscreen_capture.capture(context,cam)
                try:
                    result=array(captured)
                    centre=(p.height//2,p.width//2)
                    check(cam.data.type+' camera depth preserves opaque foreground',
                        np.max(np.abs(result[centre]-background[centre]))<.003
                        and background[centre][1]>.6)
                finally: bpy.data.images.remove(captured)
            finally:
                bpy.data.objects.remove(blocker,do_unlink=True)
                bpy.data.meshes.remove(mesh)
                bpy.data.materials.remove(mat)
            # Inject a failure after the native draw, while FITS suppression is active.
            old_draw=renderer.offscreen
            def fail(*args,**kwargs): raise RuntimeError('injected offscreen failure')
            renderer.offscreen=fail
            before_images=len(bpy.data.images)
            before_display=[(ob,ob.display_type) for _,ob in direct_gpu.projection_objects(context.scene)]
            try: offscreen_capture.capture(context,cam)
            except RuntimeError as exc: check(cam.data.type+' GPU failure reported','injected' in str(exc))
            else: raise AssertionError('Injected failure was swallowed')
            finally: renderer.offscreen=old_draw
            check(cam.data.type+' GPU failure restores suppressed FITS',len(bpy.data.images)==before_images
                and all(ob.display_type==value for ob,value in before_display))
    finally:
        direct_gpu.prepare=previous
        if renderer is not None: renderer.close()


def integration(context, cam, target):
    scene=context.scene
    image=cam.data.frelled_image
    image.width,image.height=384,288
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    image.clip_fits=False
    for kind in ('ORTHO','PERSP'):
        cam.data.type=kind
        composition_oracle(context,cam)
    cam.data.type='ORTHO'
    camera_animation.adopt(cam)
    products={}
    for method in (*projection_gpu.MODES,'VELOCITY'):
        scene.frelled.velocity_ui=method=='VELOCITY'
        if method!='VELOCITY': scene.frelled.intensity_shading=method
        before=state(context)
        started=time.perf_counter()
        path=figure_export.capture(context,cam,str(OUT/method),'PNG')
        check(method+' figure dimensions and pixels',Image.open(path).size==(384,288))
        products[method]=np.array(Image.open(path),np.float32)
        check(method+' restores capture state',before==state(context) and not direct_gpu._paused)
        timings.append(dict(method=method,seconds=time.perf_counter()-started))
    check('All six selected methods produce distinct images',len({v.tobytes() for k,v in products.items() if k!='VELOCITY'})==6)
    check('Velocity preserves channel colours',not np.array_equal(products['VELOCITY'],products['ACCUMULATION']))
    check('Native annotation survives composition',np.count_nonzero(
        (products['MAXIMUM'][...,1]>80) & (products['MAXIMUM'][...,0]<10) & (products['MAXIMUM'][...,2]<10))>5)
    # Native scene content remains visible around the scientific image.
    check('Native axes/labels survive composition',np.count_nonzero(np.min(products['MAXIMUM'],axis=2)>80)>50)
    scene.frelled.velocity_ui=False
    scene.frelled.intensity_shading='MAXIMUM'
    cam.data.type='PERSP'
    path=figure_export.capture(context,cam,str(OUT/'perspective'),'PNG')
    check('Real FITS perspective figure',Image.open(path).size==(384,288))
    cam.data.type='ORTHO'
    image.clip_fits=True
    target.scale*=.5
    context.view_layer.update()
    clipped=raw(context,cam)
    figure_export.capture(context,cam,str(OUT/'clipped'),'PNG')
    image.clip_fits=False
    unclipped=raw(context,cam)
    check('Clip FITS changes the exported volume',np.count_nonzero(np.abs(clipped-unclipped)>.01)>100)
    target.scale*=2
    context.view_layer.update()
    # Check native figure options through the new scene-composition route.
    scene.frelled_figures.preset='PRINT'
    image.enable_blackground=True
    print_with=raw(context,cam)
    figure_export.capture(context,cam,str(OUT/'print'),'PNG')
    image.enable_blackground=False
    print_without=raw(context,cam)
    check('Print background and blackground remain available',np.min(print_with[0,0,:3])>.95
        and np.count_nonzero(np.abs(print_with-print_without)>.1)>100)
    image.enable_blackground=True
    scene.frelled_figures.preset='SCREEN'
    extents=np.array(target.dimensions)
    other=regions.create(context,'Other_001','CUBOID',tuple(target.location),np.diag(extents*.3))
    regions.display(other,'WIRE')
    target.select_set(False)
    other.select_set(True)
    context.view_layer.objects.active=other
    scene.frelled_annotations.text='Other'
    scene.frelled_annotations.colour=(1,0,0)
    note=region_annotations.add(context)
    note.location=target.location+Vector((0,-extents[1],extents[2]*.55))
    image.hide_others=True
    isolated=raw(context,cam)
    check('Hide others restores region and annotation visibility',not other.hide_get() and not note.hide_get())
    image.hide_others=False
    together=raw(context,cam)
    check('Hide others excludes another region annotation',np.count_nonzero(np.abs(isolated-together)>.1)>20)
    regions.remove(other)
    target.select_set(True)
    context.view_layer.objects.active=target
    image.hide_others=True
    for fmt in ('JPEG','EPS'):
        path=figure_export.capture(context,cam,str(OUT/('format-'+fmt)),fmt)
        check(fmt+' figure saved through usual path',path.is_file() and path.stat().st_size>100)
    before=state(context)
    (OUT/'blocked.png').mkdir()
    try: figure_export.capture(context,cam,str(OUT/'blocked.png'),'PNG')
    except RuntimeError: pass
    else: raise AssertionError('Missing destination unexpectedly saved')
    check('File save failure restores owned image and capture state',before==state(context) and not direct_gpu._paused)
    # A rejected oversized target must restore selection, camera and viewport state.
    image.width=4097
    before=state(context)
    try: figure_export.capture(context,cam,str(OUT/'oversized'),'PNG')
    except ValueError as exc: check('Bounded size rejected clearly','4096' in str(exc))
    else: raise AssertionError('Oversized target accepted')
    check('Size failure restores capture state',before==state(context) and not direct_gpu._paused)
    scene.frelled_encoding.renderer='EEVEE'
    path=figure_export.capture(context,cam,str(OUT/'eevee'),'PNG')
    check('Existing Eevee native capture route retained',Image.open(path).size==(4097,288))
    scene.frelled_encoding.renderer='GPU'
    image.width,image.height=3840,2160
    old_fov=image.fov
    image.fov*=1.3
    started=time.perf_counter()
    path=figure_export.capture(context,cam,str(OUT/'4k'),'PNG')
    check('3840 x 2160 offscreen export',Image.open(path).size==(3840,2160))
    timings.append(dict(method='4K Maximum',seconds=time.perf_counter()-started))
    image.fov=old_fov
    image.width,image.height=320,240
    p=cam.data.frelled_animation
    p.start,p.end=1,3
    p.turn_frames=8
    p.format='PNG'
    p.filepath=str(OUT/'camera.png')
    scene.frelled.intensity_shading='MEAN'
    old_frame=scene.frame_current
    animation_recording.start(context,cam,asynchronous=False)
    check('Camera animation saved three GPU frames',len(list(OUT.glob('camera_*.png')))==3 and animation_recording.last_result['error']=='')
    check('Camera animation retains method and restores frame',scene.frelled.intensity_shading=='MEAN' and scene.frame_current==old_frame and not direct_gpu._paused)
    check('Turntable changes exported camera orientation',Image.open(OUT/'camera_0001.png').tobytes()!=Image.open(OUT/'camera_0003.png').tobytes())
    scene.frelled.velocity_ui=True
    p.format='MP4'
    p.filepath=str(OUT/'velocity.mp4')
    animation_recording.start(context,cam,asynchronous=False)
    check('Velocity MP4 uses usual encoder',(OUT/'velocity.mp4').is_file() and (OUT/'velocity.mp4').stat().st_size>1000)
    check('Velocity remains enabled after movie',scene.frelled.velocity_enabled and scene.frelled_encoding.renderer=='GPU')
    p.format='PNG'
    p.filepath=str(OUT/'cancel.png')
    job=animation_recording.Recording(context,cam)
    job.capture_frame()
    entries=set(direct_gpu._entries)
    direct_gpu.poll()
    check('Asynchronous capture pause retains prepared GPU resources',bool(entries) and entries==set(direct_gpu._entries))
    job.cancelled=True
    job.finish()
    check('Cancellation restores capture state',not direct_gpu._paused and camera_animation._recording is None)
    # Exercise the separate display-animation frame builder and fixed renderer snapshot.
    project_folder.set_directory(scene,str(OUT/'Project'))
    p.turn_frames=0
    scene.frelled_mapping.product='AXES'
    p.filepath=str(OUT/'display.png')
    start=animation_setup.snapshot(context,1)
    scene.frelled.opacity*=.5
    end=animation_setup.snapshot(context,2)
    record=animation_setup.make_recipe(start,end,animate_camera=False)
    animation_setup.preflight(record)
    check('Display recipe records selected GPU renderer',end['fixed']['renderer']=='GPU')
    # Save a fresh package, then use the real isolated child after the local builder check.
    package=animation_setup.prepare(context,record,OUT/'Project/Animations/GPU')
    frame_root=OUT/'frames'
    frame_root.mkdir()
    scene.frelled_encoding['renderer']=scene.frelled_encoding.bl_rna.properties['renderer'].enum_items['EEVEE'].value
    frames=animation_frames.Frames(context,record,frame_root,lambda *args:None)
    try:
        frames.frame(1)
        frames.frame(2)
        check('Display frame builder restores recorded GPU renderer',scene.frelled_encoding.renderer=='GPU')
        check('Display builder exports velocity and changing opacity',scene.frelled.velocity_enabled
            and Image.open(OUT/'display_0001.png').tobytes()!=Image.open(OUT/'display_0002.png').tobytes())
    finally:
        frames.close()
    return display_animation.start(context,str(package),destination=dict(path=str(OUT/'worker.png'),format='PNG'))


def run():
    yield 1.
    runtime.setup()
    scene=bpy.context.scene
    fixture=Path(bpy.data.filepath)
    fixture_hash=hashlib.sha256(fixture.read_bytes()).hexdigest()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    for _ in range(160):
        if direct_gpu.status(scene)=='Direct GPU (limited occlusion)': break
        yield .1
    else: raise AssertionError(direct_gpu.status(scene))
    with bpy.context.temp_override(area=area,region=region):
        context=bpy.context
        nz,ny,nx=direct_gpu.visible_item(scene)['manifest']['shape']
        extents=np.array((nx,nz*scene.frelled.spectral_stretch,ny))
        target=regions.create(context,'Export_001','CUBOID',tuple(extents/2),np.diag(extents))
        regions.display(target,'WIRE')
        for ob in context.selected_objects: ob.select_set(False)
        target.select_set(True)
        context.view_layer.objects.active=target
        cam=figure_export.create(context,target)
        cam.data.frelled_image.fov=float(max(extents)*1.8)
        cam.location.y-=float(max(extents))
        camera_animation.adopt(cam)
        scene.frelled_annotations.kind='TEXT'
        scene.frelled_annotations.text='GPU export'
        scene.frelled_annotations.scale=float(max(extents)*.045)
        scene.cursor.location=(extents[0]*.1,-extents[1]*.1,extents[2]*1.12)
        annotation=region_annotations.add(context)
        job=integration(context,cam,target)
    for _ in range(1200):
        result=job.poll()
        if result is not None: break
        yield .1
    else:
        job.cancel()
        raise AssertionError('Isolated GPU worker timed out')
    check('Isolated display-animation worker completes',result.get('success') is True)
    check('Isolated worker publishes both frames',len(list(OUT.glob('worker_*.png')))==2)
    for frame in (1,2):
        local=np.array(Image.open(OUT/f'display_{frame:04d}.png'),np.float32)
        worker=np.array(Image.open(OUT/f'worker_{frame:04d}.png'),np.float32)
        check(f'Isolated worker frame {frame} retains GPU colours',np.mean(np.abs(local-worker))<2.)
    check('Input fixture blend preserved',hashlib.sha256(fixture.read_bytes()).hexdigest()==fixture_hash)
    with bpy.context.temp_override(area=area,region=region):
        figure_export.view(bpy.context,cam)
        area.spaces.active.show_region_ui=True
    yield .5
    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Figures'
    yield .5
    bpy.ops.screen.screenshot(filepath=str(OUT/'figure-panels.png'))
    with bpy.context.temp_override(area=area,region=region):
        owned=[e['renderer'] for e in direct_gpu._entries.values()]
        direct_gpu.unregister()
        check('Unregister releases export GPU targets',not direct_gpu._entries and all(r.target is None for r in owned))
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,timings=timings,blender=bpy.app.version_string),indent=2),encoding='utf-8')
    print('DIRECT_GPU_EXPORT_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try: return next(flow)
    except StopIteration: return None
    except Exception:
        error=traceback.format_exc()
        print(error,flush=True)
        (OUT/'failure.txt').write_text(error,encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
flow=run()
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
