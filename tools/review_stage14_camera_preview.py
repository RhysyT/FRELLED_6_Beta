"""Native camera-preview pixels, depth clipping, region edits and compact UI review."""
import json
from pathlib import Path
import runpy
import traceback
import bpy
import numpy as np
from PIL import Image

# Reuse the maintained isolated M33 material fixture, before its export checks.
fixture=runpy.run_path(str(Path(__file__).with_name('review_stage14_refinements.py')))
bpy.app.timers.unregister(fixture['step'])
from viewer import figure_preview as preview, figure_export as export, geometry, work_paths
OUT=work_paths.directory('Camera preview checks')
checks=[]
state={'step':0}

def check(label,value):
    assert value,label
    checks.append(label)
    print('PASS: '+label,flush=True)

def pixels(scene,name):
    space=bpy.context.space_data
    overlay,gizmos=space.overlay.show_overlays,space.show_gizmo
    try:
        space.overlay.show_overlays=False;space.show_gizmo=False
        scene.eevee.taa_samples=scene.eevee.taa_render_samples=64
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGB'
        scene.render.image_settings.color_depth='8'
        assert bpy.ops.render.opengl(write_still=False,view_context=True)=={'FINISHED'}
        bpy.data.images['Render Result'].save_render(str(OUT/(name+'.png')),scene=scene)
    finally:
        space.overlay.show_overlays=overlay;space.show_gizmo=gizmos
    return np.asarray(Image.open(OUT/(name+'.png')).convert('RGB')).astype(int)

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
            cam=export.camera_for(scene,target)
            p=cam.data.frelled_image
            with bpy.context.temp_override(window=window,area=area,region=region):
                if i==2:
                    p.clip_fits=False
                    preview.resume(scene)
                    state['unclipped']=pixels(scene,'preview-unclipped')
                    p.clip_fits=True
                    preview.resume(scene)
                elif i==3:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'camera-panel.png'))
                    c=pixels(scene,'preview-clipped')
                    a=state['unclipped']
                    # Far outside the target box, clear of the colour bar and text.
                    check('Native camera preview removes FITS outside the box',np.count_nonzero(a[100:150,150:250,0]>40)>1000 and np.max(c[100:150,150:250])<3)
                    check('Native camera preview retains FITS inside the box',np.count_nonzero(c[300:500,400:600,0]>40)>1000)
                    check('External green annotation remains visible in the preview',np.count_nonzero((c[:230,:,1]>100)&(c[:230,:,0]<30))>100)
                    p.hide_others=False
                    export.capture(bpy.context,cam,str(OUT/'saved-camera.png'),'PNG')
                    saved=np.asarray(Image.open(OUT/'saved-camera.png').convert('RGB')).astype(int)
                    check('Camera preview pixels agree with saved-image clipping',np.max(np.abs(saved-c))<=2)
                    check('Image capture restores live camera clipping',len(preview.groups(scene))==1)
                    blocker=OUT/'write-blocker'
                    blocker.write_text('Deliberate failed-write fixture.\n')
                    failed=False
                    try:
                        export.capture(bpy.context,cam,str(blocker/'figure.png'),'PNG')
                    except (OSError,RuntimeError):
                        failed=True
                    check('A failed image save also restores live camera clipping',failed and len(preview.groups(scene))==1)
                    state['clipped']=c
                    scene.frelled.base_colour=(0,0,1)
                    scene.frelled.opacity=1
                    group=geometry.appearance_group('capture-gpu-check',scene.frelled,opaque=False)
                    mat=geometry.material(str(fixture['OUT']/'m33-slice.png'),'capture-gpu-check',group,1)
                    cx,cy,cz=target.location
                    rx,ry,rz=(v/2 for v in target.dimensions)
                    ob=fixture['plane'](scene,'Outside-depth preview slice',cx,cy-ry*1.5,cz,rx*.7,rz*.7,mat)
                    ob['frelled_owner']='capture-gpu-check'
                    bpy.context.view_layer.update()
                    preview.resume(scene)
                elif i==4:
                    c=state['clipped']
                    clipped=pixels(scene,'preview-depth-clipped')
                    check('Preview clips a translucent FITS slice beyond the box depth',np.max(np.abs(clipped-c))<=2)
                    p.clip_fits=False
                    preview.resume(scene)
                    depth=pixels(scene,'preview-depth-unclipped')
                    check('Turning clipping off reveals the slice beyond the box depth',np.count_nonzero(depth[300:500,400:600,2]>c[300:500,400:600,2]+10)>1000)
                    p.clip_fits=True
                    preview.resume(scene)
                    target.location.x+=3
                    bpy.context.view_layer.update()
                    preview.resume(scene)
                elif i==5:
                    moved=pixels(scene,'preview-moved-region')
                    c=state['clipped']
                    red=lambda im:(im[:,:,0]>40)&(im[:,:,1]<8)&(im[:,:,2]<8)
                    check('Moving the region moves the visible FITS clipping boundary',np.count_nonzero(red(moved)[300:500,710:740])>500 and not np.any(red(c)[300:500,710:740]))
                    space.region_3d.view_perspective='ORTHO'
                    preview.resume(scene)
                    check('Leaving the camera removes live clipping nodes',not preview.groups(scene))
                    space.region_3d.view_perspective='CAMERA'
                    preview.resume(scene)
                    check('Returning to the camera restores live clipping',len(preview.groups(scene))==1)
                    p.clip_fits=False
                    preview.resume(scene)
                    check('Clip FITS can be disabled while staying in camera view',not preview.groups(scene))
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
