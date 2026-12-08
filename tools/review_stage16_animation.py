"""Bounded GPU, map-family, snapshot and project-copy checks in an isolated Blender."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
args = sys.argv[sys.argv.index('--')+1:]
if '--contained' in args and sys.stdin.readline().strip()!='FRELLED_START': raise RuntimeError('Unowned check process')
fixture,out = Path(args[0]),Path(args[1])
out.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==out/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(out/'temp')
import viewer
from viewer import animation_setup as setup,animation_frames,display_animation,figure_export as figures
from viewer import camera_animation as camera,project_assets,project_folder,saving,modes,volumes,geometry,runtime
from frelled_animation import recipe
checks=[]


def check(name,value):
    assert value,name
    checks.append(name);print('PASS: '+name,flush=True)


viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(fixture),use_scripts=True)


def tests():
    scene=bpy.context.scene
    window=bpy.context.window or bpy.context.window_manager.windows[0]
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(window=window,area=area,region=region):
        project_assets.restore_all()
        runtime.setup()
        for callback in (runtime.tick,runtime.setup):
            if bpy.app.timers.is_registered(callback):bpy.app.timers.unregister(callback)
        target=next(ob for ob in scene.objects if ob.get('frelled_region'))
        for ob in bpy.context.selected_objects:ob.select_set(False)
        target.select_set(True);bpy.context.view_layer.objects.active=target
        cam=figures.camera_for(scene,target)
        base=setup.snapshot(bpy.context,1)
        base['product']=None
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        b['camera']['azimuth']=360
        a['camera']['azimuth']=0
        record=setup.make_recipe(a,b)
        check('Direct camera azimuth interpolates through 180 degrees',recipe.evaluate(record,2)['camera']['azimuth']==180)
        vid=base['active_volume']
        a['volumes'][vid]['display']['live_low']=1.
        b['volumes'][vid]['display']['live_low']=9.
        b['volumes'][vid]['display']['log_scale']=True
        b['volumes'][vid]['display']['live_high']=-2.
        record=setup.make_recipe(a,b)
        check('Logarithmic display uses geometric parameter interpolation',abs(recipe.evaluate(record,2)['volumes'][vid]['display']['live_low']-3)<1e-10)
        check('Reversed display limits remain supported',recipe.evaluate(record,3)['volumes'][vid]['display']['live_high']==-2)
        check('Non-interpolated display modes use the end value',recipe.evaluate(record,1)['volumes'][vid]['display']['log_scale'])
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        record=setup.make_recipe(a,b,overrides={'2':{'global':{'height_scale':4.}}})
        check('Explicit per-frame numeric overrides are applied',recipe.evaluate(record,2)['global']['height_scale']==4.)
        a['slice']=1;b['slice']=2
        record=setup.make_recipe(a,b)
        check('Halfway slice rounds upwards',recipe.evaluate(record,2)['slice']==2)
        bad=deepcopy(record);bad['end']['frame']=bad['start']['frame']
        try:recipe.validate(bad)
        except ValueError:check('Coincident endpoint frames are rejected',True)
        else:raise AssertionError('Invalid endpoints accepted')
        check('Compressed sequence suffix preserves padding',recipe.sequence_path('cube_test_0001.fits.gz',12)=='cube_test_0012.fits.gz')
        from astropy.io import fits
        import numpy as np
        source=base['volumes'][vid]['source']
        data=fits.getdata(source);header=fits.getheader(source)
        for name,values,changed in (('shape',data[:3],header.copy()),('calibration',data,header.copy())):
            if name=='calibration':changed['CDELT1']*=2
            bad_path=out/(name+'.fits');fits.writeto(bad_path,values,changed)
            a,b=deepcopy(base),deepcopy(base);b['frame']=3
            record=setup.make_recipe(a,b,sequences={vid:{'1':source,'2':str(bad_path),'3':source}})
            try:setup.preflight(record)
            except ValueError as exc:check('Preflight rejects changed '+name,'Incompatible' in str(exc))
            else:raise AssertionError('Incompatible sequence accepted')
        header['DATE-OBS']='2026-10-20T00:00:00'
        unrelated=out/'observation.fits';fits.writeto(unrelated,data,header)
        record=setup.make_recipe(a,b,sequences={vid:{'1':source,'2':str(unrelated),'3':source}})
        setup.preflight(record)
        check('Unrelated FITS header changes are accepted',True)
        for key in recipe.MAP_FIELDS:
            a,b=deepcopy(base),deepcopy(base);b['frame']=3
            a['product']=b['product']=key
            for snapshot,level in ((a,1.),(b,3.)):
                snapshot['maps'][key].update(minimum=level,maximum=level,level=level,step=1.,scaling='ACTUAL',spacing='ADD')
                if key in ('FLUX_CONTOURS','PEAK_CONTOURS'):
                    snapshot['maps'][key].update(minimum=level/5,maximum=level/5,scaling='NORMALISED')
                if key in ('FLUX','PEAK','MOMENT1','MOMENT2'):
                    snapshot['maps'][key].update(minimum=0.,maximum=20.+level,display='TRANSPARENT')
            record=setup.make_recipe(a,b)
            setup.preflight(record)
            folder=out/key;folder.mkdir()
            runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
                output=dict(path=str(folder/'image.png'),format='PNG'))
            try:
                runner.frame(1)
                planar=[ob for ob in scene.objects if ob.get('frelled_map_plane') and ob.get('frelled_mapping_product')==key]
                if planar:planar[0].location.y+=2
                placement=planar[0].location.y if planar else None
                runner.frame(3)
                expected=1 if key in ('FLUX','PEAK','MOMENT1','MOMENT2') else 2
                check(key+' uses scientific dependency tracking',runner.stats['regenerations']==expected)
                check(key+' captures real frames without scalar export',runner.stats['frames']==2 and runner.stats['exports']==0)
                if placement is not None:
                    planar=[ob for ob in scene.objects if ob.get('frelled_map_plane') and ob.get('frelled_mapping_product')==key]
                    check(key+' retains manual map placement',abs(planar[0].location.y-placement)<1e-5)
            finally:runner.close()
        # Empty levels remove stale geometry, and the map can return at its previous placement.
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        a['product']=b['product']='PEAK_CONTOURS'
        a['maps']['PEAK_CONTOURS'].update(minimum=.3,maximum=.3,scaling='NORMALISED')
        b['maps']['PEAK_CONTOURS'].update(minimum=.5,maximum=.5,scaling='NORMALISED')
        record=setup.make_recipe(a,b,overrides={'2':{'map':{'minimum':1.,'maximum':1.}}});setup.preflight(record)
        folder=out/'empty';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
            output=dict(path=str(folder/'empty.png'),format='PNG'))
        try:
            from viewer import flux_contours
            runner.frame(1)
            ob=next(o for o in flux_contours.objects(scene,'PEAK_CONTOURS') if o.get('frelled_mapping_region')==target)
            ob.location.y+=3;position=ob.location.y
            runner.frame(2)
            check('Empty contour frame removes previous levels',not [o for o in flux_contours.objects(scene,'PEAK_CONTOURS') if o.get('frelled_mapping_region')==target])
            runner.frame(3)
            ob=next(o for o in flux_contours.objects(scene,'PEAK_CONTOURS') if o.get('frelled_mapping_region')==target)
            check('Returning contours retain placement across an empty frame',abs(ob.location.y-position)<1e-5)
        finally:runner.close()
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        a['product']=b['product']='ISOSURFACES'
        a['maps']['ISOSURFACES'].update(minimum=1.,maximum=1.)
        b['maps']['ISOSURFACES'].update(minimum=1.,maximum=1.)
        a['global']['spectral_stretch']=0.
        record=setup.make_recipe(a,b);setup.preflight(record)
        folder=out/'flattened';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
            output=dict(path=str(folder/'flat.png'),format='PNG'))
        try:
            runner.frame(1);runner.frame(3)
            check('Maps tolerate zero spectral stretch without changing science',runner.stats['regenerations']==1)
        finally:runner.close()
        # Exercise camera math without changing native turntable handlers.
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        a['camera'].update(altitude=0.,azimuth=0.,distance=10.,target_x=1.,target_y=2.,target_z=3.,fov=20.)
        b['camera'].update(altitude=30.,azimuth=90.,distance=20.,target_x=3.,target_y=4.,target_z=5.,fov=40.)
        record=setup.make_recipe(a,b);folder=out/'camera';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None)
        middle=recipe.evaluate(record,2)
        runner.camera(middle)
        expected=Vector((2.,3.,4.))+Vector((math.cos(math.pi/12)*math.sin(math.pi/4),-math.cos(math.pi/12)*math.cos(math.pi/4),math.sin(math.pi/12)))*15
        check('Managed camera midpoint has the expected position',(cam.location-expected).length<1e-4)
        check('Camera FOV interpolates independently',abs(cam.data.ortho_scale-30)<1e-4)
        runner.close()
        record['end']['camera'].update(turn_frames=8,base_azimuth=10.)
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None)
        value=recipe.evaluate(record,3);runner.camera(value)
        check('Turntable phase uses actual animation frame',abs(math.degrees(cam.rotation_euler.z)-100)<1e-3)
        runner.close()
        record['animate_camera']=False
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None)
        runner.camera(recipe.evaluate(record,1))
        check('Disabled camera retains end pose',max(abs(cam.matrix_world[i][j]-b['camera']['matrix'][i][j]) for i in range(4) for j in range(4))<1e-4)
        runner.close()
        # Animation time and slice time are deliberately different.
        a,b=deepcopy(base),deepcopy(base)
        a.update(frame=100,mode='2D',slice=2);b.update(frame=102,mode='2D',slice=2)
        a['fixed']['renderer']=b['fixed']['renderer']='EEVEE'
        record=setup.make_recipe(a,b);setup.preflight(record)
        folder=out/'slices';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
            output=dict(path=str(folder/'slice.jpg'),format='JPEG'))
        try:
            runner.frame(100);runner.frame(102)
            check('2D slice is independent from animation frame',scene.frame_current==2)
            check('JPEG sequences use actual frame numbers',(folder/'slice_0100.jpg').is_file() and (folder/'slice_0102.jpg').is_file())
        finally:runner.close()
        # The Analysis source follows the sequence only when it was linked to that volume.
        from viewer import maps,fits_headers
        source=base['volumes'][vid]['source']
        for linked in (True,False):
            a,b=deepcopy(base),deepcopy(base);b['frame']=2
            a['product']=b['product']='FLUX'
            if not linked:
                a['fixed']['analysis']['filepath']=b['fixed']['analysis']['filepath']=recipe.sequence_path(source,3)
            else:
                overlay=fits_headers.original(source)
                edited=fits.Header.fromstring(overlay['header']);edited['BUNIT']='K'
                overlay['header']=edited.tostring()
                a['fixed']['headers']=b['fixed']['headers']={str(Path(source).resolve()):overlay}
            record=setup.make_recipe(a,b,sequences={vid:source});setup.preflight(record)
            folder=out/('linked' if linked else 'independent');folder.mkdir()
            runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
                output=dict(path=str(folder/'map.png'),format='PNG'))
            try:
                runner.frame(1)
                peak1=json.loads(next(o for o in maps.objects(scene,'FLUX') if o.get('frelled_mapping_region')==target)['frelled_map_stats'])['maximum']
                runner.frame(2)
                peak2=json.loads(next(o for o in maps.objects(scene,'FLUX') if o.get('frelled_mapping_region')==target)['frelled_map_stats'])['maximum']
                check(('Linked' if linked else 'Independent')+' Analysis FITS uses the intended source',abs(peak2/peak1-(2 if linked else 1))<1e-5)
                check(('Linked' if linked else 'Independent')+' map regeneration count',runner.stats['regenerations']==(2 if linked else 1))
                if linked:
                    stats=json.loads(next(o for o in maps.objects(scene,'FLUX') if o.get('frelled_mapping_region')==target)['frelled_map_stats'])
                    check('Accepted header overlays follow linked sequence members','K' in stats['units'])
            finally:runner.close()
        # Keep the original assets, rebuild and use the range policy for a changed export envelope.
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        initial=a['volumes'][vid]['manifest']['settings']
        b['volumes'][vid]['export']['high']=initial['high']*2
        b['volumes'][vid]['display']['live_high']=initial['high']*2
        record=setup.make_recipe(a,b);setup.preflight(record)
        folder=out/'exports';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
            output=dict(path=str(folder/'export.png'),format='PNG'))
        try:
            runner.frame(1);runner.frame(2);runner.frame(3)
            check('Covered initial range reuses PNGs, wider later ranges export',runner.stats['exports']==2)
            check('Per-frame temporary PNGs are removed before advancing',not list(folder.glob('frame-*')))
        finally:runner.close()
        # Rebuild a stable original frame before persistence tests.
        a,b=deepcopy(base),deepcopy(base);b['frame']=3
        record=setup.make_recipe(a,b);setup.preflight(record)
        folder=out/'stable';folder.mkdir()
        runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
            output=dict(path=str(folder/'stable.png'),format='PNG'))
        runner.frame(1);runner.close()
        for ob in bpy.context.selected_objects:ob.select_set(False)
        target.select_set(True);bpy.context.view_layer.objects.active=target
        p=scene.frelled_display_animation
        p.frame=4
        check('Native start-display operator executes',bpy.ops.frelled.animation_display(endpoint='start')=={'FINISHED'})
        p.frame=6
        check('Native end-display operator executes',bpy.ops.frelled.animation_display(endpoint='end')=={'FINISHED'})
        source_filename=bpy.data.filepath
        check('Native preparation operator executes',bpy.ops.frelled.prepare_display_animation()=={'FINISHED'})
        package=Path(p.package)
        check('Preparation preserves current blend filename',bpy.data.filepath==source_filename)
        # Copied products rebase, while immutable cube images remain shared.
        source_record,_,_=recipe.read(package)
        original_pngs={Path(name).resolve():hashlib.sha256(Path(name).read_bytes()).hexdigest()
                       for v in source_record['start']['volumes'].values()
                       for paths in v['manifest']['projections'].values() for name in paths}
        source_recipe=package.read_bytes()
        destination=out/'Copy/viewer.blend'
        saving.save_project(str(destination),copy=True,show_save_modified_images_dialog=False)
        relative=package.relative_to(project_folder.directory(scene))
        copied=destination.parent/relative
        check('Save Copy includes prepared animations',copied.is_file() and (copied.parent/'setup.blend').is_file())
        copied_record,_,copied_root=recipe.read(copied)
        copied_pngs={Path(name).resolve() for v in copied_record['start']['volumes'].values()
                     for paths in v['manifest']['projections'].values() for name in paths}
        check('Copied recipes retain shared cube paths',copied_root==destination.parent and copied_pngs==set(original_pngs))
        check('Save Copy preserves original recipe and PNG contents',package.read_bytes()==source_recipe and all(
            path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest for path,digest in original_pngs.items()))
        check('Repeated Save Copy accepts the rebased recipe',saving.save_project(str(destination),copy=True,
            show_save_modified_images_dialog=False)=={'FINISHED'})
        copied_bytes=copied.read_bytes();modified=copied_bytes+b'\n'
        copied.write_bytes(modified)
        try:
            try:saving.save_project(str(destination),copy=True,show_save_modified_images_dialog=False)
            except ValueError:pass
            else:raise AssertionError('Changed destination recipe was overwritten')
            check('Recipe collision preserves the changed destination',copied.read_bytes()==modified)
        finally:
            copied.write_bytes(copied_bytes)
        check('Save Copy restores source package selection',Path(scene.frelled_display_animation.package)==package)
        # Open just this panel for a native screenshot, then capture a Stage 15 regression sequence.
        cls=display_animation.FRELLED_PT_display_animation
        bpy.utils.unregister_class(cls);cls.bl_options=set();bpy.utils.register_class(cls)
        ui=next(r for r in area.regions if r.type=='UI');area.spaces.active.show_region_ui=True
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
        try:ui.active_panel_category='FITS Figures'
        except (AttributeError,RuntimeError):pass
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=2)
        bpy.ops.screen.screenshot(filepath=str(out/'panel.png'))
        cam.data.frelled_animation.start=1;cam.data.frelled_animation.end=2
        cam.data.frelled_animation.format='PNG'
        cam.data.frelled_animation.filepath=str(out/'stage15.png')
        with bpy.context.temp_override(window=window,area=area,region=region):
            camera.render(bpy.context,cam)
        check('Stage 15 recording still writes frames',(out/'stage15_0001.png').is_file() and (out/'stage15_0002.png').is_file())
        with bpy.context.temp_override(window=window,area=area,region=region):
            figures.capture(bpy.context,cam,str(out/'stage14.png'),'PNG')
        check('Stage 14 still capture still works',(out/'stage14.png').is_file())
        # Multi-volume and colour/opacity pairing use stable IDs throughout a sequence.
        from viewer import jobs,components
        import time
        scene.frelled_encoding.renderer='EEVEE';scene.frelled.blink_mode=False
        scene.frelled.data_min=base['volumes'][vid]['manifest']['settings']['low']
        scene.frelled.data_max=base['volumes'][vid]['manifest']['settings']['high']
        jobs.start_job(scene,'export',volume_action='add',source=recipe.sequence_path(source,2))
        while jobs.active:jobs.poll_job();time.sleep(.01)
        check('Multi-volume fixture loads a second cube',len(volumes.entries(scene))==2)
        for paired in (False,True):
            scene['frelled_components']=paired
            a=setup.snapshot(bpy.context,1);a['product']=None;b=deepcopy(a);b['frame']=3
            for index,item in enumerate(a['volumes'].values()):item['display']['opacity']=.2+index*.1
            for index,item in enumerate(b['volumes'].values()):item['display']['opacity']=.8-index*.1
            record=setup.make_recipe(a,b);setup.preflight(record)
            folder=out/('components' if paired else 'volumes');folder.mkdir()
            runner=animation_frames.Frames(bpy.context,record,folder,lambda *_:None,
                output=dict(path=str(folder/'image.png'),format='PNG'))
            try:
                runner.frame(1);runner.frame(3)
                check(('Multi component' if paired else 'Multi volume')+' preserves volume identities',set(v['id'] for v in volumes.entries(scene))==set(a['volumes']))
                check(('Multi component' if paired else 'Multi volume')+' applies every volume display',all(abs(v['banks']['3D']['opacity']-b['volumes'][v['id']]['display']['opacity'])<1e-5 for v in volumes.entries(scene)))
                check(('Multi component' if paired else 'Multi volume')+' reuses scalar exports',runner.stats['exports']==0)
            finally:runner.close()
        viewer.unregister();viewer.register()
        check('Stage 16 unregisters and registers cleanly',hasattr(bpy.types.Scene,'frelled_display_animation'))


def tick():
    try:
        tests()
        recipe.write_json(out/'review.json',dict(success=True,checks=checks))
    except Exception:
        traceback.print_exc()
        recipe.write_json(out/'review.json',dict(success=False,checks=checks,error=traceback.format_exc()))
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick,first_interval=.5)
