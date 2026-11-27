"""Stage 39C native clipping, mixed mesh review and production capture checks."""
import sys, traceback, json, math
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'tools'),str(REPO/'FRELLED 6')]
import check_stage39b as base
from check_stage39b import bpy,np,Vector,geometry,runtime,regions,modes,figure_export,gpu
from viewer import gpu_clipping,figure_preview,view_clipping,animation_recording,camera_animation,slice_gpu
from mathutils import Matrix
from types import SimpleNamespace
metrics=[]


def override():
    return bpy.context.temp_override(area=base.area,region=next(r for r in base.area.regions if r.type=='WINDOW'))


def capture_snapshot(scene, view):
    render=scene.render
    return dict(camera=scene.camera,local_camera=view.camera,perspective=view.region_3d.view_perspective,
        overlay=view.overlay.show_overlays,gizmos=view.show_gizmo,shading=view.shading.type,
        clipping=view.region_3d.use_clip_planes,samples=(scene.eevee.taa_samples,scene.eevee.taa_render_samples),
        render=tuple(getattr(render,k) for k in ('resolution_x','resolution_y','resolution_percentage',
            'pixel_aspect_x','pixel_aspect_y','use_border','use_crop_to_border','film_transparent','filepath')),
        image=tuple(getattr(render.image_settings,k) for k in ('media_type','file_format','color_mode','color_depth')))


