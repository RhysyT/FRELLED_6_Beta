"""Independent numerical rays and native production intensity-shading checks."""
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.dont_write_bytecode=True
import bpy
import gpu
import numpy as np
from mathutils import Matrix,Vector

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
import viewer
from viewer import projection_gpu as ray,projection_data,geometry,transfer,fits_data,work_paths
from viewer import runtime,modes,volumes,jobs,direct_gpu,auto_data_levels,saving,project_folder,scalar_encoding
from check_projection_probe import inverse_for

OUT=work_paths.directory('intensity')
checks=[];results=[];handle=None;started=False
SWAP=Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))


def check(label,result):
    if not result: raise AssertionError(label)
    checks.append(label);print('PASS',label,flush=True)


def oracle(decoded,valid,inverse,projection,indices,width,height,*,stop=None,clip=False):
    matrix=np.asarray(inverse,dtype=np.float64)
    axis={'XY':2,'XZ':1,'ZY':0}[projection]
    size=np.array(decoded.shape[::-1]);rays=[]
    for y in range(height):
        for x in range(width):
            a=matrix@np.array([(x+.5)/width*2-1,(y+.5)/height*2-1,-1,1])
            b=matrix@np.array([(x+.5)/width*2-1,(y+.5)/height*2-1,1,1])
            origin=a[:3]/a[3];delta=b[:3]/b[3]-origin
            leave=1.
            if stop is not None:
                s=matrix@np.array([(x+.5)/width*2-1,(y+.5)/height*2-1,2*stop-1,1])
                leave=min(1.,np.dot(s[:3]/s[3]-origin,delta)/np.dot(delta,delta))
            values=[]
            for index in indices:
                t=(index+.5-origin[axis])/delta[axis]
                if not 0<=t<leave: continue
                position=origin+delta*t
                if np.any(position<0) or np.any(position>=size): continue
                if clip and position[0]<2.31: continue
                xyz=np.floor(position).astype(int);xyz[axis]=index
                key=tuple(xyz[::-1])
                if valid[key]: values.append(decoded[key])
            rays.append(np.array(values,dtype=np.float64))
    return rays


def numerical():
    rng=np.random.default_rng(601)
    values=rng.uniform(-2,6,size=(7,5,6)).astype(np.float32)
    values[:,0,0]=np.nan;values[1,1,1]=np.inf;values[2,1,1]=-np.inf
    values[:,2,2]=0.;values[:,3,3]=-1.
    values[2:,4,4]=np.nan
    for storage,log in [('PNG8',False),('PNG16',True),('TIFF32',False)]:
        settings=dict(low=-3.,high=7.,log=log)
        encoded=fits_data.scale_cube(values,**dict(low=-3.,high=7.,logarithmic=log,storage=storage))
        scalars=encoded.astype(np.float32)
        if storage.startswith('PNG'):scalars/=np.iinfo(scalar_encoding.FORMATS[storage][2]).max
        decoded=settings['low']+(settings['high']-settings['low'])*transfer.convert(scalars,settings,False)
        valid=np.isfinite(values)
        for projection,direction in [('XY',(.37,.52,1)),('XZ',(.37,1,.52)),('ZY',(1,.37,.52))]:
            axis={'XY':0,'XZ':1,'ZY':2}[projection]
            indices=list(range(values.shape[axis]))
            samples=[(scalars[i,:,:] if projection=='XY' else (scalars[:,i,:] if projection=='XZ' else scalars[:,:,i])).copy() for i in indices]
            masks=[valid[i,:,:] if projection=='XY' else (valid[:,i,:] if projection=='XZ' else valid[:,:,i]) for i in indices]
            for sample,mask in zip(samples,masks):sample[~mask]=-1.
            points=[geometry.vertices(projection,i+.5,values.shape) for i in indices]
            # Tiny pages force the same multipage shader path as larger volumes.
            r=ray.Renderer(samples,points,settings,storage,limit=8)
            for variant in ('normal','reverse','depth','clip','sparse','perspective'):
                selected=indices[::2] if variant=='sparse' else indices
                test=r
                if variant=='sparse':test=ray.Renderer(samples[::2],points[::2],settings,storage,limit=8)
                inverse=inverse_for(values.shape,tuple(-v for v in direction) if variant=='reverse' else direction)
                if variant=='perspective':inverse[3][2]=.15
                matrix=inverse.inverted() @ SWAP.inverted()
                width,height=13,11
                rays=oracle(decoded,valid,inverse,projection,selected,width,height,
                    stop=.53 if variant=='depth' else None,clip=variant=='clip')
                counts=np.array([len(v) for v in rays])
                def stop():
                    gpu.state.depth_mask_set(True);gpu.state.active_framebuffer_get().clear(depth=.53)
                for mode,reducer in [('MAXIMUM',np.max),('SUM',np.sum),('MEAN',np.mean),('MEDIAN',np.median),('MINIMUM',np.min)]:
                    texture=test.offscreen(width,height,matrix,mode=mode,format='RGBA32F',diagnostic=1,
                        depth_pass=stop if variant=='depth' else None,
                        clip_planes=[(1,0,0,-2.31)] if variant=='clip' else [])
                    actual=np.array(texture.read()).reshape(-1,4)
                    expected=np.array([reducer(v) if len(v) else 0 for v in rays])
                    name=' '.join((storage,projection,variant,mode))
                    check(name+' counts',np.array_equal(actual[:,1],counts))
                    error=float(np.max(np.abs(actual[:,0]-expected)))
                    if not np.allclose(actual[:,0],expected,atol=1e-4,rtol=3e-5):
                        k=int(np.argmax(np.abs(actual[:,0]-expected)))
                        raise AssertionError(name+f' value error {error}: {actual[k,0]} vs {expected[k]}, samples {rays[k]}')
                    results.append(dict(case=name,maximum_error=error))
                    if mode=='MAXIMUM':
                        fast=np.array(test.offscreen(width,height,matrix,mode=mode,format='RGBA32F',diagnostic=2,
                            depth_pass=stop if variant=='depth' else None,
                            clip_planes=[(1,0,0,-2.31)] if variant=='clip' else []).read()).reshape(-1,4)
                        check(name+' raster valid rays',np.array_equal(fast[:,3]>0,counts>0))
                        if not np.allclose(fast[:,0],expected,atol=1e-4,rtol=3e-5):
                            bad=np.flatnonzero(~np.isclose(fast[:,0],expected,atol=1e-4,rtol=3e-5))
                            print('RASTER_VALUE_FAILURE',[(int(k),float(fast[k,0]),float(expected[k])) for k in bad[:12]],flush=True)
                        check(name+' raster values',np.allclose(fast[:,0],expected,atol=1e-4,rtol=3e-5))
                if test is not r:test.close()
            r.close()
    check('All reductions agree with independent NumPy values',len(results)==270)


