"""Measure radius scaling from the actual sparse GPU-layer capture."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
args=parser.parse_args()
im=np.array(Image.open(args.folder/'radii-screen.png').convert('RGB'))
# Read the composited viewport, excluding UI. Overlay buffers alone have unusual
# alpha semantics and are not valid colour-reference images.
signal=im[250:650,250:950,2].astype(float)
row=signal[int(np.argmax(signal.sum(axis=1)))]
mask=row>0.1*row.max()
starts=np.flatnonzero(np.diff(np.r_[False,mask].astype(int))==1)
ends=np.flatnonzero(np.diff(np.r_[mask,False].astype(int))==-1)
widths=ends-starts+1
assert len(widths)==4,(starts,ends)
ratios=widths[1:]/widths[:-1]
assert np.all(np.abs(ratios-2)<.2),ratios
result={'source':'radii-screen.png','method':'Blue-channel width at 10% of peak, scanline with maximum summed blue in viewport rectangle x=250:950,y=250:650. Finite pixel sampling tolerance 0.2 for adjacent width ratios.',
        'input_radii':[.08,.16,.32,.64],'measured_widths_px':widths.tolist(),
        'adjacent_width_ratios':ratios.tolist(),'passed':True}
(args.folder/'image-checks.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
