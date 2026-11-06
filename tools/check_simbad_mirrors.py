"""Deterministic resolver/mirror/pinning checks and bounded optional live checks."""
import importlib
import json
import os
from pathlib import Path
import sys
import threading
import time
import types
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer']=package
from viewer import simbad_service as s, resolve_source as resolver, query_transport as transport
from viewer import catalogue_services as services, query_catalog, query_links
from viewer import work_paths
BASE=Path(os.environ['FRELLED_CHECK_DIR']) if os.environ.get('FRELLED_CHECK_DIR') else work_paths.job('simbad-checks')
BASE.mkdir(parents=True,exist_ok=True)
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def raises(name,callback,text=None):
    try: callback()
    except Exception as exc:
        check(name,text is None or text in str(exc));return exc
    raise AssertionError(name)
class Reply:
    def __init__(self,text):self.body=text.encode()
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,size):return self.body[:size]

if '--live' in sys.argv:
    live=[]
    for name in ('M33','M101','VCC2000','M31'):
        start=time.monotonic(); answer=resolver.resolve(name)
        check(name+' live sky and spectral lookup',answer['redshift'] is not None and answer['provider'].startswith('SIMBAD '))
        check(name+' bounded response',time.monotonic()-start<12)
        live.append(dict(name=name,seconds=round(time.monotonic()-start,2),result=answer))
    statuses=[]
    field=dict(ra=23.4620690622,dec=30.660175112,radius=.0005)
    rows=query_catalog.fetch('SIMBAD',field,dict(types=[],redshifts_only=True),status=statuses.append)
    check('Live basic marker import uses mirror',bool(rows) and all(r.get('simbad_root') in s.ROOTS for r in rows))
    from urllib.request import Request,urlopen
    for filtered in (False,True):
        link=query_links.links(dict(field,width=.001,height=.001),dict(ned=False,simbad=True,images=False,types=[],redshifts_only=filtered))[0]
        url=s.route(link['url'],s.current())
        with urlopen(Request(url,headers={'User-Agent':'FRELLED/6'}),timeout=10) as response:
            body=response.read(512*1024).decode('utf-8',errors='replace')
        check('Live browser page returns M33 '+str(filtered),'M  33' in body or 'M 33' in body or 'M33' in body)
    with urlopen(Request(services.catalogue_url('SIMBAD','basic',s.current()),headers={'User-Agent':'FRELLED/6'}),timeout=10) as response:
        check('Live mirror documentation link works',response.status==200)
    table=services.discover('SIMBAD',BASE,table_name='basic',status=statuses.append)
    check('Live advanced metadata resolves basic table',bool(table.get('columns')))
    adql="SELECT TOP 1 main_id,ra,dec,rvz_redshift FROM basic JOIN ident ON oid=oidref WHERE id='M 33'"
    jobs=[]
    table=services.fetch('SIMBAD',adql,BASE/'advanced.vot',row_limit=2,status=statuses.append,job_state=jobs.append)
    check('Live advanced async query returns redshift',len(table)==1 and float(table['rvz_redshift'][0])<0)
    check('Live advanced job is pinned and cleaned',bool(jobs) and jobs[0]['url'].startswith(s.current()) and jobs[-1] is None)
    try: transport.request(jobs[0]['url']+'/phase',attempts=1,timeout=5)
    except HTTPError as exc: check('Live job deletion confirmed',exc.code in (404,410))
    else: raise AssertionError('Live job still exists')
    (BASE/'live.json').write_text(json.dumps(dict(checks=checks,results=live,statuses=statuses,jobs=jobs),indent=2))
    print('SIMBAD_LIVE_OK',len(checks),BASE)
    sys.exit(0)

slow=threading.Event()
def answer(root,timeout):
    if root==s.ROOTS[0]:slow.wait(1);raise TimeoutError()
    return {'redshift':-.001}
start=time.monotonic(); result,root=s.race(answer,timeout=.3)
check('Fast mirror does not wait for stalled primary',root==s.ROOTS[1] and time.monotonic()-start<.2)
slow.set()
raises('Shared deadline bounds both failed sites',lambda:s.race(lambda r,t:(_ for _ in ()).throw(TimeoutError()),timeout=.05),'Strasbourg: timed out')

