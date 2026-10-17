"""Check raw parameter alpha channels beyond 0..1 and colour-only brightness."""
from pathlib import Path
base=Path(__file__).with_name('check_refined_render.py').read_text(encoding='utf-8-sig')
exec(base.split('spec=importlib.util')[0])
report=[]
for bright,affect in ((-.8,True),(-.8,False),(.9,True),(.9,False)):
    p.brightness=bright; p.contrast=4.; p.affect_transparency=affect
    actual=render('extreme-'+str(bright)+'-'+str(affect))
    colour=np.clip((scalar-.5)*p.contrast+.5+p.brightness,0,1)
    alpha=(colour if affect else scalar)*p.opacity*(scalar>0)
    rgb_error=float(np.max(abs(actual[:,:3]-colour[:,None]*alpha[:,None])))
    alpha_error=float(np.max(abs(actual[:,3]-alpha)))
    assert max(rgb_error,alpha_error)<.002,(bright,affect,rgb_error,alpha_error)
    report.append(dict(brightness=bright,affect_transparency=affect,rgb_error=rgb_error,alpha_error=alpha_error))
(OUT/'parameter-extremes.json').write_text(json.dumps(report,indent=2))
print('PARAMETER_EXTREMES_PASSED',flush=True)
