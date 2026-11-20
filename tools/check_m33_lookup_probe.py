"""Validate actual F/L viewport images, live updates and short drawing samples."""
import json
import os
from pathlib import Path
import time
import traceback

import bpy
import gpu
import numpy as np
from PIL import Image
from mathutils import Vector

folder=os.environ.get('FRELLED_PROBE_CHECK_FOLDER','checks')
if Path(folder).name!=folder or folder in ('.','..'):raise ValueError('Expected a simple check folder name')
OUT=Path(bpy.data.filepath).parent/folder;OUT.mkdir(exist_ok=True)
phase=0;pending=None;ns=None;capture_handler=None;update_pending=None
capture_warmups=0
records=[];images={};comparisons=[];update_draws=[];sample_sequence=('F','L','F','L')
parameter_probes=[]
presets=('neutral','linear','inverted','ranges','contrast','clip','viridis','hot')
cases=[('300',1,mode,preset) for preset in presets for mode in ('F','L')]
cases += [(count,side,mode,'neutral') for count in ('80','270') for side in (-1,1) for mode in ('F','L')]
cases += [('300',-1,mode,'neutral') for mode in ('F','L')]
if os.environ.get('FRELLED_LOOKUP_QUICK')=='1':
    cases=[('300',side,mode,preset) for side,preset in ((1,'neutral'),(-1,'hot')) for mode in ('F','L')]


def check(condition,label):
    if not condition:raise AssertionError(label)
    records.append(label)


def view():
    window=bpy.context.window_manager.windows[0]
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    return window,area,region


def update_callback():
    global update_pending
    if os.environ.get('FRELLED_LOOKUP_DEBUG')=='1':
        p=bpy.context.scene.transparency_probe
        key=(p.mode,p.count,p.preset,p.opacity)
        if not parameter_probes or tuple(parameter_probes[-1]['key'])!=key:
            image=bpy.data.node_groups['FRELLED production appearance'].nodes['Display parameters 0'].image
            try:
                actual=np.array(gpu.texture.from_image(image).read(),dtype=np.float32).ravel().tolist()
            except Exception as exc:
                actual=str(exc)
            parameter_probes.append(dict(key=key,cpu=list(image.pixels[:]),gpu=actual))
            (OUT/'parameters.json').write_text(json.dumps(parameter_probes,indent=2)+'\n')
    if update_pending is not None and bpy.context.area==view()[1]:
        gpu.state.active_framebuffer_get().read_color(0,0,1,1,4,0,'UBYTE')
        update_draws.append(dict(opacity=bpy.context.scene.transparency_probe.opacity,
                                 request_to_callback_ms=(time.perf_counter()-update_pending)*1000,
                                 update=ns['_updates'][-1]))
        update_pending=None