def script_reply(request,timeout):
    if 'cds.unistra.fr' in request.full_url:raise URLError(TimeoutError())
    return Reply('FRELLED_RESULT|23.462069|30.660175|-0.000598')
with patch.object(resolver,'urlopen',side_effect=script_reply):
    answer=resolver.resolve('M33')
check('Resolver returns mirror name and negative redshift',answer['provider']=='SIMBAD Harvard mirror' and answer['redshift']==-.000598)
with patch.object(resolver,'urlopen',return_value=Reply('::error:: Identifier not found in the database')):
    raises('Unknown name is distinguished from outage',lambda:resolver.resolve('not-a-galaxy'),'Name not found')
def sesame_only(request,timeout):
    return Reply('Identifier not found in the database' if '/sim-script?' in request.full_url else '%J 10.1 +20.2')
with patch.object(resolver,'urlopen',side_effect=sesame_only):answer=resolver.resolve('Sesame-only name')
check('Names absent from SIMBAD still reach existing Sesame fallback',answer['provider'].startswith('Sesame ') and answer['ra']==10.1)
def partial_reply(request,timeout):
    if '/sim-script?' in request.full_url:raise URLError(TimeoutError())
    if 'cfa.harvard.edu' in request.full_url:return Reply('%J 10.6847083 +41.2687500\n%V v -300 -0.001')
    raise URLError(TimeoutError())
with patch.object(resolver,'urlopen',side_effect=partial_reply):answer=resolver.resolve('M31')
check('Partial answer explicitly describes sky-only extraction',answer['redshift'] is None and 'does not read velocity or redshift' in answer['note'])
with patch.object(resolver,'urlopen',side_effect=URLError(TimeoutError())):
    exc=raises('Both resolver stages report endpoint failures',lambda:resolver.resolve('M33'),'Sesame:')
    check('Failure includes both mirrors',all(label in str(exc) for label in s.LABELS))
with patch.object(resolver,'urlopen') as network:
    raises('Invalid name makes no requests',lambda:resolver.resolve('M33\nquery id M31'))
    check('Name validation precedes networking',not network.called)

ned='https://ned.ipac.caltech.edu/conesearch?a=1'
check('Routing leaves NED untouched',s.route(ned,s.ROOTS[1])==ned)
check('Routing preserves query and fragment',s.route(s.ROOTS[0]+'/simbad/sim-sam?Criteria=a%26b#x',s.ROOTS[1])==s.ROOTS[1]+'/simbad/sim-sam?Criteria=a%26b#x')
raises('Routing rejects unknown roots',lambda:s.route(ned,'https://evil.example'))
for host in ('simbad.cfa.harvard.edu','simbad.harvard.edu'):
    check('Canonical mirror job '+host,services.canonical_job('http://'+host+'/simbad/sim-tap/async/123','SIMBAD')==s.ROOTS[1]+'/simbad/sim-tap/async/123')
for url in (s.ROOTS[1]+'/simbad/sim-tap/async/.',s.ROOTS[1]+'/simbad/sim-tap/async/..',
            s.ROOTS[1]+'/simbad/sim-tap/async/../123',s.ROOTS[1]+':444/simbad/sim-tap/async/123',
            'https://evil.example/simbad/sim-tap/async/123',s.ROOTS[1]+'/simbad/sim-tap/async/123?x=1'):
    check('Reject unsafe job '+url,services.canonical_job(url,'SIMBAD') is None)

requests=[]
def sync_request(url,**kw):
    requests.append(url)
    if url.startswith(s.ROOTS[0]):raise URLError(TimeoutError())
    return b'result',url
with patch.object(s,'select',return_value=s.ROOTS[0]),patch.object(transport,'request',side_effect=sync_request):
    with s.session():
        s.sync(b'QUERY=SELECT');s.sync(b'QUERY=SELECT+page2')
check('First sync failure can switch, subsequent pages stay pinned',requests==[
    s.ROOTS[0]+'/simbad/sim-tap/sync',s.ROOTS[1]+'/simbad/sim-tap/sync',s.ROOTS[1]+'/simbad/sim-tap/sync'])