def mask_checks():
    from astropy.io import fits
    cases=[]
    singleton=np.arange(12,dtype=np.float32).reshape(1,3,4);singleton[0,0,0]=np.nan;singleton[0,0,1]=-1
    cases.append(('singleton',fits.PrimaryHDU(singleton)))
    four=np.arange(24,dtype=np.float32).reshape(1,2,3,4);four[0,0,0,0]=np.inf
    cases.append(('four-dimensional',fits.PrimaryHDU(four)))
    integer=np.arange(24,dtype=np.int16).reshape(2,3,4);integer[0,0,0]=-32768
    scaled=fits.PrimaryHDU(integer);scaled.header['BSCALE']=.5;scaled.header['BZERO']=-1.;scaled.header['BLANK']=-32768
    cases.append(('scaled-integer',scaled))
    for label,hdu in cases:
        path=OUT/(label+'.fits');hdu.writeto(path,overwrite=True)
        data,meta=fits_data.select_cube(path)
        item=dict(id='mask-fixture',manifest=dict(source=str(path),**meta))
        for projection in ('XY','XZ','ZY'):
            expected=np.isfinite(data[0,:,:] if projection=='XY' else (data[:,0,:] if projection=='XZ' else data[:,:,0]))
            mesh=bpy.data.meshes.new('mask fixture');mesh.from_pydata(geometry.vertices(projection,0,data.shape),[],[(0,1,2,3)])
            ob=bpy.data.objects.new('mask fixture',mesh)
            image=bpy.data.images.new('mask fixture',width=expected.shape[1],height=expected.shape[0],float_buffer=True)
            pixels=np.zeros((*expected.shape,4),np.float32);pixels[:,:,3]=1
            image.pixels.foreach_set(pixels.ravel())
            mat=bpy.data.materials.new('mask fixture');mat.use_nodes=True
            tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;mesh.materials.append(mat)
            scalars,points=projection_data.slices(ob,item,projection)
            check(label+' '+projection+' finite mask matches physical FITS',np.array_equal(scalars[0]>=0,expected))
            check(label+' '+projection+' finite encoded zero retained',np.all(scalars[0][expected]==0))
            bpy.data.batch_remove(ids=[ob,mesh,mat,image])


