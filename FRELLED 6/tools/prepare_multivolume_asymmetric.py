"""Asymmetric structured inputs to make orientation/order defects observable."""
from pathlib import Path
import sys,time
import numpy as np
from astropy.io import fits
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/multi-volume-implementation/asymmetric';OUT.mkdir(exist_ok=True)
import viewer
from viewer import jobs,modes,geometry
viewer.register();s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
z,y,x=np.mgrid[:4,:6,:8]
a=np.exp(-((x-2.2)**2/4+(y-1.3)**2/3+(z-.7)**2/2))-.25
b=.7*np.exp(-((x-5.1)**2/7+(y-3.8)**2/2+(z-2.1)**2))+.12*x/7
jobs.CACHE_ROOT=OUT/'cache';p.sparse_factor=1
for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,True);setattr(p,'import_'+axis,True)
def finish():
    while jobs.active or modes.active_build:jobs.poll_job();modes.poll();time.sleep(.002)
for index,(name,data,low,high,log) in enumerate([('asymmetric-A',a,-.4,1.,False),('asymmetric-B',b,-.2,1.2,True)]):
    source=OUT/(name+'.fits');fits.writeto(source,data.astype('f4'),overwrite=True)
    p.filepath=str(source);p.data_min=low;p.data_max=high;p.log_scale=log
    jobs.start_job(s,'export',volume_action='add' if index else 'reload');finish()
    assert s.get('frelled_dataset'),p.status
    p.scheme='hot' if not index else 'viridis';p.opacity=.35;p.contrast=1.2;p.affect_transparency=False;p.velocity_enabled=True
    geometry.set_appearance(s)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'multiple.blend'))
