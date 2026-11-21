"""Actual checkbox/live-viewport colour checks and compact storage notification."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths,runtime,jobs,modes,volumes,encoding_controls,project_management
OUT=work_paths.directory('gui');checks=[];colours=[]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False;bpy.context.preferences.view.show_splash=False
bpy.context.preferences.view.smooth_view=0
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)


def check(name,value):
    assert value,name
    checks.append(name);print('PASS',name,flush=True)


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def click(window,x,y):
    for event in (dict(type='MOUSEMOVE',value='NOTHING'),dict(type='LEFTMOUSE',value='PRESS'),
                  dict(type='LEFTMOUSE',value='RELEASE')):
        window.event_simulate(x=x,y=y,**event);yield .2


def scenario():
    yield 2.
    runtime.setup()  # Keep the real viewer tick running throughout the test.
    scene=bpy.context.scene;window=bpy.context.window
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    sidebar=next(r for r in area.regions if r.type=='UI');space=area.spaces.active
    sidebar.active_panel_category='FITS Display';yield 1.
    screenshot('empty-controls')
    p=scene.frelled
    check('Empty ranges remain display-only placeholders',all(k not in p for k in ('live_low','live_high','colour_low','colour_high')))
    p.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
    p.data_min,p.data_max=.001,1.;p['live_low'],p['live_high']=.001,1.
    p.log_scale=True;p.opacity=.1;p.scheme='GREY';scene.frelled_encoding.encoding='LOG'
    for axis in ('xy','xz','zy'):
        setattr(p,'export_'+axis,axis=='xy');setattr(p,'import_'+axis,axis=='xy')
    jobs.default_workers=lambda:2;jobs.start_job(scene,'export')
    while jobs.active:yield .1
    check('M33 loaded in Grey',bool(scene.get('frelled_dataset')) and p.scheme=='GREY')
    p.scheme='viridis';yield 1.
    check('Colour was changed after load with the old bank still Grey',volumes.active(scene)['banks']['3D']['scheme']=='GREY')
    scene.render.preview_pixel_size='1';space.shading.type='MATERIAL'
    space.region_3d.view_perspective='ORTHO';space.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    cls=encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(cls);cls.bl_options=set();bpy.utils.register_class(cls)
    for name in dir(bpy.types):
        other=getattr(bpy.types,name)
        if (isinstance(other,type) and issubclass(other,bpy.types.Panel) and other!=cls
                and getattr(other,'bl_category',None)=='FITS Management'):
            other.poll=classmethod(lambda cls,context:False)
    sidebar.active_panel_category='FITS Management';yield 2.
    screenshot('before-half')
    # Native control position in this template's 509-pixel left sidebar.
    yield from click(window,56,window.height-175)
    yield 1.5
    check('Actual half checkbox was enabled',scene.frelled_encoding.half)
    check('Half precision keeps current menu and bank',p.scheme=='viridis' and volumes.active(scene)['banks']['3D']['scheme']=='viridis')
    screenshot('half-live')
    im=np.asarray(Image.open(OUT/'half-live.png').convert('RGB'),dtype=float)
    # Analyse the actual already-drawn viewport, not an offscreen render that
    # could run render-init appearance updates and hide the regression.
    roi=im[260:700,590:1000,:3];bright=roi.max(axis=2)>25
    chroma=float((roi.max(axis=2)-roi.min(axis=2))[bright].mean())
    colours.append(dict(case='native-full-to-half',bright_pixels=int(bright.sum()),chroma=chroma))
    check('Full to half stays coloured in the live viewport',bright.sum()>500 and chroma>5)
    yield from click(window,56,window.height-175)
    yield 1.
    check('Native checkbox restores full precision',not scene.frelled_encoding.half)
    sidebar.active_panel_category='FITS Display';yield 1.
    yield from click(window,150,window.height-150)
    while jobs.active or modes.active_build:yield .1
    yield 1.
    check('First native 2D switch inherits Viridis',modes.current(scene)=='2D' and p.scheme=='viridis')
    screenshot('first-2d')
    p.scheme='hot';yield 1.
    yield from click(window,370,window.height-150)
    while jobs.active or modes.active_build:yield .1
    check('Native 3D return keeps Viridis',modes.current(scene)=='3D' and p.scheme=='viridis')
    yield from click(window,150,window.height-150)
    while jobs.active or modes.active_build:yield .1
    check('Native 2D return keeps Hot',modes.current(scene)=='2D' and p.scheme=='hot')
    # Native top-bar menu should remain unboxed after restoring filled controls.
    yield from click(window,45,window.height-14);yield .5
    screenshot('file-menu')
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .2
    # Restore management panels before testing the actual notification action.
    for name in dir(bpy.types):
        other=getattr(bpy.types,name)
        if (isinstance(other,type) and issubclass(other,bpy.types.Panel) and other!=cls
                and getattr(other,'bl_category',None)=='FITS Management' and 'poll' in other.__dict__):
            del other.poll
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.frelled.storage_warning('INVOKE_DEFAULT',measured='750.0 MB')
    yield 1.
    screenshot('storage-notification')
    window.event_simulate(type='RET',value='PRESS');yield .2
    window.event_simulate(type='RET',value='RELEASE');yield 1.
    check('Notification action opens management tab',sidebar.active_panel_category=='FITS Management')
    screenshot('notification-dismissed')
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,checks=checks,colours=colours),indent=2)+'\n')
    bpy.ops.wm.quit_blender()


steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except BaseException:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False,checks=checks,error=traceback.format_exc()),indent=2)+'\n')
        traceback.print_exc();screenshot('failure');bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=.5)
