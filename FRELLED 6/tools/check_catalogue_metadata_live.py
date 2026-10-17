"""Small live metadata queries. No data cube or marker import."""
from pathlib import Path
import concurrent.futures, json, sys, types
ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]; sys.modules['viewer']=package
from viewer import catalogue_services as s
OUT=ROOT/'work/viewer-checks/advanced-catalogues/live'; OUT.mkdir(parents=True,exist_ok=True)
def run(item):
    key,preset=item; folder=OUT/key; folder.mkdir(exist_ok=True)
    try:
        answer=s.discover(preset['provider'],folder,table_name=preset['table'])
        cols={c['name']:c for c in answer['columns']}
        mapped=s.validate_mapping(preset['mapping'],answer['columns'])
        return key,dict(columns=answer['columns'],mapping=mapped,missing={k:v for k,v in preset['mapping'].items() if k in ('ra','dec','name','id','type','spectral','brightness') and v not in cols})
    except Exception as exc: return key,dict(error=str(exc))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: answer=dict(pool.map(run,s.PRESETS.items()))
(OUT/'metadata.json').write_text(json.dumps(answer,indent=2))
for key,result in answer.items():
    print(key, result.get('error') or dict(count=len(result['columns']),missing=result['missing'],mapping=result['mapping']),flush=True)

