"""Focused ASU contracts, empty NED regression and optional bounded live checks."""
import copy
import io
import json
import os
from pathlib import Path
import sys
import types
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

import numpy as np
from astropy.table import Table, MaskedColumn
from astropy.io.votable import from_table, writeto

REPO = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import work_paths, vizier_mirrors as v, catalogue_services as s
from viewer import catalogue_results as r, catalogue_worker as worker, resolve_source as resolver
from viewer import survey_sources as sources, image_repository as repository

OUT = work_paths.job('stage31-catalogue-mirrors')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT/'management.json')
checks = []
def check(name, condition):
    assert condition, name
    checks.append(name)
def raises(name, call, text):
    try: call()
    except Exception as exc: check(name, text in str(exc))
    else: raise AssertionError(name)
def spec(metadata, preset='RC3'):
    p = s.PRESETS[preset]
    return dict(provider='VIZIER', table=p['table'], preset=preset, columns=metadata['columns'],
        mapping=p['mapping'], retrieve=[], display=list(p['mapping'].values())[:2],
        remote_conditions=dict(logic='ALL', children=[]), rules=[], local_dependencies=[],
        row_limit=10, byte_limit=1024*1024)
FIELD = dict(ra=23.462069, dec=30.660175, radius=.03)

def empty_regression(table, label):
    folder = OUT/label; folder.mkdir()
    r.save_table(table, folder/'table.vot')
    manifest = dict(version=r.VERSION, id=label, complete=True, provider='NED',
        mapping=dict(ra='ra',dec='dec'), field=FIELD, source=None, columns=r.columns(table))
    r.write_json(folder/'manifest.json', manifest)
    settings = dict(mapping=manifest['mapping'], post_conditions=dict(logic='ALL',children=[]), display=['ra','dec'])
    request = dict(sessions=[dict(manifest=str(folder/'manifest.json'),settings=settings,owner_key='region')])
    report = worker.evaluate(OUT, request)['reports'][0]
    check(label+' worker evaluates without bitwise error', report['count']==len(table) and report['matched']==len(table))
empty_regression(Table(names=['ra','dec'], dtype=['f8','f8']), 'ned-empty')
empty_regression(Table(dict(ra=[187.], dec=[8.])), 'ned-nonempty')

check('Catalogue sources default on', all(sources.choices(True).values()))
sources.set_choice('catalogue_harvard',False,True)
check('Catalogue choice persists independently of images', not sources.choices(True)['catalogue_harvard'] and all(sources.choices().values()))
sources.set_fixed(True); sources.failed(['catalogue_idia'],True); sources.opening(10)
check('Fix sources protects catalogue failures and reset', sources.choices(True)['catalogue_idia'] and not sources.choices(True)['catalogue_harvard'])
sources.set_fixed(False); sources.failed(['catalogue_idia'],True)
check('Outage disables catalogue source', not sources.choices(True)['catalogue_idia'])
sources.opening(20)
check('Tenth opening restores catalogue sources', all(sources.choices(True).values()))

fixture = Table()
fixture['RA2000'] = MaskedColumn(['01 33 50.9','00 00 00.0'],mask=[False,True])
fixture['DE2000'] = ['+30 39 37','+00 00 00']
fixture['name'] = ['M33','missing']
fixture['BT'] = [6.27,15.]
stream = io.BytesIO(); vot = from_table(fixture); vot.get_first_table().name='VII/155/rc3'
vot.get_first_table().fields[0].xtype='hms'; vot.get_first_table().fields[1].xtype='dms'
writeto(vot,stream); body=stream.getvalue()
meta = dict(columns=r.columns(v.normalize(fixture.copy(), next(n for n in ET.fromstring(body).iter() if v.local_name(n)=='TABLE'))))
minimal = spec(meta); minimal['mapping']=dict(ra='RA2000',dec='DE2000',name='name',ra_unit='deg',dec_unit='deg')
client = v.Client(dict(catalogue_cds=False,catalogue_harvard=True,catalogue_idia=True))
calls=[]
def request(url, **kwargs):
    calls.append(url)
    if 'cfa.harvard.edu' in url: raise URLError(TimeoutError())
    return body,url
