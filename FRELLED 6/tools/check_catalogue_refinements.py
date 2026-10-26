"""Bounded scientific and cache checks for the second Conditions refinement."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from uuid import uuid4
import json, shutil, sqlite3, sys, time

import bpy
import numpy as np
from astropy.io import fits
from astropy.table import Table, MaskedColumn
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('cat-refine')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q, catalogue_results as r, catalogue_services as services
from viewer import catalogue_worker as worker, regions, query_import, query_markers

viewer.register();check_setup_project(); scene=bpy.context.scene; scene['frelled_viewer']=True
bpy.context.preferences.use_preferences_save=False
p=scene.frelled_catalogues; checks={}
def check(name,value):
    assert value,name
    checks[name]=True
def raises(name,call):
    try: call()
    except ValueError: checks[name]=True
    else: raise AssertionError(name)

table=Table()
table['number']=MaskedColumn([1,2,3,4,0],mask=[False,False,False,False,True])
meta={c['name']:c for c in r.columns(table)}
inclusive=dict(column='number',op='BETWEEN',value='2',upper='4')
exclusive=dict(inclusive,op='BETWEEN_EX')
check('inclusive_boundaries',np.flatnonzero(r.evaluate(table,inclusive)).tolist()==[1,2,3])
check('exclusive_boundaries',np.flatnonzero(r.evaluate(table,exclusive)).tolist()==[2])
check('fractional_integer_limits',np.flatnonzero(r.evaluate(table,dict(inclusive,value='1.5',upper='3.5'))).tolist()==[1,2])
db=sqlite3.connect(':memory:'); db.execute('CREATE TABLE rows (number INTEGER)')
db.executemany('INSERT INTO rows VALUES (?)',[(r.scalar(x),) for x in table['number']])
for name,tree in [
    ('none',dict(logic='NONE',children=[inclusive])),
    ('nested_none',dict(logic='NONE',children=[dict(logic='ANY',children=[exclusive,dict(column='number',op='UNKNOWN')])]))]:
    actual=[row[0]-1 for row in db.execute('SELECT rowid FROM rows WHERE '+r.compile_condition(tree,meta))]
    check(name+'_remote_local_agreement',actual==np.flatnonzero(r.evaluate(table,tree)).tolist())
for kind in ('REDSHIFT','OPTICAL','RADIO','RELATIVISTIC'):
    mapping=dict(spectral_kind=kind,spectral_unit='m/s')
    check(kind+'_roundtrip',abs(r.spectral_redshift(r.spectral_value(.01,mapping),mapping)-.01)<1e-12)
check('description_cleanup',r.column_description('? W50')==('W50',True,False))
check('note_cleanup',r.column_description('(n) W50')==('W50',False,True))
check('ordinary_description_preserved',r.column_description('Name of galaxy')==('Name of galaxy',False,False))

w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','VOPT']; w.wcs.cunit=['deg','deg','m/s']
w.wcs.crval=[10.,20.,1e6]; w.wcs.crpix=[5.5,5.5,1]; w.wcs.cdelt=[-1/3600,1/3600,1e5]
header=w.to_header(); header['RESTFRQ']=1.420405751e9
path=OUT/'small.fits'; fits.writeto(path,np.zeros((10,10,10),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path)
owner=regions.create(bpy.context,'Refinement_001','CUBOID',(5,5,5),np.diag([10,10,10]))
cols=[dict(name='ra',datatype='double',unit='deg'),dict(name='dec',datatype='double',unit='deg'),
      dict(name='name',datatype='char'),dict(name='velocity',datatype='double',unit='km/s')]
q.set_columns(p,cols,retrieve=[c['name'] for c in cols],display=[c['name'] for c in cols])
q.set_mapping(p,dict(ra='ra',dec='dec',name='name',spectral='velocity',spectral_kind='OPTICAL',spectral_unit='km/s'))
p.provider='GAIA'; p.table_name='fixture'; p.preset='CUSTOM'; p.schema_key='GAIA|fixture'
q.ensure_region_filter(bpy.context)
check('spectral_preset_created',len(p.rules)==1 and p.rules[0].op=='BETWEEN' and p.rules[0].stage=='PRE')
check('spectral_limits_correct',np.allclose([float(p.rules[0].value),float(p.rules[0].upper)],[950,1950]))
check('spectral_limits_display_two_decimals',p.rules[0].value=='950.00' and p.rules[0].upper=='1950.00')
entries,source=q.fields(bpy.context); spec=q.specification(bpy.context)
second=dict(entries[0][2],redshift_range=[.02,.03])
resolved=r.resolve_region_rules(q.rules(p),q.mapping(p),second)[0]
check('per_region_limits',np.allclose([float(resolved['value']),float(resolved['upper'])],[.02*r.C_KMS,.03*r.C_KMS]))
check('full_precision_spectral_limits',resolved['value']!=format(.02*r.C_KMS,'.2f') and float(resolved['value'])==.02*r.C_KMS)
p.rules[0].value='1000'; q.ensure_region_filter(bpy.context)
check('edited_preset_preserved',p.rules[0].value=='1000')
p.rules[0].value=json.loads(p.rules[0].auto_values)[2]

catalogue=Table(dict(ra=[10.]*65,dec=[20.]*65,name=['NGC '+str(i) for i in range(65)]))
catalogue['velocity']=MaskedColumn(np.linspace(900,2100,65),mask=[False]*64+[True])
catalogue['ra'].unit='deg'; catalogue['dec'].unit='deg'; catalogue['velocity'].unit='km/s'
filtered=catalogue[r.evaluate(catalogue,r.rule_tree(r.resolve_region_rules(q.rules(p),q.mapping(p),entries[0][2]),'PRE'))]
original_fetch=services.fetch
def fetch(provider,sql,path,*args,**kwargs):
    r.save_table(filtered,path); return filtered
services.fetch=fetch
directory=OUT/('download-'+uuid4().hex); directory.mkdir()
request=dict(action='DOWNLOAD',spec=spec,source=source,entries=[dict(name=owner.name,bounds=entries[0][1],field=entries[0][2])])
try: answer=worker.download(directory,request)
finally: services.fetch=original_fetch
job=dict(scene=scene,request=request,entries=entries,refresh=True)
class CompletedProcess:
    def poll(self): return 0
job.update(directory=directory,process=CompletedProcess(),tree=None,log=None)
r.write_json(directory/'result.json',answer)
q.active=job; q.poll()
check('download_requests_preview',job.get('refresh_after'))
check('download_starts_preview_worker',q.active is not None and q.active['request']['action']=='EVALUATE')
check('query_progress_uses_two_requested_lines',p.status=='Query in progress, please wait...\nQuery will continue in the background if this window is closed.')
deadline=time.monotonic()+30
while q.active and time.monotonic()<deadline:
    time.sleep(.1); q.poll()
check('download_preview_worker_completed',q.active is None and bool(p.sessions[0].view))
check('same_query_reuses_cache',q.cached_downloads(p,q.specification(bpy.context),entries,source)==[0])
post=q.add_rule(p,column='velocity',op='GT',value='1000')
check('post_change_reuses_cache',q.cached_downloads(p,q.specification(bpy.context),entries,source)==[0])
post.stage='PRE'
check('pre_change_requires_download',not q.cached_downloads(p,q.specification(bpy.context),entries,source))
post.stage='POST'
changed=[(owner,entries[0][1],dict(entries[0][2],ra=11.))]
check('field_change_requires_download',not q.cached_downloads(p,q.specification(bpy.context),changed,source))

evaluation=q.evaluation_request(bpy.context); evaluated=worker.evaluate(OUT,evaluation)
q.complete(dict(scene=scene,request=evaluation,apply=False),evaluated)
session=p.sessions[0]
started=time.perf_counter()
bpy.ops.frelled.catalogue_action(action='NEXT')
check('page_reads_evaluated_view',q.active is None and json.loads(session.preview_json)['page']==1)
row=json.loads(session.preview_json)['rows'][0]['index']
bpy.ops.frelled.catalogue_action(action='DETAIL',index=row)
check('detail_reads_cached_table',q.active is None and json.loads(session.preview_json)['detail']['name']==filtered['name'][row])
first_seconds=time.perf_counter()-started
started=time.perf_counter()
for _ in range(10): q.browse_cached(p,session)
repeat_seconds=(time.perf_counter()-started)/10
check('browse_cache_is_warm',len(q._PREVIEW_CACHE)==1)

p.sort_column='velocity'; p.descending=True
check('sort_updates_offline_preview',q.active is None and json.loads(session.preview_json)['rows'][0]['index']==len(filtered)-1)
p.sort_direction='ASC'
check('direction_toggle_updates_preview',not p.descending and json.loads(session.preview_json)['rows'][0]['index']==int(np.flatnonzero(filtered['velocity']>1000)[0]))
p.result_page_display=9999
check('page_upper_limit_is_available_pages',p.result_page_display==json.loads(session.preview_json)['pages'])
p.result_page_display=1
check('page_slider_updates_without_worker',q.active is None and json.loads(session.preview_json)['page']==0)
col=next(c for c in p.columns if c.name=='name'); col.display=False
check('catalogue_display_updates_preview','name' not in json.loads(session.preview_json)['columns'] and q.active is None)
col.display=True
check('sort_dropdown_uses_table_column_order',[item[0] for item in q.sort_items(p,bpy.context)][1:]==filtered.colnames)
check('preview_controls_do_not_change_html_sort',q.session_settings(p)['sort']=='' and not q.session_settings(p)['descending'])
p.sort_column=''; p.descending=False
masked=Table(dict(value=MaskedColumn([2,1,2,0],mask=[False,False,False,True])))
check('descending_sort_stable_and_null_last',r.sorted_indices(masked,[0,1,2,3],'value',True)==[0,2,1,3])
ops=list(p.rules[0].bl_rna.properties['op'].enum_items)
check('between_choices_adjacent',next(i for i,item in enumerate(ops) if item.identifier=='BETWEEN_EX')==next(i for i,item in enumerate(ops) if item.identifier=='BETWEEN')+1)
check('existing_operator_numbers_preserved',next(item.value for item in ops if item.identifier=='IN')==7 and next(item.value for item in ops if item.identifier=='BETWEEN_EX')==12)

launch=q.launch; captured=[]
q.launch=lambda context,request,*args,**kwargs:captured.append(request['action'])
try:
    bpy.ops.frelled.catalogue_action(action='UPDATE')
    check('update_only_evaluates_unchanged_download',captured==['EVALUATE'])
    post.stage='PRE'; bpy.ops.frelled.catalogue_action(action='UPDATE')
    check('update_downloads_changed_remote_filters',captured[-1]=='DOWNLOAD')
finally: q.launch=launch
post.stage='POST'; session.is_cursor=True
raises('cursor_advanced_commit_blocked',lambda:q.staged_apply(scene,evaluation,evaluated))
try: bpy.ops.frelled.catalogue_action(action='APPLY')
except RuntimeError as exc: check('cursor_apply_action_blocked','Cursor queries cannot create markers' in str(exc) and q.active is None)
else: raise AssertionError('Cursor marker action was accepted')
raises('cursor_basic_start_blocked',lambda:query_import.start(bpy.context,[(None,None,{})],{}))
raises('cursor_basic_commit_blocked',lambda:query_markers.commit(scene,[(None,None,{})],[[]],{}))
session.is_cursor=False
q.staged_apply(scene,evaluation,evaluated)
check('region_markers_still_apply',any(query_markers.collections(scene)))

# Proximity hiding concerns markers only, using major/redshift/random preference.
companions=[dict(row_key=str(i),catalogue_id=str(i),ra=ra,dec=0.,redshift=.001,
                name=name,aliases='',brightness=None,brightness_key='')
    for i,(ra,name) in enumerate([(0.,'NGC 1'),(.0001,'IC 2'),(.0002,'minor companion'),(1.,'minor isolated'),(1.0001,'minor second')])]
hidden=r.suppress(companions,5,20,preferred=True)
check('major_identifier_preferred',len({'0','1'}-hidden.keys())==1 and '2' in hidden)
check('non_major_companions_also_hidden',len({'3','4'}&hidden.keys())==1)
check('random_ties_repeatably_chosen',hidden==r.suppress(companions,5,20,preferred=True))
measured=[dict(companions[3],redshift=.001),dict(companions[4],redshift=None)]
check('measured_redshift_preferred',set(r.suppress(measured,5,20,preferred=True))=={'4'})

post.value='900'; p.suppress_nearby=True; p.show_hidden=True
request=q.evaluation_request(bpy.context,html=True)
check('single_hiding_control_ignores_old_reveal',request['suppression']['show_hidden'] is False and request['suppression']['preference']=='MAJOR_REDSHIFT_RANDOM')
# Every fixture row is a major object. A changed name gives one nearby companion.
table_path=Path(session.manifest).with_name('table.vot')
saved=r.load_table(table_path)[:2]; saved['name'][0]='NGC 1'; saved['name'][1]='minor'; r.save_table(saved,table_path)
answer=worker.evaluate(OUT,request); report=answer['reports'][0]
view=q.read_json(Path(report['view']))
q.complete(dict(scene=scene,request=request,apply=False),answer)
check('suppressed_marker_retains_preview_row',report['suppressed']==1 and len(view['table_visible'])==report['matched'] and any(row['index']==1 for row in report['preview']['rows']))
check('suppressed_marker_not_created',not any(row['row_index']==1 for row in report['marker_rows']))
html_path=Path(report['html']); html=html_path.read_text(encoding='utf-8')
check('html_has_no_proximity_hide_checkbox','id="hidden"' not in html and "byId('hidden')" not in html)
check('html_exports_all_matching_rows',len(r.load_table(html_path.parent/'filtered.vot'))==report['matched'])
q.staged_apply(scene,request,answer)
check('apply_hides_only_companion_marker',not any(ob.get('frelled_query_name')=='minor' for coll in query_markers.collections(scene) for ob in coll.objects if ob.get('frelled_query_marker')))
p.suppress_nearby=False
request=q.evaluation_request(bpy.context); answer=worker.evaluate(OUT,request)
q.staged_apply(scene,request,answer)
check('unchecking_hiding_restores_companion',answer['reports'][0]['suppressed']==0 and any(ob.get('frelled_query_name')=='minor' for coll in query_markers.collections(scene) for ob in coll.objects if ob.get('frelled_query_marker')))

p.rules.clear(); p.region_filter_key=''; q.ensure_region_filter(bpy.context)
bpy.ops.frelled.catalogue_action(action='REMOVE_RULE',index=0); q.ensure_region_filter(bpy.context)
check('deleted_preset_stays_deleted',not p.rules and not p.region_filter_note)

manifest=q.read_json(Path(session.manifest)); manifest['table']='Basic query retained objects'
manifest['adql']='Basic paged query. See the saved request.json and provider settings.'
r.write_json(Path(session.manifest),manifest)
q.load_session(p,session); p.rules.clear(); p.region_filter_key=''; q.ensure_region_filter(bpy.context)
check('basic_cache_preset_applies_locally',p.rules[0].stage=='POST')
captured=[]; q.launch=lambda context,request,*args,**kwargs:captured.append(request['action'])
try:
    bpy.ops.frelled.catalogue_action(action='UPDATE')
    check('basic_cache_update_is_local',captured==['EVALUATE'])
    p.rules[0].stage='PRE'
    try: bpy.ops.frelled.catalogue_action(action='UPDATE')
    except RuntimeError as exc: check('basic_cache_rejects_remote_builder','retained from a basic query' in str(exc))
    else: raise AssertionError('Basic cache attempted a remote table query')
finally: q.launch=launch

# Selecting a different completed result restores its cache automatically.
new_folder=OUT/'second-result'; new_folder.mkdir(exist_ok=True)
new_manifest=dict(manifest,id='second-result')
r.write_json(new_folder/'manifest.json',new_manifest); shutil.copyfile(table_path,new_folder/'table.vot')
second=q.add_session(scene,dict(id='second-result',manifest=str(new_folder/'manifest.json')),owner)
p.session_index=len(p.sessions)-1
check('selecting_result_automatically_loads_settings',p.loaded_id==second.result_id and p.table_name==new_manifest['table'])
check('unevaluated_cache_automatically_gets_offline_preview',q.active is not None and q.active['request']['action']=='EVALUATE')
deadline=time.monotonic()+30
while q.active and time.monotonic()<deadline:
    time.sleep(.1); q.poll()
check('automatic_selected_preview_finishes',q.active is None and bool(second.view))
p.session_index=0
check('switching_back_restores_cached_preview',p.loaded_id==session.result_id and q.active is None)

report=dict(checks=checks,count=len(checks),first_page_and_detail_seconds=first_seconds,warm_browse_seconds=repeat_seconds)
(OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('CATALOGUE_REFINEMENTS',len(checks),'checks passed',report['warm_browse_seconds'],flush=True)
