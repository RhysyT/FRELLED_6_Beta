"""Read-only Phase 6 inventory. Never installs packages or imports the viewer.

Run with Blender's standalone Python, -B, and an explicit --output directory.
--wheels queries PyPI release metadata only. No wheels are downloaded.
--blender-probe runs inside factory-startup Blender with autoexec disabled.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.metadata as metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import urllib.request

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.tags import cpython_tags, compatible_tags, mac_platforms
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'FRELLED 6'
DIRECT = {
    'numpy': 'numpy', 'astropy': 'astropy', 'astropy_healpix': 'astropy-healpix',
    'scipy': 'scipy', 'skimage': 'scikit-image', 'PIL': 'pillow',
    'matplotlib': 'matplotlib', 'parmap': 'parmap', 'PySide6': 'pyside6',
}
BLENDER_MODULES = {
    'bpy', 'bmesh', 'blf', 'mathutils', 'gpu', 'gpu_extras', 'bpy_extras',
    'addon_utils', 'bl_ui', 'OpenImageIO', 'viewport_vr_preview',
}
TARGETS = {
    'windows-x64': dict(sys_platform='win32', platform_system='Windows',
                        platform_machine='AMD64', os_name='nt'),
    'linux-x64': dict(sys_platform='linux', platform_system='Linux',
                      platform_machine='x86_64', os_name='posix'),
    'macos-arm64': dict(sys_platform='darwin', platform_system='Darwin',
                        platform_machine='arm64', os_name='posix'),
}


def write(out, name, value):
    (out / name).write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def installed():
    return {canonicalize_name(d.metadata['Name']): {
        'name': d.metadata['Name'], 'version': d.version,
        'requires_python': d.metadata.get('Requires-Python'),
        'requires_dist': d.requires or [],
        'installer': (d.read_text('INSTALLER') or '').strip() or None,
        'wheel_metadata': d.read_text('WHEEL'),
        'location': str(d.locate_file('')),
    } for d in metadata.distributions() if d.metadata.get('Name')}


def imports():
    local = {p.stem for p in (RUNTIME / 'viewer').glob('*.py')} | {'viewer', 'frelled_animation'}
    found, dynamic, parse_errors = {}, [], []
    paths = [p for folder in ('viewer', 'frelled_animation', 'examples')
             for p in (RUNTIME / folder).rglob('*.py') if 'BACKUP' not in p.name]
    for path in sorted(paths):
        relative = path.relative_to(ROOT).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
        except SyntaxError as exc:
            parse_errors.append(dict(file=relative, error=str(exc)))
            continue
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split('.')[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module.split('.')[0]]
            elif isinstance(node, ast.Call) and (
                    isinstance(node.func, ast.Name) and node.func.id == '__import__' or
                    isinstance(node.func, ast.Attribute) and node.func.attr in ('import_module', 'spec_from_file_location')):
                dynamic.append(dict(file=relative, line=node.lineno, expression=ast.unparse(node)))
            for name in names:
                found.setdefault(name, []).append(dict(file=relative, line=node.lineno))
    classification = {}
    for name, sites in sorted(found.items()):
        category = ('additional-runtime' if name in DIRECT else
                    'blender-supplied' if name in BLENDER_MODULES else
                    'standard-library' if name in sys.stdlib_module_names else
                    'project-local' if name in local else 'UNRESOLVED')
        classification[name] = dict(category=category, distribution=DIRECT.get(name), sites=sites)
    return dict(files=len(paths), parse_errors=parse_errors, imports=classification, dynamic=dynamic)


def closure(distributions, roots, target):
    env = default_environment()
    env.update(TARGETS[target], python_version='3.13', python_full_version='3.13.13',
               implementation_name='cpython', platform_python_implementation='CPython')
    extras = {canonicalize_name(n): set() for n in roots}
    edges, problems = [], []
    previous = None
    while previous != {name: set(values) for name, values in extras.items()}:
        previous = {name: set(values) for name, values in extras.items()}
        for name, requested in previous.items():
            if name not in distributions:
                problem = f'Missing installed distribution: {name}'
                if problem not in problems:
                    problems.append(problem)
                continue
            for raw in distributions[name]['requires_dist']:
                req = Requirement(raw)
                if req.marker and not any(req.marker.evaluate(dict(env, extra=e)) for e in requested | {''}):
                    continue
                dep = canonicalize_name(req.name)
                extras.setdefault(dep, set()).update(req.extras)
                edge = dict(parent=name, dependency=dep, requirement=raw)
                if edge not in edges:
                    edges.append(edge)
                if dep in distributions and not req.specifier.contains(distributions[dep]['version'], prereleases=True):
                    problem = f'{name} requires {raw}, installed {dep}=={distributions[dep]["version"]}'
                    if problem not in problems:
                        problems.append(problem)
    return dict(pins={n: distributions[n]['version'] for n in sorted(extras) if n in distributions},
                edges=edges, problems=problems)


def inventory(out):
    distributions = installed()
    scan = imports()
    closures = {target: closure(distributions, DIRECT.values(), target) for target in TARGETS}
    result = dict(checked_at=datetime.now(timezone.utc).isoformat(),
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  python=sys.version, executable=sys.executable, platform=platform.platform(),
                  source=scan, distributions=distributions, runtime_closures=closures,
                  note='Target closures evaluate installed Windows metadata with target markers. Target-wheel metadata and native loading remain unverified.')
    write(out, 'environment.json', result)
    (out / 'runtime-pins-observed.txt').write_text(
        '# Observed runtime dependency closure, not an approved installer lock.\n'
        '# Includes NumPy currently supplied by the development Blender environment.\n'
        '# Clean Blender provenance and reduced Qt packaging remain Stage 2 checks.\n' +
        ''.join(f'{name}=={version}\n' for name, version in closures['windows-x64']['pins'].items()),
        encoding='utf-8')
    print(f'Inventory: {scan["files"]} source files, {len(distributions)} installed distributions, '
          f'{len(closures["windows-x64"]["pins"])} Windows runtime pins')
    print('Unresolved imports:', [n for n, v in scan['imports'].items() if v['category'] == 'UNRESOLVED'])
    print('Dependency constraints:', {t: c['problems'] for t, c in closures.items()})
    patterns = {
        'worker_executable': r'python\.exe|blender\.exe|blender-5|5\.2/python',
        'windows_api': r'WinDLL|windll|popen_spawn_win32|CREATE_NO_WINDOW|STARTUPINFO|process_token\(',
        'development_paths': r'User Stuff|LOCALAPPDATA|FRELLED_DIRECTORY|parents\[2\]|parents\[3\]',
        'global_import_state': r'sys\.path|sys\.modules|__package__\s*=',
        'network_opt_in': r'online_access',
        'user_absolute_paths': r'[A-Za-z]:[/\\]Users[/\\]',
    }
    sites = {key: [] for key in patterns}
    hashes = {}
    for folder in ('viewer', 'frelled_animation', 'examples'):
        for path in sorted((RUNTIME / folder).rglob('*')):
            if not path.is_file() or path.suffix not in ('.py', '.js', '.html', '.css') or 'BACKUP' in path.name:
                continue
            relative = path.relative_to(ROOT).as_posix()
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
            for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
                for key, expression in patterns.items():
                    if re.search(expression, line):
                        sites[key].append(dict(file=relative, line=number, text=line.strip()))
    write(out, 'source_audit.json', dict(source_commit=result['source_commit'],
        sha256=hashes, candidate_sites=sites,
        note='Search hits require interpretation. Guarded Windows-only enhancements are not automatically portability failures.'))


def import_probe(out, filename):
    modules = {}
    for name in list(DIRECT) + ['OpenImageIO', 'PySide6.QtCore', 'PySide6.QtGui',
                                'PySide6.QtWidgets', 'matplotlib.backends.backend_qtagg']:
        try:
            module = importlib.import_module(name)
            modules[name] = dict(origin=getattr(module, '__file__', None),
                                  version=str(getattr(module, '__version__', getattr(module, 'VERSION_STRING', None))))
        except Exception as exc:
            modules[name] = dict(error=f'{type(exc).__name__}: {exc}')
    write(out, filename, dict(python=sys.version, executable=sys.executable, modules=modules,
        note='Import/load check only. No application windows, science calculations or dependency installation.'))
    print('Import/load check:', len(modules), 'modules; failures:', [n for n, v in modules.items() if 'error' in v])
    return modules


def target_tags(target):
    if target == 'windows-x64':
        platforms = ['win_amd64']
    elif target == 'linux-x64':
        platforms = [f'manylinux_2_{n}_x86_64' for n in range(34, 16, -1)] + ['manylinux2014_x86_64']
    else:
        platforms = list(mac_platforms((13, 0), 'arm64'))
    return set(cpython_tags((3, 13), abis=['cp313'], platforms=platforms)) | set(
        compatible_tags((3, 13), interpreter='cp313', platforms=platforms))


def wheels(out, cached=False):
    env = json.loads((out / 'environment.json').read_text(encoding='utf-8'))
    pins = {name: version for c in env['runtime_closures'].values() for name, version in c['pins'].items()}
    # These are developer/legacy-check extras, not additions to the runtime lock.
    for name in ('h5py', 'spectral-cube'):
        if name in env['distributions']:
            pins[name] = env['distributions'][name]['version']
    result = (json.loads((out / 'wheel_availability.json').read_text(encoding='utf-8')) if cached else
              dict(checked_at=datetime.now(timezone.utc).isoformat(), releases={}, targets={}))
    result['candidate_minimums'] = dict(python='3.13.13', linux_glibc='2.34', macos='13.0', windows='win_amd64')
    for name, version in ([] if cached else sorted(pins.items())):
        url = f'https://pypi.org/pypi/{name}/{version}/json'
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'FRELLED-release-inventory/1'})
            with urllib.request.urlopen(request, timeout=40) as response:
                release = json.load(response)
            candidates = [{k: f.get(k) for k in ('filename', 'size', 'digests', 'requires_python', 'yanked', 'upload_time_iso_8601')}
                          for f in release['urls'] if f['packagetype'] == 'bdist_wheel']
            result['releases'][name] = dict(version=version, source=url,
                requires_dist=release['info'].get('requires_dist'), wheels=candidates)
        except Exception as exc:
            result['releases'][name] = dict(version=version, source=url, error=f'{type(exc).__name__}: {exc}')
        # Retain partial evidence if a query fails or the run is interrupted.
        write(out, 'wheel_availability.json', result)
    for target, c in env['runtime_closures'].items():
        tags = target_tags(target)
        selected = {}
        for name, version in c['pins'].items():
            release = result['releases'][name]
            matches = []
            for wheel in release.get('wheels', []):
                _, wheel_version, _, wheel_tags = parse_wheel_filename(wheel['filename'])
                if wheel_version != Version(version) or not tags.intersection(wheel_tags) or wheel['yanked']:
                    continue
                if wheel['requires_python'] and not SpecifierSet(wheel['requires_python']).contains('3.13.13'):
                    continue
                matches.append(wheel)
            selected[name] = dict(version=version, compatible_wheels=matches,
                                  error=release.get('error'))
        result['targets'][target] = selected
    write(out, 'wheel_availability.json', result)
    for target, packages in result['targets'].items():
        missing = [n for n, p in packages.items() if not p['compatible_wheels']]
        print(f'{target}: {len(packages)-len(missing)}/{len(packages)} packages have candidate wheels; missing/error: {missing}')
    print('Metadata only, at proposed Linux glibc 2.34 and macOS 13.0 floors. Native loading and system libraries remain unverified.')


def blender_probe(out):
    import bpy
    bpy.context.preferences.use_preferences_save = False
    expected = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == expected
    bpy.ops.wm.open_mainfile(filepath=str(RUNTIME / 'FRELLED_v6.0.0_dev.blend'), load_ui=False)
    modules = import_probe(out, 'blender_imports.json')
    write(out, 'blender_probe.json', dict(blender=bpy.app.version_string,
        build_hash=bpy.app.build_hash.decode(), python=sys.version,
        configuration=str(expected), modules=modules,
        texts=[dict(name=t.name, use_module=t.use_module, text=t.as_string()) for t in bpy.data.texts],
        scenes=[dict(name=s.name, code_root=s.get('frelled_code_root'),
                     viewer=s.get('frelled_viewer')) for s in bpy.data.scenes],
        addon_vr_available=importlib.util.find_spec('viewport_vr_preview') is not None,
        template_sha256=hashlib.sha256((RUNTIME / 'FRELLED_v6.0.0_dev.blend').read_bytes()).hexdigest(),
        startup_matches_external=next(t for t in bpy.data.texts if t.name == 'FRELLED_startup.py').as_string().strip()
            == (RUNTIME / 'viewer/startup.py').read_text(encoding='utf-8').strip(),
        note='Factory startup, autoexec disabled. Template inspected without registering viewer or saving anything. Imports only, no scientific/render tests.'))
    print('Blender/template inventory:', bpy.app.version_string, 'modules:', len(modules),
          'import failures:', [n for n, v in modules.items() if 'error' in v])


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--wheels', action='store_true')
    parser.add_argument('--cached-wheels', action='store_true')
    parser.add_argument('--blender-probe', action='store_true')
    parser.add_argument('--prepare-probe', action='store_true')
    parser.add_argument('--import-probe', action='store_true')
    options = parser.parse_args(args)
    options.output.mkdir(parents=True, exist_ok=True)
    if options.prepare_probe:
        spec = importlib.util.spec_from_file_location('audit_work_paths', RUNTIME / 'viewer/work_paths.py')
        paths = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(paths)
        print(json.dumps(dict(config=str(paths.directory('config')),
                              matplotlib=str(paths.directory('matplotlib-cache')))))
    elif options.blender_probe:
        blender_probe(options.output)
    elif options.import_probe:
        import_probe(options.output, 'standalone_imports.json')
    elif options.wheels:
        wheels(options.output)
    elif options.cached_wheels:
        wheels(options.output, cached=True)
    else:
        inventory(options.output)
