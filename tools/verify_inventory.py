"""Verify inventory integrity without executing any reference code."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()

before = json.loads((root / 'inventory/reference-hashes-before.json').read_text(encoding='utf-8-sig'))
problems = []
for item in before:
    path = Path(item['Path'])
    if not path.is_file() or digest(path).lower() != item['Hash'].lower():
        problems.append('Reference changed/missing: ' + str(path))
expected = {str(Path(item['Path']).resolve()).lower() for item in before}
actual = {str(p.resolve()).lower() for p in (root / 'FRELLED_v5.0.2_reference').rglob('*') if p.is_file()}
if expected != actual:
    problems.append('Reference file set changed')
for source in (root / 'FRELLED_v5.0.2_reference').rglob('*.blend'):
    copy = root / 'work/legacy-inspection' / source.name
    if digest(source) != digest(copy):
        problems.append('Working copy differs: ' + source.name)
texts = 0
for manifest_path in (root / 'inventory').rglob('manifest.json'):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['autoexec'] is not False:
        problems.append('Autoexec not disabled: ' + str(manifest_path))
    for text in manifest['texts']:
        texts += 1
        if digest(manifest_path.parent / text['export']) != text['sha256']:
            problems.append('Export differs: ' + text['export'])
report = dict(reference_files=len(before), working_blend_copies=4,
              verified_text_exports=texts, problems=problems,
              passed=not problems,
              scope='File hashes and disabled-autoexec metadata; no runtime or rendering assertion.')
(root / 'inventory/verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
if problems:
    raise SystemExit(1)
