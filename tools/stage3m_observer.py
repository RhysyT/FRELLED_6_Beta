"""Small installed FITS/map/save/reopen and real child-Blender animation check."""
import importlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def register(context_path):
    import bpy
    c = json.loads(Path(context_path).read_text())
    job, installation = Path(c['job']), Path(c['installation'])
    checks, animation_jobs, commands = {}, [], []
    stage, started = 'ready', time.monotonic()
    viewer = None
    np = fits = None
    launcher_before = None
    def check(name, value):
        assert value, name
        checks[name] = True
    def finish(error=None):
        for handle in animation_jobs:
            if not handle.done:
                handle.cancel()
        result = dict(passed=error is None, checks=checks, error=error,
                      target=str(job/'Project/Science.blend'),
                      launcher=str(job/'Project'/('Open_Science.cmd' if os.name=='nt' else 'Open_Science.sh')),
                      animation_jobs=[str(h.directory) for h in animation_jobs], animation_commands=commands)
        (job/(c['phase']+'.json')).write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=1.)
        return None
    def view():
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        return dict(window=window, area=area, region=region)
    def verify_map():
        maps = importlib.import_module(c['module']+'.viewer.maps')
        objects = maps.objects(bpy.context.scene, 'PEAK')
        check('one peak map', len(objects) == 1)
        ob = objects[0]
        stats = json.loads(ob['frelled_map_stats'])
        image = ob.data.materials[0].node_tree.nodes['Map'].image
        low, high = stats['low'], stats['high']
        with fits.open(job/'cube.fits') as hdus:
            expected = np.max(hdus[0].data[low[2]:high[2],low[1]:high[1],low[0]:high[0]], axis=0)
        pixels = np.array(image.pixels[:]).reshape((*expected.shape, 4))
        actual = pixels[:,:,0]*stats['texture_scale'] + stats['texture_origin']
        np.testing.assert_allclose(actual, expected, rtol=2e-6, atol=2e-6)
        check('map agrees with independent FITS maximum', True)
        check('map packed and selectable', image.packed_file is not None and not ob.hide_select)
    def tick():
        nonlocal stage, viewer, np, fits, launcher_before
        try:
            assert time.monotonic()-started < 240, 'Installed feature check timed out'
            if stage == 'ready':
                state = bpy.app.driver_namespace.get('frelled_profile_state', {})
                if c['phase']=='refusal':
                    if not state.get('error'):
                        return .2
                    extension = importlib.import_module(c['module'])
                    check('activation error readable', 'Stage3M launcher activation failure' in state['error'])
                    check('project not opened on activation failure', not state['opened'] and not bpy.data.filepath)
                    check('failed activation rolled back', not extension.viewer._registered and not hasattr(bpy.types.Scene,'frelled'))
                    check('failed wrapper stopped', extension.before_load not in bpy.app.handlers.load_pre
                          and not bpy.app.timers.is_registered(extension.activate))
                    return finish()
                if state.get('error'):
                    raise RuntimeError(state['error'])
                if not state.get('opened'):
                    return .5
                viewer = importlib.import_module(c['module']+'.viewer')
                if (bpy.app.timers.is_registered(viewer.runtime.setup)
                        or not bpy.app.timers.is_registered(viewer.runtime.tick)):
                    return .5
                import numpy as np
                from astropy.io import fits
                check('installed viewer active', viewer._registered and Path(viewer.__file__).resolve()==installation/'viewer/__init__.py')
                check('no source aliases', 'viewer' not in sys.modules and 'frelled_animation' not in sys.modules)
                check('Qt absent', not any(n.startswith(('PySide6','shiboken6')) for n in sys.modules))
                scene = bpy.context.scene
                if c['phase'] == 'reopen':
                    check('saved dataset restored', bool(scene.get('frelled_dataset')) and scene['stage3m_marker']==job.name)
                    check('saved project restored', viewer.project_folder.directory(scene)==job/'Project')
                    verify_map()
                    images = [im for im in bpy.data.images if im.get('frelled_owner') and im.filepath]
                    # Unused projections can remain lazy after file loading.
                    # Reading pixels asks Blender to resolve each saved image.
                    check('restored cube images resolve', bool(images) and all(
                        Path(bpy.path.abspath(im.filepath)).is_file() and len(im.pixels)>0 for im in images))
                    bpy.ops.screen.screenshot(filepath=str(job/'reopen-viewer.png'))
                    return finish()
                z,y,x = np.mgrid[:6,:10,:12]
                data = (10*np.exp(-((x-5.5)**2/10+(y-4.5)**2/8+(z-2.5)**2/3))).astype('f4')
                header = fits.Header({'CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CTYPE3':'VRAD',
                    'CUNIT1':'deg','CUNIT2':'deg','CUNIT3':'m/s','CRPIX1':6.,'CRPIX2':5.,'CRPIX3':1.,
                    'CRVAL1':12.,'CRVAL2':30.,'CRVAL3':1000.,'CDELT1':-.01,'CDELT2':.01,'CDELT3':100.,
                    'BUNIT':'Jy/beam','BMAJ':.02,'BMIN':.02,'RESTFRQ':1420405750.})
                fits.writeto(job/'cube.fits', data, header)
                viewer.project_folder.set_directory(scene, str(job/'Project'), adopt=False)
                scene.frelled.filepath = str(job/'cube.fits')
                scene.frelled.data_min, scene.frelled.data_max = 0., 10.
                scene.frelled.opacity = .4
                viewer.jobs.default_workers = lambda: 1
                viewer.jobs.start_job(scene, 'auto', reuse_location='KEEP')
                stage = 'load'
                return .1
            if stage == 'load':
                if viewer.jobs.active:
                    return .1
                scene = bpy.context.scene
                check('FITS loaded by real exporter', bool(scene.get('frelled_dataset')))
                check('cube worker result retained', any((job/'w/Work/Jobs').rglob('result.json')))
                scene.frelled_regions.shape = 'WHOLE_CUBE'
                with bpy.context.temp_override(**view()):
                    owner = viewer.regions.add(bpy.context)
                    maps = importlib.import_module(c['module']+'.viewer.maps')
                    check('map generated', maps.generate(bpy.context, 'PEAK')==1)
                    verify_map()
                scene['stage3m_marker'] = job.name
                check('supported save', viewer.saving.save_project(str(job/'Project/Science.blend'), show_save_modified_images_dialog=False)=={'FINISHED'})
                launcher_path = job/'Project'/('Open_Science.cmd' if os.name=='nt' else 'Open_Science.sh')
                launcher_before = launcher_path.read_bytes()
                check('saved launcher uses installed route', b'--extension-module' in launcher_before)
                bpy.ops.screen.screenshot(filepath=str(job/'first-viewer.png'))
                client = importlib.import_module(c['module']+'.frelled_animation.client')
                original_helper = client.helper
                def observed_helper(name):
                    module = original_helper(name)
                    if name == 'process_tree':
                        original_tree = module.ProcessTree
                        class ObservedTree(original_tree):
                            def start(self, command, log, **kwargs):
                                commands.append([str(v) for v in command])
                                return super().start(command, log, **kwargs)
                        module.ProcessTree = ObservedTree
                    return module
                client.helper = observed_helper
                config = dict(viewer=str(job/'Project/Science.blend'), project=str(job/'Project'), region=owner.name,
                    product=None, image=dict(width=160,height=120),
                    start=dict(frame=1, display=dict(opacity=.1,base_colour=[.2,.5,1.])),
                    end=dict(frame=2, display=dict(opacity=.8,base_colour=[1.,.3,.1])),
                    output=dict(path=str(job/'Project/Movies/tiny.png'),format='PNG'))
                handle = client.Job(dict(operation='prepare',config=config,destination=str(job/'Project/Animations/A')))
                animation_jobs.append(handle)
                stage = 'prepare'
                return .2
            if stage == 'prepare':
                result = animation_jobs[-1].poll()
                if result is None:
                    return .2
                check('child Blender preparation succeeded', result.get('success'))
                check('preparation keeps installed namespace', result['runtime']['viewer_module']==c['module']+'.viewer')
                launcher_path = job/'Project'/('Open_Science.cmd' if os.name=='nt' else 'Open_Science.sh')
                check('animation preparation preserves original launcher', launcher_path.read_bytes()==launcher_before)
                client = importlib.import_module(c['module']+'.frelled_animation.client')
                animation_jobs.append(client.run(result['package']))
                stage = 'render'
                return .2
            if stage == 'render':
                result = animation_jobs[-1].poll()
                if result is None:
                    return .2
                check('child Blender rendering succeeded', result.get('success'))
                check('rendering keeps installed namespace', result['runtime']['viewer_module']==c['module']+'.viewer'
                    and Path(result['runtime']['viewer_file']).resolve()==installation/'viewer/__init__.py')
                check('two real frames', result['frames']==2 and result['exports']==0)
                from PIL import Image
                paths = sorted((job/'Project/Movies').glob('*.png'))
                check('two PNG files', len(paths)==2)
                images = [np.array(Image.open(p).convert('RGB')) for p in paths]
                check('frame dimensions', all(im.shape==(120,160,3) for im in images))
                check('visible frames differ', np.abs(images[0].astype(float)-images[1]).mean()>.1)
                check('animation transient cleanup', all(not (h.directory/'transient').exists() and not (h.directory/'config').exists() for h in animation_jobs))
                check('animation uses installed script', len(commands)==2 and all(str(installation/'viewer/display_animation_worker.py') in command for command in commands))
                return finish()
        except Exception:
            return finish(traceback.format_exc())
    if c['phase']=='refusal':
        original_register = bpy.utils.register_class
        def broken_register(cls):
            # Fail after real RNA and handler side effects, before file loading.
            result = original_register(cls)
            if cls.__module__.startswith(c['module']+'.viewer') and cls.__name__=='FRELLED_ParticleComponent':
                bpy.utils.register_class = original_register
                raise RuntimeError('Stage3M launcher activation failure')
            return result
        bpy.utils.register_class = broken_register
    bpy.app.timers.register(tick, first_interval=.5, persistent=True)
