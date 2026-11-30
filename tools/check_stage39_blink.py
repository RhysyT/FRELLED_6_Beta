"""Exercise volume blinking, floating-point transfers and confirmation in Blender."""
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_stage39b as base
from check_stage39b import bpy, np, gpu, geometry, runtime, jobs, volumes, slice_gpu
from astropy.io import fits
from mathutils import Matrix
from viewer import palettes, transfer, scalar_encoding


def wait_for_job(scene, previous):
    deadline = time.monotonic() + 90
    while jobs.active:
        if time.monotonic() > deadline:
            raise TimeoutError(scene.frelled.status)
        jobs.poll_job()
        yield .08
    base.check('Volume load committed', scene.get('frelled_dataset') != previous)


def check_float(scene, group, image, label):
    """Map real decoded file pixels and compare the GPU output with the CPU transfer."""
    p = scene.frelled
    item = gpu.visible_item(scene)
    settings = item['manifest']['settings']
    width, height = image.size
    scalars = np.array(image.pixels[:], np.float32).reshape(height, width, image.channels)[:,:,0]
    quad = [[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]]
    uv = [[(0,0),(1,0),(1,1),(0,1)]]
    test = slice_gpu.Renderer([scalars], quad, uv, continuous=True)
    try:
        test.float_transfer(group)
        result = slice_gpu.pixels(test.offscreen(width, height, Matrix.Identity(4),
            format='RGBA32F', blend='NONE'))
        alpha = transfer.remap(scalars, settings, p['live_low'], p['live_high'], p.log_scale)
        colour = transfer.remap(scalars, settings, p['colour_low'], p['colour_high'], p.colour_log)
        colour = np.clip((colour-.5)*p.contrast+.5+p.brightness, 0, 1)
        if p.affect_transparency:
            alpha = np.clip((alpha-.5)*p.contrast+.5+p.brightness, 0, 1)
        alpha *= p.opacity * (scalars > 0)
        alpha[alpha < p.clip_alpha] = 0
        rgb = (np.repeat(colour[:,:,None], 3, axis=2) if p.scheme == 'GREY' else
               np.asarray(palettes.table(p.scheme))[np.minimum((colour*256).astype(int),255), :3])
        expected = np.dstack((rgb*np.array(p.base_colour), alpha))
        error = np.abs(expected-result).max()
        base.check(f'{label} GPU transfer agrees with CPU (max {error:.3g})', error < .001)
    finally:
        test.close()


