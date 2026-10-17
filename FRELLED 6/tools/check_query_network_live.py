"""Replay the two reported failures through the repaired transport, without Blender imports."""
from pathlib import Path
import json
import sys
import time
import types
ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]
sys.modules['viewer']=package
from viewer import query_catalog, survey_science
OUT=ROOT/'work/viewer-checks/query-network'; OUT.mkdir(parents=True,exist_ok=True)
report={}
for name,run in [('cursor','8daebed0a25248fb94c59b06f67bf450'),('large','71cd331d68de44f1a1bb695eefc9f7eb')]:
    request=json.loads((ROOT/'work/query-imports'/run/'request.json').read_text(encoding='utf-8'))
    field=request['entries'][0]['field']
    sky,_=survey_science.celestial(request['source'][0])
    started=time.monotonic(); events=[]; previous=[None]
    def status(message):
        if time.monotonic()-started>1500: raise TimeoutError('Live reproduction exceeded 25 minutes.')
        if previous[0]!=message:
            print(name,message,flush=True); previous[0]=message
        events.append(dict(elapsed=round(time.monotonic()-started,3),status=message))
        (OUT/'live-progress.json').write_text(json.dumps(dict(field=name,events=events[-8:])),encoding='utf-8')
    def job_state(url):
        path=OUT/'tap-job.json'
        if url: path.write_text(json.dumps({'url':url}),encoding='utf-8')
        else: path.unlink(missing_ok=True)
    try:
        rows=query_catalog.fetch('NED',field,request['settings'],sky,status=status,job_state=job_state,
            progress=lambda retrieved,accepted:status(f'{retrieved} retrieved, {accepted} retained from completed pages.'))
        report[name]=dict(count=len(rows),elapsed=round(time.monotonic()-started,3),complete=True,
            events=events,ids=[r['catalogue_id'] for r in rows])
        assert len({r['catalogue_id'] for r in rows})==len(rows)
    except Exception as exc:
        report[name]=dict(error=str(exc),elapsed=round(time.monotonic()-started,3),events=events)
        print(name,'FAILED',str(exc),flush=True)
    (OUT/'live-replay.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_NETWORK_LIVE',json.dumps({key:{k:v for k,v in value.items() if k not in ('events','ids')} for key,value in report.items()}),flush=True)
if any('error' in r for r in report.values()): raise SystemExit(1)