with patch.object(v.transport,'request',side_effect=request):
    table=client.fetch(minimal,FIELD,OUT/'fixture.vot',lambda: (_ for _ in ()).throw(AssertionError('TAP disabled')))
check('Harvard outage falls back to South Africa', client.root==v.ROOTS[2] and client.failed=={'catalogue_harvard'})
check('Sexagesimal RA is converted to degrees and null positions excluded', len(table)==1 and abs(table['RA2000'][0]-23.46208333)<1e-7)
with patch.object(v.transport,'request',return_value=(body,'')):
    nested=copy.deepcopy(minimal)
    nested['remote_conditions']=dict(logic='NONE', children=[dict(column='BT',op='GT',value='7')])
    table=client.fetch(nested,FIELD,OUT/'nested.vot',lambda:None)
    check('Nested before-download conditions retain required columns', len(table)==1 and 'BT' in table.colnames)
    nested['remote_conditions']['children'][0]['value']='6'
    table=client.fetch(nested,FIELD,OUT/'none.vot',lambda:None)
    check('Condition producing zero rows is valid', len(table)==0)
    limited=copy.deepcopy(minimal); limited['row_limit']=1
    raises('Raw candidate overflow rejected before filters', lambda:client.fetch(limited,FIELD,OUT/'limit.vot',lambda:None),'row budget')
    expert=copy.deepcopy(minimal); expert['expert']=True
    raises('Expert ADQL is never reinterpreted as ASU', lambda:client.fetch(expert,FIELD,OUT/'expert.vot',lambda:None),'Expert ADQL requires')
raises('Explicit service error rejected',lambda:v.document(b'<VOTABLE><INFO name="Error" value="unknown table"/></VOTABLE>'),'Incomplete')
raises('ASU truncation warning rejected',lambda:v.document(b'<VOTABLE><INFO name="Warning" value="truncated result"/></VOTABLE>'),'Incomplete')
with patch.object(v.transport,'request') as network:
    raises('All sources disabled makes no network request',lambda:v.Client(dict.fromkeys(v.KEYS,False)).run(lambda:None,lambda root:None),'Enable a catalogue')
    check('Disabled sources skipped',not network.called)
with patch.object(v.transport,'request',side_effect=HTTPError('u',400,'bad query',{},None)):
    raises('Semantic errors do not disable sources',lambda:client.fetch(minimal,FIELD,OUT/'error.vot',lambda:None),'400')
check('HTTP 400 leaves mirror enabled', 'catalogue_idia' not in client.failed)
fallback=v.Client()
def outage(url,**kwargs):
    if url.startswith(v.TAP): raise URLError(TimeoutError())
    return body,url
with patch.object(v.transport,'request',side_effect=outage):
    fallback.fetch(minimal,FIELD,OUT/'primary-down.vot',lambda: (_ for _ in ()).throw(AssertionError('Unavailable TAP must not submit a job')))
check('Primary outage skips TAP submission and falls back',fallback.failed=={'catalogue_cds'} and fallback.root==v.ROOTS[1])
manifest=dict(provider='VIZIER',table='VII/155/rc3',mapping=dict(name='name'),vizier_root=v.ROOTS[2])
check('Object and catalogue links preserve the successful mirror',s.object_url(manifest,fixture[0]).startswith(v.ROOTS[2]) and s.catalogue_url('VIZIER',manifest['table'],vizier_root=v.ROOTS[2]).startswith(v.ROOTS[2]))
manifest['vizier_root']='https://evil.invalid'
check('Untrusted saved link root rejected',s.object_url(manifest,fixture[0]).startswith(v.ROOTS[0]))

class Reply:
    def __init__(self, body): self.body=body
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,size): return self.body[:size]
def sesame(request,timeout):
    if 'idia.ac.za' in request.full_url: return Reply(b'%J 23.462069 +30.660175')
    raise URLError(TimeoutError())
with patch.object(resolver,'urlopen',side_effect=sesame):
    answer=resolver.resolve('M33')
check('South African Sesame supplies explicit sky-only fallback', answer['provider']=='Sesame South African mirror' and answer['redshift'] is None)

