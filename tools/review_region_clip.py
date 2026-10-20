"""Ordinary-view FITS clipping pixels and Display controls layout."""
import json
from pathlib import Path
import runpy
import traceback
import bpy
import numpy as np
from PIL import Image

fixture=runpy.run_path(str(Path(__file__).with_name('review_stage14_refinements.py')))
bpy.app.timers.unregister(fixture['step'])
from viewer import work_paths,figure_preview as preview,geometry
OUT=work_paths.directory('Region clip checks')
checks=[]
state={'step':0}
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
def red(im):return (im[:,:,0]>40)&(im[:,:,1]<8)&(im[:,:,2]<8)
def green(im):return (im[:,:,1]>100)&(im[:,:,0]<30)&(im[:,:,2]<30)
def step():
    try:
        i=state['step']
        if i<2:
            fixture['step']()
        else:
            scene=bpy.context.scene
            window=bpy.context.window
            area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            space=area.spaces.active
            target=scene.objects['Figure_001']
            with bpy.context.temp_override(window=window,area=area,region=region):
                if i==2:
                    bpy.ops.view3d.view_axis(type='FRONT')
                    space.region_3d.view_location=target.location
                    space.region_3d.view_distance=50
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Display'
                    scene.frelled.region_clip=False
                    preview.resume(scene)
                elif i==3:
                    state['unclipped']=pixels(scene,'ordinary-unclipped')
                    scene.frelled.region_clip=True
                elif i==4:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'display-controls.png'))
                    clipped=pixels(scene,'ordinary-clipped')
                    original=state['unclipped']
                    check('Orthographic ordinary view clips FITS to the region',np.count_nonzero(red(original))>2*np.count_nonzero(red(clipped))>2000)
                    check('Clipping preserves the external annotation',np.count_nonzero(green(original)&green(clipped))>.98*np.count_nonzero(green(original))>100)
                    state['clipped']=clipped
                    for ob in bpy.context.selected_objects:ob.select_set(False)
                    bpy.context.view_layer.objects.active=None
                    preview.resume(scene)
                    unselected=pixels(scene,'ordinary-no-selection')
                    check('Deselecting the region releases the clipping in the viewport',np.max(np.abs(unselected-original))<=2)
                    fixture['select'](target)
                    preview.resume(scene)
                    cx,cy,cz=target.location
                    rx,ry,rz=(v/2 for v in target.dimensions)
                    scene.frelled.base_colour=(0,0,1)
                    scene.frelled.opacity=1
                    group=geometry.appearance_group('capture-gpu-check',scene.frelled,opaque=False)
                    mat=geometry.material(str(fixture['OUT']/'m33-slice.png'),'capture-gpu-check',group,1)
                    depth=fixture['plane'](scene,'Outside-depth region slice',cx,cy-ry*1.5,cz,rx*.7,rz*.7,mat)
                    depth['frelled_owner']='capture-gpu-check'
                    bpy.context.view_layer.update()
                    preview.resume(scene)
                elif i==5:
                    depth=pixels(scene,'ordinary-depth-clipped')
                    check('Ordinary-view clipping removes a slice outside the box depth',np.max(np.abs(depth-state['clipped']))<=2)
                    scene.frelled.region_clip=False
                    unclip=pixels(scene,'ordinary-depth-unclipped')
                    check('Disabling Region clip reveals the outside-depth slice',np.count_nonzero(unclip[:,:,2]>depth[:,:,2]+10)>1000)
                    space.region_3d.view_perspective='PERSP'
                    scene.frelled.region_clip=True
                elif i==6:
                    clipped=pixels(scene,'perspective-clipped')
                    scene.frelled.region_clip=False
                    original=pixels(scene,'perspective-unclipped')
                    check('Perspective ordinary view also clips FITS',np.count_nonzero(red(original))>2*np.count_nonzero(red(clipped))>1000)
                    (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                    bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
                    return None
        state['step']+=1
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None
bpy.app.timers.register(step,first_interval=4)
