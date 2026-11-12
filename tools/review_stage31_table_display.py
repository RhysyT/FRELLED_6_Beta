"""Isolated native mapping/results review and HTML request integration."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy
import numpy as np
from astropy.table import Table
from astropy.io import fits
from astropy.wcs import WCS

REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import catalogue_queries as q,catalogue_results as r,catalogue_worker as worker,work_paths
OUT=work_paths.job('stage31-table-native')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(OUT/'settings.json')
os.environ['FRELLED_IMAGE_REPOSITORY']=str(OUT/'Repository')
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False;bpy.context.preferences.view.show_splash=False
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup):bpy.app.timers.unregister(viewer.runtime.setup)
scene=bpy.context.scene;scene['frelled_viewer']=True
w=WCS(naxis=3);w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ'];w.wcs.crpix=[2,2,1]
w.wcs.crval=[23.462069,30.660175,1.42e9];w.wcs.cdelt=[-.01,.01,1e5]
header=w.to_header();header['RESTFRQ']=1.42e9
fits_path=OUT/'small.fits';fits.writeto(fits_path,np.zeros((2,3,3),dtype='f4'),header)
scene.frelled_analysis.filepath=str(fits_path);scene.frelled_analysis.sky='ICRS';scene.frelled_analysis.convention='FELO'
p=scene.frelled_catalogues
t=Table(dict(name=['M33','Example'],ra=[23.462069,23.46],dec=[30.660175,30.66],z=[-.000598,.01]))
t['ra'].unit='deg';t['dec'].unit='deg'
mapping=dict(ra='ra',dec='dec',name='name',spectral='z',spectral_kind='REDSHIFT')
with q.hold_preview():
    for index in range(3):
        folder=OUT/str(index);folder.mkdir()
        r.save_table(t,folder/'table.vot')
        manifest=dict(version=r.VERSION,id=str(index),complete=True,provider='NED',table='objdir',owner='Example region '+str(index+1),
            count=len(t),columns=r.columns(t),mapping=mapping,mapping_confirmed=True,rules=[],
            source=[str(fits_path),fits_path.stat().st_size,fits_path.stat().st_mtime_ns],field=dict(ra=23.46,dec=30.66,radius=1),display=t.colnames)
        r.write_json(folder/'manifest.json',manifest)
        session=q.add_session(scene,dict(id=str(index),manifest=str(folder/'manifest.json')),None)
        session.participate=index==1
        settings=dict(mapping=mapping,rules=[],display=t.colnames,post_conditions=dict(logic='ALL',children=[]))
        r.write_json(folder/'view.json',dict(matched=[0,1],hidden={},settings=settings))
        session.view=str(folder/'view.json');session.count=session.matched=session.visible=len(t)
    p.session_index=0;q.load_session(p,p.sessions[0]);p.show_mapping=True;p.show_columns=False;p.status=''
q.refresh_preview(p,bpy.context)
checks=[]
def check(name,value):
    assert value,name
    checks.append(name)
request=q.evaluation_request(bpy.context,html=True)
check('HTML request records current axes settings',request['html_display']['sky']=='ICRS' and request['html_display']['convention']=='FELO' and Path(request['html_display']['filepath'])==fits_path)
check('Selected and checked results retain participation semantics',{s['id'] for s in request['sessions']}=={'0','1'})
answer=worker.evaluate(OUT,request)
html=Path(next(report['html'] for report in answer['reports'] if report['id']=='0'))
check('Worker HTML includes axes display', 'FRELLED axes: Optical velocity [km/s]' in html.read_text())
class Layout:
    emboss='NORMAL'
    def __init__(self):self.events=[]
    def row(self,**kwargs):return self
    def label(self,**kwargs):self.events.append(('label',kwargs))
    def prop(self,item,name,**kwargs):self.events.append(('prop',dict(name=name,**kwargs)))
for index in range(3):
    layout=Layout()
    q.FRELLED_UL_catalogue_sessions.draw_item(None,bpy.context,layout,p,p.sessions[index],None,p,'session_index',index)
    check('Result row '+str(index)+' uses only checkbox selection',not any('RADIOBUT' in e.get('icon','') for _,e in layout.events) and
        (any(e.get('icon')=='CHECKBOX_HLT' for _,e in layout.events) if index==0 else any(kind=='prop' and e['name']=='participate' for kind,e in layout.events)))
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
(work_paths.root()/'table-native-latest.txt').write_text(str(OUT))
print('TABLE DISPLAY NATIVE PASSED',len(checks),OUT,flush=True)
if '--gui' in sys.argv:
    phase=0
    def capture():
        global phase
        window=bpy.context.window;area=next(a for a in window.screen.areas if a.type=='VIEW_3D');region=next(r for r in area.regions if r.type=='WINDOW')
        if phase in (0,3):
            with q.hold_preview():p.tab='CATALOGUE' if phase==0 else 'RESULTS';p.show_mapping=True;p.status=''
            with bpy.context.temp_override(window=window,area=area,region=region):bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
        elif phase in (1,4):
            bpy.ops.screen.screenshot(filepath=str(OUT/('mapping.png' if phase==1 else 'results.png')))
        elif phase in (2,5):
            window.event_simulate(type='RET',value='PRESS');window.event_simulate(type='RET',value='RELEASE')
        else:bpy.ops.wm.quit_blender();return None
        phase+=1;return 1.
    bpy.app.timers.register(capture,first_interval=1.)
