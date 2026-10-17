"""Collect completed reusable-master checks and timing summaries."""
import json
import statistics
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'feasibility/reusable_masters'
report={'variants':[]}
for dataset in ('M33','NGC2903'):
    for mode in ('three_dynamic','six_static'):
        dest=root/f'{dataset}_{mode}'
        checks=[json.loads((dest/f'check-{p}.json').read_text()) for p in ('XY','XZ','ZY')]
        viewport=json.loads((dest/'viewport-check.json').read_text())
        load=json.loads((dest/'load-1.json').read_text())
        assert all(c['passed'] and c['audit_passed'] for c in checks)
        assert viewport['complete'] and viewport['startup_passed']
        entry={'dataset':dataset,'mode':mode,'render_directions_passed':sum(len(c['directions']) for c in checks),
               'maximum_difference_from_independent':max(d['versus_independent_max'] for c in checks for d in c['directions']),
               'maximum_ideal_srgb_error':max(d['max_srgb_error'] for c in checks for d in c['directions']),
               'startup_passed':viewport['startup_passed'],'viewport_pixels':viewport['viewport_pixels'],
               'cached_load_seconds':load['times_seconds']['total_cached_load_before_save'],'switches':{}}
        for p in ('XY','XZ','ZY'):
            switches=[s for s in viewport['switches'] if s['projection']==p]
            entry['switches'][p]={key+'_median':statistics.median(s[key] for s in switches)
                                  for key in ('update_ms','first_draw_ms','total_ms')}
        report['variants'].append(entry)
report['complete']=True
report['render_directions_passed']=sum(v['render_directions_passed'] for v in report['variants'])
(root/'summary.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
