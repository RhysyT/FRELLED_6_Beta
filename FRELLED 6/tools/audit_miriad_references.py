"""Record immutable fixtures and pinned sources without executing Miriad."""
from pathlib import Path
import difflib
import hashlib
import json
import re
import warnings
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/miriad-reference'; OUT.mkdir(parents=True, exist_ok=True)
UPSTREAM = OUT/'upstream'
revision = '1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def entry(path):
    return dict(path=path.relative_to(ROOT.parent).as_posix(), bytes=path.stat().st_size, sha256=sha(path))


manifest = dict(revision=revision, repository='https://github.com/csiro/miriad', fixtures=[], sources=[])
for name in ('FRELLED_v5.0.2_reference/M33.fits', 'MiriadReference/AGESVC1_Virgo_h3_p2.fits'):
    path = ROOT.parent/name
    item = entry(path)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        header = fits.getheader(path)
    item['header'] = {key: header.get(key) for key in ('NAXIS1', 'NAXIS2', 'NAXIS3', 'CTYPE3',
                     'BUNIT', 'BMAJ', 'BMIN', 'RESTFREQ', 'CDELT3')}
    manifest['fixtures'].append(item)
for path in sorted((ROOT.parent/'MiriadReference').glob('*logspec.txt')):
    item = entry(path)
    lines = path.read_text().splitlines()
    item['parameters'] = dict(line[1:].split('=', 1) for line in lines if re.match(r'^#[a-z]+=', line))
    item['spectrum_rows'] = sum(bool(re.match(r'^\s*[+-]?\d', line)) for line in lines)
    item['fits'] = ('FRELLED_v5.0.2_reference/M33.fits' if path.name.startswith('M33')
                    else 'MiriadReference/AGESVC1_Virgo_h3_p2.fits')
    manifest['fixtures'].append(item)
supplied = ROOT.parent/'MiriadReference/mbspect.for'
manifest['supplied_program'] = entry(supplied)
for path in sorted(UPSTREAM.rglob('*')):
    if path.is_file() and path.name != 'source-tree.json':
        item = entry(path)
        item['url'] = 'https://raw.githubusercontent.com/csiro/miriad/'+revision+'/'+path.relative_to(UPSTREAM).as_posix()
        manifest['sources'].append(item)
original = supplied.read_text().splitlines()
remote = (UPSTREAM/'src/prog/mbspect.for').read_text().splitlines()
diff = list(difflib.unified_diff(original, remote, fromfile='supplied/mbspect.for', tofile='pinned-upstream/mbspect.for', lineterm=''))
(OUT/'mbspect-source.diff').write_text('\n'.join(diff)+'\n')
manifest['programs_equal_ignoring_line_endings'] = original == remote
manifest['diff_lines'] = len(diff)
(OUT/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(f'Recorded {len(manifest["fixtures"])} fixtures and {len(manifest["sources"])} sources. Program diff: {len(diff)} lines.')
