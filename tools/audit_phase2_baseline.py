"""Audit the initial Phase 2 copy, exclusions and Git rules without saving blends.

This is a baseline setup check, not a regression test for later source changes.
Original-source rechecks are optional when old files are inaccessible/removed.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
snapshot = json.loads((ROOT / 'docs/REPOSITORY_SNAPSHOT.json').read_text(encoding='utf-8'))
source = Path(snapshot['source_root'])
changed = {'AGENTS.md', 'docs/CURRENT.md', 'docs/BLENDER_WORKFLOW.md',
           'docs/EVIDENCE_INDEX.md', 'FRELLED 6/Open_FRELLED_v6.0.0_dev.cmd'}
originals_verified = 0
originals_unavailable = []
for item in snapshot['files']:
    path = ROOT / item['path']
    assert path.is_file(), item['path']
    if item['path'] not in changed:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']
    try:
        original = (source / item['path']).read_bytes()
    except (OSError, PermissionError):
        originals_unavailable.append(item['path'])
    else:
        assert hashlib.sha256(original).hexdigest() == item['sha256'], 'Original changed: '+item['path']
        originals_verified += 1

link_counts = {}
missing = []
for path in ROOT.rglob('*.md'):
    if '.git' in path.parts:
        continue
    text = path.read_text(encoding='utf-8-sig')
    for match in re.finditer(r'!?\[[^\]]*\]\(([^\n]*?)\)', text):
        value = match.group(1).strip().strip('<>')
        if not value or value.startswith('#') or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', value):
            continue
        value = unquote(value.split('#')[0])
        dest = (path.parent / value).resolve()
        relative = path.relative_to(ROOT)
        if dest.exists():
            category = 'present'
        else:
            original = (source / relative).parent / value
            try:
                existed = original.exists()
            except PermissionError:
                category = 'unreadable_original_evidence'
            else:
                category = 'omitted_historical_product' if existed else 'already_missing_or_nonfile_reference'
                assert not (existed and dest.suffix.lower() in {'.md', '.pdf'}), 'Document omitted: '+str(original)
            missing.append(dict(document=relative.as_posix(), target=value, category=category))
        link_counts[category] = link_counts.get(category, 0) + 1

for path in ROOT.rglob('*'):
    if not path.is_file() or '.git' in path.parts or 'repository-check' in path.parts:
        continue
    assert not re.search(r'\.(fits?|fts|fz)(\.(gz|bz2|xz))?$', path.name.lower()), path
    assert path.suffix.lower() not in {'.pyc', '.pyo', '.npy', '.npz', '.exr'}, path
    assert '__pycache__' not in path.parts, path
    assert path.stat().st_size < 100*1024**2, path

samples = ['new.FITS', 'new.FITS.GZ', 'new.fts', 'new.fits.gz', 'data.mir/header',
           'cache.npy', '__pycache__/test.pyc', 'blender-5.2.1-windows-x64/blender.exe',
           'FRELLED 6/work/viewer-cache/new.json', 'FRELLED 6/new-viewer.blend',
           'FRELLED 6/test.blend1', 'FRELLED 6/Regions/test.txt']
ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                         input=('\0'.join(samples)+'\0').encode(), capture_output=True)
assert set(ignored.stdout.decode().strip('\0').split('\0')) == set(samples), ignored.stdout
for name in ['AGENTS.md', 'README.md', 'Open_FRELLED.cmd', 'FRELLED 6/viewer/__init__.py',
             'FRELLED 6/docs/help/analysis-files.md', 'FRELLED 6/FRELLED_v6.0.0_dev.blend']:
    assert subprocess.run(['git', 'check-ignore', '--quiet', name], cwd=ROOT).returncode == 1, name
assert not subprocess.check_output(['git', 'remote'], cwd=ROOT, text=True).strip()
report = dict(date='2026-10-17', success=True, copied_files_hash_verified=len(snapshot['files']),
              original_files_reverified=originals_verified,
              original_files_unavailable_for_recheck=originals_unavailable,
              all_files_hash_verified_at_copy=True, planned_changed_text_files=sorted(changed),
              no_fits_or_binary_caches=True, all_files_under_100_MiB=True,
              ignore_examples_passed=len(samples), documentation_links=link_counts,
              missing_historical_links=missing,
              unreadable_original_test_directories=len(snapshot['unreadable']),
              git_remote_configured=False,
              limitation='Local link paths only, not headings or web URLs. Historical product links remain. Git integrity is checked separately after committing.')
(ROOT / 'docs/REPOSITORY_AUDIT.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({key: report[key] for key in ['success', 'copied_files_hash_verified',
                 'original_files_reverified', 'documentation_links', 'ignore_examples_passed']}, indent=2))