def scenario():
    yield .8
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
    window = bpy.context.window
    scene = window.scene
    base.area = area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    p, encoding = scene.frelled, scene.frelled_encoding
    scene.frelled_project['directory'] = ''
    encoding.renderer = 'EEVEE'
    p.sparse_factor = 0
    p.data_min, p.data_max = 0., 1.
    encoding.encoding = 'LINEAR'
    jobs.default_workers = lambda: 1
    for axis in ('xy','xz','zy'):
        setattr(p, 'export_'+axis, True)
        setattr(p, 'import_'+axis, True)
    # Two positive samples falling in the very same PNG16 bin.
    pixels = np.tile(np.array([0., .5, .500001, .500002, .8, 1.],np.float32), (4,5,1))
    ids = []
    for index, storage in enumerate(('PNG16','TIFF32','EXR32')):
        path = base.OUT / (storage+'.fits')
        data = pixels.copy()
        data[:,:,4] = (.25,.75,.875)[index]
        fits.writeto(path, data)
        encoding.storage = storage
        previous = scene.get('frelled_dataset')
        p.filepath = str(path)
        jobs.start_job(scene,'export',volume_action='add' if index else 'reload')
        yield from wait_for_job(scene,previous)
        if index == 0:
            encoding.renderer = 'GPU'
            for operator, kwargs in (
                    (bpy.ops.frelled.mode, dict(target='2D')),
                    (bpy.ops.frelled.shading, dict(mode='WIREFRAME')),
                    (bpy.ops.frelled.components, dict(enabled=True)),
                    (bpy.ops.frelled.vr_session, {}),
                    (bpy.ops.frelled.gpu_setting, dict(setting='velocity_enabled'))):
                with bpy.context.temp_override(window=window,area=area,region=region):
                    result = operator('INVOKE_DEFAULT', **kwargs)
                base.check(operator.idname()+' offers confirmation',result=={'RUNNING_MODAL'})
                yield .15
                window.event_simulate(type='ESC',value='PRESS')
                yield .15
            base.check('Cancelled operations retain 3D display state',
                       not scene.get('frelled_components') and not p.velocity_enabled and
                       area.spaces.active.shading.type=='MATERIAL' and encoding.renderer=='GPU')
        yield from base.settle(scene)
        item = gpu.visible_item(scene)
        ids.append(item['id'])
        base.check(storage+' is the sole visible volume',
                   [v['id'] for v in volumes.entries(scene) if v['visible']] == ids[-1:] and
                   scalar_encoding.format_for(item['manifest']) == storage)
        if index:
            geometry.apply_projection(scene,'XY',False)
            p.independent_colours = True
            p.log_scale = p.colour_log = False
            p['live_low'] = p['colour_low'] = .5
            p['live_high'] = p['colour_high'] = float(np.float32(.500002))
            p.scheme = 'GREY'
            p.brightness, p.contrast, p.opacity, p.clip_alpha = 0., 1., .8, 0.
            p.base_colour = (1.,1.,1.)
            geometry.set_appearance(scene)
            ob, group, reason = gpu.eligible(scene)
            base.check(storage+' geometry and appearance ready', not reason)
            mat = next(m for m in ob.data.materials if m.get('frelled_volume_id') == item['id'])
            image = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
            with bpy.context.temp_override(window=window, area=area, region=region):
                check_float(scene, group, image, storage+' sub-PNG16 interval')
                p['live_low'], p['live_high'] = .9,.1
                p['colour_low'], p['colour_high'] = 0.,1.
                p.log_scale = p.colour_log = True
                p.brightness, p.contrast, p.clip_alpha = .08,.9,.1
                p.scheme = 'viridis'
                geometry.set_appearance(scene)
                check_float(scene, group, image, storage+' reversed log and independent colour')
        yield .5
    def flags():
        return [v['visible'] for v in volumes.entries(scene)]
    p.volume_items[0].visible = True
    yield from base.settle(scene)
    base.check('Eye changes visible volume while retaining edited row',
               flags()==[True,False,False] and p.volume_index==2 and
               [r.visible for r in p.volume_items] == flags())
    ob,group,reason = gpu.eligible(scene)
    base.check('Visible volume owns the transfer', group.get('frelled_volume_id') == ids[0])
    with bpy.context.temp_override(window=window,area=area,region=region):
        key = gpu.entry_key(bpy.context,ob)
        first = gpu._entries[key]['renderer']
        geometry.apply_projection(scene,'XY',True)
    yield .5
    with bpy.context.temp_override(window=window,area=area,region=region):
        ob,_,_ = gpu.eligible(scene)
        layers,_,_ = slice_gpu.production_slices(ob, volume_id=ids[0], world=False)
        base.check('Selected PNG slices retain their image bindings after reversal',
                   len(layers)==len(pixels) and all(abs(layer[0,4]-.25)<2e-5 for layer in layers))
    p.volume_items[0].visible = False
    area.tag_redraw()
    yield .4
    base.check('Last eye off keeps GPU selected and displays no volume',
               not any(flags()) and gpu.status(scene)=='Direct GPU (all volumes hidden)')
    p.volume_items[1].visible = True
    yield from base.settle(scene)
    p.volume_items[0].visible = True
    yield from base.settle(scene)
    base.check('Blinking back reuses scalar pages',gpu._entries[key]['renderer'] is first)
    encoding.renderer = 'EEVEE'
    p.volume_items[2].visible = True
    base.check('Eevee supports independent eye buttons', flags()==[True,False,True])
    encoding.renderer = 'GPU'
    base.check('Entering Direct GPU prefers the visible selected row',flags()==[False,False,True])
    with bpy.context.temp_override(window=window,area=area,region=region):
        encoding.half_toggle = True
    base.check('Standard half precision property waits for confirmation',
               not encoding.half_toggle and not encoding.half and encoding.renderer=='GPU')
    yield .3
    window.event_simulate(type='ESC',value='PRESS')
    yield .4
    base.check('Cancel retains renderer and precision', not encoding.half and encoding.renderer=='GPU')
    with bpy.context.temp_override(window=window,area=area,region=region):
        encoding.half_toggle = True
    yield .3
    window.event_simulate(type='RET',value='PRESS')
    yield .5
    base.check('Confirm applies both Eevee and half precision',encoding.renderer=='EEVEE' and encoding.half)
    encoding.half_toggle = False
    base.check('Standard half precision property switches off normally',not encoding.half and not encoding.half_toggle)
    scene.view_settings.gamma = 1.2
    with bpy.context.temp_override(window=window,area=area,region=region):
        result = bpy.ops.frelled.viewport_renderer('INVOKE_DEFAULT',renderer='GPU')
    base.check('Nonstandard colour settings offer Direct GPU with a warning',
               result=={'RUNNING_MODAL'} and encoding.renderer=='EEVEE')
    yield .25
    window.event_simulate(type='RET',value='PRESS')
    yield .4
    yield from base.settle(scene)
    base.check('Proceed anyway retains requested GPU display',encoding.renderer=='GPU' and not gpu.eligible(scene)[2])
    scene.view_settings.gamma = 1
    # Exercise the separate logarithmic export decoder with real float files.
    encoding.encoding = 'LOG'
    p.data_min, p.data_max = .05, 1.
    previous = scene.get('frelled_dataset')
    jobs.start_job(scene,'export')
    yield from wait_for_job(scene,previous)
    yield from base.settle(scene)
    geometry.apply_projection(scene,'XY',False)
    item = gpu.visible_item(scene)
    ob,group,_ = gpu.eligible(scene)
    mat = next(m for m in ob.data.materials if m.get('frelled_volume_id') == item['id'])
    image = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
    with bpy.context.temp_override(window=window,area=area,region=region):
        check_float(scene,group,image,'Log-encoded EXR')
    # Inspect the actual multi-volume panel, including the wrapped guidance.
    sidebar=next(r for r in area.regions if r.type=='UI')
    area.spaces.active.show_region_ui=True
    sidebar.active_panel_category='FITS Display'
    area.tag_redraw()
    yield .5
    # This retained viewer saved the volume panel collapsed.
    def click(x, y):
        for kind,value in (('MOUSEMOVE','NOTHING'),('LEFTMOUSE','PRESS'),('LEFTMOUSE','RELEASE')):
            window.event_simulate(type=kind,value=value,x=sidebar.x+x,y=area.y+area.height-y)
            yield .18
    yield from click(52,327)
    bpy.ops.screen.screenshot(filepath=str(base.OUT/'blink-panel.png'))
    yield from click(432,432)
    yield from base.settle(scene)
    bpy.ops.screen.screenshot(filepath=str(base.OUT/'blink-result.png'))
    base.check(f'Clicking the first eye in the open production panel blinks to PNG ({flags()})', flags()==[True,False,False])
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.wm.call_panel(name='FRELLED_PT_encoding')
    yield .4
    bpy.ops.screen.screenshot(filepath=str(base.OUT/'encoding-checkbox.png'))
    window.event_simulate(type='ESC',value='PRESS')
    yield .2


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.ops.wm.open_mainfile(filepath=str(base.REPO.parent/'Beta Release Testing/G39/b3/w/stage39b/Project/direct.blend'),use_scripts=True)
base.sequence=scenario()
bpy.app.timers.register(base.tick, first_interval=.5, persistent=True)