def appearance_check(scene,context,mode):
    ob=direct_gpu.objects(scene)[0]
    entry=direct_gpu.prepare(context,ob,scene['frelled_projection'],
        next(n.node_tree for m in ob.data.materials for n in m.node_tree.nodes if n.type=='GROUP' and n.node_tree and n.node_tree.get('frelled_appearance_version')==6))
    renderer=entry['renderer']
    p=scene.frelled
    old=p.scheme;p.scheme='GREY';geometry.set_appearance(scene)
    group=next(n.node_tree for m in ob.data.materials for n in m.node_tree.nodes if n.type=='GROUP' and n.node_tree and n.node_tree.get('frelled_appearance_version')==6)
    renderer.float_transfer(group)
    matrix=context.region_data.perspective_matrix @ ob.matrix_world
    raw=np.array(renderer.offscreen(128,96,matrix,mode=mode,format='RGBA32F',diagnostic=2 if mode=='MAXIMUM' else 1).read()).reshape(96,128,4)
    mapped=np.array(renderer.offscreen(128,96,matrix,mode=mode,format='RGBA32F').read()).reshape(96,128,4)
    expected=np.zeros_like(mapped)
    values=raw[:,:,0];valid=raw[:,:,3]>0 if mode=='MAXIMUM' else raw[:,:,1]>0
    def remap(low,high,log):
        q=np.clip((values-low)/(high-low),0,1)
        return transfer.remap(q,dict(low=low,high=high,log=False),low,high,log)
    alpha=remap(p['live_low'],p['live_high'],p.log_scale)
    prefix='colour' if p.independent_colours else 'live'
    colour=remap(p[prefix+'_low'],p[prefix+'_high'],p.colour_log if p.independent_colours else p.log_scale)
    colour=np.clip((colour-.5)*p.contrast+.5+p.brightness,0,1)
    if p.affect_transparency:alpha=np.clip((alpha-.5)*p.contrast+.5+p.brightness,0,1)
    alpha*=p.opacity;alpha=np.where(alpha<p.clip_alpha,0,alpha)
    expected[:,:,3]=np.where(valid,alpha,0)
    expected[:,:,:3]=np.where(valid,colour*alpha,0)[:,:,None]*np.asarray(p.base_colour)
    check(mode+' uses production opacity/colour transfers',np.allclose(mapped,expected,rtol=2e-4,atol=2e-5))
    p.scheme=old;geometry.set_appearance(scene);renderer.float_transfer(group)


