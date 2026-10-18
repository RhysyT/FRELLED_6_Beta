"""Standalone edge checks for project export discovery and index loss.

Usage: bundled Python -B tools/check_asset_store.py NEW_EXTERNAL_RUN_FOLDER
"""
import copy
import json
import os
from pathlib import Path
import sys
import types
from uuid import uuid4

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
BASE = Path(sys.argv[1]).resolve()
assert not BASE.is_relative_to(REPO) and not BASE.exists()
BASE.mkdir(parents=True)
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
package = types.ModuleType('viewer')
package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import asset_store, cache, sampling, work_paths

checks = []
def check(name, condition):
    assert condition, name
    checks.append(name)

source = BASE/'input.fits'
source.write_bytes(b'Identity fixture only. PNG encoding is tested with the real worker separately.')
request = dict(operation='export', source=str(source), source_identity=cache.identity(source),
               exporter=cache.exporter_id(), settings=dict(low=0.,high=1.,log=False),
               projections=list(sampling.AXIS), sparse_factor=0)
original = BASE/'Project A/Assets/Cubes'/('input__export__'+uuid4().hex)
original.mkdir(parents=True)
result = dict(version=2,success=True,source=str(source),settings=request['settings'],
              shape=[5,8,11],hdu=0,encoding=sampling.ENCODING,sparse_factor=0,
              indices=sampling.indices([5,8,11]),projections={})
for axis, indices in result['indices'].items():
    result['projections'][axis] = []
    for index in indices:
        height,width={'XY':(8,11),'XZ':(5,11),'ZY':(5,8)}[axis]
        path = original/f'{axis}_{index:05d}.png'
        Image.fromarray(np.full((height,width),index,dtype=np.uint16)).save(path)
        result['projections'][axis].append(str(path))
asset_store.publish(original,request,result)
check('Published index contains JSON pointers and no images', all(p.suffix=='.json' for p in (BASE/'Scratch/Export index').iterdir()))

# An unrelated damaged projection cannot prevent safe reuse of requested XY.
Path(result['projections']['XZ'][0]).unlink()
receiver = BASE/'Project B/Assets/Cubes'
sparse_request = dict(request,sparse_factor=2)
selected = asset_store.resolve(receiver,sparse_request,['XY'])
check('Valid requested slices are reused despite unrelated missing files', selected is not None and selected['indices']['XY']==[0,2,4])
check('Partial reuse copies only selected project-owned images', len(list(receiver.rglob('*.png')))==3 and all(Path(path).is_relative_to(receiver) for path in selected['projections']['XY']))
check('Partial bundle is discoverable without its source', cache.resolve(receiver,sparse_request,['XY']) is not None)

# Stale or malformed pointers are optional and must be ignored.
index=BASE/'Scratch/Export index'
(index/'invalid.json').write_text('not json')
(index/'stale.json').write_text(json.dumps({'directory':str(BASE/'missing')}))
check('Stale and malformed index records are ignored', asset_store.resolve(receiver,sparse_request,['XY']) is not None)

# Never use a bundle for changed source identity/settings/exporter.
wrong=copy.deepcopy(request); wrong['source_identity']['mtime_ns']+=1
check('Changed source identity rejects reuse', asset_store.resolve(receiver,wrong,['XY']) is None)
wrong=dict(request,settings=dict(low=0.,high=2.,log=False))
check('Changed export bounds reject reuse', asset_store.resolve(receiver,wrong,['XY']) is None)
wrong=dict(request,exporter='different exporter')
check('Incompatible exporter rejects reuse', asset_store.resolve(receiver,wrong,['XY']) is None)

existing=(original/asset_store.BUNDLE).read_bytes()
try:
    asset_store.publish(original,request,result)
except ValueError:
    pass
else:
    raise AssertionError('An existing export was overwritten')
check('Existing bundles cannot be overwritten', (original/asset_store.BUNDLE).read_bytes()==existing)

# An override into the maintained checkout must fail before creating outputs.
os.environ['FRELLED_WORK_DIR']=str(REPO/'work/new-cache')
try:
    work_paths.root()
except ValueError:
    pass
else:
    raise AssertionError('Internal disposable folder accepted')
check('Disposable work cannot be configured inside the checkout', not (REPO/'work/new-cache').exists())
os.environ['FRELLED_WORK_DIR']=str(BASE/'Scratch')
(BASE/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
print('ASSET_STORE_CHECKS_OK:',len(checks))
