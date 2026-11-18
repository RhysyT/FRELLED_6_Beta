"""Bounded source/extension import and bundled-interpreter dispatch checks."""
import ast
import importlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import types
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO/'FRELLED 6'
checks = {}


def package(name, folder):
    module = types.ModuleType(name)
    module.__path__ = [str(folder)]
    sys.modules[name] = module


sys.path.insert(0, str(SOURCE))
package('viewer', SOURCE/'viewer')
source = importlib.import_module('viewer.animation_modules')
for name in ('recipe','client','standalone'):
    assert getattr(source,name) is importlib.import_module('frelled_animation.'+name)
    checks['source '+name] = True
for name in list(sys.modules):
    if name == 'viewer' or name.startswith('viewer.') or name == 'frelled_animation' or name.startswith('frelled_animation.'):
        del sys.modules[name]
sys.path.remove(str(SOURCE))
for name in ('bl_ext','bl_ext.frelled_h','bl_ext.frelled_h.frelled_stage3h'):
    package(name, SOURCE)
package('bl_ext.frelled_h.frelled_stage3h.viewer', SOURCE/'viewer')
installed = importlib.import_module('bl_ext.frelled_h.frelled_stage3h.viewer.animation_modules')
for name in ('recipe','client','standalone'):
    assert getattr(installed,name).__name__ == 'bl_ext.frelled_h.frelled_stage3h.frelled_animation.'+name
    checks['installed '+name] = True
assert 'frelled_animation' not in sys.modules and 'viewer' not in sys.modules
checks['no global aliases'] = True
runner = REPO/'tools/stage3h_runner.py'
blender = REPO.parent/'Beta Release Testing/Blender/blender-5.2.1-windows-x64/blender.exe'
argv = [str(runner), str(blender), 'predecessor with spaces', '--ui-only']
with patch.object(sys,'argv',argv), patch.object(subprocess,'call',return_value=23) as call:
    try:
        runpy.run_path(str(runner), run_name='__main__')
    except SystemExit as exc:
        assert exc.code == 23
    else:
        raise AssertionError('Expected bundled Python dispatch')
    command = call.call_args.args[0]
    assert Path(command[0]) == blender.parent/'5.2/python/bin/python.exe'
    assert command[1:] == ['-I','-B',str(runner),*argv[1:]]
checks['bundled Python dispatch preserves arguments and exit status'] = True
for path in [*SOURCE.glob('viewer/animation_modules.py'), *REPO.glob('tools/*stage3h*.py'),
             *REPO.glob('tools/stage3h_extension/*.py')]:
    ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
checks['changed harness syntax'] = True
out = REPO/'docs/phase6-installation/stage3h/evidence/import-checks.json'
out.write_text(json.dumps(dict(passed=True, checks=checks),indent=2)+'\n',encoding='ascii')
print(str(len(checks))+' source/installed import, dispatch and syntax checks passed.')
