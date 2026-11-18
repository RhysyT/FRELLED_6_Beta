"""Focused safety checks for release isolation, tamper refusal and profile locks."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    helper = load('profile', ROOT / 'FRELLED 6/launch_profile.py')
    bootstrap = load('bootstrap', ROOT / 'tools/release/bootstrap.py')
    runtime = load('locations', ROOT / 'FRELLED 6/viewer/runtime_locations.py')
    dependencies = load('dependencies', ROOT / 'FRELLED 6/installed_dependencies.py')
    checks = []
    for path in [ROOT / 'tools/build_release.py', * (ROOT / 'tools/release').glob('*.py'),
                 ROOT / 'FRELLED 6/launch_profile.py', ROOT / 'FRELLED 6/viewer/runtime_locations.py']:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    checks.append('release Python parses')
    base = ROOT.parent / 'Beta Release Testing/B4'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='contract-', dir=base) as name:
        folder = Path(name)
        kit = folder / 'kit'; kit.mkdir()
        (kit / 'payload').write_text('original')
        (kit / 'kit.json').write_text(json.dumps(dict(files={'payload':bootstrap.sha(kit / 'payload')})))
        bootstrap.verify(kit)
        (kit / 'payload').write_text('changed')
        try:
            bootstrap.verify(kit)
            raise AssertionError('Changed kit accepted')
        except ValueError:
            pass
        checks.append('changed setup payload refused')
        (kit / 'kit.json').write_text(json.dumps(dict(files={'../outside':'0' * 64})))
        try:
            bootstrap.verify(kit)
            raise AssertionError('Escaping path accepted')
        except ValueError:
            pass
        checks.append('escaping setup member refused')
        lock = folder / 'pins.json'; lock.write_text(json.dumps({'scipy':'1.18.1'}))
        with patch.object(dependencies.metadata, 'version', return_value=None):
            try:
                dependencies.check(lock)
                raise AssertionError('Invalid package metadata accepted')
            except ValueError as exc:
                assert 'scipy' in str(exc) and 'metadata' in str(exc)
        checks.append('invalid dependency metadata names the package')
        with patch.object(bootstrap, 'HERE', kit):
            try:
                bootstrap.validate_profile(kit / 'nested', folder / 'blender/blender.exe')
                raise AssertionError('Profile inside kit accepted')
            except ValueError:
                pass
            occupied = folder / 'occupied'; occupied.mkdir(); (occupied / 'personal').write_text('keep')
            try:
                bootstrap.validate_profile(occupied, folder / 'blender/blender.exe')
                raise AssertionError('Unowned nonempty profile accepted')
            except ValueError:
                pass
        checks.append('unowned/profile overlap refused')
        profile = folder / 'profile (β)'
        script = ('import importlib.util,sys; from pathlib import Path; '
                  's=importlib.util.spec_from_file_location("p",sys.argv[1]); '
                  'm=importlib.util.module_from_spec(s); s.loader.exec_module(m); '
                  'context=m.profile_operation(Path(sys.argv[2])); '
                  'context.__enter__(); context.__exit__(None,None,None)')
        command = [sys.executable, '-I', '-B', '-c', script, str(ROOT / 'FRELLED 6/launch_profile.py'), str(profile)]
        with helper.profile_operation(profile):
            p = subprocess.run(command, capture_output=True, text=True)
            assert p.returncode and 'already running' in p.stderr
        assert subprocess.run(command, capture_output=True).returncode == 0
        checks.append('concurrent process refused and lock reusable')
        private = folder / 'libxcb-cursor.so.0'; private.write_bytes(b'fixture')
        before = dict(os.environ)
        with patch.object(runtime.sys, 'platform', 'linux'), patch.object(runtime, 'resource', return_value=private), \
             patch('ctypes.util.find_library', return_value=None):
            env = runtime.spectrum_environment()
            assert env['LD_LIBRARY_PATH'].startswith(str(folder)) and env['QT_API'] == 'pyside6'
        assert dict(os.environ) == before
        with patch.object(runtime.sys, 'platform', 'linux'), patch.object(runtime, 'resource', return_value=private), \
             patch('ctypes.util.find_library', return_value='libxcb-cursor.so.0'):
            assert runtime.spectrum_environment().get('LD_LIBRARY_PATH') == os.environ.get('LD_LIBRARY_PATH')
        checks.append('private cursor fallback scoped to child and system preferred')
    print(json.dumps(dict(passed=True, checks=checks), indent=2))


if __name__ == '__main__':
    main()
