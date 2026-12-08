"""Native encoding layout, real GPU readback and supplied-cube manual views."""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
import gpu
import numpy as np
from astropy.io import fits
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import jobs, modes, volumes, runtime, scalar_encoding, work_paths, encoding_controls
OUT = work_paths.directory('Stage29 Encoding GUI')
config = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == config
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
# Configure before trusted startup registers the panel's RNA options.
encoding_controls.FRELLED_PT_encoding.bl_options = set()
encoding_draws = []
original_encoding_draw = encoding_controls.FRELLED_PT_encoding.draw


def observed_encoding_draw(self, context):
    original_encoding_draw(self, context)
    encoding_draws.append(context.area.width)


encoding_controls.FRELLED_PT_encoding.draw = observed_encoding_draw
volume_draws = []


class FRELLED_PT_encoding_volume_fixture(viewer.ui.ViewerPanel, bpy.types.Panel):
    # A unique native sidebar container avoids saved collapse state and stale
    # header coordinates. Its controls are the production panel's draw method.
    bl_label = viewer.ui.FRELLED_PT_volumes.bl_label
    bl_order = 2
    bl_options = set()

    def draw(self, context):
        viewer.ui.FRELLED_PT_volumes.draw(self, context)
        volume_draws.append(len(context.scene.frelled.volume_items))


bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
viewer.register()
jobs.default_workers = lambda: 2
checks = []
probes = []
LAYOUT_ONLY = os.environ.get('FRELLED_ENCODING_LAYOUT_ONLY') == '1'


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def scenario():
    yield 2.
    scene = bpy.context.scene; window = bpy.context.window
    scene['frelled_viewer'] = True
    runtime.setup()
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    sidebar = next(r for r in area.regions if r.type == 'UI')
    area.spaces.active.show_region_ui = True
    # Only the relevant management panel is expanded for these layout captures.
    for cls in (viewer.project_management.FRELLED_PT_project_management,
                viewer.safety_limits.FRELLED_PT_safety_limits,
                viewer.blender_controls.FRELLED_PT_blender_controls,
                viewer.component_controls.FRELLED_PT_components,
                viewer.recreation.FRELLED_PT_recreation,
                viewer.survey_mirrors.FRELLED_PT_survey_mirrors):
        cls.poll = classmethod(lambda cls, context: False)
    sidebar.active_panel_category = 'FITS Management'
    p = scene.frelled; e = scene.frelled_encoding
    e.renderer = 'EEVEE'  # Precision controls intentionally exercise native textures.
    path = OUT/'ramp.fits'
    data = np.linspace(0, 1, 5*12*16, dtype='f4').reshape(5,12,16)
    fits.writeto(path, data, overwrite=True)
    p.filepath = str(path); p.data_min, p.data_max = 0., 1.
    p['live_low'], p['live_high'] = 0., 1.
    e.encoding = 'LINEAR'
    for storage in (('PNG16',) if LAYOUT_ONLY else scalar_encoding.FORMATS):
        e.storage = storage
        jobs.start_job(scene, 'export')
        while jobs.active: yield .1
        assert not p.status.startswith('Operation failed'), p.status
        manifest = volumes.active(scene)['manifest']
        for half in (() if LAYOUT_ONLY else (False, True)):
            e.half = half
            yield .4
            image = next(im for im in bpy.data.images if im.filepath == manifest['projections']['XY'][2])
            texture = gpu.texture.from_image(image)
            pixels = np.asarray(texture.read())
            actual = pixels.reshape(image.size[1],image.size[0],-1)[:,:,0].astype(float)
            if np.issubdtype(pixels.dtype,np.integer):actual /= np.iinfo(pixels.dtype).max
            expected = np.asarray(image.pixels[:]).reshape(image.size[1],image.size[0],4)[:,:,0]
            error = float(np.max(np.abs(actual-expected)))
            assert error < (.0005 if '16F' in texture.format else 2e-7), (storage,half,texture.format,error)
            expected_format = 'R8' if storage=='PNG8' else ('R16F' if half else 'R32F')
            admitted = {expected_format, 'RGBA16F' if half else 'RGBA32F'} if storage=='EXR32' else {expected_format}
            assert texture.format in admitted, (storage,half,texture.format)
            probes.append(dict(storage=storage,half=half,format=texture.format,max_error=error))
    e.storage = 'PNG16'; e.half = False; e.encoding = 'LOG'
    yield 1.
    # Drag the sidebar edge to two actual panel widths.
    for width, name in ((509,'encoding-normal'),(300,'encoding-narrow')):
        y = area.y+area.height-120
        x = sidebar.x+sidebar.width-1
        # Runtime puts the sidebar on the left in the maintained viewer.
        target = area.x+width if sidebar.x < area.x+10 else area.x+area.width-width
        edge = x if sidebar.x < area.x+10 else sidebar.x+1
        for event in (dict(type='MOUSEMOVE',value='NOTHING',x=edge,y=y),
                      dict(type='LEFTMOUSE',value='PRESS',x=edge,y=y),
                      dict(type='MOUSEMOVE',value='NOTHING',x=target,y=y),
                      dict(type='LEFTMOUSE',value='RELEASE',x=target,y=y)):
            window.event_simulate(**event); yield .3
        area.tag_redraw(); yield 1.
        screenshot(name)
        assert encoding_draws, 'Encoding controls must be expanded and drawn'
        checks.append(dict(case=name,width=sidebar.width,encoding_draws=len(encoding_draws)))
    sidebar.active_panel_category = 'FITS Display'; yield 1.
    screenshot('main-loading-buttons')
    checks.append(dict(case='main-loading-buttons'))
    jobs.start_job(scene,'export',volume_action='add',source=str(path))
    while jobs.active:yield .1
    assert 'poll' not in viewer.ui.FRELLED_PT_volumes.__dict__
    viewer.ui.FRELLED_PT_volumes.poll = classmethod(lambda cls, context: False)
    bpy.utils.register_class(FRELLED_PT_encoding_volume_fixture)
    yield 1.
    assert 2 in volume_draws, 'Multi-volume controls must draw both loaded entries'
    screenshot('multi-volume-reload')
    checks.append(dict(case='multi-volume-reload',volume_draws=volume_draws.copy()))
    bpy.utils.unregister_class(FRELLED_PT_encoding_volume_fixture)
    del viewer.ui.FRELLED_PT_volumes.poll
    volumes.structural(scene,'remove')
    while jobs.active:yield .1

    # Actual popup, with the production severe-loss guard and a native Cancel.
    bad = OUT/'extreme.fits'
    values = np.linspace(1,120,5*12*16).reshape(5,12,16); values.flat[0]=-2.50174e14
    fits.writeto(bad,values,overwrite=True)
    p.filepath = str(bad); scene['frelled_mode']='2D'; e.separate=True
    with bpy.context.temp_override(window=window,area=area):
        jobs.start_job(scene,'auto')
    while jobs.active and not jobs.active.get('waiting_precision'):yield .1
    assert jobs.active and jobs.active.get('waiting_precision'), p.status
    yield 1.
    screenshot('precision-warning')
    checks.append(dict(case='precision-warning',messages=jobs.active['precision_warnings']))
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .5
    assert jobs.active is None, 'Native Cancel did not cancel the pending load'
    checks.append(dict(case='native-warning-cancel'))
    scene['frelled_mode']='3D'; e.separate=False
    supplied = (('M33.fits',(0.,100.),(.0001,1.),True),
                ('NGC2903_CO_21_p2_SN.fits',(0.,120.),(1.,10.),False))
    for name,bounds,live,log in (() if LAYOUT_ONLY else supplied):
        p.filepath=str(REPO.parent/'User Stuff/FITS Files'/name)
        p.data_min,p.data_max=bounds
        p['live_low'],p['live_high']=live
        p.log_scale=log;p.scheme='jet';e.encoding='LOG' if log else 'LINEAR'
        p.sparse_factor=16
        for axis in ('xy','xz','zy'):
            setattr(p,'export_'+axis,axis=='xy');setattr(p,'import_'+axis,axis=='xy')
        jobs.start_job(scene,'export')
        while jobs.active:yield .1
        assert not p.status.startswith('Operation failed'),p.status
        area.spaces.active.shading.type='MATERIAL'
        view=area.spaces.active.region_3d
        view.view_rotation=Vector((.7,-1,.5)).to_track_quat('Z','Y')
        view.view_perspective='ORTHO'
        runtime.frame_cube(scene,modes.manifest(scene)['shape'])
        yield 3.
        screenshot('manual-'+name.split('.')[0])
        checks.append(dict(case='manual-'+name,settings=modes.manifest(scene)['settings'],live=[p['live_low'],p['live_high']]))
        modes.request_mode(scene,'2D')
        while jobs.active or modes.active_build:yield .1
        yield 2.
        screenshot('slice-'+name.split('.')[0])
        modes.request_mode(scene,'3D')
        while jobs.active or modes.active_build:yield .1
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,layout_only=LAYOUT_ONLY,checks=checks,gpu=probes),indent=2)+'\n')
    print('STAGE29_ENCODING_GUI',len(checks),len(probes),flush=True)
    bpy.ops.wm.quit_blender()


steps = scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=1.)
