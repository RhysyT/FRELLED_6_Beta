"""Visible M33 parity, sampling, ordering and lifecycle checks."""
import json
import os
from pathlib import Path
import time
import traceback

import bpy
import numpy as np
from PIL import Image
from mathutils import Vector

OUT=Path(bpy.data.filepath).parent/'checks';OUT.mkdir(exist_ok=True)
phase=0
pending=None
module=None
images={}
records=[]
comparisons=[]
cases=[(count,side,mode,'1',.1) for count in ('80','270','300') for side in (-1,1) for mode in ('A','C')]
cases += [('300',1,mode,pixel,.2) for pixel in ('1','2','4') for mode in ('A','C')]


def check(value,label):
    if not value:raise AssertionError(label)
    records.append(label)


def view():
    window=bpy.context.window_manager.windows[0]
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    return window,area,region


def stop(error=None):
    report=dict(passed=error is None,error=error,checks=records,comparisons=comparisons,
                samples=list(module['_results']) if module else [])
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print('M33_TEXTURE_CHECK',report['passed'],error or '',flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    global phase,pending,module
    try:
        if phase==0:
            window=bpy.context.window_manager.windows[0]
            scene=window.scene
            check(Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve(),'isolated resources')
            bpy.context.preferences.use_preferences_save=False
            check(not bpy.app.autoexec_fail,'no blocked script state')
            check(not any(t.use_module for t in bpy.data.texts),'no automatic scripts')
            check(len(bpy.data.images)==653,'650 packed slices and three atlases')
            check(all(im.packed_file for im in bpy.data.images),'all images packed')
            for count in (80,270,300):
                ob=bpy.data.objects['A_'+str(count)]
                check(len(ob.data.polygons)==count and len(ob.data.materials)==count,'geometry '+str(count))
            for name in ('m33_texture_probe.py','transparency_path_probe.py'):
                text='probe_common.py' if name.startswith('transparency') else name
                check(bpy.data.texts[text].as_string()==(Path(bpy.data.filepath).parent/name).read_text(encoding='utf-8'),'embedded source '+name)
            bpy.ops.screen.screenshot(filepath=str(OUT/'startup.png'))
            editor=next(a for a in window.screen.areas if a.type=='TEXT_EDITOR')
            with bpy.context.temp_override(window=window,area=editor):bpy.ops.text.run_script()
            module=bpy.app.driver_namespace['_frelled_m33_texture_probe']['module']
            phase=1
            return 4
        window,area,region=view()
        p=window.scene.transparency_probe
        if pending:
            label=pending
            target=OUT/(label+'-window.png')
            bpy.ops.screen.screenshot(filepath=str(target))
            with Image.open(target) as image:
                crop=image.crop((region.x,image.height-region.y-region.height,region.x+region.width,image.height-region.y))
                crop.save(OUT/(label+'.png'));images[label]=np.array(crop.convert('RGB'),dtype=np.float32)/255
            check(not module['_error'],'GPU draw '+label)
            pending=None
        i=phase-1
        if i<len(cases):
            count,side,mode,pixel,opacity=cases[i]
            p.mode=mode;p.count=count;p.pixels=pixel;p.opacity=opacity
            area.spaces.active.show_region_ui=area.spaces.active.show_region_toolbar=False
            direction=Vector((1.2,-1.5,1))*side
            area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
            pending=f'{count}_{side}_{mode}_{pixel}_{opacity}'
            visible=[o for o in window.scene.objects if not o.hide_get()]
            check(len(visible)==(1 if mode=='A' else 0),'visibility '+pending)
            phase+=1;area.tag_redraw()
            return 2
        if phase==len(cases)+1:
            for count in ('80','270','300'):
                for side in (-1,1):
                    a=images[f'{count}_{side}_A_1_0.1'];c=images[f'{count}_{side}_C_1_0.1']
                    delta=np.abs(a-c)
                    union=(a.max(axis=2)>.05)|(c.max(axis=2)>.05)
                    mean=float(delta[union].mean());whole=float(delta.mean())
                    check(mean<.025 and whole<.008,f'A/C textured appearance {count} side {side}')
                    check(float(c.max())>.2,'visible M33 signal '+count)
                    comparisons.append(dict(planes=int(count),side=side,signal_mean_abs_error=mean,whole_mean_abs_error=whole))
            p.mode='C';p.count='300';p.pixels='1';p.opacity=.1
            area.spaces.active.show_region_ui=True
            module['reset_view']()
            phase+=1
            return 2
        if phase==len(cases)+2:
            p.notes='C ZY sample note'
            with bpy.context.temp_override(window=window,area=area,region=region):bpy.ops.transparency_probe.sample()
            phase+=1
            return .4
        if phase==len(cases)+3:
            if module['_trial']:return .4
            result=module['_results'][-1]
            check(result['reason']=='completed' and len(result['draw_callback_ms'])==6,'short sample complete')
            check(result['settings']['notes']=='C ZY sample note','sample retains notes')
            check(result['settings']['projection']=='ZY','sample projection')
            p.notes='Later shared notes'
            check(result['settings']['notes']=='C ZY sample note','earlier notes survive edits')
            bpy.ops.screen.screenshot(filepath=str(OUT/'controls.png'))
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.transparency_probe.save_report(filepath=str(OUT/'export.json'))
                bpy.ops.transparency_probe.pause()
            report=json.loads((OUT/'export.json').read_text())
            check(report['notes']=='Later shared notes' and report['samples'][0]['settings']['notes']=='C ZY sample note','export all notes')
            check(all(o.hide_get() for o in window.scene.objects),'pause hides data')
            # Copy samples before cleanup clears driver namespace.
            samples=list(module['_results'])
            bpy.ops.wm.read_factory_settings(use_empty=True)
            check('_frelled_m33_texture_probe' not in bpy.app.driver_namespace,'load cleanup')
            check(not hasattr(bpy.types.Scene,'transparency_probe'),'properties removed')
            module['_results']=samples
            stop();return None
    except Exception:
        stop(traceback.format_exc());return None


if bpy.app.background:
    # A second process verifies packed atlas persistence, including row orientation.
    scalar_checks=[]
    for projection,count in (('XY',80),('XZ',270),('ZY',300)):
        atlas=bpy.data.images['Atlas_'+projection]
        aw,ah=atlas.size
        pixels=np.array(atlas.pixels[:],dtype=np.float32).reshape(ah,aw,4)[:,:,0]
        first=bpy.data.images[f'{projection}_00000'];w,h=first.size
        maximum=0.
        for i in range(count):
            im=bpy.data.images[f'{projection}_{i:05d}']
            expected=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[:,:,0]
            actual=pixels[(i//10)*h:(i//10+1)*h,(i%10)*w:(i%10+1)*w]
            maximum=max(maximum,float(np.max(np.abs(actual-expected))))
        assert maximum<1e-6,(projection,maximum)
        scalar_checks.append(dict(projection=projection,planes=count,maximum_saved_atlas_error=maximum))
    (OUT/'saved-scalars.json').write_text(json.dumps(scalar_checks,indent=2)+'\n')
    print('M33_SAVED_SCALARS_PASS',flush=True)
else:
    bpy.app.timers.register(tick,first_interval=2)
