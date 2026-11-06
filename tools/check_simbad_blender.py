"""Native navigation workers and asynchronous browser mirror selection."""
import json
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch
import bpy
from astropy import units as u

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
BASE=Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==BASE/'config'
os.environ['FRELLED_WORK_DIR']=str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY']=str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import navigation as nav, queries, query_links, simbad_service as s, diagnostics as diag
checks=[]; timings=[]
def check(label,value):
    assert value,label
    checks.append(label)

bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(),{})
scene=bpy.context.scene
scene.frelled_analysis.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
scene.frelled_analysis.convention='FELO'
p=scene.frelled_navigation
p.auto=False
cursor=tuple(scene.cursor.location)
for name,z in (('M33',-.000598),('M101',.000811),('VCC2000',.003623),('M31',-.001)):
    p.source_name=name
    start=time.monotonic();nav.lookup(scene)
    while nav._lookup is not None and time.monotonic()-start<15:
        nav.poll_lookup();time.sleep(.01)
    check(name+' native worker completes',nav._lookup is None)
    check(name+' status identifies SIMBAD server',p.status.startswith('Sky coordinates found (SIMBAD '))
    check(name+' spectral coordinate restored',abs(p.spectral-(z*299792.458*u.km/u.s).to_value(nav.source(scene).spec_unit))<.05)
    check(name+' lookup retains cursor',tuple(scene.cursor.location)==cursor)
    timings.append(dict(name=name,seconds=round(time.monotonic()-start,2),status=p.status,spectral=p.spectral))

diag.log_path=str(BASE/'navigation-feedback.txt');diag.set_logging(True);diag.drain()
size=Path(diag.active_path).stat().st_size
previous=(p.longitude,p.latitude,p.spectral)
nav.apply_lookup(scene,dict(error='Name not found in SIMBAD.'))
check('Failed lookup retains coordinate entries',previous==(p.longitude,p.latitude,p.spectral))
nav.apply_lookup(scene,dict(ra=p.longitude,dec=p.latitude,redshift=None,provider='Sesame Harvard mirror',
    note='SIMBAD unavailable. Sesame supplied sky coordinates only. This fallback does not read velocity or redshift.'))
check('Partial status explains unrequested spectral extraction','does not read velocity or redshift' in p.status and p.spectral==previous[2])
diag.drain()
check('Routine navigation feedback does not enter console log',Path(diag.active_path).stat().st_size==size)
diag.set_logging(False)

field=dict(ra=23.462069,dec=30.660175,width=.01,height=.01,radius=.0005)
settings=dict(ned=True,ned_mode='MODERN',simbad=True,images=False,types=[],redshifts_only=True)
opened=[]
def wait_web():
    deadline=time.monotonic()+3
    while queries._web_job is not None and time.monotonic()<deadline:
        queries.poll_web();time.sleep(.001)
    check('Pending web selection completes',queries._web_job is None)
with patch.object(queries.webbrowser,'open',side_effect=lambda url:opened.append(url) or True):
    entries=[('region',field,query_links.links(field,settings))]
    target=query_links.index(BASE/'Browser',entries)
    original_ned=entries[0][2][0]['url']
    with patch.object(s,'select',return_value=s.ROOTS[1]):
        queries.open_web(scene,entries,target,False)
        wait_web()
    check('Browser opens unchanged NED URL and working SIMBAD mirror',opened[0]==original_ned and opened[1].startswith(s.ROOTS[1]))
    check('Existing link index updated instead of duplicated',len(list((BASE/'Browser').glob('*.html')))==1)
    check('Updated index retains alternate SIMBAD site',all(root in target.read_text() for root in s.ROOTS))
    check('Browser status identifies selected site','Harvard mirror' in scene.frelled_queries.status)
    entries=[('region',field,query_links.links(field,settings))]
    target=query_links.index(BASE/'Browser failure',entries)
    with patch.object(s,'select',side_effect=ValueError('SIMBAD servers unavailable (both timed out).')):
        queries.open_web(scene,entries,target,False)
        wait_web()
    check('Both-server outage opens recoverable index',opened[-1]==target.as_uri() and all(root in target.read_text() for root in s.ROOTS) and 'both timed out' in target.read_text())
    check('Both-server outage is explicit in panel','both timed out' in scene.frelled_queries.status)
    gate=threading.Event()
    def delayed():gate.wait(2);return s.ROOTS[1]
    count=len(opened)
    with patch.object(s,'select',side_effect=delayed):
        queries.open_web(scene,entries,target,False)
        ned_entries=[('region',field,query_links.links(field,dict(settings,simbad=False)))]
        ned_target=query_links.index(BASE/'NED while waiting',ned_entries)
        queries.open_web(scene,ned_entries,ned_target,False)
        check('NED-only browsing does not wait for pending SIMBAD selection',len(opened)==count+1 and queries._web_job is not None)
        count=len(opened)
        queries.cancel_web();gate.set();time.sleep(.02);queries.poll_web()
    check('Cancelled selection does not open a stale browser query',len(opened)==count)
    # NED-only browsing retains immediate behaviour and makes no SIMBAD probe.
    entries=[('region',field,query_links.links(field,dict(settings,simbad=False)))]
    target=query_links.index(BASE/'NED only',entries)
    with patch.object(s,'select') as probe:
        queries.open_web(scene,entries,target,False)
        check('NED-only browsing needs no availability check',not probe.called and opened[-1]==entries[0][2][0]['url'])

viewer.unregister()
check('Unregister removes web timer and pending state',queries._web_job is None and not bpy.app.timers.is_registered(queries.poll_web))
(BASE/'blender-checks.json').write_text(json.dumps(dict(checks=checks,timings=timings),indent=2))
print('SIMBAD_BLENDER_OK',len(checks),BASE)
