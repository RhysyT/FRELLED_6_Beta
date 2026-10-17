"""Actual M33 frame renders, opaque alpha and unchanged 3D return view."""
from pathlib import Path
import json
import sys
import numpy as np
import bpy
from math import pi
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/two-d/renders'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,modes,palettes
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/colour-2d/M33-colours.blend'),use_scripts=False)
scene=bpy.context.scene
for ob in list(scene.objects):
    if not ob.get('frelled_owner'):
        bpy.data.objects.remove(ob,do_unlink=True)
scene.frelled.scheme='GREY'; scene.frelled.brightness=0; scene.frelled.contrast=1
scene.frelled.base_colour=(1,1,1)
scene.frelled.opacity=.1; scene.frelled.clip_alpha=0
geometry.reset_live_range(scene); geometry.set_appearance(scene)
camera=bpy.data.cameras.new('2D check camera')
cam=bpy.data.objects.new('2D check camera',camera);scene.collection.objects.link(cam)
scene.camera=cam;camera.type='ORTHO'
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=1
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA'
scene.render.image_settings.color_depth='32'
report={}; panels=[]

def camera_for(projection):
    width,height={'XY':(300,270),'XZ':(300,80),'ZY':(270,80)}[projection]
    scene.render.resolution_x=width;scene.render.resolution_y=height
    camera.ortho_scale=width*.01
    cam.location={'XY':(0,0,4),'XZ':(0,-4,0),'ZY':(4,0,0)}[projection]
    # Explicit roll makes camera-right/up match the UV axes in every projection.
    cam.rotation_euler={'XY':(0,0,0),'XZ':(pi/2,0,0),'ZY':(pi/2,0,pi/2)}[projection]

def render(name):
    path=OUT/(name+'.exr');scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    return read(path)

def read(path):
    im=bpy.data.images.load(str(path),check_existing=False)
    data=np.array(im.pixels[:]).reshape(scene.render.resolution_y,scene.render.resolution_x,4)
    bpy.data.images.remove(im)
    return data

camera_for('XY');modes.project(scene,'XY',False)
before=render('3D-before')
modes.request_mode(scene,'2D')
while modes.active_build:modes.poll()
scene.frelled.opacity=.001;scene.frelled.clip_alpha=1
for projection in ('XY','XZ','ZY'):
    modes.project(scene,projection)
    camera_for(projection)
    paths=modes.manifest(scene)['projections'][projection]
    for frame in (1,(len(paths)+1)//2,len(paths)):
        scene.frelled.scheme='GREY' if frame==1 else 'viridis'
        scene.frame_set(frame)
        actual=render(f'{projection}-{frame}')
        with Image.open(paths[frame-1]) as png:
            scalar=np.flipud(np.asarray(png).astype(float)/65535)
        if scene.frelled.scheme=='GREY':
            expected=np.repeat(scalar[:,:,None],3,axis=2)
        else:
            expected=palettes.table('viridis')[np.minimum((scalar*256).astype(int),255),:3]
        error=float(np.max(abs(actual[:,:,:3]-expected)))
        print('SLICE',projection,frame,'actual',actual.min(axis=(0,1)),actual.max(axis=(0,1)),
              'expected',expected.min(),expected.max(),'error',error,flush=True)
        if error>=.003:
            Image.fromarray(np.uint8(np.flipud(np.clip(actual[:,:,:3],0,1))*255)).save(OUT/'mismatch.png')
        assert np.max(abs(actual[:,:,3]-1))<1e-6,(projection,frame)
        assert error<.003,(projection,frame,error)
        report[f'{projection}-{frame}']=error
        if frame==(len(paths)+1)//2:
            rgb=np.clip(actual[:,:,:3],0,1)
            srgb=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
            img=Image.fromarray(np.uint8(np.flipud(srgb)*255))
            panel=Image.new('RGB',(320,300),'#202020')
            ImageDraw.Draw(panel).text((8,8),f'{projection} frame {frame}',fill='white')
            panel.paste(img,(10,26));panels.append(panel)
# Rendering an animation must exercise the frame handler without the orbit timer.
modes.project(scene,'XY');camera_for('XY');scene.frelled.scheme='GREY'
scene.frame_step=39  # Exercise frames 1, 40, 79 within the owned XY range 1..80.
scene.render.filepath=str(OUT/'animation-')
bpy.ops.render.render(animation=True)
for frame in (1,40,79):
    actual=read(OUT/f'animation-{frame:04d}.exr')
    with Image.open(modes.manifest(scene)['projections']['XY'][frame-1]) as png:
        expected=np.flipud(np.asarray(png).astype(float)/65535)
    assert np.max(abs(actual[:,:,0]-expected))<.003
report['animation_frames_match']=True
scene.frame_step=1
modes.request_mode(scene,'3D');camera_for('XY');modes.project(scene,'XY',False)
after=render('3D-after')
assert np.array_equal(before,after),float(np.max(abs(before-after)))
report['three_d_return_exact']=True
sheet=Image.new('RGB',(960,300),'#202020')
for i,panel in enumerate(panels):sheet.paste(panel,(320*i,0))
sheet.save(OUT/'orthogonal-slices.png')
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('TWO_D_RENDER_CHECKS_PASSED',flush=True)
