"""Known-value channel/opacity checks and native velocity display lifecycle."""
import json
import copy
import os
from pathlib import Path
import sys
import traceback
import uuid
from types import SimpleNamespace

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Vector
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO/'FRELLED 6'), str(REPO/'tools')]
from viewer import (auto_data_levels, direct_gpu, display_parameters, geometry, jobs,
                    lookup_transfer, modes, palettes, projection_gpu, renderer_transition,
                    runtime, saving, shader_transfer, slice_gpu, spectral, transfer, ui, volumes, work_paths)
from check_renderer_dialogs import capture, button
import check_renderer_dialogs as dialogs
from check_renderer_modes import panel_picture
import check_renderer_modes as pictures

OUT = work_paths.directory('velocity')
checks = []
errors = []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def numerical():
    p = SimpleNamespace(contrast=1.3, brightness=.07, opacity=.6, clip_alpha=.08,
        affect_transparency=True, base_colour=(.2,.7,.4), scheme='plasma',
        velocity_scheme='jet', velocity_enabled=True)
    group = geometry.appearance_group('velocity-oracle', p)
    width, height, count = 11, 7, 7
    uvs = [[(0,0),(1,0),(1,1),(0,1)]]*3
    points = [[(-1,-1,z),(1,-1,z),(1,1,z),(-1,1,z)] for z in (-.4,0,.4)]
    codes = np.array([0,19000,53000],dtype=np.float32)
    scalars = [np.full((height,width),code/65535,dtype=np.float32) for code in codes]
    for logarithmic in (False, True):
        settings = dict(low=1.,high=10.,log=logarithmic)
        shader_transfer.configure(group, settings, not logarithmic, False)
        display_parameters.update(group, [0,1,0,1,p.opacity,p.clip_alpha,p.contrast,.5+p.brightness,
            *p.base_colour,float(p.affect_transparency),1,1,count,0]
            + transfer.display_parameters(1.,10.,not logarithmic) + [0.]*4)
        config = dict(encoding=settings,alpha_range=(1.,10.),colour_range=(1.,10.),
            alpha_log=not logarithmic,colour_log=False,opacity=p.opacity,clip=p.clip_alpha,
            contrast=p.contrast,brightness=p.brightness,affect=True,scheme=p.scheme,tint=p.base_colour)
        # The independent CPU transfer determines opacity, including encoded zero.
        alpha = lookup_transfer.table(config).reshape(-1,4)[codes.astype(int),3]
        for projection, q in [('XY',[3.5/count]*4),('XZ',[0,0,1,1]),('ZY',[0,1,1,0])]:
            coords = [q]*3
            r = slice_gpu.Renderer(scalars, points, uvs, continuous=True, spectral_coords=coords, limit=16)
            try:
                for scheme in ('jet','viridis'):
                    from viewer import velocity
                    velocity.palette(group, 'velocity-oracle', scheme)
                    r.float_transfer(group)
                    fraction = (np.full((height,width),3/count) if projection=='XY' else
                        np.repeat(np.arange(height)[:,None]/count,width,axis=1) if projection=='XZ' else
                        np.repeat((np.floor((np.arange(width)+.5)/width*count)/count)[None,:],height,axis=0))
                    rgb = palettes.table(scheme)[np.minimum(np.floor(fraction*256).astype(int),255),:3]
                    for reverse in (False, True):
                        actual = slice_gpu.pixels(r.offscreen(width,height,Matrix.Identity(4),reverse,format='RGBA32F'))
                        expected = np.zeros_like(actual)
                        for a in alpha[::-1] if reverse else alpha:
                            expected[:,:,:3] = rgb*a+expected[:,:,:3]*(1-a)
                            expected[:,:,3] = a+expected[:,:,3]*(1-a)
                        error = float(np.max(np.abs(actual-expected)))
                        errors.append(error)
                        check(f'Known channel colours and opacity {logarithmic=} {projection} {scheme} {reverse=}', error < 3e-5)
            finally:
                r.close()
    geometry.dispose_dataset('velocity-oracle')


def settle(scene):
    for _ in range(240):
        yield .05
        if jobs.active or modes.active_build or renderer_transition.busy():
            continue
        if scene.frelled_encoding.renderer == 'GPU' and direct_gpu.status(scene) != 'Direct GPU (limited occlusion)':
            continue
        yield .2
        return
    raise AssertionError((direct_gpu.status(scene), scene.frelled.status))