with patch.object(s,'select',return_value=s.ROOTS[1]),patch.object(transport,'request',side_effect=[(b'one','url'),URLError(TimeoutError())]) as network:
    with s.session():
        s.sync(b'QUERY=SELECT')
        raises('Mid-result failure does not mix mirror snapshots',lambda:s.sync(b'QUERY=SELECT+page2'),'Run the query again')
    check('Mid-result failure issues no cross-server replay',network.call_count==2)
with patch.object(s,'select',return_value=s.ROOTS[1]),patch.object(transport,'request',side_effect=HTTPError('url',400,'bad ADQL',{},None)) as network:
    raises('Invalid query is not a mirror availability error',lambda:s.sync(b'QUERY=broken'))
    check('Invalid query is not replayed',network.call_count==1)

job=s.ROOTS[1]+'/simbad/sim-tap/async/fixture'; calls=[]; states=[]
def mutation(url,**kw):calls.append(url);return b'',job
def phase(url,**kw):calls.append(url);return (b'COMPLETED' if url.endswith('/phase') else b'VOTABLE'),url
with patch.object(s,'select',return_value=s.ROOTS[1]),patch.object(services,'uws_mutation',side_effect=mutation),patch.object(transport,'request',side_effect=phase):
    body=services.asynchronous('SIMBAD',dict(QUERY='SELECT TOP 1 * FROM basic'),job_state=states.append)
check('Advanced creation polling result and cleanup stay on mirror',body==b'VOTABLE' and all(url.startswith(s.ROOTS[1]) for url in calls) and states[-1] is None)
with patch.object(s,'select',return_value=s.ROOTS[1]),patch.object(services,'uws_mutation',side_effect=TimeoutError()) as submit:
    raises('Ambiguous async creation is not resubmitted',lambda:services.asynchronous('SIMBAD',{}))
    check('Only one async mutation attempted',submit.call_count==1)

field=dict(ra=23.46,dec=30.66,radius=.01,width=.01,height=.01)
settings=dict(ned=False,simbad=True,images=False,redshifts_only=False,types=[])
destinations=query_links.links(field,settings)
check('Basic browser link has Harvard alternative',destinations[0]['alternate_url'].startswith(s.ROOTS[1]))
path=query_links.index(BASE,[('test',field,destinations)])
check('Link index exposes both sites',all(root in path.read_text() for root in s.ROOTS))
from astropy.table import Table
from viewer import catalogue_worker
table=Table(dict(main_id=['M 33'],ra=[23.462069],dec=[30.660175],rvz_redshift=[-.000598]))
table['ra'].unit=table['dec'].unit='deg'
spec=dict(provider='SIMBAD',table='basic',expert=True,adql='SELECT TOP 1 * FROM basic',
    mapping=dict(ra='ra',dec='dec',name='main_id',spectral='rvz_redshift',spectral_kind='REDSHIFT'),
    row_limit=2,byte_limit=100000,remote_conditions=dict(logic='ALL',children=[]),rules=[])
folder=BASE/('worker-'+uuid4().hex[:8]);folder.mkdir()
with patch.object(services,'fetch',return_value=table),patch.object(s,'current',return_value=s.ROOTS[1]):
    answer=catalogue_worker.download(folder,dict(spec=spec,source=None,entries=[dict(name='cursor',field=field)]))
manifest=json.loads(Path(answer['datasets'][0]['manifest']).read_text())
check('Advanced manifest records selected mirror',manifest['simbad_root']==s.ROOTS[1])
check('Advanced source and guide links use working mirror paths',manifest['links'][0]['url'].startswith(s.ROOTS[1]) and
      manifest['links'][1]['url']==s.ROOTS[1]+'/simbad/guide/otypes.htx')
check('Advanced object links follow retained server',services.object_url(manifest,table[0]).startswith(s.ROOTS[1]+'/simbad/sim-id?'))
print('SIMBAD_MIRRORS_OK',len(checks),BASE)
(BASE/'checks.json').write_text(json.dumps(checks,indent=2))
