"""Executed by clean Blender only, with all user resources below the test root."""
import importlib
import importlib.metadata as metadata
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import addon_utils
import bpy

ROOT = Path(os.environ['FRELLED_STAGE2_ROOT']).resolve()
PKG = 'bl_ext.frelled_stage2.frelled_stage2_probe'


def owned(path):
    value = os.path.realpath(path)
    if value.startswith('\\\\?\\'):
        value = value[4:]
    path = Path(value)
    assert path.is_relative_to(ROOT), path
    return path


def main():
    bpy.context.preferences.use_preferences_save = False
    for key, kind in (('BLENDER_USER_CONFIG', 'CONFIG'), ('BLENDER_USER_SCRIPTS', 'SCRIPTS'),
                      ('BLENDER_USER_DATAFILES', 'DATAFILES'), ('BLENDER_USER_EXTENSIONS', 'EXTENSIONS')):
        assert owned(bpy.utils.user_resource(kind)) == owned(os.environ[key]), (key, bpy.utils.user_resource(kind))
    mode = sys.argv[sys.argv.index('--')+1]
    result = dict(mode=mode, blender=bpy.app.version_string,
                  config=bpy.utils.user_resource('CONFIG'), extensions=bpy.utils.user_resource('EXTENSIONS'))
    if mode == 'setup':
        preferences = bpy.context.preferences
        for repo in list(preferences.extensions.repos):
            preferences.extensions.repos.remove(repo)
        directory = owned(Path(bpy.utils.user_resource('EXTENSIONS')) / 'frelled_stage2')
        directory.mkdir(parents=True, exist_ok=True)
        repo = preferences.extensions.repos.new(name='FRELLED Stage 2', module='frelled_stage2',
            custom_directory=str(directory))
        repo.use_custom_directory = True
        repo.use_remote_url = False
        bpy.ops.wm.save_userpref()
        result['repo'] = repo.directory
    elif mode in ('project-save', 'project-reopen'):
        filepath = owned(ROOT / 'Work/stage2-empty-project.blend')
        filepath.parent.mkdir(parents=True, exist_ok=True)
        if mode == 'project-save':
            bpy.context.scene['frelled_stage2_document'] = True
            assert not any(text.use_module for text in bpy.data.texts)
            bpy.ops.wm.save_as_mainfile(filepath=str(filepath), check_existing=False)
        else:
            bpy.ops.wm.open_mainfile(filepath=str(filepath), load_ui=False)
            assert bpy.context.scene.get('frelled_stage2_document') is True
            assert hasattr(bpy.types.Scene, 'frelled_stage2_ready')
            assert hasattr(bpy.types, 'FRELLED_STAGE2_PT_probe')
            assert not any(text.use_module for text in bpy.data.texts)
        result.update(filepath=str(filepath), installed_registration_present=True, embedded_startup=False)
    elif mode == 'removed':
        assert not hasattr(bpy.types.Scene, 'frelled_stage2_ready')
        assert not hasattr(bpy.types, 'FRELLED_STAGE2_PT_probe')
        assert not owned(Path(bpy.utils.user_resource('EXTENSIONS')) / 'frelled_stage2/frelled_stage2_probe').exists()
        absent = []
        for name in ('astropy', 'scipy', 'pyside6-essentials', 'shiboken6'):
            try:
                metadata.version(name)
            except metadata.PackageNotFoundError:
                absent.append(name)
            else:
                raise AssertionError(f'Dependency left discoverable after removal: {name}')
        result['dependency_metadata_absent'] = absent
        result['package_and_registration_absent'] = True
    else:
        module = importlib.import_module(PKG)
        if mode == 'lifecycle':
            cycles = []
            for index in range(3):
                addon_utils.disable(PKG, default_set=True)
                assert not hasattr(bpy.types.Scene, 'frelled_stage2_ready')
                assert not hasattr(bpy.types, 'FRELLED_STAGE2_PT_probe')
                assert addon_utils.enable(PKG, default_set=True) is not None
                assert hasattr(bpy.types.Scene, 'frelled_stage2_ready')
                assert hasattr(bpy.types, 'FRELLED_STAGE2_PT_probe')
                cycles.append(index+1)
            result['cycles'] = cycles
        else:
            assert hasattr(bpy.types.Scene, 'frelled_stage2_ready'), 'Extension did not persist enabled across restart'
            pins = json.loads(Path(module.__file__).with_name('pins.json').read_text())
            result['pins'] = {name: metadata.version(name) for name in pins}
            assert result['pins'] == pins
            numpy = importlib.import_module('numpy')
            result['numpy'] = dict(version=numpy.__version__, path=numpy.__file__)
            assert owned(numpy.__file__).is_relative_to(ROOT / 'Blender')
            imports = ['astropy', 'astropy_healpix', 'scipy', 'skimage', 'PIL', 'matplotlib', 'parmap']
            result['module_paths'] = {name: importlib.import_module(name).__file__ for name in imports}
            assert all(owned(path).is_relative_to(ROOT / 'Profiles') for path in result['module_paths'].values())
            site = owned(Path(bpy.utils.user_resource('EXTENSIONS')) / '.local/lib/python3.13/site-packages')
            python = ROOT / 'Blender/blender-5.2.1-windows-x64/5.2/python/bin/python.exe'
            spec = importlib.util.spec_from_file_location('stage2_work_paths',
                Path(module.__file__).parent / 'viewer_fixture/work_paths.py')
            work_paths = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(work_paths)
            output = work_paths.directory(mode)
            command = [str(python), '-I', '-B', str(Path(module.__file__).with_name('worker_probe.py')),
                       '--site', str(site), '--output', str(output)]
            if mode == 'qt':
                command.append('--qt')
            worker = subprocess.run(command, env=os.environ.copy(), text=True, capture_output=True,
                                    timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
            result['worker'] = dict(returncode=worker.returncode, stdout=worker.stdout, stderr=worker.stderr)
            assert worker.returncode == 0, result['worker']
        bpy.ops.wm.save_userpref()
    path = owned(ROOT / 'Results' / f'{mode}.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print('Stage 2 Blender check passed:', mode, flush=True)


main()
