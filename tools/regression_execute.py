"""Child-process entry point. Never used to rewrite code or bypass assertions."""
import json
import os
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
arguments = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
script, complete, check_id, *arguments = arguments
os.environ['FRELLED_REGRESSION_CHECK'] = check_id
if '--contained' in arguments:
    arguments.remove('--contained')
    assert sys.stdin.readline() == 'FRELLED_START\n'
if 'bpy' in sys.modules:
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'FRELLED 6'))
    import launch_profile
    for resource in ('CONFIG', 'SCRIPTS', 'DATAFILES', 'EXTENSIONS'):
        expected = launch_profile.canonical(os.environ['BLENDER_USER_'+resource])
        actual = launch_profile.canonical(bpy.utils.user_resource(resource))
        assert actual == expected, f'Blender {resource} is not isolated: {actual}'
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    bpy.context.preferences.filepaths.temporary_directory = os.environ['TEMP']
sys.argv = [script, *arguments]
namespace = runpy.run_path(script, run_name='__main__')
manifest = json.loads((Path(__file__).with_name('regression_manifest.json')).read_text(encoding='utf-8'))
entry = next(item for item in manifest['checks'] if item['id'] == check_id)
reports = []
for report in entry.get('reports', []):
    path = Path(namespace[report['variable']])/report['file']
    data = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(data, dict):
        assert data.get('success', True) is not False and not data.get('error'), data
    reports.append(str(path))
Path(complete).write_text(json.dumps({'completed': True, 'reports': reports}), encoding='utf-8')
