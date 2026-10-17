"""Summarise completed build, render and viewport runs without rerunning them."""
import json
import statistics
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root/'feasibility/ngc2903_imports'
viewport = json.loads((out/'viewport-checks.json').read_text())
assert viewport.get('complete') and 'error' not in viewport
assert len(viewport['runs']) == 9
summary = dict(gpu=viewport['gpu'],viewport_pixels=[1100,850],methods={})
for method in ('independent','joined','edit_mesh'):
    builds = [json.loads((out/method/f'build-{i}.json').read_text()) for i in (1,2,3)]
    timing = {key:dict(median=statistics.median(b['times_seconds'][key] for b in builds),
                     minimum=min(b['times_seconds'][key] for b in builds),
                     maximum=max(b['times_seconds'][key] for b in builds)) for key in builds[0]['times_seconds']}
    runs = [run for run in viewport['runs'] if run['method']==method]
    assert len(runs)==3 and all(len(run['directions'])==6 for run in runs)
    fps = {}
    for projection in ('XY','XZ','ZY'):
        values = []
        for run in runs:
            samples = [t for d in run['directions'] if d['projection']==projection for t in d['frame_seconds']]
            assert len(samples)==viewport['frames_per_direction']*2
            values.append(len(samples)/sum(samples))
        fps[projection] = dict(median=statistics.median(values),minimum=min(values),maximum=max(values),runs=values)
    renders = [check for projection in ('XY','XZ','ZY') for check in json.loads((out/method/f'render-checks-{projection}.json').read_text())]
    (out/method/'render-checks.json').write_text(json.dumps(renders,indent=2))
    summary['methods'][method] = dict(build_seconds=timing,counts=builds[-1]['counts'],
         saved_blend_mib=builds[-1]['blend_bytes']/1048576,
         blend_open_seconds=statistics.median(run['blend_open_seconds'] for run in runs),
         load_to_first_forced_draw_seconds=dict(median=statistics.median(run['load_to_first_forced_draw_seconds'] for run in runs),runs=[run['load_to_first_forced_draw_seconds'] for run in runs]),
         viewport_redraw_fps=fps,render_checks=renders,
         order_updates_seconds=[d['visibility_and_order_update_seconds'] for run in runs for d in run['directions']])
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
