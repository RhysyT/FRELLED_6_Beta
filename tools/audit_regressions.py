"""Check review completeness and suite wiring, without executing historical tools."""
import ast
from collections import Counter
import json
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[1]


def audit():
    inventory = json.loads((REPO/'docs/regression-suite/inventory.json').read_text(encoding='utf-8'))
    records = inventory['scripts']
    by_path = {record['path']: record for record in records}
    assert len(by_path) == len(records), 'Duplicate inventory paths'
    baseline = set(subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', 'phase-2-complete', '--', 'tools', 'FRELLED 6/tools'], cwd=REPO, text=True).splitlines())
    assert len(baseline) == 293
    assert {record['path'] for record in records if record['baseline']} == baseline, 'Incomplete Phase 2 review'
    current = {path.relative_to(REPO).as_posix() for folder in ('tools', 'FRELLED 6/tools')
               for path in (REPO/folder).rglob('*') if path.suffix in ('.py', '.ps1')}
    assert set(by_path) == current, f'Unreviewed/removed scripts: {sorted(set(by_path)^current)}'
    for name in current:
        if name.endswith('.py'):
            ast.parse((REPO/name).read_text(encoding='utf-8-sig'), filename=name)
        assert by_path[name]['reason'] and by_path[name]['disposition']
    manifest = json.loads((REPO/'tools/regression_manifest.json').read_text(encoding='utf-8'))
    from run_regressions import selection
    checks = manifest['checks']
    selection(checks, 'full', None)
    identifiers = {entry['id'] for entry in checks}
    assert all(set(record['checks']) <= identifiers for record in records), 'Inventory references an unknown check'
    assert all(entry['runtime'] in ('python', 'blender', 'gui') and entry['profile'] in ('background', 'gpu')
               and entry['timeout'] > 0 for entry in checks), 'Invalid runtime/profile/timeout'
    maintained = {entry['script'] for entry in checks}
    assert maintained == {record['path'] for record in records if record['disposition'] == 'maintained'}, 'Inventory/manifest mismatch'
    assert all(entry.get('reports') or entry.get('results') or entry.get('assertions_only') for entry in checks), 'Declare a result contract for every check'
    return dict(baseline=len(baseline), current=len(current), checks=len(checks),
                dispositions=dict(Counter(record['disposition'] for record in records)))


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
