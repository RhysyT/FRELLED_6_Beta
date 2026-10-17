"""Small live table-browser, grouped-condition agreement and ADQL join checks."""
from pathlib import Path
import concurrent.futures,json,sys,types
ROOT=Path(__file__).resolve().parents[1];package=types.ModuleType('viewer');package.__path__=[str(ROOT/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s,catalogue_results as r
import warnings
warnings.filterwarnings('ignore',module='astropy.io.votable')
OUT=ROOT/'work/viewer-checks/advanced-catalogues/live';checks={}
def check(name,value):assert value,name;checks[name]=True
searches=dict(NED='objdir',SIMBAD='basic',VIZIER='VIII/73/hicat',GAIA='gaiadr3.gaia_source',IRSA='fp_psc')
def browser(item):
    provider,name=item;folder=OUT/('browser-'+provider);folder.mkdir(exist_ok=True)
    result=s.discover(provider,folder,search=name)
    assert any(name.lower() in row['name'].lower() for row in result['tables']),(provider,result)
    return provider,len(result['tables'])
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for provider,count in pool.map(browser,searches.items()):check(provider+'_table_browser',count>0);print(provider,'browser',count,flush=True)
# Restrict a remote comparison to an existing tiny fixture, so TOP does not
# change which input rows participate in the agreement check.
for key in ('NED','SIMBAD','RC3'):
    preset=s.PRESETS[key];folder=OUT/key;provider=preset['provider'];path=folder/('verified.vot' if key in ('NED','SIMBAD','2MASS_PSC') else 'async-sample.vot')
    table=r.load_table(path);mapping=preset['mapping'];identity=mapping.get('id') or mapping['name']
    quote=lambda n:s.native_identifier(provider,n)
    fence=quote(identity)+' IN ('+','.join(r.literal(r.scalar(v)) for v in table[identity])+')'
    if mapping.get('brightness'):
        col=mapping['brightness'];v=float(table[col][0]);node=dict(logic='ANY',children=[dict(column=col,op='LE',value=repr(v)),dict(column=col,op='UNKNOWN')])
    else:
        col=mapping['spectral'];node=dict(logic='ANY',children=[dict(column=col,op='KNOWN'),dict(logic='ALL',children=[dict(column=col,op='UNKNOWN'),dict(column=mapping['type'],op='EQ',value=str(table[mapping['type']][0]))])])
    tree=dict(logic='ALL',children=[node,dict(column=identity,op='IN',value=json.dumps([r.scalar(v) for v in table[identity]]))])
    spec=dict(provider=provider,table=preset['table'],columns=r.columns(table),mapping=mapping,retrieve=table.colnames,remote_conditions=tree)
    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.02))
    returned=s.fetch(provider,sql,folder/'agreement.vot',row_limit=10,asynchronous_query=False)
    expected=table[r.evaluate(table,node)]
    check(key+'_remote_local_grouped_agreement',sorted(str(v) for v in returned[identity])==sorted(str(v) for v in expected[identity]))
    print(key,'remote/local',len(returned),flush=True)
table=r.load_table(OUT/'RC3/async-sample.vot');pgc=r.scalar(table['PGC'][0])
sql='SELECT a."PGC" AS exact_id,a."RA2000" AS longitude,a."DE2000" AS latitude,a."name" AS label FROM "VII/155/rc3" AS a JOIN "VII/155/rc3" AS b ON a."PGC"=b."PGC" WHERE a."PGC"='+r.literal(pgc)
joined=s.fetch('VIZIER',sql,OUT/'joined.vot',row_limit=3,asynchronous_query=False)
check('live_adql_join_aliases',len(joined)==1 and joined.colnames==['exact_id','longitude','latitude','label'] and r.scalar(joined['exact_id'][0])==pgc)
r.write_json(OUT/'agreement-checks.json',dict(count=len(checks),checks=checks,adql=sql,limitations=['IRSA remote/local grouped comparison timed out at its synchronous gateway. Its three presets succeeded asynchronously.']))
print('ADVANCED_LIVE_AGREEMENT',len(checks),'checks passed',flush=True)
