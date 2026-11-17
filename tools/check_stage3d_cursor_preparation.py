"""Validate cursor package/probe preparation without executing Linux binaries."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import zipfile

REPO = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    builder = load('cursor_builder', REPO / 'tools/stage3d_cursor_bundle.py')
    runner = load('cursor_runner', REPO / 'tools/stage3d_cursor_runner.py')
    paths = load('work_paths', REPO / 'FRELLED 6/viewer/work_paths.py')
    os.environ['FRELLED_WORK_DIR'] = str(builder.ROOT / 'Work')
    out = paths.job('stage3d-cursor-preparation')
    checks = {}
    data = (builder.ROOT / 'Downloads/native-linux' / builder.FILENAME).read_bytes()
    assert hashlib.sha256(data).hexdigest() == builder.EXPECTED
    library, notice, control, info = builder.unpack(data)
    assert info['machine'] == 'AMD64' and info['soname'] == 'libxcb-cursor.so.0'
    assert 'GLIBC_2.8' in info['glibc_versions'] and notice and 'Version: 0.1.1-4ubuntu1' in control
    checks['official_package_checksum_control_and_elf'] = True
    for value in (b'not an ar archive', b'!<arch>\n' + b'0'*60):
        try: builder.ar_members(value)
        except ValueError: pass
        else: raise AssertionError('Malformed ar accepted')
    invalid = bytearray(library); invalid[18:20] = b'\0\0'
    try: builder.elf_info(bytes(invalid))
    except ValueError: pass
    else: raise AssertionError('Wrong ELF architecture accepted')
    checks['malformed_archive_and_architecture_rejection'] = True
    assert runner.private_library_path('/test path/lib', '') == '/test path/lib'
    assert runner.private_library_path('/private/lib', '/old/lib') == '/private/lib:/old/lib'
    checks['child_library_path_prefix_and_no_empty_fallback'] = True
    qt = out / 'qt'
    if os.name == 'nt':
        qt = Path('\\\\?\\' + str(qt))
    for name, version in (('stage3d-qt-good', '6.9.3'), ('stage3d-qt-wrong-version', '6.11.2')):
        job = qt / 'Beta Release Testing' / name
        site = job / 'extensions/.local/lib/python3.13/site-packages'
        plugin = site / 'PySide6/Qt/plugins/platforms/libqxcb.so'
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(b'fixture only')
        (job / 'imports.json').write_text(json.dumps(dict(passed=True, runtime_qt=version)))
        (job / 'offscreen.json').write_text(json.dumps(dict(passed=True)))
    chosen, site = runner.select_site(qt, '6.9.3')
    assert chosen.name == 'stage3d-qt-good'
    checks['prior_site_selection_rejects_wrong_candidate'] = True
    folder = builder.ROOT / 'Stage3D/FRELLED_Linux_Stage3D_Cursor'
    manifest = runner.verify(folder)
    assert (folder / 'lib/libxcb-cursor.so.0').read_bytes() == library
    checks['bundle_hashes_and_unmodified_library'] = True
    with zipfile.ZipFile(builder.ROOT / 'Packages/FRELLED_Linux_Stage3D_Cursor.zip') as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(manifest['files']) + 1
        for name, item in manifest['files'].items():
            assert hashlib.sha256(archive.read(folder.name + '/' + name)).hexdigest() == item['sha256']
    checks['final_zip_crcs_and_member_hashes'] = True
    ast.parse((REPO / 'tools/stage3d_cursor_runner.py').read_text(encoding='ascii'), feature_version=(3,8))
    checks['controller_python38_syntax'] = True
    result = dict(passed=True, checks=checks, native_execution=False,
        note='Preparation validated on Windows. Linux loader and GUI need the native follow-up.')
    (out / 'checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
    print('Preparation results:', out)
    print(json.dumps(result,indent=2))
    return out


if __name__ == '__main__':
    main()