def run_numerical():
    global started
    if started:return
    started=True
    try:
        numerical()
        mask_checks()
        (OUT/'numerical.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,values=results),indent=2),encoding='utf-8')
        bpy.app.timers.register(quit_blender if '--numerical-only' in sys.argv else begin_integration,first_interval=.2)
    except Exception:fail()


def fail():
    error=traceback.format_exc();print(error,flush=True)
    (OUT/'failure.txt').write_text(error,encoding='utf-8')
    bpy.app.timers.register(quit_blender,first_interval=.2)


def begin_integration():
    global scenario
    try:
        for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.context.scene['frelled_viewer']=True
        bpy.context.scene['frelled_code_root']=str(REPO/'FRELLED 6')
        startup=bpy.data.texts.new('FRELLED_startup.py')
        startup.write((REPO/'FRELLED 6/viewer/startup.py').read_text(encoding='utf-8'));startup.use_module=True
        from viewer import ui
        ui.FRELLED_PT_display_advanced.bl_options=set()
        viewer.register()
        scenario=integration()
        bpy.app.timers.register(tick,first_interval=.5)
    except Exception:fail()


def settle(scene):
    for _ in range(60):
        area.tag_redraw();yield .1
        if direct_gpu.status(scene).startswith('Direct GPU') and direct_gpu._entries:
            yield .3;return
    raise AssertionError(direct_gpu.status(scene))


def integration():
    global area
    yield 1.
    scene=bpy.context.scene
    runtime.setup()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    view=area.spaces.active
    p,e=scene.frelled,scene.frelled_encoding
    check('Renderer default remains Eevee',e.renderer=='EEVEE')
    check('Intensity default remains standard accumulation',p.intensity_shading=='ACCUMULATION')
    project_folder.set_directory(scene,str(OUT/'Project'),adopt=False)
    p.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
    p.data_min=.001;p.data_max=1.;p.log_scale=True;p.sparse_factor=2;p.opacity=.7;p.scheme='viridis'
    e.encoding='LOG';e.storage='PNG16'
    jobs.default_workers=lambda:2
    jobs.start_job(scene,'export')
    deadline=time.monotonic()+180
    while jobs.active:
        if time.monotonic()>deadline:raise TimeoutError(p.status)
        jobs.poll_job();yield .1
    check('M33 loaded through production worker',bool(scene.get('frelled_dataset')))
    view.shading.type='MATERIAL';view.shading.use_scene_world=True;view.shading.use_scene_lights=True
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=0.;scene.view_settings.gamma=1.
    scene.world.color=(0,0,0);scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(0,0,0,1)
    scene.render.preview_pixel_size='2'
    p.spectral_stretch=3.75
    from viewer import spectral
    spectral.apply(scene);runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    view.region_3d.view_rotation=Vector((.4,-1,.3)).to_track_quat('Z','Y')
    view.region_3d.view_perspective='ORTHO'
    # Inspect exactly the panels changed by this task, with no startup splash.
    from viewer import ui
    advanced=ui.FRELLED_PT_display_advanced
    for name in dir(bpy.types):
        cls=getattr(bpy.types,name)
        if isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and getattr(cls,'bl_category',None)=='FITS Display' and cls not in (ui.FRELLED_PT_loading,advanced):
            cls.poll=classmethod(lambda cls,context:False)
    examples=bpy.data.collections.new('Occlusion checks');scene.collection.children.link(examples)
    for name,position,colour in [('Front', (100,-70,140),(.02,.8,1,1)),('Inside',(150,150,140),(1,.2,.02,1)),('Behind',(200,370,140),(.8,.02,.8,1))]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=18,segments=16,ring_count=8,location=position)
        ob=bpy.context.object;ob.name=name
        for c in list(ob.users_collection):c.objects.unlink(ob)
        examples.objects.link(ob)
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        mat.node_tree.nodes.clear();emission=mat.node_tree.nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=colour;output=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface']);ob.data.materials.append(mat)
        ob.select_set(False)
    scene.cursor.location=(40,-40,200)
    for ob in scene.objects:
        if ob.type=='LIGHT':ob.hide_set(True)
    e.renderer='GPU'
    yield from settle(scene)
    for mode in ray.MODES:
        p.intensity_shading=mode
        yield from settle(scene)
        with bpy.context.temp_override(area=area,region=region):
            check(mode+' Auto data levels',bpy.ops.frelled.auto_data_levels()=={'FINISHED'})
        check(mode+' changes both opacity and colour levels',p['live_low']==p['colour_low'] and p['live_high']==p['colour_high'])
        if mode=='SUM':check('Sum levels can exceed source range',p['live_high']>1.)
        yield .4
        if mode!='ACCUMULATION':
            with bpy.context.temp_override(area=area,region=region):appearance_check(scene,bpy.context,mode)
            yield .3
        bpy.ops.screen.screenshot(filepath=str(OUT/(mode.lower()+'.png')))
    item=volumes.active(scene)
    import copy
    missing=copy.deepcopy(item);missing['manifest']['source']=str(OUT/'not-present.fits')
    for projection,ob in direct_gpu.projection_objects(scene):
        samples,points=projection_data.slices(ob,missing,projection)
        check(projection+' finite masks work with offline FITS',len(samples)>0)
    # UI descriptions are checked independently of native screenshots.
    check('Intensity tooltip header and standard entry',ray.ITEMS[0][2]==ray.HEADER+'\nStandard accumulated value along the line of sight.')
    check('Auto levels tooltip matches request',auto_data_levels.FRELLED_OT_auto_data_levels.bl_description=='Set data levels from the central 98% of valid values in this projected view.')
    p.intensity_shading='MAXIMUM'
    yield from settle(scene)
    for projection in ('XY','XZ','ZY'):
        geometry.apply_projection(scene,projection,False)
        yield from settle(scene)
        check(projection+' reduction uses its own sparse planes',any(x.get('reduction') and x['projection']==projection for x in direct_gpu._entries.values()))
    with bpy.context.temp_override(area=area,region=region):
        check('Maximum automatic levels fit',bpy.ops.frelled.auto_data_levels()=={'FINISHED'})
    e.renderer='EEVEE';yield .5
    with bpy.context.temp_override(area=area,region=region):
        check('Eevee automatic levels use projected maximum',bpy.ops.frelled.auto_data_levels()=={'FINISHED'} and auto_data_levels.mode(scene)=='MAXIMUM')
    bpy.ops.screen.screenshot(filepath=str(OUT/'eevee.png'))
    modes.request_mode(scene,'2D')
    while modes.active_build:modes.poll();yield .1
    yield .4
    with bpy.context.temp_override(area=area,region=region):
        check('Eevee 2D automatic levels',bpy.ops.frelled.auto_data_levels()=={'FINISHED'})
    modes.request_mode(scene,'3D')
    while modes.active_build:modes.poll();yield .1
    yield .4
    e.renderer='GPU';p.intensity_shading='MEDIAN';yield from settle(scene)
    check('Saved production project',saving.save_project(str(OUT/'Project/Intensity.blend'),show_save_modified_images_dialog=False)=={'FINISHED'})
    (OUT/'integration.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,status=direct_gpu.status(scene)),indent=2),encoding='utf-8')
    print('INTENSITY_INTEGRATION_DONE',flush=True)
    yield .2
    quit_blender()


def tick():
    try:return next(scenario)
    except StopIteration:return None
    except Exception:fail();return None


def quit_blender():
    if handle:bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
    bpy.ops.wm.quit_blender()


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    handle=bpy.types.SpaceView3D.draw_handler_add(run_numerical,(),'WINDOW','POST_PIXEL')
