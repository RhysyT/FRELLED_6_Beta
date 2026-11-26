"""Offline advanced-query defaults, service waiting limits and worker propagation."""
import copy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np
from astropy.table import Table

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import (catalogue_services as s, catalogue_results as r, catalogue_queries as q,
                    catalogue_worker as w, query_transport as t, query_worker,
                    survey_sources, survey_mirrors, work_paths)

OUT=work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/advanced')
bpy.context.preferences.use_preferences_save=False
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True
from regression_paths import setup_project
setup_project()
checks={}
report=dict(passed=False,checks=checks)


def check(name,value):
    checks[name]=bool(value)
    assert value,name


def fails(name,action,fragment):
    try: action()
    except ValueError as exc: check(name,fragment in str(exc))
    else: raise AssertionError(name)


try:
    props=bpy.context.window_manager.frelled_survey_mirrors
    check('retry_default_ten',props.catalogue_retries==10)
    props.catalogue_retries=17
    check('retry_setting_persisted',survey_sources.image_repository.settings()['catalogue_wait_retries']==17)
    survey_sources.opening(10)
    check('mirror_reset_keeps_retry_limit',props.catalogue_retries==17)
    props.catalogue_retries=10

    raw=r.load_table(REPO/'docs/phase6-installation/beta-advanced-queries/simbad-metadata.vot')
    with patch.object(s,'fetch',return_value=raw):
        metadata=s.discover('SIMBAD',OUT,table_name='basic')['columns']
    mapped=s.validate_mapping(s.PRESETS['SIMBAD']['mapping'],metadata)
    check('live_simbad_scalar_mapping_preserved',mapped==s.PRESETS['SIMBAD']['mapping'])
    check('live_numeric_columns_not_arrays',not any(c['array'] for c in metadata
          if c['name'] in ('ra','dec','oid','rvz_redshift')))
    p=scene.frelled_catalogues
    p.preset='SIMBAD'
    bpy.ops.frelled.catalogue_action(action='PRESET')
    q.complete(dict(scene=scene,request=dict(action='DISCOVER',provider='SIMBAD',table='basic')),
               dict(columns=metadata))
    spec=q.specification(bpy.context)
    spec['remote_conditions']=dict(column='rvz_redshift',op='BETWEEN',value='0',upper='.02')
    field=dict(ra=23.4621,dec=30.6599,radius=.02)
    sql=s.builder(spec,field)
    check('simbad_default_builder_with_spectral_filter', 'rvz_redshift' in sql and 'BETWEEN' in sql)
    check('simbad_default_selection_has_no_arrays',not any(c.array and (c.retrieve or c.display) for c in p.columns))
    for datatype,size,expected in [('DOUBLE',-1,False),('BIGINT',1,False),('FLOAT',None,False),
                                 ('DOUBLE',' 1 ',False),('DOUBLE',2,True),('DOUBLE','*',True),
                                 ('DOUBLE','2x3',True),('VARCHAR',80,False),('DOUBLE ARRAY',-1,True)]:
        check('metadata_'+datatype+'_'+str(size),s.metadata_array(datatype,size)==expected)
    vector=dict(name='vector_flux',datatype='DOUBLE',array=True)
    condition=dict(column='vector_flux',op='KNOWN')
    fails('remote_array_error_names_column',lambda:r.compile_condition(condition,{'vector_flux':vector}),'vector_flux')
    table=Table(dict(vector_flux=np.array([[1.,2.],[3.,4.]])))
    fails('local_array_error_names_column',lambda:r.evaluate(table,condition),'vector_flux')
    arrays=copy.deepcopy(spec); arrays['columns']+= [vector,dict(name='positions',datatype='DOUBLE',array=True)]
    arrays['retrieve']+=['vector_flux','positions']
    fails('builder_lists_array_columns',lambda:s.builder(arrays,field),'positions, vector_flux')
    check('default_mapping_drops_real_array_roles',s.validate_mapping({'spectral':'vector_flux'},[vector])=={})

    for provider in s.SERVICES:
        job=s.service(provider)['base']+'/async/check'
        states=[]; statuses=[]
        with t.waiting_limit(3), patch.object(s,'uws_mutation',return_value=(b'',job)), \
             patch.object(s.simbad_service,'select',return_value=s.simbad_service.ROOTS[0]), \
             patch.object(s,'cleanup') as cleanup, patch.object(t,'request',return_value=(b'QUEUED',job)) as request, \
             patch.object(t.time,'sleep'):
            fails(provider+'_wait_limit',lambda:s.asynchronous(provider,{},status=statuses.append,job_state=states.append),'3 service checks')
        check(provider+'_poll_count',request.call_count==3)
        check(provider+'_cleanup_after_limit',cleanup.call_count==1 and states[-1] is None)
        check(provider+'_progress_has_limit','(3/3)' in statuses[-1])
        with t.waiting_limit(3), patch.object(s,'uws_mutation',return_value=(b'',job)), patch.object(s,'cleanup'), \
             patch.object(s.simbad_service,'select',return_value=s.simbad_service.ROOTS[0]), \
             patch.object(t,'request',side_effect=[(b'QUEUED',job),(b'EXECUTING',job),(b'COMPLETED',job),(b'result',job)]), \
             patch.object(t.time,'sleep'):
            check(provider+'_can_complete_last_check',s.asynchronous(provider,{})==b'result')
    job=t.NED_ASYNC+'/check'
    states=[]
    with t.waiting_limit(2),patch.object(t,'request',side_effect=[(b'',job),(b'EXECUTING',job),(b'EXECUTING',job)]) as request, \
         patch.object(t,'delete_job') as cleanup,patch.object(t.time,'sleep'):
        fails('basic_ned_wait_limit',lambda:t.async_ned({},job_state=states.append),'2 service checks')
    check('basic_ned_cleanup',cleanup.call_count==1 and states[-1] is None)
    check('waiting_context_restored',t.wait_retries()==10)

    # The real worker entry point must take the frozen user preference, and
    # NED's small automatic query must match the basic synchronous route.
    for provider,radius,expert,expected_async in [('NED',.02,False,False),('NED',1.,False,True),
                                                ('NED',.02,True,True),('SIMBAD',.02,False,True)]:
        preset=s.PRESETS[provider]
        meta=[dict(name=n,datatype='DOUBLE',array=False) for n in preset['mapping'].values()
              if n not in ('REDSHIFT',)]
        spec=dict(provider=provider,table=preset['table'],preset=provider,expert=expert,adql='SELECT ra FROM objdir',
                  mapping=preset['mapping'],columns=meta,retrieve=[],display=[],rules=[],local_dependencies=[],
                  remote_conditions=dict(logic='ALL',children=[]),row_limit=10,byte_limit=1048576)
        folder=OUT/(provider+str(radius)+str(expert));folder.mkdir()
        r.write_json(folder/'request.json',dict(action='DOWNLOAD',catalogue_retries=7,spec=spec,
                     entries=[dict(name='Region_001',field=dict(field,radius=radius))]))
        observed=[]
        def fetch(provider,adql,path,*args,**kwargs):
            observed.append((t.wait_retries(),kwargs['asynchronous_query']))
            table=Table(dict(ra=[23.46],dec=[30.66]));r.save_table(table,path)
            return table
        with patch.object(s,'fetch',side_effect=fetch):w.main(folder)
        check('worker_'+folder.name,observed==[(7,expected_async)] and (folder/'result.json').is_file())
    folder=OUT/'basic';folder.mkdir()
    r.write_json(folder/'request.json',dict(source=['fixture'],settings={},providers=['NED'],catalogue_retries=4,
                 entries=[dict(name='Region_001',field=field)]))
    observed=[]
    def basic_fetch(*args,**kwargs):observed.append(t.wait_retries());return []
    with patch.object(query_worker.survey_science,'celestial',return_value=(None,None)), \
         patch.object(query_worker.query_catalog,'fetch',side_effect=basic_fetch):query_worker.main(folder)
    check('basic_worker_frozen_limit',observed==[4])
    check('worker_context_restored',t.wait_retries()==10)
    viewer.unregister();viewer.register()
    check('registration_cycle_preserves_retry_setting',bpy.context.window_manager.frelled_survey_mirrors.catalogue_retries==10)
    report['passed']=True
finally:
    (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('ADVANCED_QUERIES',len(checks),'checks passed',flush=True)
