"""Known failures must not be accepted as successful regression results."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from regression_paths import work
from run_regressions import blend_path, isolated_environment, selection, validate_reports
import launch_profile

OUT = work('runner')
OUT.mkdir(parents=True, exist_ok=True)
checks = []

# Hostile inherited resource paths must not reach Blender or its children.
environment_root = OUT/'environment'
(environment_root/'config').mkdir(parents=True, exist_ok=True)
(environment_root/'temp').mkdir()
with patch.dict(os.environ, dict(BLENDER_USER_EXTENSIONS=str(OUT/'ordinary-extensions'),
                                FRELLED_PROFILE_DIR=str(OUT/'ordinary-profile'),
                                FRELLED_TEST_DATA=str(OUT/'supplied-fits'))):
    env = isolated_environment(environment_root, Path(sys.executable), Path(sys.executable))
for name in ('BLENDER_USER_RESOURCES', 'BLENDER_USER_CONFIG', 'BLENDER_USER_SCRIPTS',
             'BLENDER_USER_DATAFILES', 'BLENDER_USER_EXTENSIONS', 'APPDATA', 'LOCALAPPDATA'):
    path = launch_profile.canonical(env[name])
    assert path.is_relative_to(environment_root.resolve()) and path.is_dir(), (name, path)
checks.append('Every Blender resource and user-data root is existing and isolated')
assert 'FRELLED_PROFILE_DIR' not in env and 'FRELLED_ISOLATED' not in env
assert env['FRELLED_TEST_DATA'] == str(OUT/'supplied-fits') and env['PYTHONNOUSERSITE'] == '1'
checks.append('Isolation retains explicit FITS inputs and ordinary source-session semantics')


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
                       ('Counted GPU failures', {'passed': 40, 'failed': 1}),
                       ('Recorded exception', {'error': 'failed assertion'}), ('Empty result', {})]:
    report.write_text(json.dumps(payload))
    rejected(label, lambda: validate_reports([report]), AssertionError)
report.write_text('{corrupt')
rejected('Malformed result fails', lambda: validate_reports([report]), json.JSONDecodeError)
rejected('Missing result fails', lambda: validate_reports([OUT/'missing.json']), FileNotFoundError)
report.write_text(json.dumps({'success': True, 'checks': ['expected injected failure was rejected']}))
validate_reports([report])
checks.append('Successful nonempty result accepted')
fixture = OUT/'fresh.blend'
fixture.write_bytes(b'Path validation fixture, not a Blender file')
assert blend_path({'blend': str(fixture)}, OUT) == fixture.resolve()
checks.append('Fresh per-run viewer paths are supported')
rejected('External retained viewers are rejected',
         lambda: blend_path({'blend': str(OUT.parent/'retained.blend')}, OUT), ValueError)
rejected('Missing fresh viewer is rejected',
         lambda: blend_path({'blend': str(OUT/'missing.blend')}, OUT), FileNotFoundError)
(OUT/'checks.json').write_text(json.dumps({'success': True, 'checks': checks}))
