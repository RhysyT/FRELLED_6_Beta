"""Maintained Windows regression runner; see docs/REGRESSION_SUITE.md."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'FRELLED 6/viewer'))
import launch_profile
from process_tree import ProcessTree
from regression_paths import work_paths


def isolated_environment(run, binary, python):
    # CONFIG alone does not isolate Blender's managed extension wheels. In
    # particular, registration/save/reopen can trigger wheel synchronization.
    env = launch_profile.environment(run/'profile')
    # These are ordinary source-regression sessions, not profile-launcher tests.
    env.pop('FRELLED_ISOLATED', None)
    env.pop('FRELLED_PROFILE_DIR', None)
    env.update(FRELLED_REGRESSION_RUN=str(run), FRELLED_WORK_DIR=str(run),
               FRELLED_IMAGE_REPOSITORY=str(run/'Image Repository'), FRELLED_MANAGEMENT_SETTINGS=str(run/'management.json'),
               FRELLED_TEST_PYTHON=str(python), FRELLED_BLENDER=str(binary),
               BLENDER_USER_CONFIG=str(run/'config'), PYTHONDONTWRITEBYTECODE='1',
               TEMP=str(run/'temp'), TMP=str(run/'temp'), MPLCONFIGDIR=str(run/'matplotlib'),
               QT_QPA_PLATFORM='offscreen',
               PYTHONPATH=os.pathsep.join((str(REPO/'tools'), str(REPO/'FRELLED 6'))))
    if os.environ.get('FRELLED_TEST_DATA'):
        env['FRELLED_TEST_DATA'] = os.environ['FRELLED_TEST_DATA']
    return env


def selection(entries, profile, requested):
    by_id = {entry['id']: entry for entry in entries}
    if len(by_id) != len(entries):
        raise ValueError('Duplicate check IDs')
    selected = requested or [entry['id'] for entry in entries if profile == 'full' or
                            entry['profile'] == 'background' and (profile != 'science' or entry['runtime'] == 'python')]
    ordered, active = [], set()

    def visit(name):
        if name not in by_id:
            raise ValueError('Unknown check: '+name)
        if name in active:
            raise ValueError('Dependency cycle: '+name)
        if name in ordered:
            return
        active.add(name)
        for dependency in by_id[name]['dependencies']:
            visit(dependency)
        active.remove(name)
        ordered.append(name)
    for name in selected:
        visit(name)
    return [by_id[name] for name in ordered]


def validate_reports(paths):
    for path in paths:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if not data or isinstance(data, dict) and (data.get('success') is False or data.get('passed') is False or data.get('error')):
            raise AssertionError(f'Failed/empty report: {path}')
        if isinstance(data, dict) and isinstance(data.get('failed'), (int, float)) and data['failed'] > 0:
            raise AssertionError(f'Report contains failed checks: {path}')


def blend_path(entry, run):
    value = entry.get('blend')
    if not value:
        return None
    path = (REPO/value.format(run=run)).resolve()
    template = (REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend').resolve()
    if path != template and not path.is_relative_to(run.resolve()):
        raise ValueError('Regression viewers must be the empty template or a fresh run fixture')
    if not path.is_file():
        raise FileNotFoundError('Missing regression viewer: '+str(path))
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('science', 'background', 'full'), default='background')
    parser.add_argument('--checks', nargs='+', help='Check IDs. Prerequisites are included automatically.')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    entries = json.loads((REPO/'tools/regression_manifest.json').read_text(encoding='utf-8'))['checks']
    chosen = selection(entries, args.profile, args.checks)
    from audit_regressions import audit
    review = audit()
    if args.list:
        for entry in chosen:
            print(f"{entry['id']:32} {entry['runtime']:7} {entry['script']}")
        return 0
    binary = Path(os.environ.get('FRELLED_BLENDER', REPO.parent/'blender-5.2.1-windows-x64/blender.exe')).resolve()
    python = Path(os.environ.get('FRELLED_TEST_PYTHON', binary.parent/'5.2/python/bin/python.exe')).resolve()
    if not binary.is_file() or not python.is_file():
        raise FileNotFoundError('Set FRELLED_BLENDER and FRELLED_TEST_PYTHON to the development Blender and scientific interpreter')
    # Keep the outer prefix short: real worker tests add their own project,
    # asset and diagnostics folders beneath it on Windows.
    os.environ.setdefault('FRELLED_WORK_DIR', str(REPO.parent/'Beta Release Testing/R4'))
    run = work_paths.directory('Runs')/uuid4().hex[:12]
    run.mkdir()
    (run/'config').mkdir()
    (run/'temp').mkdir()
    (run/'logs').mkdir()
    print('RUN: '+str(run), flush=True)
    env = isolated_environment(run, binary, python)
    results = []
    report = dict(version=1, run=str(run), started=datetime.now(timezone.utc).isoformat(),
                  revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
                  dirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=REPO, text=True)),
                  blender=str(binary), python=str(python), profile=args.profile, requested=args.checks,
                  inventory=review, manifest_sha256=hashlib.sha256((REPO/'tools/regression_manifest.json').read_bytes()).hexdigest(),
                  runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  results=results, success=False)

    def write():
        temporary = run/'results.tmp'
        temporary.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        temporary.replace(run/'results.json')
    write()
    for entry in chosen:
        name = entry['id']
        blocked = [dep for dep in entry['dependencies'] if next(r for r in results if r['id'] == dep)['status'] != 'passed']
        item = dict(id=name, script=entry['script'], source_sha256=hashlib.sha256((REPO/entry['script']).read_bytes()).hexdigest(),
                    status='blocked' if blocked else 'running', dependencies=blocked)
        results.append(item)
        if blocked:
            print('BLOCKED: '+name+' ('+', '.join(blocked)+')', flush=True)
            write()
            continue
        log_path = run/'logs'/(name+'.log')
        item['log'] = str(log_path)
        complete = run/'logs'/(name+'.completed.json')
        child_env = dict(env)
        child_env['FRELLED_REGRESSION_CHECK'] = name
        for key, value in entry.get('env', {}).items():
            child_env[key] = value.format(run=run)
        Path(child_env['BLENDER_USER_CONFIG']).mkdir(parents=True, exist_ok=True)
        # Phase 3 deliberately deletes its own Scratch tree. Give it its own
        # asserted configuration while retaining the outer run and other fixtures.
        if name in ('phase3_projects', 'stage27_management_gui'):
            config = Path(child_env['FRELLED_CHECK_DIR'])/'config'
            config.mkdir(parents=True, exist_ok=True)
            child_env['BLENDER_USER_CONFIG'] = str(config)
        arguments = [str(REPO/entry['script']), str(complete), name] + [value.format(run=run) for value in entry.get('args', [])]
        for pattern in reversed(entry.get('artifact_args', [])):
            matches = list(run.glob(pattern))
            if len(matches) != 1:
                item.update(status='failed', error=f'Expected one prerequisite artifact: {pattern}, found {len(matches)}')
                break
            arguments.insert(3, str(matches[0]))
        if item['status'] == 'failed':
            print('FAILED: '+name+' ('+item['error']+')', flush=True)
            write()
            continue
        wrapper = str(REPO/'tools/regression_execute.py')
        if entry['runtime'] == 'python':
            command = [str(python), '-B', wrapper, *arguments]
        else:
            command = [str(binary), '--factory-startup',
                       '--enable-autoexec' if entry['runtime'] == 'gui' else '--disable-autoexec',
                       '--python-exit-code', '1']
            command += entry.get('blender_args', [])
            if entry['runtime'] == 'blender':
                command += ['--background']
            else:
                command += ['--window-geometry', '40', '40', '1600', '1000']
            try:
                fixture = blend_path(entry, run)
            except (ValueError, FileNotFoundError) as exc:
                item.update(status='failed', error=str(exc))
                print('FAILED: '+name+' ('+str(exc)+')', flush=True)
                write()
                continue
            if fixture:
                command += [str(fixture)]
            command += ['--python', wrapper, '--', *arguments]
        start = time.monotonic()
        print('START: '+name, flush=True)
        tree = ProcessTree(32)
        try:
            with log_path.open('w', encoding='utf-8') as log:
                if entry['runtime'] == 'gui':
                    # Only this run's asserted config is written. Avoid first-run
                    # overlays obscuring screenshots of trusted test projects.
                    sys.path.insert(0, str(REPO/'FRELLED 6'))
                    from frelled_animation import client
                    client.bootstrap_config(binary, Path(child_env['BLENDER_USER_CONFIG']), child_env, log)
                process = tree.start(command, log, hide_window=True, env=child_env)
                code = process.wait(timeout=entry['timeout'])
            item['exit_code'] = code
            if code:
                raise AssertionError(f'Process exited {code}')
            if not complete.is_file():
                raise AssertionError('Check did not complete its entry point')
            reports = json.loads(complete.read_text())['reports']
            for pattern in entry.get('results', []):
                matches = list(run.glob(pattern))
                if not matches:
                    raise AssertionError('Missing required result: '+pattern)
                reports.extend(str(path) for path in matches)
            if entry['runtime'] == 'gui' and not reports:
                raise AssertionError('GUI checks require a final result file')
            validate_reports(reports)
            item.update(status='passed', reports=reports)
        except Exception as exc:
            item.update(status='failed', error=str(exc))
            print(log_path.read_text(encoding='utf-8', errors='replace')[-2000:], flush=True)
        finally:
            tree.stop()
            tree.close()
            item['seconds'] = round(time.monotonic()-start, 3)
        print(item['status'].upper()+': '+name+f" ({item['seconds']} s)", flush=True)
        write()
    report['finished'] = datetime.now(timezone.utc).isoformat()
    report['counts'] = {state: sum(item['status'] == state for item in results) for state in ('passed', 'failed', 'blocked')}
    report['success'] = all(item['status'] == 'passed' for item in results)
    write()
    print(json.dumps(report['counts']), flush=True)
    print('RESULT: '+str(run/'results.json'), flush=True)
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
