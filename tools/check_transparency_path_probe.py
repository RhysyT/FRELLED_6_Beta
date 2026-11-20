"""Audit the delivered blend in a real isolated GUI, including all draw paths."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import gpu
import numpy as np
from PIL import Image

DEST = Path(bpy.data.filepath).parent / 'checks'
DEST.mkdir(exist_ok=True)
START = time.monotonic()
phase = 0
capture = None
capture_ready = 0
captured = {}
report = {'checks': [], 'passed': False}
cases = [(mode, str(count), '1') for count in (0,40,80,160,300) for mode in ('A','B','C')]
cases += [(mode, '80', pixels) for pixels in ('2','4') for mode in ('A','B','C')]
quick = '--quick' in sys.argv
if quick:
    cases = [(mode, '80', '1') for mode in ('A','B','C')]
handle = None
module = None


def check(condition, label):
    if not condition:
        raise AssertionError(label)
    report['checks'].append(label)


def get_view():
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return window, area, region


def capture_window():
    global capture
    _, _, region = get_view()
    target = DEST/(capture+'-window.png')
    bpy.ops.screen.screenshot(filepath=str(target))
    with Image.open(target) as window_image:
        viewport = window_image.crop((region.x,window_image.height-region.y-region.height,
                                      region.x+region.width,window_image.height-region.y))
        captured[capture] = np.asarray(viewport.convert('RGB'),dtype=np.float32)/255
        viewport.save(DEST/(capture+'.png'))
    capture = None


def end(error=None):
    if error:
        report['error'] = error
        print(error, flush=True)
    report['elapsed_seconds'] = time.monotonic()-START
    (DEST/'gui-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if handle:
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
    print('TRANSPARENCY_PATH_CHECK '+str(report['passed']), flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    global phase, capture, capture_ready, handle, module
    try:
        if phase == 0:
            window = bpy.context.window_manager.windows[0]
            area = next(a for a in window.screen.areas if a.type == 'TEXT_EDITOR')
            region = next(r for r in area.regions if r.type == 'WINDOW')
        else:
            window, area, region = get_view()
        scene = window.scene
        if phase == 0:
            check(Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve(), 'isolated profile')
            bpy.context.preferences.use_preferences_save = False
            check(not any(t.use_module for t in bpy.data.texts), 'no automatic embedded scripts')
            check(not bpy.app.autoexec_fail, 'no script blocking popup state')
            check('_frelled_transparency_path_probe' not in bpy.app.driver_namespace, 'manual startup required')
            check(not bpy.utils.blend_paths(absolute=True), 'no external blend dependencies')
            check(not bpy.data.images, 'no image textures')
            check(not any(k=='viewer' or k.startswith('viewer.') for k in sys.modules), 'no FRELLED runtime imports')
            for ob in scene.objects:
                n, mode = ob['probe_count'], ob['probe_mode']
                check(len(ob.data.polygons)==n and len(ob.data.vertices)==4*n, ob.name+' geometry')
                check(len(ob.data.materials)==(n if mode=='A' else 1), ob.name+' material count')
            source = (Path(bpy.data.filepath).parent/'transparency_path_probe.py').read_text(encoding='utf-8')
            check(source==bpy.data.texts['transparency_path_probe.py'].as_string(), 'embedded controller matches delivered source')
            report['controller_sha256'] = hashlib.sha256(source.encode()).hexdigest()
            bpy.ops.screen.screenshot(filepath=str(DEST/'startup.png'))
            editor = next(a for a in window.screen.areas if a.type=='TEXT_EDITOR')
            with bpy.context.temp_override(window=window,area=editor):
                bpy.ops.text.run_script()
            module = bpy.app.driver_namespace['_frelled_transparency_path_probe']['module']
            phase = 1
            return 5
        if capture:
            capture_window()
        index = phase-1
        if index < len(cases):
            if index:
                check(not module['_error'], 'draw '+str(cases[index-1]))
            mode, count, pixels = cases[index]
            area.spaces.active.show_region_ui = False
            area.spaces.active.show_region_toolbar = False
            p = scene.transparency_probe
            original = list(area.spaces.active.region_3d.view_rotation)
            p.mode, p.count, p.pixels = mode, count, pixels
            check(list(area.spaces.active.region_3d.view_rotation)==original, 'preserved view '+str(cases[index]))
            visible = [o for o in scene.objects if not o.hide_get()]
            check(len(visible)==(0 if count=='0' or mode=='C' else 1), 'only chosen stack visible '+str(cases[index]))
            if mode != 'C' and count!='0':
                check(visible[0]['probe_mode']==mode and visible[0]['probe_count']==int(count), 'correct visible mesh '+str(cases[index]))
            capture = f'{mode}_{count}_{pixels}'
            capture_ready = time.monotonic()+1.2
            # Capture on the following timer, after native shaders/view updates settle.
            phase += 1
            area.tag_redraw()
            return 2
        if capture:
            area.tag_redraw()
            return .2
        if phase == len(cases)+1:
            check(not module['_error'], 'final draw has no GPU error')
            report['comparisons'] = []
            for count in ((80,) if quick else (0,40,80,160,300)):
                a,b,c = (captured[f'{m}_{count}_1'][:,:,:3] for m in ('A','B','C'))
                h,w,_=a.shape
                mid = np.s_[h//2-10:h//2+10,w//2-10:w//2+10,:]
                values = dict(count=count, a_b_mean=float(np.abs(a-b).mean()),
                              b_c_mean=float(np.abs(b-c).mean()),
                              a_center=a[mid].mean(axis=(0,1)).tolist(),
                              b_center=b[mid].mean(axis=(0,1)).tolist(),
                              c_center=c[mid].mean(axis=(0,1)).tolist())
                report['comparisons'].append(values)
                check(values['a_b_mean']<.005, f'A/B same appearance {count}')
                check(float(np.abs(b[mid]-c[mid]).mean())<.025, f'B/C central colour {count}')
                # Compare illuminated footprint with a one-pixel edge allowance.
                mb,mc = b.max(axis=2)>.05,c.max(axis=2)>.05
                union=(mb|mc).sum()
                overlap=float((mb&mc).sum()/max(union,1))
                values['footprint_overlap']=overlap
                check(count==0 or overlap>.97, f'B/C geometry footprint {count}')
            p=scene.transparency_probe
            p.mode,p.count,p.pixels='C','80','1'
            area.spaces.active.show_region_ui = True
            with bpy.context.temp_override(window=window,area=area,region=region):
                report['system']=module['snapshot'](bpy.context)
                bpy.ops.transparency_probe.sample()
            phase+=1
            return .4
        if phase == len(cases)+2:
            if module['_trial']:
                return .4
            result=module['_results'][-1]
            check(result['reason']=='completed' and len(result['draw_callback_ms'])==6, 'bounded measurement completes with six retained drawing samples')
            if len(module['_results']) == 1:
                bpy.ops.screen.screenshot(filepath=str(DEST/'controls.png'))
            if len(module['_results']) < 3:
                scene.transparency_probe.mode=('C','A','B')[len(module['_results'])]
                phase=len(cases)+5
                return 2
            report['local_samples']=list(module['_results'])
            scene.transparency_probe.samples='0'
            check(scene.eevee.taa_samples==0, 'unlimited control reproduces FRELLED sample setting')
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.transparency_probe.pause()
            check(scene.transparency_probe.paused and all(o.hide_get() for o in scene.objects), 'pause hides volume')
            check(area.spaces.active.shading.type=='SOLID', 'pause stops Eevee refinement')
            # Real file-selector invoke is covered by manual UI review separately.
            with bpy.context.temp_override(window=window,area=area,region=region):
                result=bpy.ops.transparency_probe.save_report(filepath=str(DEST/'export.json'))
            exported=json.loads((DEST/'export.json').read_text())
            check(result=={'FINISHED'} and exported['samples'] and exported['current'], 'JSON export with current snapshot')
            module['cleanup']()
            check(not hasattr(bpy.types.Scene,'transparency_probe'), 'cleanup removes scene property')
            check('_frelled_transparency_path_probe' not in bpy.app.driver_namespace, 'cleanup removes controller state')
            check(bpy.types.Panel.bl_rna_get_subclass_py('PROBE_PT_transparency') is None, 'cleanup unregisters panel')
            exec(compile(bpy.data.texts['transparency_path_probe.py'].as_string(),'probe','exec'),{'__name__':'__main__'})
            module=bpy.app.driver_namespace['_frelled_transparency_path_probe']['module']
            check(not module['_error'], 'restart after cleanup')
            # Repeat manual startup without explicit cleanup too.
            exec(compile(bpy.data.texts['transparency_path_probe.py'].as_string(),'probe','exec'),{'__name__':'__main__'})
            module=bpy.app.driver_namespace['_frelled_transparency_path_probe']['module']
            check(not module['_error'], 'repeated startup')
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.transparency_probe.save_report('INVOKE_DEFAULT')
            phase+=1
            return 1
        if phase == len(cases)+3:
            chooser_window=next(w for w in bpy.context.window_manager.windows
                                if any(a.type=='FILE_BROWSER' for a in w.screen.areas))
            chooser=next(a for a in chooser_window.screen.areas if a.type=='FILE_BROWSER')
            chooser.spaces.active.params.directory=str(DEST).encode()
            chooser.spaces.active.params.filename='chooser-export.json'
            with bpy.context.temp_override(window=chooser_window,area=chooser):
                bpy.ops.file.execute()
            phase+=1
            return 1
        if phase == len(cases)+4:
            check(json.loads((DEST/'chooser-export.json').read_text())['current']['probe_version']=='1.0', 'file chooser invocation retains hardware snapshot')
            # A different blend must automatically remove the controller and UI.
            bpy.ops.wm.read_factory_settings(use_empty=True)
            check('_frelled_transparency_path_probe' not in bpy.app.driver_namespace, 'load-pre cleanup removes controller')
            check(not hasattr(bpy.types.Scene,'transparency_probe'), 'load-pre cleanup removes properties')
            check(bpy.types.Panel.bl_rna_get_subclass_py('PROBE_PT_transparency') is None, 'load-pre cleanup removes panel')
            report['passed']=True
            end()
            return None
        if phase == len(cases)+5:
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.transparency_probe.sample()
            phase=len(cases)+2
            return .4
    except Exception:
        end(traceback.format_exc())
        return None


bpy.app.timers.register(tick,first_interval=2)
