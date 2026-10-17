"""Bounded rendered and numerical controls, run only when GUI FPS run is idle."""
from pathlib import Path
import sys,json,traceback,time
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));import engine as e
report=dict(cases=[],controls=[]);ART=e.OUT/'accuracy';ART.mkdir(exist_ok=True)

def save(): (e.OUT/'accuracy.json').write_text(json.dumps(report,indent=2))
def check(s,label,axis='XY',sign=1):
    actual=e.render(s,label,axis,sign);expected=e.reference(s,axis,sign)
    np.savez_compressed(ART/f'{label}.npz',actual=actual,expected=expected)
    d=abs(actual-expected)
    row=dict(label=label,method=s['method'],count=s['count'],mode=s['mode'],axis=axis,sign=sign,frame=s['frame'],max_rgb=float(d[:,:,:3].max()),mean_rgb=float(d[:,:,:3].mean()),p99_rgb=float(np.percentile(d[:,:,:3],99)),max_alpha=float(d[:,:,3].max()),mean_alpha=float(d[:,:,3].mean()),maximum_signal=float(actual[:,:,:3].max()))
    report['cases'].append(row);save();print('ACCURACY',label,row['max_rgb'],row['max_alpha'],flush=True);return actual,expected

def oblique(s,label):
    # Ray/plane intersection with nearest-neighbour image sampling. Data axes
    # map to world (x,channel,y); all planes are parallel within a projection.
    direction=Vector((1,.8,.6)).normalized();axis='ZY';sign=1;e.camera(s,axis,sign)
    cam=bpy.context.scene.camera;cam.rotation_quaternion=direction.to_track_quat('Z','Y');cam.location=Vector((50,50,50))+direction*250
    scene=bpy.context.scene;scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32';scene.render.filepath=str(ART/f'{label}.exr');bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False);actual=np.array(im.pixels[:]).reshape(100,100,4);bpy.data.images.remove(im)
    q=cam.rotation_quaternion;right=np.array(q@Vector((1,0,0)));up=np.array(q@Vector((0,1,0)));normal=np.array(direction)
    yy,xx=np.mgrid[:100,:100];base=50+(xx[...,None]+.5-50)*right+(yy[...,None]+.5-50)*up
    fields=[e.rgba(r,p) for r,p in zip(s['fixtures'],s['props'])];expected=np.zeros_like(actual)
    for i in range(100):
        points=base+((i-base[:,:,0])/normal[0])[...,None]*normal
        zi=np.floor(points[:,:,1]).astype(int);yi=np.floor(points[:,:,2]).astype(int);valid=(zi>=0)&(zi<100)&(yi>=0)&(yi<100);zi=np.clip(zi,0,99);yi=np.clip(yi,0,99)
        for c,a in reversed(fields):
            rgb=c[zi,yi,i];alpha=a[zi,yi,i]*valid
            expected[:,:,:3]=rgb*alpha[...,None]+expected[:,:,:3]*(1-alpha[...,None]);expected[:,:,3]=alpha+expected[:,:,3]*(1-alpha)
    d=abs(actual-expected);row=dict(label=label,method=s['method'],count=s['count'],mode=s['mode'],axis='oblique ZY',max_rgb=float(d[:,:,:3].max()),mean_rgb=float(d[:,:,:3].mean()),max_alpha=float(d[:,:,3].max()),maximum_signal=float(actual[:,:,:3].max()))
    np.savez_compressed(ART/f'{label}.npz',actual=actual,expected=expected);report['cases'].append(row);save();print('OBLIQUE',row,flush=True)

try:
    for n in (1,2,4,8):
        for mode in ('3D','2D'):
            for method in e.METHODS:
                if method=='shared' and n==8:
                    report['cases'].append(dict(method=method,count=n,mode=mode,status='unsupported',reason='GUI shader compilation: 34 samplers required, 32 available'));save();continue
                s=e.build(method,n,mode)
                views=[('XY',1),('XY',-1)] if n==1 else [(a,d) for a in ('XY','XZ','ZY') for d in (1,-1)]
                for axis,sign in views:check(s,f'{method}-{n}-{mode}-{axis}-{sign}',axis,sign)
                if n==2 and mode=='3D':oblique(s,f'{method}-2-oblique')
                if n!=2:continue
                baseline,_=check(s,f'{method}-{mode}-control-base')
                resources=e.counts(s);other=list(s['groups'][1].nodes['Display parameters 0'].image.pixels[:])
                p=s['props'][0];p.independent_colours=True;p.clow=.1;p.chigh=.7;p.scheme='viridis';p.base_colour=(.8,.6,1)
                e.update(s['groups'][0],p,s['fixtures'][0]['manifest']['settings']);changed,_=check(s,f'{method}-{mode}-colour-edit')
                report['controls'].append(dict(method=method,mode=mode,kind='colour-only',max_alpha_change=float(abs(changed[:,:,3]-baseline[:,:,3]).max()),max_colour_change=float(abs(changed[:,:,:3]-baseline[:,:,:3]).max()),other_volume_parameters_unchanged=other==list(s['groups'][1].nodes['Display parameters 0'].image.pixels[:]),objects_unchanged=e.counts(s)['objects']==resources['objects'],planes_unchanged=e.counts(s)['planes']==resources['planes'],materials_unchanged=e.counts(s)['materials']==resources['materials']))
                p.low=.025;p.high=.9;p.log_scale=True;p.colour_log=True;p.clow=.012;p.chigh=.8;p.brightness=.1;p.contrast=1.3;p.affect_transparency=True;p.clip_alpha=.04
                e.update(s['groups'][0],p,s['fixtures'][0]['manifest']['settings']);check(s,f'{method}-{mode}-log-brightness-clip')
                p.low=.9;p.high=.04;p.clow=.8;p.chigh=.02
                e.update(s['groups'][0],p,s['fixtures'][0]['manifest']['settings']);check(s,f'{method}-{mode}-reverse')
                # Hide volume 0 through its small parameter image; no mesh edit.
                p.opacity=0;e.update(s['groups'][0],p,s['fixtures'][0]['manifest']['settings']);hidden,_=check(s,f'{method}-{mode}-hide-volume-0')
                report['controls'].append(dict(method=method,mode=mode,kind='hidden-volume',resources=e.counts(s)))
                if mode=='2D':
                    for frame in (0,25,99):e.set_frame(s,frame);check(s,f'{method}-2D-frame-{frame}')
                save()
    report['complete']=True;save()
except Exception:
    report['error']=traceback.format_exc();save();raise