def stop(error=None):
    report=dict(passed=error is None,error=error,checks=records,comparisons=comparisons,
                samples=list(ns['_results']) if ns else [],updates=list(ns['_updates']) if ns else [],
                update_draws=update_draws,
                update_protocol='Opacity request to POST_VIEW synchronous one-pixel readback. Includes CPU table calculation, reference update, deferred GPU work and event scheduling. Excludes final presentation.')
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    if capture_handler:bpy.types.SpaceView3D.draw_handler_remove(capture_handler,'WINDOW')
    print('M33_LOOKUP_CHECK',report['passed'],error or '',flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    global phase,pending,ns,capture_handler,update_pending,capture_warmups
    try:
        if phase==0:
            window=bpy.context.window_manager.windows[0];scene=window.scene
            check(Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve(),'isolated resources')
            bpy.context.preferences.use_preferences_save=False
            check(not bpy.context.preferences.view.show_splash,'prepared isolated preferences')
            check(not bpy.app.autoexec_fail and not any(t.use_module for t in bpy.data.texts),'manual scripts without blocking state')
            check(all(im.packed_file for im in bpy.data.images),'all images packed')
            check(tuple(bpy.data.images['FRELLED lookup table'].size)==(256,256),'complete scalar table dimensions')
            for count in (80,270,300):
                ob=bpy.data.objects['A_'+str(count)]
                check(len(ob.data.polygons)==count and len(ob.data.materials)==count,'same slice bank '+str(count))
            bpy.ops.screen.screenshot(filepath=str(OUT/'startup.png'))
            editor=next(a for a in window.screen.areas if a.type=='TEXT_EDITOR')
            with bpy.context.temp_override(window=window,area=editor):bpy.ops.text.run_script()
            ns=bpy.app.driver_namespace['_frelled_m33_lookup_probe']['module']
            capture_handler=bpy.types.SpaceView3D.draw_handler_add(update_callback,(),'WINDOW','POST_VIEW')
            phase=1;return 4
        window,area,region=view();p=window.scene.transparency_probe
        if pending:
            if capture_warmups<3:
                capture_warmups+=1;area.tag_redraw();return .5
            target=OUT/(pending+'-window.png');bpy.ops.screen.screenshot(filepath=str(target))
            with Image.open(target) as image:
                crop=image.crop((region.x,image.height-region.y-region.height,region.x+region.width,image.height-region.y))
                crop.save(OUT/(pending+'.png'));images[pending]=np.array(crop.convert('RGB'),dtype=np.float32)/255
            check(not ns['_error'],'no drawing error '+pending)
            mat=bpy.data.objects['A_'+p.count].data.materials[0]
            output=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
            check(output.inputs['Surface'].links[0].from_node.name==('Lookup appearance' if p.mode=='L' else 'Production appearance'),'correct active shader '+pending)
            pending=None
        index=phase-1
        if index<len(cases):
            count,side,mode,preset=cases[index]
            p.count=count;p.mode=mode;p.preset=preset
            area.spaces.active.show_region_ui=area.spaces.active.show_region_toolbar=False
            area.spaces.active.region_3d.view_rotation=(Vector((1.2,-1.5,1))*side).to_track_quat('Z','Y')
            pending=f'{count}_{side}_{mode}_{preset}'
            capture_warmups=0
            check(sum(not ob.hide_get() for ob in window.scene.objects)==1,'one projection '+pending)
            check(window.scene.render.preview_pixel_size=='1' and window.scene.eevee.taa_samples==1,'fixed render settings '+pending)
            phase+=1;area.tag_redraw();return 2
        if phase==len(cases)+1:
            for count,side,_,preset in cases[::2]:
                f=images[f'{count}_{side}_F_{preset}'];l=images[f'{count}_{side}_L_{preset}']
                delta=np.abs(f-l);signal=(f.max(axis=2)>.05)|(l.max(axis=2)>.05)
                mean=float(delta[signal].mean()) if signal.any() else 0
                whole=float(delta.mean())
                comparisons.append(dict(projection=count,side=side,preset=preset,signal_mean_abs_error=mean,whole_mean_abs_error=whole))
                check(mean<.01 and whole<.003,f'F/L image {count} {side} {preset}')
            p.preset='neutral';p.count='300';p.mode='L'
            ns['reset_view']();area.spaces.active.show_region_ui=True
            phase+=1;return 2
        if phase==len(cases)+2:
            if len(ns['_results'])>=len(sample_sequence):
                phase=len(cases)+4;return .1
            p.mode=sample_sequence[len(ns['_results'])]
            phase+=1;return 2
        if phase==len(cases)+3:
            if ns['_trial']:return .4
            if len(ns['_results']) and ns['_results'][-1]['settings']['mode']==p.mode and len(ns['_results'])==getattr(tick,'started',0):
                check(ns['_results'][-1]['reason']=='completed','completed '+p.mode+' short sample')
                phase=len(cases)+2;return .4
            p.notes=p.mode+' ZY lookup comparison'
            with bpy.context.temp_override(window=window,area=area,region=region):bpy.ops.transparency_probe.sample()
            tick.started=len(ns['_results'])+1
            return .4
        if phase==len(cases)+4:
            p.mode='L'
            phase+=1;return 2
        if phase==len(cases)+5:
            if update_pending is not None:return .2
            if len(update_draws)<10:
                update_pending=time.perf_counter();p.opacity=.05+.01*len(update_draws)
                area.tag_redraw();return .2
            check(len(update_draws)==10 and all(np.isfinite(x['request_to_callback_ms']) for x in update_draws),'ten live opacity updates complete')
            p.opacity=.1;p.notes='Final shared notes'
            bpy.ops.screen.screenshot(filepath=str(OUT/'controls.png'))
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.transparency_probe.save_report(filepath=str(OUT/'export.json'))
                bpy.ops.transparency_probe.pause()
            exported=json.loads((OUT/'export.json').read_text())
            check(len(exported['samples'])==4 and exported['current']['lookup_updates'],'report retains samples and update timings')
            check(exported['samples'][0]['settings']['notes']=='F ZY lookup comparison','sample notes retained')
            check(all(ob.hide_get() for ob in window.scene.objects),'pause hides data')
            samples=list(ns['_results']);updates=list(ns['_updates'])
            bpy.ops.wm.read_factory_settings(use_empty=True)
            check('_frelled_m33_lookup_probe' not in bpy.app.driver_namespace and not hasattr(bpy.types.Scene,'transparency_probe'),'load cleanup')
            ns['_results']=samples;ns['_updates']=updates
            stop();return None
    except Exception:
        stop(traceback.format_exc());return None


bpy.app.timers.register(tick,first_interval=2)