def eevee_reference():
    """Compare the real native material graph with the GPU, including slice order."""
    scene = bpy.data.scenes.new('Velocity Eevee reference')
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 1
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '32'
    cam = bpy.data.cameras.new('Velocity reference camera')
    camera = bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location.z = 3
    cam.type = 'ORTHO';cam.ortho_scale = 2
    p = SimpleNamespace(contrast=1.2,brightness=.05,opacity=.6,clip_alpha=.01,
        affect_transparency=True,base_colour=(.3,.6,.9),scheme='plasma',velocity_scheme='jet',velocity_enabled=True)
    group = geometry.appearance_group('velocity-native',p)
    shader_transfer.configure(group,dict(low=0.,high=1.,log=False),False,False)
    display_parameters.update(group,[0,1,0,1,p.opacity,p.clip_alpha,p.contrast,.5+p.brightness,
        *p.base_colour,1,1,1,7,0]+[0.]*8)
    points = [[(-1,-1,z),(1,-1,z),(1,1,z),(-1,1,z)] for z in (-.4,0,.4)]
    uvs = [[(0,0),(1,0),(1,1),(0,1)]]*3
    scalars = [np.full((32,32),s,np.float32) for s in (.2,.5,.9)]
    mesh = bpy.data.meshes.new('Velocity reference slices')
    mesh.from_pydata([v for face in points for v in face],[],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(3)])
    ob = bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(ob)
    scalar_uv = mesh.uv_layers.new(name='SliceUV')
    channel_uv = mesh.uv_layers.new(name='FrelledSpectral')
    for i,face in enumerate(mesh.polygons):
        image = bpy.data.images.new('Velocity reference scalar',width=32,height=32,float_buffer=True)
        image['frelled_owner'] = 'velocity-native'
        image.colorspace_settings.name = 'Non-Color'
        image.alpha_mode = 'NONE'
        image.pixels[:] = np.repeat(scalars[i].ravel()[:,None],4,axis=1).ravel()
        image.update();image.pack()
        mesh.materials.append(geometry.material('', 'velocity-native',group,i,image=image))
        face.material_index = i
        for loop,uv in zip(face.loop_indices,uvs[i]):
            scalar_uv.data[loop].uv = uv
    for projection,coords in [('XY',[[.5/7]*4,[3.5/7]*4,[6.5/7]*4]),
                             ('XZ',[[0,0,1,1]]*3),('ZY',[[0,1,1,0]]*3)]:
        for face,values in zip(mesh.polygons,coords):
            for loop,q in zip(face.loop_indices,values):
                channel_uv.data[loop].uv = (q,.5)
        mesh.update()
        r = slice_gpu.Renderer(scalars,points,uvs,continuous=True,spectral_coords=coords)
        try:
            r.float_transfer(group)
            actual = slice_gpu.pixels(r.offscreen(32,32,Matrix.Identity(4),format='RGBA32F'))
            scene.render.filepath = str(OUT/('native-'+projection+'.exr'))
            bpy.ops.render.render(write_still=True,scene=scene.name)
            im = bpy.data.images.load(scene.render.filepath,check_existing=False)
            expected = np.asarray(im.pixels[:],np.float32).reshape(32,32,4)
            bpy.data.images.remove(im)
            # Ignore a one-pixel silhouette border affected by native AA.
            error = float(np.max(np.abs(actual[1:-1,1:-1]-expected[1:-1,1:-1])))
            print('NATIVE_REFERENCE',projection,error,'GPU',actual[16,16].tolist(),'Eevee',expected[16,16].tolist(),flush=True)
            np.save(OUT/('gpu-'+projection+'.npy'),actual)
            errors.append(error)
            check(projection+' native Eevee material matches GPU channel colours and accumulation',error < .003)
        finally:
            r.close()
        yield .05
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.objects.remove(camera,do_unlink=True);bpy.data.cameras.remove(cam)
    bpy.data.scenes.remove(scene)
    geometry.dispose_dataset('velocity-native')