live=[]
if '--live' in sys.argv:
    for index in (1,2):
        selected=dict.fromkeys(v.KEYS,False); selected[v.KEYS[index]]=True
        client=v.Client(selected,status=lambda m:print(m,flush=True))
        folder=OUT/str(index);folder.mkdir()
        found=s.discover('VIZIER',folder,search='RC3',mirror_client=client)
        check(v.LABELS[index]+' catalogue search',any(t['name']=='VII/155/rc3' for t in found['tables']))
        for preset,field in [('RC3',FIELD),('HIPASS',dict(ra=225.0641667,dec=1.9025,radius=.02))]:
            metadata=s.discover('VIZIER',folder,table_name=s.PRESETS[preset]['table'],mirror_client=client)
            definition=spec(metadata,preset)
            check(v.LABELS[index]+' '+preset+' mapping complete',all(val in {c['name'] for c in metadata['columns']} for key,val in definition['mapping'].items() if key in ('ra','dec','name','id','type','spectral','brightness','aliases')))
            table=client.fetch(definition,field,folder/(preset+'.vot'),lambda:None)
            rows=r.mapped_rows(table,definition['mapping'],'VIZIER',preset)
            check(v.LABELS[index]+' '+preset+' nonempty sky/spectral rows', bool(rows) and all(row['ra'] is not None and row['redshift'] is not None for row in rows))
            live.append(dict(root=client.root,preset=preset,count=len(table),rows=rows))
            if preset=='RC3':
                definition['remote_conditions']=dict(logic='ALL',children=[dict(column='BT',op='LT',value='7')])
                filtered=client.fetch(definition,field,folder/'filtered.vot',lambda:None)
                check(v.LABELS[index]+' live before-download filter',len(filtered)==1)
                empty=client.fetch(definition,dict(ra=1.,dec=80.,radius=.00001),folder/'empty.vot',lambda:None)
                check(v.LABELS[index]+' live empty field',len(empty)==0)
                # Exercise the real download/evaluation/cache/HTML path too.
                pipeline=folder/'pipeline';pipeline.mkdir()
                answer=worker.download(pipeline,dict(spec=definition,entries=[dict(name='M33',field=field)]),client)
                manifest_path=answer['datasets'][0]['manifest'];manifest=json.loads(Path(manifest_path).read_text())
                settings=dict(mapping=manifest['mapping'],post_conditions=dict(logic='ALL',children=[]),display=['name','RA2000','cz'])
                evaluated=worker.evaluate(pipeline,dict(sessions=[dict(manifest=manifest_path,owner_key='M33',settings=settings)],html=True,active_id=manifest['id']))
                check(v.LABELS[index]+' worker cache, coordinates and HTML',evaluated['reports'][0]['matched']==1 and manifest['vizier_root']==client.root and manifest['protocol']=='ASU' and Path(evaluated['reports'][0]['html']).is_file())
        from urllib.request import urlopen
        with urlopen(v.ROOTS[index]+'/viz-bin/nph-sesame/SNV?M33',timeout=10) as response:
            check(v.LABELS[index]+' live Sesame',b'%J' in response.read(65536))
    # Replay the retained bounded SQL, without depending on a user project.
    original=REPO/'docs/phase5-developer-tools/stage31/catalogue-mirrors/ned-comparison.json'
    comparison=json.loads(original.read_text())
    wrong=comparison['original_adql']; sql=comparison['corrected_adql']
    table=s.fetch('NED',sql,OUT/'ned-corrected.vot',row_limit=3,job_state=lambda job:r.write_json(OUT/'ned-job.json',job),status=lambda m:print(m,flush=True))
    check('Corrected saved NED Galaxy query returns rows',len(table)>0 and all(str(value).strip()=='G' for value in table['prefphytype']))
    r.write_json(OUT/'ned-comparison.json',dict(original_adql=wrong,corrected_adql=sql,count=len(table),rows=[{n:r.scalar(row[n]) for n in table.colnames} for row in table]))
r.write_json(OUT/'checks.json',dict(count=len(checks),checks=checks,live=live))
print('CATALOGUE MIRRORS PASSED',len(checks),OUT,flush=True)
