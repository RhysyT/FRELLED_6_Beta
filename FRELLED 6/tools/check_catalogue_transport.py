"""Deterministic TAP lifecycle, trusted URLs and expert joined-output checks."""
from regression_paths import work as check_work
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs,urlparse
import json,sys,types
from astropy.table import Table
import numpy as np
ROOT=Path(__file__).resolve().parents[1];package=types.ModuleType('viewer');package.__path__=[str(ROOT/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s,catalogue_results as r,catalogue_worker as w
OUT=check_work('viewer-checks/advanced-catalogues/transport');OUT.mkdir(parents=True,exist_ok=True)
checks={}
def check(name,value):assert value,name;checks[name]=True
def raises(name,call):
    try:call()
    except (ValueError,HTTPError):checks[name]=True
    else:raise AssertionError(name)
check('ned_default_https_port',s.canonical_job('https://ned.ipac.caltech.edu:443/tap/async/123','NED')==s.service('NED')['base']+'/async/123')
check('trusted_simbad_alias',s.canonical_job('http://simbad.u-strasbg.fr/simbad/sim-tap/async/123','SIMBAD')==s.service('SIMBAD')['base']+'/async/123')
for i,url in enumerate(['https://evil.example/tap/async/1','https://ned.ipac.caltech.edu/tap/async/1/phase','https://ned.ipac.caltech.edu:444/tap/async/1','https://user@ned.ipac.caltech.edu/tap/async/1','https://ned.ipac.caltech.edu/tap/async/../1','https://ned.ipac.caltech.edu/tap/async/1?x=1']):check('reject_untrusted_job_'+str(i),s.canonical_job(url,'NED') is None)
for provider in s.SERVICES:
    job=s.service(provider)['base']+'/async/fixture';calls=[];phases=iter([b'PENDING',b'EXECUTING',b'COMPLETED']);state=[]
    def mutation(url,data=None,method=None,**kw):calls.append((url,data,method));return b'',job
    def request(url,**kw):return (next(phases) if url.endswith('/phase') else b'VOTABLE',url)
    with patch.object(s,'uws_mutation',mutation),patch.object(s.query_transport,'request',request),patch.object(s.time,'sleep',lambda _:None),patch.object(s.simbad_service,'select',return_value='https://simbad.cds.unistra.fr'):
        body=s.asynchronous(provider,dict(QUERY='SELECT TOP 1 x FROM t'),job_state=lambda v:state.append(v))
    check(provider+'_completed',body==b'VOTABLE' and state[0]['url']==job and state[-1] is None)
    check(provider+'_one_submission',sum(c[0].endswith('/async') for c in calls)==1)
    check(provider+'_starts_pending',any(c[0].endswith('/phase') and c[1]==b'PHASE=RUN' for c in calls))
    check(provider+'_cleanup',calls[-1][0]==job)
    params=parse_qs(calls[0][1].decode());check(provider+'_native_submit_parameters',('PHASE' in params)==(provider!='IRSA'))
job=s.service('GAIA')['base']+'/async/failure';state=[]
with patch.object(s,'uws_mutation',return_value=(b'',job)),patch.object(s.query_transport,'request',side_effect=[(b'ERROR',job),(b'<message>bad query</message>',job)]):
    raises('uws_error_reported',lambda:s.asynchronous('GAIA',{},job_state=lambda v:state.append(v)))
check('error_still_cleanup',state[-1] is None)
with patch.object(s,'uws_mutation',side_effect=HTTPError('url',504,'gateway',{},None)) as submit:
    raises('ambiguous_submission_not_retried',lambda:s.asynchronous('IRSA',{}))
    check('single_failed_mutation',submit.call_count==1)
with patch.object(s,'uws_mutation',return_value=(b'',job)),patch.object(s.time,'monotonic',side_effect=[0,721]):raises('bounded_uws_timeout',lambda:s.asynchronous('GAIA',{}))
with patch.object(s,'uws_mutation',side_effect=HTTPError(job,404,'gone',{},None)),patch.object(s.query_transport,'request',side_effect=HTTPError(job,404,'gone',{},None)):
    s.cleanup(job,'GAIA');check('cleanup_confirms_absent_job',True)
with patch.object(s,'uws_mutation',side_effect=HTTPError(job,500,'error',{},None)),patch.object(s.query_transport,'request',return_value=(b'EXECUTING',job)):
    raises('cleanup_failure_retains_state',lambda:s.cleanup(job,'GAIA'))
# A 303 is exposed directly, rather than following a remote job-list page.
class Opener:
    def open(self,req,timeout):raise HTTPError(req.full_url,303,'See Other',{'Location':'/tap/async/job'},None)
with patch.object(s,'build_opener',return_value=Opener()) as opener:
    body,url=s.uws_mutation('https://ned.ipac.caltech.edu/tap/async',data=b'QUERY=select')
    check('uws_303_not_followed',body==b'' and url.endswith('/tap/async/job'))
    check('redirect_handler_refuses_replay',opener.call_args.args[0].redirect_request(None,None,303,'',{},url) is None)
# Arbitrary joined ADQL and aliases must reach the provider unchanged.
adql='SELECT a.source_id AS id, a.ra AS longitude, a.dec AS latitude, a.designation AS label FROM gaiadr3.gaia_source AS a JOIN gaiadr3.gaia_source AS b ON a.source_id=b.source_id WHERE a.source_id=1'
table=Table(dict(id=np.array([9223372036854770000],dtype='int64'),longitude=[1.],latitude=[2.],label=['source']))
received=[]
def fake_fetch(provider,sql,path,*args,**kw):received.append(sql);r.save_table(table,path);return table
from uuid import uuid4
folder=OUT/('expert-'+uuid4().hex);folder.mkdir()
spec=dict(provider='GAIA',table='expert join',expert=True,adql=adql,mapping=dict(ra='longitude',dec='latitude',name='label',id='id'),mapping_confirmed=True,row_limit=1,byte_limit=1024*1024,remote_conditions=dict(logic='ALL',children=[]),rules=[])
with patch.object(s,'fetch',fake_fetch):answer=w.download(folder,dict(spec=spec,source=None,entries=[dict(name='cursor',field=dict(ra=3.,dec=4.,radius=.01))]))
manifest=json.loads(Path(answer['datasets'][0]['manifest']).read_text(encoding='utf-8'))
check('expert_join_unchanged',received==[adql] and manifest['adql']==adql)
check('expert_aliases_automatically_mapped',manifest['mapping_confirmed'] and manifest['mapping']['ra']=='longitude')
check('joined_integer_exact',r.load_table(folder/'result-0/table.vot')['id'][0]==9223372036854770000)
check('changed_schema_drops_mappings',s.validate_mapping(dict(ra='gone',name='label'),r.columns(table))==dict(name='label'))
r.write_json(OUT/'checks.json',dict(checks=checks,count=len(checks)))
print('ADVANCED_TRANSPORT',len(checks),'checks passed')
