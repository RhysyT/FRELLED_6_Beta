"""Scientific display conversion checks and portable browser fixtures."""
import json
import os
from pathlib import Path
import re
import sys
import types
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.table import Table, MaskedColumn
from astropy.io import fits
from astropy.wcs import WCS

REPO=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer');package.__path__=[str(REPO/'FRELLED 6/viewer')];sys.modules['viewer']=package
from viewer import catalogue_display as d,catalogue_html as h,catalogue_results as r,coordinates,navigation_coordinates as nav,work_paths
OUT=work_paths.job('stage31-table-display')
checks=[]
def check(name,value):
    assert value,name
    checks.append(name)
w=WCS(naxis=3);w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ'];w.wcs.cunit=['deg','deg','Hz']
w.wcs.crpix=[2.,2.,1.];w.wcs.crval=[23.462069,30.660175,1.42e9];w.wcs.cdelt=[-.01,.01,1e5]
header=w.to_header();header['RESTFRQ']=1.42e9;header['RADESYS']='FK5';header['EQUINOX']=2000.
path=OUT/'science.fits';fits.writeto(path,np.zeros((2,3,3),dtype='f4'),header)
t=Table()
t['name']=['M33','Galactic centre','RA wrap','Missing','Zero']
t['ra']=MaskedColumn([23.462069/15,266.4051/15,359.999999999/15,0.,0.],mask=[False,False,False,True,False],unit='hourangle')
t['dec']=np.deg2rad([30.660175,-28.936175,-.000000001,0.,0.]);t['dec'].unit='rad'
t['z']=MaskedColumn([-.000598,.1,.05,0.,0.],mask=[False,False,False,True,False])
t['source_id']=np.array([9223372036854770001]*5,dtype='int64')
mapping=dict(ra='ra',dec='dec',spectral='z',name='name',spectral_kind='REDSHIFT',sky_frame='icrs')
settings=dict(sky='ICRS',convention='FELO',rest_frequency='1430 MHz')
info,rows=d.prepare(t,mapping,list(range(len(t))),settings,path)
check('Axes defaults choose equatorial sexagesimal and exact axes spectrum',info['defaults']==dict(sky='ICRS',format='SEXAGESIMAL',spectral='AXES'))
check('Mapped hourangles and radians converted to canonical degrees',np.allclose(rows[0]['sky']['ICRS'],[23.462069,30.660175],atol=1e-10))
check('Galactic-centre transform agrees with Astropy',np.allclose(rows[1]['sky']['GALACTIC'],[SkyCoord(266.4051*u.deg,-28.936175*u.deg).galactic.l.deg,SkyCoord(266.4051*u.deg,-28.936175*u.deg).galactic.b.deg]))
check('Missing positions and spectral values stay missing',not rows[3]['sky'] and rows[3]['z'] is None and rows[3]['axes_spectral'] is None)
check('Zero and approaching spectral values retained',rows[4]['axes_spectral']==0 and rows[0]['axes_spectral']<0)
for mode in ('DEFAULT','FELO','VELO','RELATIVISTIC','FREQ','REDSHIFT'):
    src=coordinates.Source(path,'1430 MHz',mode,'ICRS')
    z=np.array([-.001,0,.01,.5,2.])
    expected=[nav.from_redshift(src,float(value)) for value in z]
    check(mode+' vector axes conversion matches navigation',np.allclose(d.axes_spectral(z,src),expected,rtol=1e-11,atol=1e-9))
for kind in ('OPTICAL','RADIO','RELATIVISTIC'):
    velocity=Table(dict(v=[r.spectral_value(z,dict(spectral_kind=kind,spectral_unit='m/s')) for z in (-.001,0,.1)]))
    velocity['v'].unit='m/s'
    converted,values=d.prepare(velocity,dict(spectral='v',spectral_kind=kind),[0,1,2])
    check(kind+' source column units and convention honoured',np.allclose([row['z'] for row in values],[-.001,0,.1]))
native,values=d.prepare(t,mapping,[0],dict(settings,sky='NATIVE'),path)
expected=SkyCoord(23.462069*u.deg,30.660175*u.deg).transform_to(coordinates.Source(path,'1430 MHz','FELO','NATIVE').frame)
check('Native FK5 axes preserve their exact frame',native['defaults']['sky']=='AXES' and np.allclose(values[0]['sky']['AXES'],[expected.ra.deg,expected.dec.deg],rtol=0,atol=1e-10))
galactic,values=d.prepare(t,mapping,[0],dict(settings,sky='GALACTIC'),path)
check('Galactic axes set the browser default',galactic['defaults']['sky']=='GALACTIC')
current_axes,values=d.prepare(t,mapping,[0],dict(settings,filepath=str(path)),OUT/'old-missing-source.fits')
check('Current axes file overrides a cached query source for display defaults',current_axes['defaults']['spectral']=='AXES' and not current_axes['notes'])
galactic_input=Table(dict(l=[rows[0]['sky']['GALACTIC'][0]],b=[rows[0]['sky']['GALACTIC'][1]]))
reverse,values=d.prepare(galactic_input,dict(ra='l',dec='b',sky_frame='galactic'),[0])
check('Galactic source mapping converts back to equatorial',np.allclose(values[0]['sky']['ICRS'],[23.462069,30.660175],atol=1e-9))
empty,values=d.prepare(t,mapping,[],settings,path)
check('Empty result retains useful display choices',not values and empty['sky'] and empty['spectral'])
unmapped,values=d.prepare(t,{},[0])
check('Unmapped tables retain source display without an invented rest line',not unmapped['sky'] and not unmapped['spectral'] and unmapped['rest'] is None)
bad,values=d.prepare(t,dict(mapping,ra_unit='kg'),[0],settings,path)
check('Invalid sky mapping disables only that conversion with explanation',not bad['sky'] and bad['spectral'] and bool(bad['notes']))
manifest=dict(id='fixture',provider='NED',table='objdir',mapping=mapping,adql='SELECT source columns',source=[str(path),path.stat().st_size,path.stat().st_mtime_ns])
view=dict(matched=list(range(len(t))),settings=dict(mapping=mapping))
html=Path(h.snapshot(OUT/'html',t,manifest,view,t.colnames,settings))
payload=json.loads(re.search(r'id="data">(.*?)</script>',html.read_text(),re.S).group(1))
check('Source cells retain source units and large integer identity',payload['rows'][0]['values'][1]==23.462069/15 and payload['rows'][0]['values'][4]=='9223372036854770001')
check('Portable HTML embeds coordinate code and axes units', '__DISPLAY_SCRIPT__' not in html.read_text() and 'Optical velocity [km/s]' in payload['presentation']['spectral_axes']['label'])
check('Source VOTable preserves original units and values',r.load_table(OUT/'html/filtered.vot')['ra'].unit==u.hourangle and float(r.load_table(OUT/'html/filtered.vot')['z'][0])==-.000598)
h.snapshot(OUT/'empty',t[:0],manifest,dict(matched=[],settings=dict(mapping=mapping)),t.colnames,settings)
h.snapshot(OUT/'unmapped',t,dict(manifest,mapping={}),dict(matched=list(range(len(t))),settings={}),t.colnames,settings)
h.snapshot(OUT/'native',t,manifest,view,t.colnames,dict(settings,sky='NATIVE'))
r.write_json(OUT/'checks.json',dict(count=len(checks),checks=checks,html=str(html)))
(work_paths.root()/'table-display-latest.txt').write_text(str(OUT))
print('TABLE DISPLAY SCIENCE PASSED',len(checks),OUT,flush=True)
