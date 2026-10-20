"""Compare live transform clipping against independent static capture parameters."""
import json
from pathlib import Path
import runpy
import traceback
import bpy
import numpy as np
from PIL import Image

fixture=runpy.run_path(str(Path(__file__).with_name('review_stage14_refinements.py')))
bpy.app.timers.unregister(fixture['step'])
from viewer import figure_preview as preview,figure_export as export,work_paths
OUT=work_paths.directory('Region clip transform checks')
state={'step':0};checks=[]
def check(label,value):
    assert value,label
    checks.append(label);print('PASS: '+label,flush=True)
def pixels(scene,name):
    space=bpy.context.space_data
    overlay,gizmos=space.overlay.show_overlays,space.show_gizmo
    try:
        space.overlay.show_overlays=False;space.show_gizmo=False
        scene.eevee.taa_samples=scene.eevee.taa_render_samples=64
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGB'
        assert bpy.ops.render.opengl(write_still=False,view_context=True)=={'FINISHED'}
        bpy.data.images['Render Result'].save_render(str(OUT/(name+'.png')),scene=scene)
    finally:
        space.overlay.show_overlays=overlay;space.show_gizmo=gizmos
    return np.asarray(Image.open(OUT/(name+'.png')).convert('RGB')).astype(int)
def step():
    try:
        i=state['step']
        if i<2:fixture['step']()
        else:
            scene=bpy.context.scene;window=bpy.context.window
            area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            target=scene.objects['Figure_001'];cam=export.camera_for(scene,target)
            with bpy.context.temp_override(window=window,area=area,region=region):
                case=(i-2)//2
                name=('base','translated','scaled','rotated')[case]
                if i%2==0:
                    if case==0:
                        state['matrix']=target.matrix_world.copy()
                        cam.data.frelled_image.clip_fits=True
                        cam.data.frelled_image.hide_others=False
                    target.matrix_world=state['matrix'].copy()
                    if case==1:target.location.x+=3
                    elif case==2:target.scale=(.7,1.2,.8)
                    elif case==3:target.rotation_euler=(.2,.35,.15)
                    bpy.context.view_layer.update()
                    preview.resume(scene)
                else:
                    live=pixels(scene,name+'-live')
                    export.capture(bpy.context,cam,str(OUT/(name+'-static.png')),'PNG')
                    saved=np.asarray(Image.open(OUT/(name+'-static.png')).convert('RGB')).astype(int)
                    check(name+' live clipping agrees with static export',np.max(np.abs(live-saved))<=2)
                    if case==0:
                        state['base']=live
                        check('The live clipping fixture draws visible FITS data',np.count_nonzero((live[:,:,0]>40)&(live[:,:,1]<8))>1000)
                    else:
                        check(name+' changes the visible clipping boundary',np.count_nonzero(np.max(np.abs(live-state['base']),axis=2)>30)>1000)
                    if case==3:
                        cam.data.frelled_image.clip_fits=False
                        preview.resume(scene)
                        check('Ending clipping removes all temporary uniform images',not any(im.get('frelled_clip_parameters') for im in bpy.data.images))
                        (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
                        return None
        state['step']+=1
        return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc());traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None
bpy.app.timers.register(step,first_interval=4)
