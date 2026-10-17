from pathlib import Path
import json,sys,types
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s,catalogue_results as r
out=root/'work/viewer-checks/advanced-catalogues/live';previous=json.loads((out/'async-queries.json').read_text(encoding='utf-8'));answer={}
for key,preset in s.PRESETS.items():
    folder=out/key;record=json.loads((folder/'verified.json').read_text(encoding='utf-8')) if (folder/'verified.json').is_file() else previous[key]
    table=r.load_table(folder/('verified.vot' if (folder/'verified.json').is_file() else 'async-sample.vot'))
    answer[key]=dict(provider=preset['provider'],count=len(table),adql=record['adql'],mapping=record['mapping'],columns=r.columns(table),rows=r.mapped_rows(table,record['mapping'],preset['provider'],key),cleanup_confirmed=record['cleanup_confirmed'],source_evidence=str(folder))
assert all(value['count']>0 and value['cleanup_confirmed'] for value in answer.values())
r.write_json(out/'validated-results.json',dict(presets=answer,limitations=['Synchronous IRSA grouped-filter agreement timed out. Async preset downloads and cleanup passed.']))
print('VALIDATED_PRESETS',len(answer),flush=True)
for provider,url in [('NED','https://ned.ipac.caltech.edu/tap/async/1790762243557'),('SIMBAD','https://simbad.cds.unistra.fr/simbad/sim-tap/async/1790762244028'),('IRSA','https://irsa.ipac.caltech.edu/TAP/async/23852680'),('IRSA','https://irsa.ipac.caltech.edu/TAP/async/23852681')]:
    try:s.cleanup(url,provider);print('Test job cleanup',provider,url.rsplit('/',1)[-1],'confirmed',flush=True)
    except Exception as exc:print('Test job cleanup',provider,str(exc),flush=True)
