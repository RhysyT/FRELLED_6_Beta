"""Bounded catalogue worker, marker transactions and saved-scene checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json,sys,time
import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.table import Table,MaskedColumn
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('cat-blender');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import catalogue_queries as q,catalogue_results as r,catalogue_worker as worker,query_markers as markers
from viewer import navigation,query_import,regions,region_axes
checks={}
def check(name,value):
    assert value,name
    checks[name]=True
def raises(name,call):
    try: call()
    except (ValueError,KeyError,OSError): checks[name]=True
    else: raise AssertionError(name)
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True
p=scene.frelled_catalogues
check('registered_native_dialog',hasattr(bpy.types,'FRELLED_OT_catalogue_dialog'))
check('advanced_sidebar_panel_removed',not hasattr(bpy.types,'FRELLED_PT_catalogues'))
check('default_budgets',p.row_limit==100000 and p.byte_limit_mb==128)
check('default_thresholds',p.angular_threshold==5 and p.speed_threshold==20)
q.set_columns(p,[dict(name='col'+str(i),datatype='double') for i in range(10)])
check('default_display_columns_retrieved',all(c.retrieve for c in p.columns if c.display) and sum(c.display for c in p.columns)==6)
p.columns[0].retrieve=False
check('disabling_retrieval_disables_display',not p.columns[0].display)
p.columns[7].display=True
check('enabling_display_enables_retrieval',p.columns[7].retrieve)
p.column_search='col0';p.display_all=True
check('all_display_includes_search_hidden_columns',all(c.display and c.retrieve for c in p.columns))
p.retrieve_all=False
check('all_retrieval_off_clears_display',not any(c.retrieve or c.display for c in p.columns))
p.retrieve_all=True;p.display_all=False
check('all_display_off_retains_retrieval',all(c.retrieve and not c.display for c in p.columns))
p.column_search=''
p.ra_unit_choice='hourangle';p.dec_unit_choice='rad';p.spectral_unit_choice='m/s';p.spectral_frame_choice='heliocentric'
check('dropdowns_set_mapping_values',q.mapping(p)['ra_unit']=='hourangle' and p.map_dec_unit=='rad' and p.map_spectral_unit=='m/s' and p.map_spectral_frame=='heliocentric')
p.ra_unit_choice='CUSTOM';p.map_ra_unit='mas'
check('custom_unit_preserved',p.ra_unit_choice=='CUSTOM' and q.mapping(p)['ra_unit']=='mas')
q.set_mapping(p,dict(ra_unit='deg',spectral_unit='km/s',spectral_frame='barycentric'))
check('loaded_mapping_sets_dropdowns',p.ra_unit_choice=='deg' and p.spectral_unit_choice=='km/s' and p.spectral_frame_choice=='barycentric')
q.set_mapping(p,dict(spectral_frame='Local Group'))
check('custom_reference_frame_preserved',p.spectral_frame_choice=='CUSTOM' and p.map_spectral_frame=='Local Group')
p.column_page_display=2
q.set_columns(p,[dict(name='short'+str(i),datatype='double') for i in range(3)],display=[])
check('explicit_empty_display_and_new_page_reset',not any(c.display for c in p.columns) and p.column_page_display==1)
w=WCS(naxis=3);w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ'];w.wcs.cunit=['deg','deg','Hz']
w.wcs.crval=[0.,0.,1.42e9];w.wcs.crpix=[20.5,16.5,1];w.wcs.cdelt=[-1/3600,1/3600,1e5]
header=w.to_header();header['RESTFRQ']=1.42e9;path=OUT/'small.fits'
fits.writeto(path,np.zeros((3,32,40),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path);scene.cursor.location=navigation.to_world(scene,[20,16,1])
stat=path.stat();source=[str(path),stat.st_size,stat.st_mtime_ns]
owner=regions.create(bpy.context,'CatalogueCheck_001','CUBOID',(20,1.5,16),np.diag([40,3,32]))
bounds=region_axes.bounds(scene,owner)
field=dict(ra=0.,dec=0.,radius=.02,width=.02,height=.02,sky_rectangle=True)
table=Table(dict(name=['survey','NGC 1','other'],ra=[.0002,0.,.005],dec=[0.,0.,0.],id=np.array([9223372036854770000,9223372036854770001,9223372036854770002],dtype='int64'),mag=[12.,14.,18.]))
table['z']=MaskedColumn([0.,0.,0.],mask=[False,False,True])
table['ra'].unit='deg';table['dec'].unit='deg'
mapping=dict(ra='ra',dec='dec',name='name',id='id',spectral='z',spectral_kind='REDSHIFT',brightness='mag',brightness_kind='MAGNITUDE',brightness_key='test B magnitude')
manifest=dict(version=1,id='fixture',provider='GAIA',table='fixture',mapping=mapping,mapping_confirmed=True,columns=r.columns(table),
    source=source.copy(),owner=owner.name,field=field,bounds=bounds,count=3,rules=[],complete=True,adql='SELECT * FROM fixture',remote_conditions=dict(logic='ALL',children=[]))
folder=OUT/'fixture';folder.mkdir(exist_ok=True);r.save_table(table,folder/'table.vot');r.write_json(folder/'manifest.json',manifest)
session=q.add_session(scene,dict(id='fixture',manifest=str(folder/'manifest.json')),owner)
q.load_session(p,session);check('loaded_cached_schema',len(p.columns)==6 and q.session_settings(p)['mapping_confirmed'])
check('decimal_download_limit',q.specification(bpy.context)['byte_limit']==128000000)
p.column_page=100
check('column_page_clamped',p.column_page==0 and p.column_page_display==1)
p.column_page_display=100
check('display_page_clamped',p.column_page==0 and p.column_page_display==1)
rule=q.add_rule(p,column='mag',op='LE',value='15')
check('condition_saved_outside_dialog',len(p.rules)==1 and p.rules[0].value=='15')
def run(action):
    bpy.ops.frelled.catalogue_action(action=action)
    deadline=time.monotonic()+30
    while q.active and time.monotonic()<deadline: time.sleep(.05);q.poll()
    assert q.active is None,'Worker deadline'
    assert 'not updated' not in p.status,p.status
run('PREVIEW')
check('local_worker_preview',session.matched==2 and session.visible==2)
check('preview_integer_exact',json.loads(session.preview_json)['rows'][1]['values'][3]==9223372036854770001)
run('APPLY')
check('two_markers_applied',sum(bool(o.get('frelled_query_marker')) for c in markers.collections(scene) for o in c.objects)==2)
old=list(markers.collections(scene))
p.suppress_nearby=True;run('PREVIEW')
check('suppression_major_preference',session.suppressed==1 and session.visible==1)
check('preview_does_not_change_markers',markers.collections(scene)==old)
run('APPLY')
check('suppressed_row_unmaterialized',len([o for c in markers.collections(scene) for o in c.objects if o.get('frelled_query_marker')])==1)
p.suppress_nearby=False;run('APPLY')
check('reveal_without_query',len([o for c in markers.collections(scene) for o in c.objects if o.get('frelled_query_marker')])==2)
check('reveal_respects_post_filter',session.visible==2 and all(o.get('frelled_query_name')!='other' for c in markers.collections(scene) for o in c.objects if o.get('frelled_query_marker')))
# HTML is evaluated through the same worker but keep this test from opening a browser.
request=q.evaluation_request(bpy.context,html=True);htmlout=OUT/'htmljob';htmlout.mkdir(exist_ok=True)
answer=worker.evaluate(htmlout,request)
report=answer['reports'][0]
check('html_same_row_identity',r.load_table(Path(report['html']).parent/'filtered.vot')['id'].tolist()==[9223372036854770000,9223372036854770001])
# Change the original FITS identity: apply must retain prior scene batches.
prior=markers.collections(scene);manifest['source'][2]-=1;r.write_json(folder/'manifest.json',manifest)
raises('source_change_rollback',lambda:q.staged_apply(scene,request,answer))
check('source_failure_preserves_batches',markers.collections(scene)==prior)
manifest['source']=source.copy();manifest['source'][2]=path.stat().st_mtime_ns;r.write_json(folder/'manifest.json',manifest)
# Inject an over-limit selection without instantiating a large object population.
overflow=json.loads(json.dumps(answer));overflow['reports'][0]['visible']=1001
raises('marker_allowance_before_build',lambda:q.staged_apply(scene,request,overflow))
check('allowance_preserves_batches',markers.collections(scene)==prior)
# Missing coordinate mappings still allow table review but prevent marker import.
p.map_ra='';run('PREVIEW')
check('table_without_coordinate_mapping',session.visible==2)
request=q.evaluation_request(bpy.context);answer=worker.evaluate(htmlout,request)
raises('missing_coordinate_mapping_rejected',lambda:q.staged_apply(scene,request,answer))
p.map_ra='ra'
# No manual confirmation flag is needed, including cached custom/expert outputs.
request=q.evaluation_request(bpy.context);request['sessions'][0]['settings']['mapping_confirmed']=False
answer=worker.evaluate(htmlout,request)
check('coordinate_mapping_needs_no_confirmation',answer['reports'][0]['mapping_confirmed'] and len(answer['reports'][0]['marker_rows'])==2)
# Inject failure while building replacements. Old objects must survive.
request=q.evaluation_request(bpy.context);answer=worker.evaluate(htmlout,request)
original=markers.build
def broken(*a,**kw): raise ValueError('injected build failure')
markers.build=broken
try: raises('build_failure_rollback',lambda:q.staged_apply(scene,request,answer))
finally: markers.build=original
check('build_failure_preserves_batches',markers.collections(scene)==prior)
# Cancellation retains complete cached results.
q.launch(bpy.context,dict(action='DISCOVER',provider='GAIA',table='gaiadr3.gaia_source'))
q.cancel();check('cancel_retains_sessions',len(p.sessions)==1 and q.active is None)
# Basic batches enter the same cache without changing their provider provenance.
rows=[[dict(provider='NED',name='NED source',ra=.004,dec=0.,redshift=None,object_type='G',catalogue_id=123)]]
directory=OUT/'basic';directory.mkdir(exist_ok=True)
job=dict(entries=[(owner,bounds,field)],directory=directory,request=dict(source=source,providers=['NED'],settings={}))
records=q.basic_cache(job,rows);markers.commit(scene,job['entries'],rows,dict(marker='CIRCLE',marker_size=3,text_size=2,colour=[1,1,0],label_position='RIGHT'))
q.add_session(scene,records[0],owner)
check('basic_cache_participates',len(p.sessions)==2 and any(c.get('frelled_catalogue_session')==records[0]['id'] for c in markers.collections(scene)))
# A large unapplied cache must not block importing another selected result.
large=Table(dict(name=['cached '+str(i) for i in range(1001)],ra=np.zeros(1001),dec=np.zeros(1001)))
large_folder=OUT/'large-unapplied';large_folder.mkdir(exist_ok=True)
r.save_table(large,large_folder/'table.vot')
large_manifest=dict(manifest,id='large-unapplied',count=1001,columns=r.columns(large),mapping=dict(ra='ra',dec='dec',name='name'))
r.write_json(large_folder/'manifest.json',large_manifest)
large_session=q.add_session(scene,dict(id='large-unapplied',manifest=str(large_folder/'manifest.json')),owner)
request=q.evaluation_request(bpy.context)
check('unapplied_large_cache_not_participating',not large_session.participate and all(s['id']!='large-unapplied' for s in request['sessions']))
run('APPLY');check('small_selection_with_large_cache_applies',p.sessions[0].visible==2)
prior=markers.collections(scene);large_session.participate=True
request=q.evaluation_request(bpy.context);answer=worker.evaluate(htmlout,request)
raises('opted_in_large_cache_hits_allowance',lambda:q.staged_apply(scene,request,answer))
check('opt_in_allowance_preserves_markers',markers.collections(scene)==prior)
# Explicitly excluded saved batches preserve their suppression flags and style.
p.sessions[1].participate=False
basic_batch=next(c for c in prior if c.get('frelled_catalogue_session')==records[0]['id'])
basic_marker=next(ob for ob in basic_batch.objects if ob.get('frelled_query_marker'))
basic_marker['frelled_query_suppressed']=True;basic_batch['frelled_query_colour']=[.2,.3,.4]
large_session.participate=False;p.sessions.remove(len(p.sessions)-1)
orphan=p.sessions.add();orphan.result_id='deleted-owner';orphan.is_cursor=False;orphan.participate=True;orphan.manifest=str(large_folder/'manifest.json')
check('deleted_owner_does_not_join_selected_region',all(s['id']!='deleted-owner' for s in q.evaluation_request(bpy.context)['sessions']))
p.sessions.remove(len(p.sessions)-1)
run('APPLY')
check('excluded_batch_preserved',basic_batch in markers.collections(scene) and basic_marker['frelled_query_suppressed'] and np.allclose(basic_batch['frelled_query_colour'],[.2,.3,.4]))
p.sessions[1].participate=True
# Reopen uses the saved references and condition state without network requests.
run('PREVIEW')
blend=OUT/'saved.blend';check_save(filepath=str(blend));bpy.ops.wm.open_mainfile(filepath=str(blend))
p=bpy.context.scene.frelled_catalogues
check('saved_sessions',len(p.sessions)==2)
check('saved_conditions',p.rules[0].value=='15')
check('saved_result_references',Path(p.sessions[0].manifest).is_file())
check('saved_objects_selectable',all(not o.hide_select for c in markers.collections(bpy.context.scene) for o in c.objects if o.get('frelled_query_marker')))
# Removing a cache table reports unavailable filtering without deleting markers.
session=p.sessions[0];cache=Path(session.manifest).with_name('table.vot');temporary=cache.with_suffix('.held');cache.rename(temporary)
try:
    raises('missing_cache_reported',lambda:q.load_session(p,session))
    p.session_index=1;q.load_session(p,p.sessions[1])
    request=q.evaluation_request(bpy.context)
    check('missing_other_cache_still_filterable',len(request['sessions'])==1)
    check('missing_cache_markers_participate_as_existing',bool(request['existing']))
finally: temporary.rename(cache)
check('missing_cache_keeps_markers',bool(markers.collections(bpy.context.scene)))
viewer.unregister();viewer.register()
check('unregister_reregister',hasattr(bpy.context.scene,'frelled_catalogues'))
p=bpy.context.scene.frelled_catalogues
item=p.tables.add();item.name='J/ApJ/861/49/table2';item.provider='VIZIER'
started=[];original_launch=q.launch
q.launch=lambda context,request,entries=None,apply=False: started.append(request)
before_columns=[c.name for c in p.columns];before_rules=q.rules(p)
try:
    bpy.ops.frelled.catalogue_action(action='CHOOSE',index=0)
    check('radio_only_selects_table',not started and [c.name for c in p.columns]==before_columns and q.rules(p)==before_rules)
    bpy.ops.frelled.catalogue_action(action='COLUMNS')
finally: q.launch=original_launch
check('radio_selects_one_table',p.table_name==item.name and p.provider=='VIZIER' and p.preset=='CUSTOM')
check('explicit_load_fetches_selected_columns',len(started)==1 and started[0]['table']==item.name)
from viewer import catalogue_help
help_pages=[];original_open=catalogue_help.open_help
catalogue_help.open_help=lambda context,page: help_pages.append(page)
try:
    for tab in ('CATALOGUE','CONDITIONS','RESULTS'):
        p.tab=tab;bpy.ops.frelled.catalogue_action(action='HELP')
finally: catalogue_help.open_help=original_open
check('tab_native_help_routes',help_pages==['CATALOGUE','CONDITIONS','RESULTS'])
(OUT/'checks.json').write_text(json.dumps(checks,indent=2))
print('ADVANCED_BLENDER',len(checks),'checks passed')

