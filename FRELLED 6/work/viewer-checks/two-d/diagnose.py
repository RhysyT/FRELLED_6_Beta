from pathlib import Path
import bpy,json,numpy as np
from PIL import Image
root=Path.cwd()/'FRELLED 6/work/viewer-checks'
bpy.ops.wm.open_mainfile(filepath=str(root/'colour-2d/M33-colours.blend'),use_scripts=False)
m=json.loads(bpy.context.scene['frelled_manifest'])
im=bpy.data.images.load(str(root/'two-d/renders/XY-1.exr'),check_existing=False)
a=np.array(im.pixels[:]).reshape(270,300,4)[:,:,0]
old=bpy.data.images.load(str(root/'two-d/renders/3D-before.exr'),check_existing=False)
print('VS3D',np.max(abs(a-np.array(old.pixels[:]).reshape(270,300,4)[:,:,0])),flush=True)
scores=[]
for i,p in enumerate(m['projections']['XY']):
    b=np.asarray(Image.open(p)).astype(float)/65535
    for flip in (False,True):
        c=np.flipud(b) if flip else b
        for horizontal in (False,True):
            d=np.fliplr(c) if horizontal else c
            scores.append((float(np.mean(abs(a-d))),float(np.max(abs(a-d))),i+1,flip,horizontal))
print('BEST',sorted(scores)[:8],flush=True)
