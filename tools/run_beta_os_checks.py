"""Run a focused Blender script with disposable, isolated user resources."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('script')
parser.add_argument('--name', required=True)
parser.add_argument('--gui', action='store_true')
args = parser.parse_args()
spec = importlib.util.spec_from_file_location('work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paths)
os.environ['FRELLED_WORK_DIR'] = str(REPO.parent/'Beta Release Testing/OS1')
root = paths.directory(args.name)
assert len(str(root/'resources/extensions')) < 180
env = os.environ.copy()
for key, leaf in [('CONFIG', 'config'), ('SCRIPTS', 'scripts'),
                  ('DATAFILES', 'datafiles'), ('EXTENSIONS', 'extensions')]:
    directory = root/'resources'/leaf
    directory.mkdir(parents=True, exist_ok=True)
    env['BLENDER_USER_'+key] = str(directory)
for key in ('APPDATA', 'LOCALAPPDATA', 'TEMP', 'TMP', 'MPLCONFIGDIR'):
    directory = root/key.lower()
    directory.mkdir(exist_ok=True)
    env[key] = str(directory)
env['PYTHONDONTWRITEBYTECODE'] = '1'
env['PYTHONNOUSERSITE'] = '1'
env['FRELLED_OS_CHECK_OUT'] = str(root)
env['FRELLED_IMAGE_REPOSITORY'] = str(root/'repository')
env['FRELLED_MANAGEMENT_SETTINGS'] = str(root/'management.json')
assert len(str(root/'repository/sets'/('f'*64)/'XY/plane_000001.png')) < 240
env['FRELLED_REGRESSION_RUN'] = str(paths.directory(args.name+'/regression'))
env['FRELLED_REGRESSION_CHECK'] = args.name
env['FRELLED_TEST_PYTHON'] = str(REPO.parent/'blender-5.2.1-windows-x64/5.2/python/bin/python.exe')
assert len(str(root/'regression/legacy/viewer-checks/scientific-maps/maps.blend')) < 240
blender = REPO.parent/'blender-5.2.1-windows-x64/blender.exe'
command = [str(blender)]
if not args.gui:
    command += ['--background']
elif env.get('FRELLED_UX_MANUAL') != '1':
    command += ['--enable-event-simulate']
command += ['--factory-startup', '--enable-autoexec' if args.gui else '--disable-autoexec', '--python-exit-code', '1',
            '--python-expr', f'import sys; sys.path.insert(0, {str(REPO/"tools")!r})',
            '--python', str(REPO/args.script)]
with (root/'blender.log').open('w', encoding='utf-8') as log:
    result = subprocess.run(command, env=env, cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
print('BLENDER_CHECK', args.name, 'exit', result.returncode, 'log', root/'blender.log')
print((root/'blender.log').read_text(encoding='utf-8', errors='replace')[-3500:])
failed = result.returncode != 0
if Path(args.script).name.startswith(('check_beta_', 'review_beta_')):
    receipts = list(root.rglob('checks.json'))
    failed |= not receipts
    for receipt in receipts:
        report = json.loads(receipt.read_text())
        failed |= bool(report.get('failure')) or report.get('passed') is not True
raise SystemExit(1 if failed else 0)
