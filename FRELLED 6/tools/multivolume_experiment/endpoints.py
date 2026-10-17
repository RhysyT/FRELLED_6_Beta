"""Correct the endpoint fixture: XY frame 49 was too faint to reach alpha=1."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent));import engine as e
rows=[]
for method in e.METHODS:
    s=e.build(method,2,'2D',fixtures=json.loads((e.OUT/'m33-fixtures.json').read_text(encoding='utf-8-sig')))
    for p,g,r in zip(s['props'],s['groups'],s['fixtures']):
        p.opacity=1;p.log_scale=False;p.low=0;p.high=.01;p.clip_alpha=.5;e.update(g,p,r['manifest']['settings'])
    actual=e.render(s,f'opaque-endpoints-XZ-{method}','XZ');expected=e.reference(s,'XZ');d=abs(actual-expected)
    np.savez_compressed(e.OUT/'accuracy'/f'opaque-endpoints-XZ-{method}.npz',actual=actual,expected=expected)
    rows.append(dict(method=method,max_rgb=float(d[:,:,:3].max()),max_alpha=float(d[:,:,3].max()),minimum_alpha=float(actual[:,:,3].min()),maximum_alpha=float(actual[:,:,3].max()),opaque_pixels=int(np.sum(actual[:,:,3]==1)),zero_pixels=int(np.sum(actual[:,:,3]==0))))
    assert actual[:,:,3].max()==1 and actual[:,:,3].min()==0
(e.OUT/'endpoints.json').write_text(json.dumps(rows,indent=2));print(rows)
