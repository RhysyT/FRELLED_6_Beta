"""Diagnostic only: compare existing XZ render to candidate accumulation precisions."""
from pathlib import Path
import numpy as np
from PIL import Image
p=Path(__file__).resolve().parents[1]/'feasibility/reusable_masters'
actual=np.asarray(Image.open(p/'M33_three_dynamic/review/XZ_1.png'))[:,:,0]/255.
a=np.zeros((80,300)); b=a.copy(); c=a.copy(); wrong=a.copy()
imgs=[np.flipud(np.asarray(Image.open(p/'images/M33'/f'XZ_{i:05d}.png')))/65535. for i in range(270)]
for s in imgs:
    a=s*s*.1+a*(1-s*.1)
    b=(s*s*.1+b*(1-s*.1)).astype(np.float16).astype(float)
    c=((s*s*.1).astype(np.float16).astype(float)+c*(1-(s*.1).astype(np.float16).astype(float))).astype(np.float16).astype(float)
for s in reversed(imgs): wrong=s*s*.1+wrong*(1-s*.1)
for name,x in [('ideal',a),('half',b),('half_source',c),('wrong',wrong)]:
    x=np.flipud(np.fliplr(x))
    srgb=np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
    error=np.abs(actual-srgb)
    print(name,error.mean(),error.max())
