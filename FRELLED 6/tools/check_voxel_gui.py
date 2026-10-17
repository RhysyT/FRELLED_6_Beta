from pathlib import Path
import sys,json,time,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'work/viewer-checks/voxel-coordinates';sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,modes,geometry,spectral,runtime,gpu_preparation
viewer.register();phase=0;step=0;report={};started=time.monotonic()
sequence=[('NUMPAD_1',False,'XY',True),('NUMPAD_7',False,'XZ',False),('NUMPAD_1',True,'XY',False),('NUMPAD_7',True,'XZ',True)]
def area():return next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
def key(key,ctrl):
    a=area();r=next(r for r in a.regions if r.type=='WINDOW');w=bpy.context.window
    for value in ('PRESS','RELEASE'):w.event_simulate(type=key,value=value,ctrl=ctrl,x=r.x+r.width-150,y=r.y+r.height//2)
def check():
    global phase,step,framing
    try:
        assert time.monotonic()-started<100
        scene=bpy.context.scene;p=scene.frelled
        if phase==0:
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.data_min=.001;p.data_max=1;p.sparse_factor=2;p.log_scale=True
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,True)
            jobs.start_job(scene,'export');phase=1
        elif phase==1 and not jobs.active:
            assert modes.ready(scene,'3D');r=area().spaces.active.region_3d
            assert tuple(r.view_location)==spectral.centre([80,270,300],1)
            framing=(tuple(r.view_location),r.view_distance);p.spectral_stretch=3.75;p.velocity_enabled=True
            assert framing==(tuple(r.view_location),r.view_distance)
            phase=2
        elif phase==2:
            if step:
                k,ctrl,projection,negative=sequence[step-1]
                assert scene['frelled_projection']==projection,(k,scene['frelled_projection'])
                assert bool(scene['frelled_negative'])==negative
            if step<len(sequence):
                key(*sequence[step][:2]);step+=1;return .8
            report['simulated_native_keypad_and_ctrl_views']=True
            key('NUMPAD_1',False);phase=3;return .8
        elif phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-numpad1.png'))
            modes.request_mode(scene,'2D');phase=4
        elif phase==4 and not modes.active_build:
            key('NUMPAD_1',False);phase=5;return .8
        elif phase==5:
            assert scene['frelled_projection']=='XY';scene.frame_set(1)
            coll=next(c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'] and c.get('frelled_mode')=='2D' and c['projection']=='XY')
            assert coll.objects[0].location.y==0
            r=area().spaces.active.region_3d;before=(tuple(r.view_location),r.view_distance,tuple(r.view_rotation))
            gpu_preparation.views(scene)
            after=(tuple(r.view_location),r.view_distance,tuple(r.view_rotation))
            report['gpu_before']=before;report['gpu_after']=after
            assert before[:2]==after[:2] and max(abs(a-b) for a,b in zip(before[2],after[2]))<1e-6, (before,after)
            # Native mappings still apply when the scene is not a FRELLED viewer.
            scene['frelled_viewer']=False;key('NUMPAD_1',False);phase=6;return .8
        elif phase==6:
            direction=area().spaces.active.region_3d.view_rotation @ __import__('mathutils').Vector((0,0,1))
            assert direction.y<-.99 and abs(direction.z)<.01,tuple(direction)
            report.update(success=True,one_unit_framing=True,stretch_no_reframe=True,zero_channel_2d=True,gpu_restore=True,native_other_scene_fallback=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
        return .1
    except Exception:
        report['error']=traceback.format_exc();print(report['error'],flush=True);(OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(check,first_interval=2)
