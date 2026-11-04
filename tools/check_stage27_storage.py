"""Standalone shared-storage safety and reuse checks. All outputs isolated in TEMP."""
import concurrent.futures
import errno
import json
import os
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import patch
from uuid import uuid4
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']) if os.environ.get('FRELLED_CHECK_DIR') else Path(tempfile.mkdtemp(prefix='frelled-stage27-storage-'))
BASE.mkdir(parents=True, exist_ok=True)
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
package = types.ModuleType('viewer')
package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import asset_store, cache, sampling, image_repository as repository
checks = []
def check(name, condition):
    assert condition, name
    checks.append(name)

source = BASE/'input.fits'
source.write_bytes(b'FITS identity fixture (PNG storage checks only)')
request = dict(operation='export', source=str(source), source_identity=cache.identity(source),
               exporter=cache.exporter_id(), settings=dict(low=0., high=1., log=False),
               projections=list(sampling.AXIS), sparse_factor=0)
original = repository.root()/('input__export__'+uuid4().hex)
original.mkdir()
result = dict(version=2, success=True, source=str(source), settings=request['settings'],
              shape=[5,8,11], hdu=0, encoding=sampling.ENCODING, sparse_factor=0,
              indices=sampling.indices([5,8,11]), projections={})
for axis, indices in result['indices'].items():
    result['projections'][axis] = []
    for index in indices:
        height, width = {'XY':(8,11), 'XZ':(5,11), 'ZY':(5,8)}[axis]
        path = original/f'{axis}_{index:05d}.png'
        Image.fromarray(np.full((height,width), index, dtype=np.uint16)).save(path)
        result['projections'][axis].append(str(path))
asset_store.publish(original, request, result)
identifier = repository.register(original)
receiver = BASE/'Project B/Assets/Cubes'
selected = asset_store.resolve(receiver, dict(request, sparse_factor=2), ['XY'])
check('Reuse creates no receiving PNG files', not receiver.exists())
check('Sparse reuse retains source paths and coverage', selected['indices']['XY'] == [0,2,4] and Path(selected['projections']['XY'][0]).parent == original)
check('Export range mismatch prevents reuse', asset_store.resolve(receiver, dict(request, settings=dict(low=0., high=2., log=False)), ['XY']) is None)
repository.save_viewer(BASE/'A/a.blend', BASE/'A', {identifier: False})
repository.save_viewer(BASE/'B/b.blend', BASE/'B', {identifier: True})
check('Registry distinguishes packed and external dependencies', {r['packed'] for r in repository.users(identifier)} == {0,1})
moved = repository.relocate(original, receiver)
check('Relocation retains identity without PNG duplicates', not original.exists() and repository.locations()[identifier] == str(moved))
check('Reuse follows registered relocation', Path(asset_store.resolve(BASE/'C', request, ['XY'])['projections']['XY'][0]).parent == moved)
try:
    repository.delete(moved, receiver, [], identifier)
except ValueError:
    check('Changed dependencies prevent deletion', moved.exists())
else:
    raise AssertionError('Dependencies were ignored')
(moved/'unrelated.fits').write_bytes(b'preserve me')
try:
    repository.delete(moved, receiver, repository.users(identifier), identifier)
except ValueError:
    check('Unrelated files prevent cleanup', (moved/'unrelated.fits').read_bytes() == b'preserve me')
else:
    raise AssertionError('Unrelated file deleted')
(moved/'unrelated.fits').unlink()
rename = Path.rename
def cross_drive(self, target):
    if self == moved:
        raise OSError(errno.EXDEV, 'simulated cross-filesystem move')
    return rename(self, target)
with patch.object(Path, 'rename', cross_drive), patch('shutil.copy2', side_effect=OSError('simulated full disk')):
    try:
        repository.relocate(moved, BASE/'Failed')
    except OSError:
        check('Cross-filesystem copy failure retains original', moved.exists())
repository.reconcile()
with patch.object(Path, 'rename', cross_drive):
    central = repository.relocate(moved, repository.root())
check('Cross-filesystem relocation validates then removes original', central.exists() and not moved.exists())
def writer(index):
    repository.save_viewer(BASE/f'Concurrent/{index}.blend', BASE/'Concurrent', {identifier: False})
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
    list(executor.map(writer, range(24)))
check('Concurrent writers retain all dependencies', len(repository.users(identifier)) == 26)
rows = [row for row in repository.inspect(repository.root()) if row]
check('Inspection reports exact PNG bytes and slice count', rows[0]['size'] == sum(p.stat().st_size for p in central.glob('*.png')) and rows[0]['count'] == 24)
(BASE/'B').mkdir()
repository.notice(BASE/'B')
notice = BASE/'B/ReadThisWhenDeletingTheProject.txt'
notice.write_text('User edits')
repository.notice(BASE/'B')
check('Project notice preserves user edits', notice.read_text() == 'User edits')
repository.settings(enabled=False, limit_mb=700, openings=19)
check('Global warning settings persist', repository.settings() == dict(enabled=False, limit_mb=700, openings=19))
repository.settings(enabled=True, openings=0)
check('Periodic scan is due only every tenth opening', [repository.record_opening() for _ in range(20)] == [False]*9+[True]+[False]*9+[True])
repository.settings(enabled=False, openings=9)
check('Suppression prevents the tenth-opening scan', not repository.record_opening())
repository.delete(central, repository.root(), repository.users(identifier), identifier)
check('Confirmed cleanup removes PNG set but retains FITS and dependency records', not central.exists() and source.exists() and len(repository.users(identifier)) == 26)
report = dict(success=True, count=len(checks), checks=checks, directory=str(BASE))
(BASE/'checks.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
