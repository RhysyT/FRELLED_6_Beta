"""Known failures must not be accepted as successful regression results."""
import json
from pathlib import Path
import sys

from regression_paths import work
from run_regressions import selection, validate_reports

OUT = work('runner')
OUT.mkdir(parents=True, exist_ok=True)
checks = []


def rejected(label, operation, errors):
    try:
        operation()
    except errors:
        checks.append(label)
    else:
        raise AssertionError(label)


entries = [dict(id='a', profile='background', runtime='python', dependencies=[]),
           dict(id='b', profile='gpu', runtime='gui', dependencies=['a'])]
assert [entry['id'] for entry in selection(entries, 'background', ['b'])] == ['a', 'b']
checks.append('Requested checks include prerequisites in order')
assert [entry['id'] for entry in selection(entries, 'science', None)] == ['a']
checks.append('Science profile excludes GUI checks')
rejected('Unknown IDs fail', lambda: selection(entries, 'full', ['missing']), ValueError)
rejected('Duplicate IDs fail', lambda: selection(entries+entries, 'full', None), ValueError)
entries[0]['dependencies'] = ['b']
rejected('Dependency cycles fail', lambda: selection(entries, 'full', None), ValueError)
report = OUT/'result.json'
for label, payload in [('Explicit failed result', {'success': False}), ('GUI failed result', {'passed': False}),
                       ('Recorded exception', {'error': 'failed assertion'}), ('Empty result', {})]:
    report.write_text(json.dumps(payload))
    rejected(label, lambda: validate_reports([report]), AssertionError)
report.write_text('{corrupt')
rejected('Malformed result fails', lambda: validate_reports([report]), json.JSONDecodeError)
rejected('Missing result fails', lambda: validate_reports([OUT/'missing.json']), FileNotFoundError)
report.write_text(json.dumps({'success': True, 'checks': ['expected injected failure was rejected']}))
validate_reports([report])
checks.append('Successful nonempty result accepted')
(OUT/'checks.json').write_text(json.dumps({'success': True, 'checks': checks}))
