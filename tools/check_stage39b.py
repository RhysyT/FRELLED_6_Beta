"""Focused native integration and lifecycle checks for the optional FITS renderer."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'tools'),str(REPO/'FRELLED 6')]
import check_stage39a as reference
from check_stage39a import bpy,np,Image,Vector
import viewer
from viewer import direct_gpu as gpu, slice_gpu,geometry,runtime,modes,volumes,encoding_controls,saving,shared_images,figure_export,regions,jobs
from analyze_stage39a_viewport import measure
from viewer import work_paths
OUT=work_paths.directory('stage39b')
checks=[];cases=[];layouts=[]


def check(label,value):
    if not value:
        raise AssertionError(label)
    checks.append(label);print('PASS',label,flush=True)


def source(scene):
    return gpu.objects(scene)[0]


def bound_images(scene):
    return list({node.image.as_pointer():node.image for coll in scene.collection.children
        if coll.get('frelled_owner')==scene.get('frelled_dataset') for ob in coll.objects
        for mat in getattr(ob.data,'materials',()) if mat and mat.use_nodes
        for node in mat.node_tree.nodes if node.type=='TEX_IMAGE' and node.image}.values())


def captures(label):
    path=OUT/(label+'-window.png');bpy.ops.screen.screenshot(filepath=str(path))
    region=next(r for r in area.regions if r.type=='WINDOW')
    with Image.open(path) as im:
        crop=im.crop((region.x,im.height-region.y-region.height,region.x+region.width,im.height-region.y))
        crop.save(OUT/(label+'.png'))
        return np.asarray(crop.convert('RGB'),np.float32)/255


def active(scene):
    return gpu.status(scene).startswith('Direct GPU') and any(k[0]==scene.as_pointer() for k in gpu._entries)


def settle(scene):
    for _ in range(40):
        area.tag_redraw();yield .1
        if active(scene) and source(scene).display_type=='BOUNDS':
            area.tag_redraw();yield .3;return
    raise AssertionError('GPU activation timed out: '+gpu.status(scene))


def fallback(scene,label,reason):
    area.tag_redraw();yield .4
    check(label,scene.frelled_encoding.renderer=='GPU' and gpu.status(scene).startswith('Eevee:')
          and reason.lower() in gpu.status(scene).lower() and all(gpu.MARKER not in ob for ob in scene.objects))


def scenario():
    global area
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    window=bpy.context.window;scene=window.scene
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    view=area.spaces.active
    view.show_region_ui=view.show_region_toolbar=False;view.overlay.show_overlays=False
    view.show_gizmo=False;view.region_3d.use_clip_planes=False
    view.shading.type='MATERIAL';view.shading.use_scene_world=True
    scene.world=bpy.data.worlds.new('Stage39B background');scene.world.use_nodes=True
    next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(0,0,0,1)
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1;scene.render.film_transparent=False
    scene.render.preview_pixel_size='1';scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    check('New renderer choice defaults to Eevee',scene.frelled_encoding.renderer=='EEVEE')
    p,e=scene.frelled,scene.frelled_encoding
    p.opacity=.1;p.scheme='viridis';p.spectral_stretch=2.3
    geometry.set_appearance(scene);runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    view.region_3d.view_perspective='ORTHO'
    view.region_3d.view_rotation=Vector((.65,-1,.4)).to_track_quat('Z','Y')
    geometry.apply_projection(scene,'XY',True)
    reference.isolate_cube(scene)
    reference.group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset']
                         and g.get('frelled_appearance_version')==6 and g.get('frelled_mode','3D')=='3D')
    reference.Renderer=slice_gpu.Renderer;reference.production_slices=slice_gpu.production_slices
    with bpy.context.temp_override(window=window,area=area,region=region):
        reference.numerical()
    checks.extend(reference.checks)
    area.tag_redraw();yield 1.
    native=captures('eevee')
    area.tag_redraw();yield .4
    repeat=captures('eevee-repeat')
    check('Native reference is stable before switching',np.abs(native-repeat).max()<=1/255)
    e.renderer='GPU';yield from settle(scene)
    custom=captures('direct')
    result=measure(native,custom,0);cases.append(result)
    check('Integrated GPU appearance meets native mean tolerances',result['within_tolerance'])
    ob=source(scene);original=gpu._entries[next(k for k in gpu._entries if k[0]==scene.as_pointer())]['renderer']
    group=reference.group
    check('Native lookup stays connected while Bounds suppresses cube surfaces',group.get('frelled_lookup_active') and ob.display_type=='BOUNDS')
    uploads=original.uploads
    p.opacity=.6;geometry.set_appearance(scene);yield .4
    check('Opacity updates lookup without rebuilding scalar pages',original in [x['renderer'] for x in gpu._entries.values()] and original.uploads>uploads)
    check('Live GPU lookup opacity matches requested value',np.isclose(np.array(group.nodes['Transfer lookup'].image.pixels[3::4]).max(),.6))
    p.opacity=.1;geometry.set_appearance(scene)
    p.spectral_stretch=1.7;viewer.runtime.spectral.apply(scene);yield .4
    check('Spectral stretch reuses scalar pages',original in [x['renderer'] for x in gpu._entries.values()])
    p.spectral_stretch=2.3;viewer.runtime.spectral.apply(scene)
    for projection in ('XZ','ZY','XY'):
        geometry.apply_projection(scene,projection,True);area.tag_redraw();yield from settle(scene)
        check('Projection activates '+projection,source(scene).display_type=='BOUNDS')
    check('Returning to XY reuses its scalar pages',original in [x['renderer'] for x in gpu._entries.values()])
    for factor in ('2','4','AUTO','1'):
        scene.render.preview_pixel_size=factor;area.tag_redraw();yield .3
        check('Viewport pixel size '+factor,active(scene))
    p.show_fits=False;geometry.apply_projection(scene,'XY',True)
    yield .4
    check('Hidden FITS pauses custom drawing and retains its scalar pages',
          gpu.status(scene)=='Direct GPU (FITS hidden)' and original in [e['renderer'] for e in gpu._entries.values()])
    p.show_fits=True;geometry.apply_projection(scene,'XY',True);yield from settle(scene)
    e.half=True;yield from fallback(scene,'Half precision fallback preserves requested renderer','precision')
    e.half=False;yield from settle(scene)
    p.velocity_enabled=True;yield from fallback(scene,'Velocity colouring fallback','Velocity')
    p.velocity_enabled=False;geometry.set_appearance(scene);yield from settle(scene)
    scene.view_settings.gamma=1.2;yield from fallback(scene,'Unsupported colour management fallback','Gamma')
    scene.view_settings.gamma=1;yield from settle(scene)
    scene.view_settings.use_curve_mapping=True;yield from fallback(scene,'Colour-curve fallback','curves')
    scene.view_settings.use_curve_mapping=False;yield from settle(scene)
    view.region_3d.use_clip_planes=True;yield from settle(scene)
    check('Viewport clipping keeps Direct GPU active',active(scene))
    view.region_3d.use_clip_planes=False;yield from settle(scene)
    modes.request_mode(scene,'2D')
    while modes.active_build:modes.poll();yield .1
    yield from fallback(scene,'2D fallback retains GPU preference','2D')
    modes.request_mode(scene,'3D')
    while modes.active_build:modes.poll();yield .1
    yield from settle(scene)
    # Persistent failure suppression: one failed allocation, then native drawing.
    constructor=gpu.Renderer;attempts=[]
    def fail(*args,**kwargs):
        attempts.append(True);raise RuntimeError('Injected Stage39B allocation failure')
    e.renderer='EEVEE';gpu.Renderer=fail;e.renderer='GPU'
    yield from fallback(scene,'Allocation failure restores native surfaces','failed')
    for _ in range(4):area.tag_redraw();yield .15
    check('Failed GPU allocation is not retried each redraw',len(attempts)==1)
    gpu.Renderer=constructor;e.renderer='EEVEE';e.renderer='GPU';yield from settle(scene)
    # Native capture guard applies to both figures and the shared animation state.
    with gpu.suspended(scene):
        check('Capture suspension restores original native display',gpu.MARKER not in source(scene) and source(scene).display_type=='TEXTURED')
        check('Capture eligibility explicitly uses Eevee','capture' in gpu.eligible(scene)[2])
    yield from settle(scene)
    # Scene.copy shares objects initially. Manager uses the existing binding isolation.
    table_before=np.array(group.nodes['Transfer lookup'].image.pixels[:])
    copied=scene.copy();copied.name='Stage39B copy'
    yield .6
    check('Copied scene dataset bindings become independent',scene['frelled_dataset']!=copied['frelled_dataset'])
    copied.frelled.opacity=.33;geometry.set_appearance(copied)
    original_group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset']
                        and g.get('frelled_appearance_version')==6 and g.get('frelled_mode','3D')=='3D')
    check('Copied appearance changes do not change original lookup',np.array_equal(table_before,np.array(original_group.nodes['Transfer lookup'].image.pixels[:])))
    window.scene=copied;yield from settle(copied)
    check('Scene switching activates its own GPU resources',any(k[0]==copied.as_pointer() for k in gpu._entries))
    window.scene=scene;yield from settle(scene)
    bpy.data.scenes.remove(copied);yield .4
    # Explicit undo snapshots include transient Bounds markers. Load/undo handlers
    # must restore native display before rebuilding current GPU resources.
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.ed.undo_push(message='Stage39B before opacity')
    scene.frelled.opacity=.42;geometry.set_appearance(scene)
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.ed.undo_push(message='Stage39B after opacity');bpy.ops.ed.undo()
    scene=window.scene;p=scene.frelled;e=scene.frelled_encoding
    yield from settle(scene)
    check('Undo restores appearance and usable GPU state',np.isclose(p.opacity,.1))
    # The production figure API must temporarily use native surfaces, then restore
    # the saved renderer request and interactive drawing.
    with bpy.context.temp_override(window=window,area=area,region=region):
        shape=modes.manifest(scene)['shape']
        centre=runtime.spectral.centre(shape,p.spectral_stretch)
        target=regions.create(bpy.context,'GPU_001','CUBOID',centre,np.diag((shape[2],shape[0]*p.spectral_stretch,shape[1])))
        cam=figure_export.create(bpy.context,target)
        cam.data.frelled_image.width=160;cam.data.frelled_image.height=120
        cam.data.frelled_image.clip_fits=False
        figure_export.capture(bpy.context,cam,str(OUT/'native-capture.png'),'PNG')
    with Image.open(OUT/'native-capture.png') as im:
        check('Production figure capture succeeds with GPU requested',im.size==(160,120) and np.asarray(im).max()>50)
    yield from settle(scene)
    # Packed supported save/reopen. Rewrite only in-memory test references, leaving
    # the retained a7 PNG bundle untouched, to exercise offline image loading.
    shared_images.pack(scene)
    prefix=str(REPO.parent/'Beta Release Testing/G39/a7')
    absent=str(OUT/'absent')
    for image in bound_images(scene):
        image.filepath=absent+'/'+Path(image.filepath).name
    for key in list(scene.keys()):
        if isinstance(scene[key],str):scene[key]=scene[key].replace(prefix,absent)
    p.filepath=str(OUT/'absent/M33.fits')
    project=OUT/'Project';project.mkdir(exist_ok=True)
    path=project/'direct.blend'
    check('Supported project save succeeds',saving.save_project(str(path),show_save_modified_images_dialog=False)=={'FINISHED'})
    check('Save serialises original display types without GPU markers',all(gpu.MARKER not in o for o in scene.objects))
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=True);yield 1.
    scene=bpy.context.scene;window=bpy.context.window
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW');view=area.spaces.active
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    yield from settle(scene)
    check('GPU choice persists through packed reopen',scene.frelled_encoding.renderer=='GPU')
    bound=bound_images(scene)
    check('Packed reopen renders with unavailable external image paths',bound and all(i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists() for i in bound))
    captures('packed-reopened')
    # Two native viewport regions get independently owned context resources.
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.screen.area_split(direction='VERTICAL',factor=.5)
    yield .5
    areas=[a for a in window.screen.areas if a.type=='VIEW_3D']
    for a in areas:a.spaces.active.shading.type='MATERIAL';a.tag_redraw()
    yield .6
    check('Two views have independent GPU resources',len({k[2] for k in gpu._entries if k[0]==scene.as_pointer()})==2)
    extra=next(a for a in areas if a!=area)
    with bpy.context.temp_override(window=window,area=extra):bpy.ops.screen.area_close()
    yield .5
    check('Closed viewport resources are released',len({k[2] for k in gpu._entries if k[0]==scene.as_pointer()})==1)
    # Isolate the changed panel and inspect both native sidebar sizes.
    cls=encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(cls);cls.bl_options=set();bpy.utils.register_class(cls)
    for name in dir(bpy.types):
        other=getattr(bpy.types,name)
        if isinstance(other,type) and issubclass(other,bpy.types.Panel) and other!=cls and getattr(other,'bl_category',None)=='FITS Management':
            other.poll=classmethod(lambda cls,context:False)
    sidebar=next(r for r in area.regions if r.type=='UI')
    sidebar.active_panel_category='FITS Management';area.spaces.active.show_region_ui=True
    for width,label in ((509,'normal'),(300,'narrow')):
        yield .5;y=area.y+area.height-120
        left=sidebar.x<area.x+10;edge=sidebar.x+sidebar.width-1 if left else sidebar.x+1
        target=area.x+width if left else area.x+area.width-width
        for event in (dict(type='MOUSEMOVE',value='NOTHING',x=edge,y=y),dict(type='LEFTMOUSE',value='PRESS',x=edge,y=y),
                      dict(type='MOUSEMOVE',value='NOTHING',x=target,y=y),dict(type='LEFTMOUSE',value='RELEASE',x=target,y=y)):
            window.event_simulate(**event);yield .2
        area.tag_redraw();yield .5
        bpy.ops.screen.screenshot(filepath=str(OUT/('panel-'+label+'.png')))
        layouts.append(dict(name=label,width=sidebar.width))
        check(label+' sidebar reaches requested width',abs(sidebar.width-width)<30)
    # Lifecycle teardown restores objects before encoding properties disappear.
    viewer.unregister()
    check('Unregister releases callbacks, cached GPU data and native suppression',gpu._handle is None and not gpu._entries and all(gpu.MARKER not in o for o in bpy.data.objects))
    viewer.register();yield .8
    check('Register after teardown restores exactly one draw handler',gpu._handle is not None)


def finish(error=None):
    gpu.reset()
    (OUT/'report.json').write_text(json.dumps(dict(passed=error is None,error=error,checks=checks,comparisons=cases,layouts=layouts),indent=2)+'\n')
    print('STAGE39B',error or 'PASS',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:return next(sequence)
    except StopIteration:finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();finish(error);return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    bpy.ops.wm.open_mainfile(filepath=str(REPO.parent/'Beta Release Testing/G39/a7/p/temp/quit.blend'),use_scripts=True)
    sequence=scenario()
    bpy.app.timers.register(tick,first_interval=.5,persistent=True)