def scenario():
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    scene=bpy.context.scene
    base.area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
    view=base.area.spaces.active
    view.show_region_ui=view.show_region_toolbar=False
    view.overlay.show_overlays=False;view.show_gizmo=False
    view.shading.type='MATERIAL';view.shading.use_scene_world=True
    view.region_3d.use_clip_planes=False;view.region_3d.view_perspective='ORTHO'
    view.region_3d.view_rotation=Vector((.65,-1,.4)).to_track_quat('Z','Y')
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1
    scene.render.preview_pixel_size='1'
    scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    scene.frelled.opacity=.1;scene.frelled.scheme='viridis';geometry.set_appearance(scene)
    geometry.apply_projection(scene,'XY',True)
    runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    bpy.context.view_layer.update()
    source=base.source(scene)
    coords=[source.matrix_world @ v.co for v in source.data.vertices]
    centre=Vector(tuple((min(p[i] for p in coords)+max(p[i] for p in coords))/2 for i in range(3)))
    extent=Vector(tuple(max(p[i] for p in coords)-min(p[i] for p in coords) for i in range(3)))
    scene.frelled_encoding.renderer='GPU';yield from base.settle(scene)
    baseline=base.captures('unclipped')
    with override():
        # Native plane property is the same world-space contract used by Alt+B.
        view.region_3d.clip_planes=((1,0,0,-centre.x),(-1,0,0,centre.x+extent.x),
                                   (0,1,0,10000),(0,-1,0,10000),(0,0,1,10000),(0,0,-1,10000))
    for name in ('viewport','region','combined','camera'):
        view.region_3d.use_clip_planes=name in {'viewport','combined'}
        scene.frelled.region_clip=name in {'region','combined'}
        if name=='region':
            with override():
                owner=regions.create(bpy.context,'GPUclip_001','CUBOID',centre,np.diag(tuple(extent*.55)))
                owner.rotation_euler.z=.22
                regions.display(owner,'WIRE')
        if name=='camera':
            with override():cam=figure_export.create(bpy.context,owner)
            cam.data.frelled_image.width=160;cam.data.frelled_image.height=120
            cam.data.frelled_image.clip_fits=True
            scene.camera=cam;view.region_3d.view_perspective='CAMERA'
        with override():
            view_clipping.sync(scene,view,force=True)
            figure_preview.sync(scene,view,bpy.context.view_layer,bpy.context.evaluated_depsgraph_get())
        scene.frelled_encoding.renderer='EEVEE';base.area.tag_redraw();yield 1.
        native=base.captures(name+'-eevee')
        scene.frelled_encoding.renderer='GPU';yield from base.settle(scene)
        direct=base.captures(name+'-gpu')
        error=float(np.abs(native-direct).mean())
        metrics.append(dict(case=name,mean_error=error))
        base.check(name+' clipping keeps Direct GPU active',base.active(scene))
        base.check(name+' native/direct mean RGB error below .008',error<.008)
        if name=='viewport':base.check('Viewport clipping changes the visible image',float(np.abs(baseline-direct).mean())>.0001)
    # Test that local-plane conversion remains equivalent after a world transform.
    with override():
        world=Matrix.Translation((30,-10,4)) @ Matrix.Rotation(.4,4,'Z')
        data=gpu_clipping.Buffer(); data.set([(1,2,3,4)],world)
        local=Vector((.2,.4,.8,1)); p=Vector((1,2,3,4))
        base.check('Clipping coefficients preserve transformed signed distances',
                   abs(Vector(data.signature[0]).dot(local)-p.dot(world@local))<1e-5)
    # True production still-image route and cancellation/failure restoration.
    saved=capture_snapshot(scene,view)
    with override():
        path=figure_export.capture(bpy.context,cam,str(base.OUT/'clipped.png'),'PNG')
    base.check('Clipped production figure is saved',Path(path).is_file())
    base.check('Still image restores viewport/render/camera state',capture_snapshot(scene,view)==saved)
    scene.frelled_encoding.renderer='EEVEE'
    with override():native_path=figure_export.capture(bpy.context,cam,str(base.OUT/'clipped-native.png'),'PNG')
    with base.Image.open(path) as a,base.Image.open(native_path) as b:
        error=float(np.abs(np.asarray(a,np.float32)-np.asarray(b,np.float32)).mean()/255)
        base.check('GPU-requested export matches native Eevee export within .002 RGB',error<.002)
    scene.frelled_encoding.renderer='GPU'
    yield from base.settle(scene)
    old_frame=scene.frame_current
    p=cam.data.frelled_animation
    p.start=1;p.end=2;p.format='PNG';p.filepath=str(base.OUT/'short.png');p.turn_frames=12
    saved=capture_snapshot(scene,view)
    with override():
        job=animation_recording.start(bpy.context,cam,asynchronous=True)
        if bpy.app.timers.is_registered(job.timer):bpy.app.timers.unregister(job.timer)
        base.check('Animation capture explicitly suspends Direct GPU',gpu._paused.get(scene.as_pointer())==1)
        for _ in range(3):job.step()
    base.check('Two-frame production animation saves both frames',job.done and len(job.frames)==2 and all(Path(f).is_file() for f in job.frames))
    with base.Image.open(job.frames[0]) as a,base.Image.open(job.frames[1]) as b:
        base.check('Short animation contains changing camera views',not np.array_equal(np.asarray(a),np.asarray(b)))
    base.check('Animation success restores renderer and frame',not gpu._paused and scene.frelled_encoding.renderer=='GPU' and scene.frame_current==old_frame)
    base.check('Animation success restores viewport/render/camera state',capture_snapshot(scene,view)==saved)
    for fail in (False,True):
        saved=capture_snapshot(scene,view)
        with override():
            job=animation_recording.start(bpy.context,cam,asynchronous=True)
            if bpy.app.timers.is_registered(job.timer):bpy.app.timers.unregister(job.timer)
            if fail:
                def broken():raise RuntimeError('Injected capture failure')
                job.capture_frame=broken;job.step()
            else:animation_recording.cancel()
        base.check(('Failure' if fail else 'Cancellation')+' restores animation capture state',
                   job.done and not gpu._paused and camera_animation._recording is None and scene.frame_current==old_frame)
        base.check(('Failure' if fail else 'Cancellation')+' restores viewport/render/camera state',capture_snapshot(scene,view)==saved)
    yield from base.settle(scene)
    base.check('Direct GPU resumes after all capture paths',base.active(scene))
    # A bounded artifact investigation: simple and complex mesh silhouettes,
    # two useful resolutions and three view rotations. No speculative bias fix.
    view.region_3d.view_perspective='ORTHO';scene.frelled.region_clip=False
    for ob in regions.regions(scene):ob.hide_set(True)
    with override():
        bpy.ops.mesh.primitive_monkey_add(size=extent.x*.3,location=centre)
        monkey=bpy.context.object
        for coll in list(monkey.users_collection):coll.objects.unlink(monkey)
        scene.collection.objects.link(monkey);regions.set_colour(monkey,(.8,.1,.1))
    for pixel in ('1','2'):
        scene.render.preview_pixel_size=pixel
        for i,direction in enumerate(((.65,-1,.4),(.2,-1,.8),(-.7,-1,.2))):
            view.region_3d.view_rotation=Vector(direction).to_track_quat('Z','Y')
            base.area.tag_redraw();yield .5
            base.captures('monkey-'+pixel+'-'+str(i))
    base.check('Mixed-mesh review captures complete without fallback',base.active(scene))
    # Offline mixed-scene smoke, using the actual product material/render classes.
    from viewer import region_annotations,surveys,particle_render,vector_render,opaque_gpu
    owner.hide_set(False)
    for ob in scene.objects:ob.select_set(False)
    owner.select_set(True);bpy.context.view_layer.objects.active=owner
    with override():
        for kind in ('ARROW','TEXT'):
            scene.frelled_annotations.kind=kind;scene.frelled_annotations.scale=extent.x*.08
            scene.cursor.location=centre+Vector((extent.x*.4,0,0))
            region_annotations.add(bpy.context)
        bpy.ops.mesh.primitive_plane_add(size=extent.x*.3,location=centre+Vector((-extent.x*.35,0,0)),rotation=(math.pi/2,0,0))
        survey=bpy.context.object
        for coll in list(survey.users_collection):coll.objects.unlink(survey)
        scene.collection.objects.link(survey)
    image=bpy.data.images.new('Offline survey fixture',width=2,height=2)
    image.pixels=[.1,.8,.1,1]*4
    values=dict(brightness=1,contrast=1,opacity=.5,display='OPAQUE',palette='GREY')
    survey['frelled_survey']='stage39c';survey['frelled_mapping_region']=owner
    survey.data.materials.append(surveys.material(image,'stage39c',True,values))
    surveys.apply_appearance(survey,values)
    base.check('Opaque survey material is recognised by the depth pass',opaque_gpu.opaque_source(survey.active_material) is False)
    values['display']='TRANSPARENT';surveys.apply_appearance(survey,values)
    base.check('Transparent survey material does not become an opaque blocker',opaque_gpu.opaque_source(survey.active_material) is None)
    points=np.array([[*(centre+Vector((i*extent.x*.3,0,0))),extent.x*.015,1,.2,1,1] for i in (-1,0,1)],np.float32)
    particles=particle_render.QuadRenderer(scene);particles.update(points)
    arrows=vector_render.GPUVectors(np.array([[*p[:3],0,0,extent.x*.1] for p in points],np.float32))
    props=SimpleNamespace(length=1,thickness=1,arrow_size=1,line_colour=(1,1,0),arrow_colour=(1,1,0))
    drawn=[];failure=[]
    def extra():
        try:
            particles.draw();arrows.draw(props);drawn.append(True)
        except Exception:failure.append(traceback.format_exc())
    handle=bpy.types.SpaceView3D.draw_handler_add(extra,(),'WINDOW','POST_VIEW')
    try:
        base.area.tag_redraw();yield .6
        base.captures('mixed-products')
        base.check('Actual particle and vector shaders draw with Direct GPU',bool(drawn) and not failure and base.active(scene))
    finally:
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW');particles.close();arrows.close()
    (base.OUT/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')


bpy.ops.wm.open_mainfile(filepath=str(REPO.parent/'Beta Release Testing/G39/a7/p/temp/quit.blend'),use_scripts=True)
sequence=scenario()
def tick():
    try:return next(sequence)
    except StopIteration:base.finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();base.finish(error);return None
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