def run():
    global area, region
    yield 1.
    scene = bpy.context.scene
    runtime.setup()
    area = next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region = next(r for r in area.regions if r.type=='WINDOW')
    numerical()
    yield from eevee_reference()
    p = scene.frelled
    p.velocity_enabled = False
    scene.frelled_encoding.renderer = 'GPU'
    yield from settle(scene)
    for method in projection_gpu.MODES:
        p.intensity_shading = method
        p.velocity_ui = True
        yield from settle(scene)
        check(method+' enables velocity with Standard and keeps GPU', p.velocity_enabled and
            p.intensity_shading=='ACCUMULATION' and p.velocity_intensity==method and scene.frelled_encoding.renderer=='GPU')
        p.velocity_enabled = True
        yield from settle(scene)
        check(method+' repeated enable retains previous choice', p.velocity_intensity==method)
        check(method+' actually draws velocity on GPU', any(e['renderer'].velocity
            for e in direct_gpu._entries.values() if e['scene']==scene) and not direct_gpu._pending_fallbacks)
        p.velocity_ui = False
        yield from settle(scene)
        check(method+' disabling restores previous choice', not p.velocity_enabled and p.intensity_shading==method)

    p.intensity_shading = 'MEDIAN'
    p.velocity_ui = True
    yield from settle(scene)
    # Check the stored channel UVs used by production geometry, independently of stretch.
    p.spectral_stretch = .6
    p.opacity = .1
    area.spaces.active.show_region_ui = False
    view = area.spaces.active.region_3d
    view.view_location = spectral.centre(modes.manifest(scene)['shape'],p.spectral_stretch)
    view.view_distance = spectral.extent(modes.manifest(scene)['shape'],p.spectral_stretch)*1.6
    view.view_perspective = 'ORTHO'
    for projection in ('XY','XZ','ZY'):
        source = next(ob for proj,ob in direct_gpu.projection_objects(scene) if proj==projection)
        coords = slice_gpu.production_spectral(source)
        count = modes.manifest(scene)['shape'][0]
        expected = [[(source.data.vertices[v].co.y+(.5 if projection=='XY' else 0))/count
                     for v in face.vertices] for face in source.data.polygons]
        check(projection+' production spectral coordinates preserve original channels', np.allclose(coords,expected))
        direction = {'XY':(0,-1,0),'XZ':(0,0,1),'ZY':(1,0,0)}[projection]
        view.view_rotation = Vector(direction).to_track_quat('Z','Y')
        modes.project(scene,projection,direction[geometry.AXES[projection]]<0)
        yield from settle(scene)
        check(projection+' live GPU view remains eligible with velocity', direct_gpu.eligible(scene)[2]=='')
        bpy.ops.screen.screenshot(filepath=str(OUT/(projection+'-gpu.png')))
        scene.frelled_encoding.renderer = 'EEVEE'
        yield from settle(scene)
        for _ in range(20):
            area.tag_redraw()
            yield .05
        bpy.ops.screen.screenshot(filepath=str(OUT/(projection+'-eevee.png')))
        scene.frelled_encoding.renderer = 'GPU'
        yield from settle(scene)
    p.velocity_scheme = 'viridis'
    yield from settle(scene)
    check('Live velocity colour changes refresh the drawn GPU texture',any(e['renderer'].velocity_key[1]=='viridis'
        for e in direct_gpu._entries.values() if e['scene']==scene))
    p.velocity_scheme = 'jet'
    area.spaces.active.show_region_ui = True
    p.spectral_stretch = 1.
    modes.project(scene,'XY')
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.mode('INVOKE_DEFAULT',target='2D')
    yield from settle(scene)
    check('2D still selects Eevee', modes.current(scene)=='2D' and scene.frelled_encoding.renderer=='EEVEE')
    p.velocity_ui = False
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.mode('INVOKE_DEFAULT',target='3D')
    yield from settle(scene)
    check('3D restores GPU velocity and its previous intensity choice', p.velocity_enabled and
        p.intensity_shading=='ACCUMULATION' and p.velocity_intensity=='MEDIAN' and scene.frelled_encoding.renderer=='GPU')

    capture(auto_data_levels.FRELLED_OT_intensity_shading)
    bpy.context.window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=650,y=450)
    yield .2
    with bpy.context.temp_override(area=area,region=region):
        result = bpy.ops.frelled.intensity_shading('INVOKE_DEFAULT',mode='MAXIMUM')
    yield .4
    check('Intensity change asks before disabling velocity',result=={'RUNNING_MODAL'} and p.velocity_enabled and p.intensity_shading=='ACCUMULATION')
    bpy.ops.screen.screenshot(filepath=str(OUT/'confirmation.png'))
    yield from button('frelled.intensity_shading',False)
    check('Native Cancel keeps velocity, Standard and the saved choice',p.velocity_enabled and p.intensity_shading=='ACCUMULATION' and p.velocity_intensity=='MEDIAN')
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.intensity_shading('INVOKE_DEFAULT',mode='MAXIMUM')
    yield .4
    yield from button('frelled.intensity_shading',True)
    yield from settle(scene)
    check('Native confirmation disables velocity and applies the requested intensity',not p.velocity_enabled and p.intensity_shading=='MAXIMUM')
    p.velocity_ui = True
    yield from settle(scene)
    with bpy.context.temp_override(area=area,region=region):
        result = bpy.ops.frelled.intensity_shading('INVOKE_DEFAULT',mode='ACCUMULATION')
    check('Reselecting Standard needs no popup or velocity change',result=={'FINISHED'} and p.velocity_enabled)
    # Save a disposable copy using the normal project-save route, then load it.
    modes.stash(scene)
    saved = work_paths.root()/'v.blend'
    check('Velocity project copy saves',saving.save_project(str(saved),copy=True)=={'FINISHED'})
    bpy.ops.wm.open_mainfile(filepath=str(saved))
    yield 1.5
    scene = bpy.context.scene
    p = scene.frelled
    area = next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region = next(r for r in area.regions if r.type=='WINDOW')
    yield from settle(scene)
    check('Reopen keeps GPU velocity and previous intensity',p.velocity_enabled and p.velocity_intensity=='MAXIMUM'
        and p.intensity_shading=='ACCUMULATION' and scene.frelled_encoding.renderer=='GPU')
    p.velocity_ui = False
    yield from settle(scene)
    check('Disable after reopen restores Maximum',p.intensity_shading=='MAXIMUM')
    # Older banks omit the saved-state fields. Restoring one must not inherit another volume's choice.
    old = modes.snapshot(scene)
    old.pop('velocity_intensity');old.pop('velocity_intensity_saved')
    old.update(velocity_enabled=True,intensity_shading='MEAN')
    modes.restore(scene,old)
    check('Old velocity settings adopt Standard and remember Mean',p.intensity_shading=='ACCUMULATION' and p.velocity_intensity=='MEAN')
    p.velocity_ui = False
    yield from settle(scene)
    check('Old velocity settings restore Mean when disabled',p.intensity_shading=='MEAN')
    banks = json.loads(scene['frelled_display_banks'])
    banks['2D'].pop('velocity_intensity',None);banks['2D'].pop('velocity_intensity_saved',None)
    scene['frelled_display_banks'] = json.dumps(banks)
    p.velocity_ui = True
    modes.reopen(scene)
    banks = json.loads(scene['frelled_display_banks'])
    check('Old inactive mode banks do not inherit the active saved intensity',
          banks['2D']['velocity_intensity']=='ACCUMULATION' and not banks['2D']['velocity_intensity_saved'])
    p.velocity_ui = False
    scene.frelled_encoding.renderer = 'EEVEE'
    p.velocity_ui = True
    p.velocity_ui = False
    check('Eevee uses the same reversible intensity policy',scene.frelled_encoding.renderer=='EEVEE' and p.intensity_shading=='MEAN')
    scene.frelled_encoding.renderer = 'GPU'
    p.velocity_ui = True
    yield from settle(scene)
    pictures.area = area
    yield from panel_picture((ui.FRELLED_PT_loading,ui.FRELLED_PT_velocity),'panels.png')
    # Velocity stays unavailable in the multi-volume panel, but its saved state
    # must return when the other volume is removed.
    modes.stash(scene)
    original = copy.deepcopy(volumes.entries(scene)[0])
    second = copy.deepcopy(original)
    second['id'] = uuid.uuid4().hex;second['name'] = 'Velocity removal check'
    for bank in second['banks'].values():
        bank.update(velocity_enabled=False,velocity_intensity_saved=False,velocity_intensity='ACCUMULATION')
    token = uuid.uuid4().hex
    for _ in volumes.build(scene,[original,second],token,'3D'):
        yield .01
    volumes.commit(dict(scene=scene,token=token,entries=[original,second],active_volume=second['id'],mode='3D',
        manifest=original['manifest'],operation='assembly',volume_action='add'))
    yield from settle(scene)
    check('Multi-volume assembly keeps GPU while velocity is unavailable',volumes.multiple(scene) and not p.velocity_enabled and scene.frelled_encoding.renderer=='GPU')
    volumes.visibility(scene,original['id'],True)
    with bpy.context.temp_override(area=area,region=region):
        result = bpy.ops.frelled.volume_list('INVOKE_DEFAULT',action='remove')
    check('Removing the other volume needs no Eevee confirmation',result=={'FINISHED'})
    yield from settle(scene)
    check('Remaining volume resumes GPU velocity with its remembered intensity',not volumes.multiple(scene)
        and p.velocity_enabled and p.velocity_intensity=='MEAN' and scene.frelled_encoding.renderer=='GPU')
    # Unregister must release the shader, spectral attributes and owned GPU textures.
    owned = [e['renderer'] for e in direct_gpu._entries.values() if e['scene']==scene]
    direct_gpu.unregister()
    check('Unregister releases velocity GPU resources',not direct_gpu._entries and all(r.velocity_lookup is None for r in owned))
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,
        maximum_numerical_error=max(errors),blender=bpy.app.version_string),indent=2),encoding='utf-8')
    print('VELOCITY_GPU_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(flow)
    except StopIteration:
        return None
    except Exception:
        error = traceback.format_exc()
        print(error,flush=True)
        (OUT/'failure.txt').write_text(error,encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    flow=run()
    bpy.app.timers.register(tick,first_interval=.5,persistent=True)
