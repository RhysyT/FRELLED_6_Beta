"""Operation histories through real maps and offline browser/worker submissions."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import sys,json,time
from uuid import uuid4
import bpy
import numpy as np
from astropy.io import fits

ROOT=Path(__file__).resolve().parents[1]
BASE=check_work('stage10c/region-history-2026-10-13')
OUT=BASE/('check-'+uuid4().hex[:8])
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import (region_history as h, regions, mapping, maps, region_axes, queries,
                    query_import, catalogue_queries as cq, surveys, project_folder)
viewer.register();check_setup_project()
s=bpy.context.scene;s['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
check('project_history_routing',project_folder.directory(s).is_relative_to(check_work('projects')))
project_folder.set_directory(s,str(OUT),adopt=False)
HISTORY=OUT/'Regions'
check('empty_fixture',not HISTORY.exists())

bpy.context.preferences.use_preferences_save=False
for ob in list(s.objects): bpy.data.objects.remove(ob,do_unlink=True)
cube=1+np.indices((8,7,8))[0]+np.indices((8,7,8))[2]
header=fits.Header({'BUNIT':'Jy/beam','CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CTYPE3':'VRAD',
    'CUNIT1':'deg','CUNIT2':'deg','CUNIT3':'m/s','CRVAL1':23.5,'CRVAL2':30.67,'CRVAL3':1000.,
    'CRPIX1':4.5,'CRPIX2':4.,'CRPIX3':1.,'CDELT1':-.01,'CDELT2':.01,'CDELT3':2000.})
source=OUT/'ramp.fits';fits.writeto(source,cube.astype(float),header,overwrite=True)
mask=OUT/'mask.fits';fits.writeto(mask,(1+(np.indices(cube.shape)[2]>=4)).astype(float),header,overwrite=True)
s.frelled.spectral_stretch=2
s.frelled_analysis.filepath=str(source)
owners=[regions.create(bpy.context,n,'CUBOID',(4,8,3.5),np.diag((8,16,7))) for n in ('Record_001','Record_002')]
def select():
    for ob in s.objects: ob.select_set(False)
    for owner in owners: owner.select_set(True)
    bpy.context.view_layer.objects.active=owners[0]
def history(name,category): return json.loads((HISTORY/(h.filename(name)+'_'+category+'.json')).read_text())['history']
for key in mapping.SPEC:
    if key in ('SURVEY','VECTORS','VOXELS'): continue  # VOXELS has its own flux-result history contract.
    select();s.frelled_mapping.product=key;p=getattr(s.frelled_mapping,key.lower())
    if key=='FLUX_CONTOURS': p.minimum=80;p.maximum=160;p.step=40
    elif key=='PEAK_CONTOURS': p.minimum=9;p.maximum=13;p.step=2
    elif key=='RENZOGRAM': p.level=7.25
    elif key=='ISOSURFACES': p.minimum=3;p.maximum=9;p.step=3
    elif key=='SEGMENTATION': p.filepath=str(mask)
    expected=h.map_parameters(s,key)
    if key in ('ISOSURFACES','SEGMENTATION'):
        check('effective_opacity_'+key,expected['map']['opacity']==p.iso_opacity and expected['map']['display']['value']==p.display)
    before=len(history(owners[0].name,'maps')) if HISTORY.exists() else 0
    check('generate_'+key,bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
    for owner in owners:
        records=history(owner.name,'maps')
        check('one_entry_'+key+'_'+owner.name,len(records)==before+1)
        check('parameters_'+key+'_'+owner.name,records[-1]['parameters']==expected)
        check('operation_'+key+'_'+owner.name,records[-1]['operation']==mapping.SPEC[key][1] and records[-1]['state']=='completed')
        check('timestamp_'+key+'_'+owner.name,datetime.fromisoformat(records[-1]['timestamp_utc'].replace('Z','+00:00')).tzinfo is not None)

select();before=history(owners[0].name,'maps')
s.frelled_mapping.axes.line_width=.33
region_axes.action(bpy.context,'VISIBILITY');region_axes.action(bpy.context,'SELECT')
owners[0].location.x+=.1
check('appearance_and_transforms_not_logged',history(owners[0].name,'maps')==before)
owners[0].location.x-=.1
for ob in s.objects: ob.select_set(False)
try: maps.generate(bpy.context,'FLUX')
except ValueError: pass
else: raise AssertionError('Failed map generation unexpectedly succeeded')
check('failed_map_not_logged',history(owners[0].name,'maps')==before)
select();s.frelled_mapping.product='FLUX';s.frelled_mapping.flux.minimum=.123
maps.generate(bpy.context,'FLUX')
saved=history(owners[0].name,'maps')[-1]['parameters']['map']['minimum']
s.frelled_mapping.flux.minimum=.456
check('record_is_frozen',history(owners[0].name,'maps')[-1]['parameters']['map']['minimum']==saved)

class Process:
    def poll(self): return None
class Tree:
    def __init__(self,*args): pass
    def start(self,*args,**kwargs): return Process()
    def stop(self): pass
    def close(self): pass

select()
with patch.object(surveys,'ProcessTree',Tree):
    surveys.start(bpy.context)
    check('survey_request_recorded',history(owners[0].name,'maps')[-1]['state']=='submitted' and history(owners[0].name,'maps')[-1]['operation']=='Survey image')
    check('no_placeholder_resolution', 'resolution' not in history(owners[0].name,'maps')[-1]['parameters']['map'])
    snapshots=history(owners[0].name,'maps')
    surveys.cancel()
    check('survey_cancel_does_not_add',history(owners[0].name,'maps')==snapshots)

basic=s.frelled_queries
basic.ned=True;basic.simbad=True;basic.fov=2.5
index=queries.query_links.index
def wait_web(label):
    deadline=time.monotonic()+3
    try:
        while queries._web_job is not None:
            if time.monotonic()>deadline:raise TimeoutError(label+' browser query did not finish')
            queries.poll_web()
            if queries._web_job is not None:time.sleep(.001)
    finally:
        queries.cancel_web()
    check(label+'_browser_job_completed',not bpy.app.timers.is_registered(queries.poll_web))

with (patch.object(queries.simbad_service,'select',return_value=queries.simbad_service.ROOTS[1]) as selection,
      patch.object(queries.webbrowser,'open',return_value=True) as browser,
      patch.object(queries.query_links,'index',lambda directory,entries,**kwargs:index(OUT/'links',entries,**kwargs))):
    check('basic_web_query',bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'})
    submitted={owner.name:history(owner.name,'queries') for owner in owners}
    wait_web('basic')
    check('basic_browser_opens_once',selection.call_count==1 and browser.call_count==1)
    check('basic_browser_completion_preserves_history',
          all(history(owner.name,'queries')==submitted[owner.name] for owner in owners))
for owner in owners:
    entry=history(owner.name,'queries')[-1]
    check('basic_links_'+owner.name,len(entry['parameters']['external_links'])==2)
    check('basic_fov_'+owner.name,entry['parameters']['query']['field_of_view']==2.5)
    check('basic_no_object_import_'+owner.name,not entry['parameters']['query']['import_catalogue_objects'])
before=len(history(owners[0].name,'queries'))
basic.import_objects=True
with (patch.object(query_import,'ProcessTree',Tree),
      patch.object(queries.simbad_service,'select',return_value=queries.simbad_service.ROOTS[1]) as selection,
      patch.object(queries.webbrowser,'open',return_value=True) as browser,
      patch.object(queries.query_links,'index',lambda directory,entries,**kwargs:index(OUT/'links',entries,**kwargs))):
    check('combined_browser_objects_query',bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'})
    wait_web('combined')
    check('combined_browser_opens_once',selection.call_count==1 and browser.call_count==1)
    entry=history(owners[0].name,'queries')[-1]
    check('combined_records_once',len(history(owners[0].name,'queries'))==before+1)
    check('combined_keeps_links_and_appearance','marker_appearance' in entry['parameters'] and len(entry['parameters']['external_links'])==2)
    check('combined_object_import_flag',entry['parameters']['query']['import_catalogue_objects'])
    query_import.cancel()
basic.ned=False;basic.simbad=False
with patch.object(query_import,'ProcessTree',Tree):
    check('objects_only_query',bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'})
    check('objects_only_parameters',history(owners[0].name,'queries')[-1]['parameters']['query']['import_catalogue_objects'] and not history(owners[0].name,'queries')[-1]['parameters'].get('external_links'))
    query_import.cancel()
basic.ned=True;basic.simbad=True
basic.import_objects=False
for ob in s.objects: ob.select_set(False)
before={p.name:p.read_bytes() for p in HISTORY.glob('*_queries.json')}
with (patch.object(queries.simbad_service,'select',return_value=queries.simbad_service.ROOTS[1]),
      patch.object(queries.webbrowser,'open',return_value=True) as browser):
    bpy.ops.frelled.query_placeholder(action='RUN')
    wait_web('cursor')
    check('cursor_browser_opens',browser.called)
check('cursor_query_not_logged',before=={p.name:p.read_bytes() for p in HISTORY.glob('*_queries.json')})

select();advanced=s.frelled_catalogues
advanced.provider='SIMBAD';advanced.table_name='basic';advanced.preset='CUSTOM'
cq.set_columns(advanced,[dict(name='ra',datatype='double',unit='deg',ucd='',description='Right ascension'),
    dict(name='dec',datatype='double',unit='deg',ucd='',description='Declination')],['ra','dec'])
cq.set_mapping(advanced,dict(ra='ra',dec='dec'))
advanced.schema_key='SIMBAD|basic'
with patch.object(cq,'ProcessTree',Tree):
    check('advanced_builder_download',bpy.ops.frelled.catalogue_action(action='DOWNLOAD')=={'FINISHED'})
    entry=history(owners[0].name,'queries')[-1]
    check('builder_adql_recorded','SELECT' in entry['parameters']['adql'] and 'POLYGON' in entry['parameters']['adql'])
    check('builder_mapping_recorded',entry['parameters']['query']['mapping']['ra']=='ra')
    cq.cancel()
    advanced.expert=True;advanced.query_text=bpy.data.texts.new('History expert query')
    advanced.query_text.write('SELECT TOP 17 ra, dec FROM basic WHERE ra > 0')
    check('advanced_expert_download',bpy.ops.frelled.catalogue_action(action='DOWNLOAD')=={'FINISHED'})
    check('expert_adql_exact',history(owners[0].name,'queries')[-1]['parameters']['adql']==advanced.query_text.as_string())
    cq.cancel()
    before=len(history(owners[0].name,'queries'))
    cq.launch(bpy.context,dict(action='DISCOVER',provider='SIMBAD',table='basic'))
    check('discovery_not_logged',len(history(owners[0].name,'queries'))==before)
    cq.cancel()

manifest=OUT/'cached-manifest.json'
manifest.write_text(json.dumps(dict(provider='SIMBAD',table='basic',adql='SELECT ra, dec FROM basic')))
session=advanced.sessions.add();session.result_id='history-cached';session.owner=owners[0];session.manifest=str(manifest)
request=dict(action='EVALUATE',sessions=[dict(id=session.result_id,manifest=str(manifest),settings=dict(rules=[dict(column='ra',op='GE',value='23')]))],suppression=dict(enabled=True,angular=5,speed=10))
with patch.object(cq,'ProcessTree',Tree):
    before=len(history(owners[0].name,'queries'))
    cq.launch(bpy.context,request)
    check('automatic_preview_not_logged',len(history(owners[0].name,'queries'))==before);cq.cancel()
    cq.launch(bpy.context,request,record=True)
    check('manual_cached_evaluation_logged',len(history(owners[0].name,'queries'))==before+1);cq.cancel()
    cq.launch(bpy.context,request,apply=True)
    check('apply_markers_logged',history(owners[0].name,'queries')[-1]['parameters']['catalogues'][0]['action']=='Apply markers');cq.cancel()

check('two_files_per_region',len(list(HISTORY.glob('*.json')))==4)
check('json_indented','\n  "schema_version"' in next(HISTORY.glob('*.json')).read_text())
bad='unsafe:/name';other='unsafe__name'
h.append(bad,'maps',dict(parameters={},timestamp_utc=h.timestamp(),operation='test'))
h.append(other,'maps',dict(parameters={},timestamp_utc=h.timestamp(),operation='test'))
check('sanitised_names_distinct',h.filename(bad)!=h.filename(other))
check('no_directory_escape',all(path.parent==HISTORY for path in HISTORY.glob('*.json')))
check('invalid_name_preserved',json.loads((HISTORY/(h.filename(bad)+'_maps.json')).read_text())['region']==bad)
upper=h.append('CaseName','maps',dict(operation='Upper'))
lower=h.append('casename','maps',dict(operation='Lower'))
check('case_collisions_separate',str(upper).casefold()!=str(lower).casefold() and json.loads(upper.read_text())['region']=='CaseName' and json.loads(lower.read_text())['region']=='casename')
target=HISTORY/'Record_001_maps.json';original=target.read_bytes()
with patch.object(h.os,'replace',side_effect=OSError('fixture replacement failure')):
    errors=h.write_records(s,['Record_001'],'maps','Fixture',{})
check('failed_write_preserves_history',target.read_bytes()==original and bool(errors))
check('failed_write_has_no_tempfiles',not list(HISTORY.glob('.history-*.tmp')))
select()
with patch.object(h,'append',side_effect=PermissionError('fixture read-only folder')):
    check('history_failure_does_not_cancel_map',maps.generate(bpy.context,'FLUX')==2)
    check('map_history_failure_is_visible','could not be saved' in s.frelled_mapping.status)
check('map_history_failure_keeps_prior_bytes',target.read_bytes()==original)
before=len(history(owners[0].name,'queries'))
with patch.object(cq,'ProcessTree',Tree),patch.object(h,'append',side_effect=PermissionError('fixture read-only folder')):
    check('history_failure_does_not_cancel_query',bpy.ops.frelled.catalogue_action(action='DOWNLOAD')=={'FINISHED'} and cq.active is not None)
    check('query_history_failure_is_visible','could not be saved' in advanced.status)
    cq.cancel()
check('query_history_failure_keeps_prior_entries',len(history(owners[0].name,'queries'))==before)
class FailedTree(Tree):
    def start(self,*args,**kwargs): raise OSError('fixture launch failure')
with patch.object(cq,'ProcessTree',FailedTree):
    try: cq.launch(bpy.context,dict(action='DOWNLOAD',spec={},source=[]),entries=[])
    except OSError: pass
    else: raise AssertionError('Fixture process launch unexpectedly succeeded')
check('failed_launch_not_logged',len(history(owners[0].name,'queries'))==before)
corrupt=HISTORY/'Broken_maps.json';corrupt.write_text('{ damaged')
errors=h.write_records(s,['Broken'],'maps','Fixture',{})
check('corrupt_file_preserved',bool(errors) and corrupt.read_text()=='{ damaged')
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(lambda i:h.append('Concurrent','queries',dict(operation=str(i))),range(20)))
check('threaded_append_keeps_all',len(history('Concurrent','queries'))==20)
viewer.unregister();viewer.register();viewer.unregister()
check('registration_cycle',True)
(BASE/'checks.json').write_text(json.dumps(report,indent=2))
(BASE/'latest-run.txt').write_text(str(OUT))
print(f'Stage10c history: {len(report)} assertions passed')
