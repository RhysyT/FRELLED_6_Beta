from pathlib import Path
import sys,json,time,traceback
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import engine as e
report=[]
try:
    for method in e.METHODS:
        s=e.build(method,2,'3D')
        for axis,sign in [('XY',1),('XY',-1),('XZ',1),('XZ',-1),('ZY',1),('ZY',-1)]:
            actual=e.render(s,f'pilot-{method}-{axis}-{sign}',axis,sign);expected=e.reference(s,axis,sign)
            delta=abs(actual-expected);report.append(dict(method=method,axis=axis,sign=sign,max_rgb=float(delta[:,:,:3].max()),mean_rgb=float(delta[:,:,:3].mean()),max_alpha=float(delta[:,:,3].max()),nonzero=float(actual[:,:,:3].max())))
            print(report[-1],flush=True)
    (e.OUT/'pilot.json').write_text(json.dumps(report,indent=2))
except Exception:
    (e.OUT/'pilot-error.txt').write_text(traceback.format_exc());raise
