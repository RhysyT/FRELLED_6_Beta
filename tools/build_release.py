"""Build recorded offline FRELLED candidates from Git, never the live runtime.

Outputs and download caches are confined to ../Beta Release Testing. No pip,
system setup, publication or installation occurs in this builder.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import email
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')


def fetch(row, cache, online):
    path = cache / row['filename']
    if path.is_file():
        if path.stat().st_size != row['size'] or sha(path) != row['sha256']:
            raise ValueError('Existing cached input is changed. Preserve/inspect it: ' + str(path))
        return path
    if not online:
        raise ValueError('Missing verified cache input. Re-run with --fetch: ' + str(path))
    cache.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + '.part')
    last = time.monotonic()
    print('Fetching ' + row['filename'], flush=True)
    with urllib.request.urlopen(row['url'], timeout=60) as response, partial.open('wb') as dest:
        total = 0
        for block in iter(lambda: response.read(1024 * 1024), b''):
            dest.write(block)
            total += len(block)
            if time.monotonic() - last > 15:
                print(row['filename'] + ': ' + str(total // (1024 * 1024)) + ' MiB', flush=True)
                last = time.monotonic()
    if partial.stat().st_size != row['size'] or sha(partial) != row['sha256']:
        raise ValueError('Downloaded input failed its recorded size/hash: ' + str(partial))
    partial.replace(path)
    return path


def inventory(folder, exclude=()):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and p.relative_to(folder).as_posix() not in exclude}


def archive(folder, destination):
    """One enclosing folder, deterministic metadata, verified exact member set."""
    paths = sorted(p for p in folder.rglob('*') if p.is_file())
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_STORED) as z:
        for p in paths:
            info = zipfile.ZipInfo(folder.name + '/' + p.relative_to(folder).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if p.suffix == '.sh' else 0o100644) << 16
            # Stream large source archives rather than holding them in RAM.
            with z.open(info, 'w', force_zip64=True) as dest, p.open('rb') as source:
                shutil.copyfileobj(source, dest, 1024 * 1024)
    with zipfile.ZipFile(destination) as z:
        expected = {folder.name + '/' + p.relative_to(folder).as_posix() for p in paths}
        if set(z.namelist()) != expected or len(z.namelist()) != len(expected) or z.testzip():
            raise ValueError('Archive member/CRC verification failed: ' + str(destination))
    return dict(filename=destination.name, bytes=destination.stat().st_size, sha256=sha(destination), files=len(paths))


SOURCE_GROUPS = ['FRELLED 6/viewer', 'FRELLED 6/frelled_animation', 'FRELLED 6/docs', 'FRELLED 6/tools',
              'FRELLED 6/examples', 'FRELLED 6/work/miriad-reference/upstream', 'tools', 'docs',
              'FRELLED 6/launch_profile.py', 'FRELLED 6/installed_dependencies.py', 'FRELLED 6/extension_entry.py',
              'FRELLED 6/FRELLED_v6.0.0_dev.blend', 'FRELLED 6/Open_FRELLED_v6.0.0_dev.cmd',
              'FRELLED 6/Open_FRELLED_v6.0.0_dev.sh', 'Open_FRELLED.cmd', 'Open_FRELLED.sh',
              'Start_FRELLED.cmd', 'Start_FRELLED.sh', 'Installation Roadmap.md', '.gitattributes',
              '.gitignore', 'LICENSE', 'LICENSING.md']


def export(revision, destination):
    content = subprocess.check_output(['git', 'archive', revision, '--', *SOURCE_GROUPS], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(content), mode='r:') as tar:
        for member in tar:
            if not member.isfile() or member.name == 'docs/TechGuide.md':
                continue
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or '..' in relative.parts or member.name.endswith(('.blend1', '.pyc')):
                raise ValueError('Unexpected source archive member: ' + member.name)
            path = destination.joinpath(*relative.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(tar.extractfile(member).read())
    return inventory(destination)


def delivery_inputs(manual, sample, changelog=None):
    """Select explicit external delivery inputs without collecting adjacent files."""
    files = {}
    if manual:
        manual = Path(manual).resolve(strict=True)
        marker = manual / '_meta/.frelled-html-export.json'
        if not marker.is_file():
            marker = manual / '.frelled-html-export.json'
        report = json.loads(marker.read_text(encoding='utf-8'))
        if not report.get('success') or report.get('warnings'):
            raise ValueError('The HTML manual must have a successful, warning-free export report.')
        if 'index.html' not in report['files'] or 'manual/index.html' not in report['files']:
            raise ValueError('The HTML manual is missing its entry pages.')
        for name in report['files']:
            relative = PurePosixPath(name)
            if relative.is_absolute() or '..' in relative.parts or '\\' in name or ':' in name:
                raise ValueError('Unsafe HTML manual member: ' + name)
            path = manual.joinpath(*relative.parts).resolve(strict=True)
            if not path.is_relative_to(manual) or not path.is_file():
                raise ValueError('HTML manual input escapes its export folder: ' + name)
            key = 'HTML_Manual/' + relative.as_posix()
            if key in files:
                raise ValueError('Duplicate HTML manual member: ' + name)
            files[key] = path
    if sample:
        sample = Path(sample).resolve(strict=True)
        if sample.name != 'M33.fits' or not sample.is_file():
            raise ValueError('Only the explicitly approved M33.fits sample may be bundled.')
        files['Examples/M33.fits'] = sample
    if changelog:
        changelog = Path(changelog).resolve(strict=True)
        if not changelog.is_file() or changelog.name.lower() != 'changelog.txt':
            raise ValueError('Select the explicit Changelog.txt release input.')
        files['Changelog.txt'] = changelog
    return {name: dict(path=path, sha256=sha(path)) for name, path in files.items()}


def copy_delivery_inputs(files, destination):
    for name, row in files.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(row['path'], target)
        if sha(target) != row['sha256']:
            raise ValueError('Delivery input changed during construction: ' + name)


def run_blender(blender, helper, profile, output, label, args):
    env = helper.environment(profile)
    log = output / (label + '.log')
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run([str(blender), '--background', '--factory-startup', '--disable-autoexec',
                                 '--python-exit-code', '1', *args], env=env, stdout=stream,
                                stderr=subprocess.STDOUT, timeout=240)
    if result.returncode:
        raise RuntimeError(label + ' failed. See ' + str(log))


def source_notices(source_paths):
    """Retain upstream notices even when a binary wheel omits its licence files."""
    result = []
    for archive_path in source_paths:
        component = 'pyside' if archive_path.name.startswith('pyside') else 'qt'
        cache = TESTING / 'Downloads/release-notices' / (component + '-' + sha(archive_path)[:12])
        index = cache / 'index.json'
        if index.is_file():
            record = json.loads(index.read_text())
            if record['archive_sha256'] != sha(archive_path) or any(sha(cache / r['file']) != r['sha256'] for r in record['files']):
                raise ValueError('Changed cached source notice collection')
        else:
            if cache.exists():
                raise ValueError('Incomplete source notice cache. Preserve/inspect: ' + str(cache))
            cache.mkdir(parents=True)
            print('Collecting upstream notices: ' + archive_path.name, flush=True)
            rows = []
            with tarfile.open(archive_path, 'r|xz') as tar:
                for member in tar:
                    name = PurePosixPath(member.name)
                    leaf = name.name.lower()
                    wanted = (any(word in leaf for word in ('license', 'licence', 'copying', 'copyright', 'notice'))
                              or leaf == 'qt_attribution.json' or ('3rdparty' in name.parts and leaf.startswith('readme')))
                    if member.isfile() and wanted and member.size <= 8 * 1024 * 1024:
                        data = tar.extractfile(member).read()
                        filename = hashlib.sha256(member.name.encode()).hexdigest()[:16] + '-' + name.name[:60]
                        (cache / filename).write_bytes(data)
                        rows.append(dict(file=filename, original_path=member.name, sha256=hashlib.sha256(data).hexdigest()))
            if not rows:
                raise ValueError('No upstream notices collected')
            record = dict(component=component, archive=archive_path.name, archive_sha256=sha(archive_path), files=rows)
            write(index, record)
        result.append((cache, record))
    return result


def notices(wheels, staging, sources, upstream_notices):
    components = {}
    retained = []
    for cache, record in upstream_notices:
        destination = staging / 'licenses/upstream' / record['component']
        destination.mkdir(parents=True)
        excluded = {'.py', '.cpp', '.cc', '.c', '.h', '.hpp', '.js', '.ts', '.qml', '.qdoc',
                    '.sh', '.bat', '.png', '.svg', '.qrc', '.sha1', '.gif', '.jpg'}
        rows = [r for r in record['files'] if PurePosixPath(r['original_path']).suffix.lower() not in excluded]
        # Preserve the original notice bytes, while avoiding thousands of tiny
        # installed files (and their Windows directory-rename contention).
        indexed = []
        with (destination / 'NOTICES.txt').open('wb') as stream:
            for row in rows:
                stream.write(('\n===== ' + row['original_path'] + ' =====\n').encode('utf-8'))
                data = (cache / row['file']).read_bytes()
                offset = stream.tell()
                stream.write(data)
                stream.write(b'\n')
                indexed.append(dict(original_path=row['original_path'], sha256=row['sha256'], offset=offset, size=len(data)))
        write(destination / 'index.json', dict(record, files=indexed,
            collection='NOTICES.txt contains concatenated original bytes. Offsets/sizes and hashes recover each original notice.'))
        retained.append(dict(component=record['component'], files=len(rows),
                             index=(destination / 'index.json').relative_to(staging).as_posix()))
    for name, path in sorted(wheels.items()):
        with zipfile.ZipFile(path) as z:
            metadata = email.message_from_bytes(z.read(next(n for n in z.namelist() if n.endswith('.dist-info/METADATA'))))
            copied = []
            binaries = []
            for entry in z.namelist():
                leaf = PurePosixPath(entry).name.lower()
                if entry.endswith(('.dll', '.so', '.dylib')) or '.so.' in leaf:
                    binaries.append(entry)
                if not entry.endswith('/') and (any(word in leaf for word in ('license', 'licence', 'copying', 'copyright', 'notice'))
                                                or '/licenses/' in entry.lower()):
                    if '..' in PurePosixPath(entry).parts:
                        raise ValueError('Unsafe wheel notice path')
                    dest = staging / 'licenses/wheels' / name / entry
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(entry))
                    copied.append(dest.relative_to(staging).as_posix())
            if name in ('pyside6-essentials', 'shiboken6'):
                copied.extend(r['index'] for r in retained)
            if not copied:
                raise ValueError('No notices found in ' + path.name)
            components[name] = dict(version=str(metadata['Version']), wheel=path.name, sha256=sha(path),
                license_expression=str(metadata.get('License-Expression') or metadata.get('License', '')),
                notices=copied, native_members=binaries)
    write(staging / 'redistribution.json', dict(schema=1, components=components, sources=sources, upstream_notice_collections=retained,
        source_delivery='Provide the same-version developer download and exact upstream source links beside the binary downloads. Retain verified source archives as a fallback.',
        original_code='GPL-3.0-or-later', inherited_spectral_algorithms='GPL-2.0-or-later',
        blender='External download. Blender and its stock libraries are not redistributed in these kits.'))
    (staging / 'THIRD_PARTY_NOTICES.md').write_text(
        '# Third-party notices\n\nFRELLED retains the licences and credits of its dependencies.\n'
        'The unchanged wheels contain their original notices. Copies are under licenses/wheels/.\n'
        'redistribution.json lists the exact versions, wheel hashes, native members and notice paths.\n'
        'MIRIAD spectral provenance and its original notice are under licenses/miriad/.\n'
        'The Linux cursor library retains its original MIT/X Consortium notice.\n\n'
        'SOURCES.md links to the exact Qt 6.9.3 and PySide/shiboken 6.9.3 source archives,\n'
        'including their build scripts and bundled third-party source/notices.\n'
        'Copies of upstream notices are also under licenses/upstream/. This collection includes\n'
        'notices for some unshipped source modules. Native wheel member lists identify what ships.\n'
        'Sources and instructions are described in SOURCES.md. Third-party terms remain authoritative.\n', encoding='utf-8')


def wrappers(folder, platform):
    for name, action in [('Install_FRELLED', 'install'), ('Start_FRELLED', 'start'),
                         ('Remove_FRELLED', 'remove'), ('Prepare_Development', 'prepare-dev'),
                         ('Start_Development', 'start-dev'), ('Remove_Development', 'remove-dev')]:
        installing = action in ('install', 'prepare-dev')
        if platform == 'windows-x64':
            text = ('@echo off\nsetlocal DisableDelayedExpansion\n'
                    'if not defined FRELLED_BLENDER for %%I in (blender.exe) do set "FRELLED_BLENDER=%%~$PATH:I"\n'
                    'if not defined FRELLED_BLENDER goto missing\n'
                    'if not exist "%FRELLED_BLENDER%" goto missing\n'
                    'set "FRELLED_SERIES="\n'
                    'for /f "tokens=1,2" %%I in (\'""%FRELLED_BLENDER%" --version"\') do if "%%I"=="Blender" for /f "tokens=1,2 delims=." %%K in ("%%J") do set "FRELLED_SERIES=%%K.%%L"\n'
                    'if not defined FRELLED_SERIES goto python_missing\n'
                    'for %%I in ("%FRELLED_BLENDER%") do set "FRELLED_PYTHON=%%~dpI%FRELLED_SERIES%\\python\\bin\\python.exe"\n'
                    'if not exist "%FRELLED_PYTHON%" goto python_missing\n'
                    '"%FRELLED_PYTHON%" -I -B "%~dp0bootstrap.py" ' + action + ' --blender "%FRELLED_BLENDER%" %*\n'
                    + ('if not "%errorlevel%"=="0" exit /b %errorlevel%\necho Installation complete\nexit /b 0\n' if installing
                       else 'exit /b %errorlevel%\n') +
                    ':python_missing\n'
                    'echo The Python supplied with the selected Blender could not be found.\n'
                    'exit /b 1\n:missing\n'
                    'echo To select Blender, set FRELLED_BLENDER to the full path of blender.exe.\n'
                    'exit /b 1\n')
            (folder / (name + '.cmd')).write_bytes(text.replace('\n', '\r\n').encode('utf-8'))
        else:
            text = ('#!/bin/sh\nset -eu\n'
                    'kit=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)\n'
                    'FRELLED_BLENDER=${FRELLED_BLENDER:-$(command -v blender || true)}\n'
                    'if [ -z "$FRELLED_BLENDER" ] || [ ! -x "$FRELLED_BLENDER" ]; then\n'
                    '    printf "%s\\n" "To select Blender, set FRELLED_BLENDER to its full executable path." >&2\n'
                    '    exit 1\nfi\n'
                    'blender_dir=$(CDPATH= cd -- "$(dirname -- "$FRELLED_BLENDER")" && pwd -P)\n'
                    'blender_series=$("$FRELLED_BLENDER" --version | sed -n \'1s/^Blender \\([0-9]*\\.[0-9]*\\).*/\\1/p\')\n'
                    'python=\n'
                    'if [ -n "$blender_series" ]; then\n'
                    '    for candidate in "$blender_dir/$blender_series/python/bin"/python[0-9]*; do\n'
                    '        [ -x "$candidate" ] || continue\n'
                    '        case "${candidate##*/}" in *-*) continue ;; esac\n'
                    '        python=$candidate\n'
                    '        break\n'
                    '    done\n'
                    'fi\n'
                    'if [ -z "$python" ]; then\n'
                    '    printf "%s\\n" "The Python supplied with the selected Blender could not be found." >&2\n'
                    '    exit 1\nfi\n'
                    + ('' if installing else 'exec ') + '"$python" -I -B "$kit/bootstrap.py" ' + action +
                    ' --blender "$FRELLED_BLENDER" "$@"\n'
                    + ('printf "%s\\n" "Installation complete"\n' if installing else ''))
            path = folder / (name + '.sh')
            path.write_text(text, encoding='utf-8', newline='\n')
            path.chmod(0o755)


def setup_readme(version, target, developer_name, developer_url, *, html_manual=False, sample_fits=False):
    readme = ('FRELLED ' + version + ' (' + target + ')\n\n'
        'This setup ZIP contains a Blender extension ZIP. The outer ZIP is not the add-on file.\n'
        'To use the tested isolated route, select a separate Blender 5.2.1 installation with FRELLED_BLENDER.\n'
        'Other Blender/Python versions produce a warning. You can choose whether to continue installation.\n'
        'Install_FRELLED installs or updates this profile. A successful install reports "Installation complete".\n'
        'Start_FRELLED opens the viewer. On first use, choose a working folder. Projects may be stored elsewhere.\n'
        'To remove the extension, close FRELLED and use Remove_FRELLED. Your work and settings are retained.\n'
        'On Linux these entry points can be run with sh, for example:\n'
        'FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Install_FRELLED.sh\n'
        'FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Start_FRELLED.sh\n\n'
        'On Windows, in a Command Prompt opened in this setup folder, for example:\n'
        'set "FRELLED_BLENDER=C:\\Programs\\blender-5.2.1-windows-x64\\blender.exe"\n'
        'Install_FRELLED.cmd\nStart_FRELLED.cmd\n\n'
        'Or in Windows PowerShell opened in this setup folder:\n'
        '$env:FRELLED_BLENDER = \'C:\\Programs\\blender-5.2.1-windows-x64\\blender.exe\'\n'
        '.\\Install_FRELLED.cmd\n.\\Start_FRELLED.cmd\n\n'
        'The setup folder can move after installation. Moving Blender or the installed profile requires\n'
        'selecting the intended locations, reinstalling if needed, opening the project with Start_FRELLED\n'
        'and saving through FRELLED to regenerate its owned reopen file. Custom launchers are protected.\n'
        'An optional --profile chooses another dedicated profile. No system Python or pip is required.\n\n'
        'Optional developer material: ' + developer_name + '\n' + developer_url + '\n'
        'This is a planned release-asset link until publication. Local builders supply the sibling file.\n'
        'The developer and third-party-source downloads accompany this candidate. See SOURCES.md.\n'
        'Qt 6.9.3 is the initial limited-beta baseline. Newer Linux desktop support is still being tested.\n')
    if html_manual:
        readme += '\nTo read the offline manual, open HTML_Manual/index.html in a web browser.\n'
    if sample_fits:
        readme += 'The example cube is Examples/M33.fits. To try it, select it through the FITS loading controls.\n'
    return readme


def build(args):
    revision = subprocess.check_output(['git', 'rev-parse', args.revision + '^{commit}'], cwd=ROOT, text=True).strip()
    extras = delivery_inputs(args.html_manual, args.sample_fits, args.changelog)
    extra_hashes = {name: row['sha256'] for name, row in extras.items()}
    output = TESTING / 'B4' / args.job
    if not args.job.isalnum() or len(args.job) > 16 or output.exists():
        raise ValueError('Choose a new short alphanumeric --job, preserving earlier outputs.')
    output.mkdir(parents=True)
    source = output / 'source'
    selected = export(revision, source)
    release = source / 'tools/release'
    lock = json.loads((source / 'docs/phase6-installation/stage4a/candidate-dependencies.json').read_text())
    source_lock = json.loads((release / 'third_party_sources.json').read_text())['sources']
    helper_spec = importlib.util.spec_from_file_location('_build_profile', source / 'FRELLED 6/launch_profile.py')
    helper = importlib.util.module_from_spec(helper_spec); helper_spec.loader.exec_module(helper)
    blender = Path(args.blender).resolve(strict=True)
    # Required source archives are cached and hash-verified, independently of user wheels.
    with ThreadPoolExecutor(max_workers=2) as pool:
        source_paths = list(pool.map(lambda r: fetch(r, TESTING / 'Downloads/release-sources', args.fetch), source_lock))
    upstream_notices = source_notices(source_paths)
    packages = output / 'packages'; packages.mkdir()
    sources_name = 'FRELLED-' + args.version + '-third-party-sources'
    sources_folder = output / sources_name; sources_folder.mkdir()
    for p in source_paths:
        shutil.copyfile(p, sources_folder / p.name)
    write(sources_folder / 'sources.json', source_lock)
    source_links = '\n'.join('- ' + r['filename'] + '\n  ' + r['url'] + '\n  SHA-256: ' + r['sha256'] for r in source_lock)
    sources_text = ('# Source delivery\n\nThe matching FRELLED developer download contains the original Python/build source.\n'
                    'The links below provide the exact unchanged upstream source archives, including\n'
                    'module/third-party source, notices and build scripts. Verified copies are retained\n'
                    'in ' + sources_name + '.zip as a fallback if upstream access becomes unavailable.\n'
                    'No Qt or PySide binary is modified.\n'
                    'Extract the source archives to obtain their README, build configuration and licence files.\n\n' + source_links + '\n')
    (sources_folder / 'README.md').write_text(sources_text, encoding='utf-8')
    artifacts = [archive(sources_folder, packages / (sources_name + '.zip'))]
    for target in args.target:
        rows = lock['targets'][target]['packages']
        wheels = {}
        for name, row in rows.items():
            row = dict(row)
            if 'url' not in row:
                cached = TESTING / 'Downloads/wheels' / row['filename']
                if not cached.exists() and args.fetch:
                    with urllib.request.urlopen(row['metadata_url'], timeout=45) as response:
                        metadata = json.load(response)
                    upstream = next(r for r in metadata['urls'] if r['filename'] == row['filename'])
                    if upstream['digests']['sha256'] != row['sha256']:
                        raise ValueError('Wheel publisher hash differs from the recorded lock')
                    row['url'] = upstream['url']
            wheels[name] = fetch(row, TESTING / 'Downloads/wheels', args.fetch)
        staging = output / ('extension-' + target); staging.mkdir()
        for package in ('viewer', 'frelled_animation'):
            dest = staging / package; dest.mkdir()
            for path in (source / 'FRELLED 6' / package).glob('*.py'):
                shutil.copyfile(path, dest / path.name)
        for filename in ('catalogue_html.html', 'catalogue_display.js'):
            shutil.copyfile(source / 'FRELLED 6/viewer' / filename, staging / 'viewer' / filename)
        shutil.copytree(source / 'FRELLED 6/docs/help', staging / 'docs/help')
        copy_delivery_inputs(extras, staging)
        for filename in ('launch_profile.py', 'installed_dependencies.py', 'extension_entry.py'):
            shutil.copyfile(source / 'FRELLED 6' / filename, staging / filename)
        wrapper = (source / 'tools/stage3h_extension/__init__.py').read_text()
        (staging / '__init__.py').write_text(wrapper.replace('Experimental installed-viewer lifecycle wrapper, without release launchers.',
            'FRELLED installed viewer lifecycle.').replace('installed prototype', 'installed viewer'), encoding='utf-8')
        shutil.copyfile(source / 'LICENSE', staging / 'LICENSE')
        shutil.copyfile(source / 'LICENSING.md', staging / 'LICENSING.md')
        miriad = staging / 'licenses/miriad'; miriad.mkdir(parents=True)
        shutil.copyfile(source / 'FRELLED 6/work/miriad-reference/upstream/LICENSE', miriad / 'LICENSE')
        (miriad / 'PROVENANCE.txt').write_text('CSIRO MIRIAD 1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d\n'
            'https://github.com/csiro/miriad/tree/1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d\n'
            'Retained source: developer bundle FRELLED 6/work/miriad-reference/upstream/\n', encoding='utf-8')
        if target == 'linux-x64':
            cursor = lock['targets'][target]['native_cursor']
            deb = fetch(dict(cursor['package'], filename=Path(cursor['package']['url']).name,
                             size=cursor['package']['bytes']), TESTING / 'Downloads/native-linux', args.fetch)
            spec = importlib.util.spec_from_file_location('_cursor', source / 'tools/stage3d_cursor_bundle.py')
            unpacker = importlib.util.module_from_spec(spec); spec.loader.exec_module(unpacker)
            library, notice, _, _ = unpacker.unpack(deb.read_bytes())
            native = staging / 'native/linux-x64'; native.mkdir(parents=True)
            (native / 'libxcb-cursor.so.0').write_bytes(library)
            notice_dir = staging / 'licenses/libxcb-cursor0'; notice_dir.mkdir()
            (notice_dir / 'copyright').write_bytes(notice)
            for data, name in [(library, 'lib/libxcb-cursor.so.0'), (notice, 'licenses/libxcb-cursor0/copyright')]:
                if hashlib.sha256(data).hexdigest() != cursor['files'][name]['sha256']:
                    raise ValueError('Cursor input hash mismatch')
            write(notice_dir / 'provenance.json', cursor['package'])
        wheel_dir = staging / 'wheels'; wheel_dir.mkdir()
        for path in wheels.values():
            shutil.copyfile(path, wheel_dir / path.name)
        notices(wheels, staging, source_lock, upstream_notices)
        (staging / 'SOURCES.md').write_text(sources_text, encoding='utf-8')
        write(staging / 'dependency_pins.json', {name:r['version'] for name,r in rows.items()})
        manifest = ('schema_version = "1.0.0"\nid = "frelled"\nversion = ' + json.dumps(args.version) + '\n'
            'name = "FRELLED"\ntagline = "Explore and analyse astronomical FITS cubes"\n'
            'maintainer = "Rhys Taylor"\ntype = "add-on"\nblender_version_min = "4.2.0"\n'
            'license = ["SPDX:GPL-3.0-or-later"]\n'
            'platforms = [' + json.dumps(target) + ']\n'
            'wheels = ' + json.dumps(['./wheels/' + p.name for p in wheels.values()]) + '\n'
            '[permissions]\nfiles = "Read FITS data and save projects and scientific maps"\n'
            'network = "Query astronomical catalogues and surveys when requested"\n')
        (staging / 'blender_manifest.toml').write_text(manifest, encoding='utf-8')
        write(staging / 'release.json', dict(schema=1, version=args.version, platform=target,
            source_revision=revision, build_recipe_sha256=sha(Path(__file__)), dependency_lock_sha256=sha(source / 'docs/phase6-installation/stage4a/candidate-dependencies.json'),
            delivery_inputs=extra_hashes,
            qt_policy='6.9.3 for initial limited beta. Final policy follows actual beta tests.'))
        run_blender(blender, helper, output / 'build-profile', output, 'template-' + target,
                    ['--python', str(release / 'template.py'), '--', str(source / 'FRELLED 6/FRELLED_v6.0.0_dev.blend'),
                     str(staging / 'FRELLED_v6.0.0_dev.blend'), str(output / ('template-' + target + '.json'))])
        write(staging / 'package-files.json', inventory(staging))
        ext_out = output / ('built-' + target); ext_out.mkdir()
        run_blender(blender, helper, output / 'build-profile', output, 'build-' + target,
                    ['--command', 'extension', 'build', '--source-dir', str(staging), '--output-dir', str(ext_out)])
        extension = next(ext_out.glob('*.zip'))
        run_blender(blender, helper, output / 'build-profile', output, 'validate-' + target,
                    ['--command', 'extension', 'validate', str(extension)])
        with zipfile.ZipFile(extension) as z:
            expected = inventory(staging)
            if set(z.namelist()) != set(expected) or len(z.namelist()) != len(expected):
                raise ValueError('Extension file list differs from staged inputs')
            for name, digest in expected.items():
                if hashlib.sha256(z.read(name)).hexdigest() != digest:
                    raise ValueError('Extension file mismatch: ' + name)
        if args.direct_install:
            direct = packages / ('frelled-' + args.version + '-' + target + '.zip')
            shutil.copyfile(extension, direct)
            artifacts.append(dict(filename=direct.name, bytes=direct.stat().st_size,
                                  sha256=sha(direct), files=len(expected)))
        kit = output / ('FRELLED-' + args.version + '-' + target + '-setup'); kit.mkdir()
        extension_name = 'frelled-' + args.version + '-' + target + '.zip'
        shutil.copyfile(extension, kit / extension_name)
        for filename in ('bootstrap.py', 'blender_setup.py'):
            shutil.copyfile(release / filename, kit / filename)
        shutil.copyfile(source / 'FRELLED 6/launch_profile.py', kit / 'profile_runtime.py')
        shutil.copyfile(source / 'LICENSE', kit / 'LICENSE')
        shutil.copyfile(staging / 'SOURCES.md', kit / 'SOURCES.md')
        copy_delivery_inputs(extras, kit)
        developer_name = 'FRELLED-' + args.version + '-developer.zip'
        developer_url = 'https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v' + args.version + '/' + developer_name
        readme = setup_readme(args.version, target, developer_name, developer_url,
                             html_manual=bool(args.html_manual), sample_fits=bool(args.sample_fits))
        (kit / 'README.txt').write_text(readme, encoding='utf-8')
        wrappers(kit, target)
        write(kit / 'kit.json', dict(schema=1, version=args.version, platform=target, source_revision=revision,
            extension=extension_name, files=inventory(kit)))
        artifacts.append(archive(kit, packages / (kit.name + '.zip')))
    developer = output / ('FRELLED-' + args.version + '-developer')
    shutil.copytree(source, developer)
    copy_delivery_inputs(extras, developer)
    guide = Path(args.writing_guide).resolve(strict=True)
    shutil.copyfile(guide, developer / 'docs/DEVELOPMENT_WRITING_GUIDE.md')
    shutil.copyfile(release / 'DEVELOPER_AGENTS.md', developer / 'AGENTS.md')
    (developer / 'README.md').write_text('# FRELLED developer bundle\n\n'
        'The starting point is [DEVELOPING.md](docs/phase6-installation/stage4a/DEVELOPING.md).\n'
        'To prepare dependencies, use Prepare_Development from the same-version user setup kit.\n'
        'To start this editable source, use Start_Development with --source-root followed by the full\n'
        'path to this bundle\'s "FRELLED 6" folder. This uses a separate developer profile.\n'
        'Blender and optional developer-only libraries are external prerequisites.\n'
        'Some historical reference trees and science fixtures are omitted. They remain available at\n'
        'https://github.com/RhysyT/FRELLED_6_Beta/tree/' + revision + '\n', encoding='utf-8')
    write(developer / 'developer-release.json', dict(schema=1, version=args.version, source_revision=revision,
        writing_guide_sha256=sha(guide), files=inventory(developer)))
    artifacts.append(archive(developer, packages / (developer.name + '.zip')))
    (packages / 'SHA256SUMS.txt').write_text(''.join(r['sha256']+'  '+r['filename']+'\n' for r in artifacts), encoding='ascii')
    write(output / 'build.json', dict(schema=1, version=args.version, source_revision=revision,
        source_files=len(selected), artifacts=artifacts, output=str(output), build_recipe_sha256=sha(Path(__file__)),
        delivery_inputs=extra_hashes))
    print(json.dumps(dict(output=str(output), source_revision=revision, artifacts=artifacts), indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--version', default='6.0.0-beta.1')
    parser.add_argument('--target', nargs='+', choices=('windows-x64', 'linux-x64'), default=['windows-x64', 'linux-x64'])
    parser.add_argument('--job', required=True)
    parser.add_argument('--blender', required=True)
    parser.add_argument('--writing-guide', required=True)
    parser.add_argument('--html-manual', help='Approved export folder containing .frelled-html-export.json')
    parser.add_argument('--sample-fits', help='Explicit path to the approved M33.fits example')
    parser.add_argument('--changelog', help='Explicit path to the maintained Changelog.txt')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--direct-install', action='store_true', help='Also deliver the extension ZIP directly')
    build(parser.parse_args())
