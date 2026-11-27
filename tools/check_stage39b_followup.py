"""Picking, independent window contexts, real PNG8 replacement and final panel QA."""
import hashlib
import os
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'tools'))
import check_stage39b as base
from check_stage39b import bpy,np,Image,Vector,gpu,geometry,runtime,modes,jobs,encoding_controls
from bpy_extras.view3d_utils import location_3d_to_region_2d
OUT=base.OUT
FIXTURE=REPO.parent/'Beta Release Testing/G39/b3/w/stage39b/Project/direct.blend'
fixture_hash=hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
FITS=REPO.parent/'User Stuff/FITS Files/M33.fits'
fits_hash=hashlib.sha256(FITS.read_bytes()).hexdigest()


def scenario():
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    window=bpy.context.window;scene=window.scene
    base.area=area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW');view=area.spaces.active
    view.show_region_ui=view.show_region_toolbar=False
    view.shading.type='MATERIAL';view.region_3d.use_clip_planes=False
    base.reference.isolate_cube(scene)
    yield from base.settle(scene)
    ob=base.source(scene);ob.hide_select=False
    view.overlay.show_overlays=True
    for obj in scene.objects:
        if obj.name in window.view_layer.objects:obj.select_set(False)
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.view3d.select(location=(region.width//2,region.height//2),deselect_all=True)
    centre_picked=ob.select_get()
    if not centre_picked:
        point=ob.matrix_world @ ((Vector(ob.bound_box[0])+Vector(ob.bound_box[1]))*.5)
        pixel=location_3d_to_region_2d(region,view.region_3d,point)
        with bpy.context.temp_override(window=window,area=area,region=region):
            bpy.ops.view3d.select(location=(round(pixel.x),round(pixel.y)),deselect_all=True)
    base.check('Native mouse picking selects the original Bounds cube',ob.select_get())
    print('Centre picking:',centre_picked,flush=True)
    area.tag_redraw();yield .3;base.captures('picked')
    view.overlay.show_overlays=False
    ob.hide_set(True)
    yield from base.fallback(scene,'Native object hiding suppresses GPU FITS too','hidden')
    ob.hide_set(False);yield from base.settle(scene)
    # One local view excludes FITS while the other remains a normal GPU view.
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.screen.area_split(direction='VERTICAL',factor=.5)
    yield .4
    peer=next(a for a in window.screen.areas if a.type=='VIEW_3D' and a!=area)
    peer.spaces.active.shading.type='MATERIAL'
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.mesh.primitive_cube_add(size=.1,location=(99999,0,0))
        bpy.ops.view3d.localview(frame_selected=False)
    area.tag_redraw();peer.tag_redraw();yield .5
    base.check('Local view excludes FITS while its peer still uses GPU',
        not ob.visible_get(view_layer=window.view_layer,viewport=view) and
        ob.visible_get(view_layer=window.view_layer,viewport=peer.spaces.active) and base.active(scene))
    local=base.captures('local-view')
    h,w=local.shape[:2]
    base.check('Excluded local view contains no custom FITS overlay',float(local[h//4:3*h//4,w//4:3*w//4].mean())<.001)
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.view3d.localview(frame_selected=False)
    with bpy.context.temp_override(window=window,area=peer):bpy.ops.screen.area_close()
    yield .4
    # Duplicate only this test-owned Blender window, retaining the scene.
    before={w.as_pointer() for w in bpy.context.window_manager.windows}
    with bpy.context.temp_override(window=window,area=area,region=region):bpy.ops.wm.window_new()
    yield .5
    extra=next(w for w in bpy.context.window_manager.windows if w.as_pointer() not in before)
    for a in extra.screen.areas:
        if a.type=='VIEW_3D':a.spaces.active.shading.type='MATERIAL';a.tag_redraw()
    area.tag_redraw();yield .6
    base.check('Each Blender window owns separate GPU context resources',
        {k[1] for k in gpu._entries if k[0]==scene.as_pointer()}=={window.as_pointer(),extra.as_pointer()})
    with bpy.context.temp_override(window=extra):bpy.ops.wm.window_close()
    yield .5
    base.check('Closing a window releases its GPU context resources',
               {k[1] for k in gpu._entries if k[0]==scene.as_pointer()}=={window.as_pointer()})
    # New exports go only into this job's repository. The retained packed fixture
    # and its old shared image bundle remain untouched.
    scene.frelled_project['directory']=''
    p=scene.frelled;e=scene.frelled_encoding
    p.filepath=str(FITS);e.storage='PNG8';e.separate=False;p.sparse_factor=0
    for axis in ('xy','xz','zy'):
        setattr(p,'export_'+axis,True);setattr(p,'import_'+axis,True)
    old_token=scene['frelled_dataset']
    jobs.default_workers=lambda:2
    jobs.start_job(scene,'export');deadline=time.monotonic()+150
    while jobs.active:
        if time.monotonic()>deadline:raise TimeoutError(p.status)
        jobs.poll_job();yield .1
    base.check('Production PNG8 replacement succeeds',scene.get('frelled_dataset')!=old_token and not p.status.startswith('Operation failed'))
    yield from base.settle(scene)
    base.check('Replacement discards every old dataset GPU entry',all(entry['token']!=old_token for entry in gpu._entries.values()))
    base.check('Actual PNG8 scalar images are full precision and eligible',
               all(not i.use_half_precision for i in encoding_controls.scalar_images(scene)) and not gpu.eligible(scene)[2])
    generated=[Path(path) for paths in modes.manifest(scene)['projections'].values() for path in paths]
    base.check('New PNG8 products stay inside the current isolated job',all(path.is_relative_to(Path(os.environ['FRELLED_STAGE39_ROOT'])) for path in generated))
    base.captures('png8-direct')
    # Final narrow label and fallback status after the two-line adjustment.
    cls=encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(cls);cls.bl_options=set();bpy.utils.register_class(cls)
    for name in dir(bpy.types):
        other=getattr(bpy.types,name)
        if isinstance(other,type) and issubclass(other,bpy.types.Panel) and other!=cls and getattr(other,'bl_category',None)=='FITS Management':
            other.poll=classmethod(lambda cls,context:False)
    sidebar=next(r for r in area.regions if r.type=='UI')
    sidebar.active_panel_category='FITS Management';view.show_region_ui=True
    for width,label in ((509,'normal'),(300,'narrow')):
        yield .5;y=area.y+area.height-120
        left=sidebar.x<area.x+10;edge=sidebar.x+sidebar.width-1 if left else sidebar.x+1
        target=area.x+width if left else area.x+area.width-width
        for event in (dict(type='MOUSEMOVE',value='NOTHING',x=edge,y=y),dict(type='LEFTMOUSE',value='PRESS',x=edge,y=y),
                      dict(type='MOUSEMOVE',value='NOTHING',x=target,y=y),dict(type='LEFTMOUSE',value='RELEASE',x=target,y=y)):
            window.event_simulate(**event);yield .2
        area.tag_redraw();yield .4;bpy.ops.screen.screenshot(filepath=str(OUT/('panel-'+label+'.png')))
        base.check('Final '+label+' panel width',abs(sidebar.width-width)<30)
    scene.view_settings.use_curve_mapping=True
    yield from base.fallback(scene,'Colour curves give a specific fallback reason','curves')
    bpy.ops.screen.screenshot(filepath=str(OUT/'panel-fallback.png'))
    scene.view_settings.use_curve_mapping=False;yield from base.settle(scene)
    geometry.dispose_dataset(scene['frelled_dataset'])
    base.check('Dataset disposal releases cached renderers and suppression',not gpu._entries and not gpu._suppressed)
    base.check('Retained packed fixture unchanged',hashlib.sha256(FIXTURE.read_bytes()).hexdigest()==fixture_hash)
    base.check('Supplied FITS input unchanged',hashlib.sha256(FITS.read_bytes()).hexdigest()==fits_hash)


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.ops.wm.open_mainfile(filepath=str(FIXTURE),use_scripts=True)
sequence=scenario()


def tick():
    try:return next(sequence)
    except StopIteration:base.finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();base.finish(error);return None


bpy.app.timers.register(tick,first_interval=.5,persistent=True)
