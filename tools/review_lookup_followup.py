"""Native colour transitions, clean internal images and ordinary menu styling."""
import json
import os
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths,runtime,jobs,modes,geometry
OUT=work_paths.directory('gui');checks=[];colours=[]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)


def check(name,value):
    assert value,name
    checks.append(name);print('PASS',name,flush=True)


def scenario():
    yield 2.
    runtime.setup()
    for fn in (runtime.setup,runtime.tick):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    scene=bpy.context.scene;window=bpy.context.window
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW');space=area.spaces.active
    p=scene.frelled
    p.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
    p.data_min,p.data_max=.001,1.;p['live_low'],p['live_high']=.001,1.
    p.log_scale=True;p.opacity=.1;p.scheme='viridis'
    scene.frelled_encoding.encoding='LOG'
    for axis in ('xy','xz','zy'):
        setattr(p,'export_'+axis,axis=='xy');setattr(p,'import_'+axis,axis=='xy')
    jobs.default_workers=lambda:2;jobs.start_job(scene,'export')
    while jobs.active:jobs.poll_job();yield .1
    check('M33 loaded',bool(scene.get('frelled_dataset')) and not p.status.startswith('Operation failed'))
    scene.render.preview_pixel_size='1';scene.render.resolution_x=400;scene.render.resolution_y=320
    scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
    space.shading.type='MATERIAL';space.overlay.show_overlays=False
    space.region_3d.view_perspective='ORTHO'
    space.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    runtime.frame_cube(scene,modes.manifest(scene)['shape']);geometry.apply_projection(scene,'XY',False)
    for half,name in ((False,'full-before'),(True,'half'),(False,'full-after')):
        scene.frelled_encoding.half=half
        yield 2.
        with bpy.context.temp_override(window=window,area=area,region=region):
            bpy.ops.render.opengl(write_still=False,view_context=True)
            bpy.data.images['Render Result'].save_render(str(OUT/(name+'.png')),scene=scene)
        im=np.asarray(Image.open(OUT/(name+'.png')).convert('RGB'),dtype=float)
        bright=im.max(axis=2)>25
        chroma=float((im.max(axis=2)-im.min(axis=2))[bright].mean())
        colours.append(dict(case=name,chroma=chroma,bright_pixels=int(bright.sum())))
        check(name+' retains Viridis without menu refresh',p.scheme=='viridis' and bright.sum()>500 and chroma>5)
        check(name+' has no dirty internal images',not any(im.is_dirty for im in bpy.data.images
            if im.get('frelled_controls') or im.get('frelled_transfer_lookup')))
    # Capture normal native menus with the viewer's action theme active.
    space.overlay.show_overlays=True
    sidebar=next(r for r in area.regions if r.type=='UI');sidebar.active_panel_category='FITS Display'
    yield 1.
    bpy.ops.screen.screenshot(filepath=str(OUT/'controls.png'))
    for event in (dict(type='MOUSEMOVE',value='NOTHING',x=45,y=window.height-14),
                  dict(type='LEFTMOUSE',value='PRESS',x=45,y=window.height-14),
                  dict(type='LEFTMOUSE',value='RELEASE',x=45,y=window.height-14)):
        window.event_simulate(**event);yield .2
    yield .5
    bpy.ops.screen.screenshot(filepath=str(OUT/'file-menu.png'))
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .2
    # A native enum popup exercises the same theme as the colour/format menus.
    def popup(self,context):self.layout.prop(scene.frelled_encoding,'storage',expand=True)
    window_manager=bpy.context.window_manager
    window_manager.popup_menu(popup,title='Image formats',icon='NONE')
    yield .5
    bpy.ops.screen.screenshot(filepath=str(OUT/'dropdown.png'))
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .2
    check('No dirty images before closing',not any(im.is_dirty for im in bpy.data.images
        if im.type not in {'RENDER_RESULT','COMPOSITING'}))
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,checks=checks,colours=colours),indent=2)+'\n')
    bpy.ops.wm.quit_blender()


steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except BaseException:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False,checks=checks,error=traceback.format_exc()),indent=2)+'\n')
        traceback.print_exc();bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=.5)
