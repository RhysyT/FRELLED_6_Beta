"""Aggregate equal-size trials; exclude any trial with changed viewport size."""
from pathlib import Path
import json
import math
import statistics
OUT=Path(__file__).resolve().parents[1]/'work/performance-comparison'
names=['opacity-1.json','opacity-01-before.json','opacity-1-after.json','opacity-01-after.json']
summary={}
for name in names:
    path=OUT/name
    if not path.exists():continue
    report=json.loads(path.read_text())
    if not report.get('complete'):
        print(name,'RUNNING',[(r['case'],r['trial'],len(r['directions'])) for r in report['runs']]);continue
    valid=[r for r in report['runs'] if all(d['pixels']==[1100,850] for d in r['directions'])]
    skipped=[dict(case=r['case'],trial=r['trial'],reason='Viewport size changed') for r in report['runs'] if r not in valid]
    groups=[]
    for case in ('prototype','viewer'):
        for mode in ('quiet','polling'):
            for projection in ('XY','XZ','ZY'):
                directions=[d for r in valid if r['case']==case for d in r['directions'] if d['mode']==mode and d['projection']==projection]
                times=[t for d in directions for t in d['seconds']]
                if not times:continue
                ordered=sorted(times)
                groups.append(dict(case=case,mode=mode,projection=projection,frames=len(times),fps=len(times)/sum(times),
                    median_ms=statistics.median(times)*1000,p95_ms=ordered[math.ceil(.95*len(times))-1]*1000,max_ms=max(times)*1000))
    switches={case:statistics.median([s['total_ms'] for r in valid if r['case']==case for s in r['switches']]) for case in ('prototype','viewer')}
    summary[name]=dict(opacity=report['opacity'],skipped=skipped,groups=groups,switch_median_ms=switches)
    print(name,[(g['case'],g['projection'],round(g['fps'],1),round(g['p95_ms'],1)) for g in groups if g['mode']=='polling'])
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
