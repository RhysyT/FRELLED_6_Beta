"""Standard-library lifecycle checks, run with Blender's bundled Python.

The offline bundle carries the exact maintained runtime sources. No science
packages, network, user projects or graphical windows are involved.
"""
import argparse
import ast
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
import types
from unittest.mock import patch


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--blender', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.root.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ['FRELLED_WORK_DIR'] = str(out / 'work')
    viewer = root / 'viewer'
    sys.path.insert(0, str(viewer))
    tree_module = load('process_tree', viewer / 'process_tree.py')
    locations = load('runtime_locations', viewer / 'runtime_locations.py')
    policy = load('worker_config', viewer / 'worker_config.py')
    package = types.ModuleType('frelled_animation')
    package.__path__ = [str(root / 'frelled_animation')]
    sys.modules['frelled_animation'] = package
    client = load('frelled_animation.client', root / 'frelled_animation/client.py')
    results = dict(platform=sys.platform, python=sys.version, checks={}, failures={}, skipped=[])

    def check(name, function):
        try:
            function()
            results['checks'][name] = True
        except Exception:
            results['failures'][name] = traceback.format_exc()
        (out / 'checks.json').write_text(json.dumps(results, indent=2), encoding='ascii')

    def publish(path, value):
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(value))
        temporary.replace(path)

    def wait_file(path, process):
        deadline = time.monotonic() + 20
        while not path.is_file():
            assert process.poll() is None, ('Process exited early', process.returncode, path)
            assert time.monotonic() < deadline, ('Timed out', path)
            time.sleep(.02)
        return json.loads(path.read_text())

    def tokens(pids):
        values = {pid: client.process_token(pid) for pid in pids}
        assert all(token not in (None, 'unknown') for token in values.values()), values
        return values

    def gone(values):
        deadline = time.monotonic() + 8
        while True:
            remaining = {pid: token for pid, token in values.items() if client.process_token(pid) in (token, 'unknown')}
            if not remaining:
                return
            assert time.monotonic() < deadline, ('Owned processes remain', remaining)
            time.sleep(.02)

    gate = "from worker_bootstrap import wait_for_start\nassert wait_for_start()\n"
    script_header = 'import json,os,subprocess,sys,time\nfrom pathlib import Path\n' + gate
    sleeper = out / 'sleepers.py'
    sleeper.write_text(script_header + '''
p=subprocess.Popen([sys.executable,'-I','-B','-c','import time; time.sleep(60)'],
    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
path=Path(sys.argv[1]); temp=path.with_suffix('.tmp')
temp.write_text(json.dumps([os.getpid(),p.pid]));temp.replace(path)
time.sleep(60)
''')

    def start(name, script, arguments=(), limit=2):
        tree = tree_module.ProcessTree(limit)
        log = (out / (name + '.log')).open('w', encoding='utf-8')
        try:
            process = tree.start(locations.worker_command(script, *arguments), log)
            return tree, log, process
        except BaseException:
            tree.close(); log.close()
            raise

    def ownership():
        unrelated = subprocess.Popen([sys.executable, '-I', '-B', '-c', 'import time; time.sleep(60)'],
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            for method in ('stop', 'close'):
                marker = out / (method + '-pids.json')
                tree, log, process = start(method, sleeper, [marker])
                try:
                    values = tokens(wait_file(marker, process))
                    assert tree.counts()[0] >= 2, tree.counts()
                    getattr(tree, method)()
                    process.wait(timeout=10)
                    gone(values)
                    if method == 'stop':
                        assert tree.counts()[0] == 0
                    assert unrelated.poll() is None
                finally:
                    tree.close(); log.close()
        finally:
            unrelated.kill(); unrelated.wait(timeout=5)
    check('cancel_close_and_unrelated_process_preservation', ownership)

    def owner_death(nested=False):
        marker = out / ('nested-pids.json' if nested else 'owner-pids.json')
        owner = out / ('nested-owner.py' if nested else 'owner.py')
        target = sleeper
        if nested:
            target = out / 'nested-worker.py'
            target.write_text(script_header + '\nsys.path.insert(0,' + repr(str(viewer)) + ')\n' +
                'from process_tree import ProcessTree\nfrom runtime_locations import worker_command\n' +
                'tree=ProcessTree(2)\np=tree.start(worker_command(' + repr(str(sleeper)) + ',sys.argv[1]),None)\n' +
                'p.wait()\ntree.close()\n')
        owner.write_text('import sys,time\nsys.path.insert(0,' + repr(str(viewer)) + ')\n' +
            'from process_tree import ProcessTree\nfrom runtime_locations import worker_command\n' +
            'tree=ProcessTree(6)\np=tree.start(worker_command(' + repr(str(target)) + ',' + repr(str(marker)) + '),None)\n' +
            'time.sleep(60)\n')
        with (out / (owner.stem + '.log')).open('w') as log:
            process = subprocess.Popen([sys.executable, '-I', '-B', str(owner)], stdout=log, stderr=log,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                values = tokens(wait_file(marker, process))
                if sys.platform.startswith('linux'):
                    # Also record supervisors/nested coordinators, not just the
                    # final sleeper pair published by the fixture.
                    posix = load('posix_probe', viewer / 'posix_process_tree.py')
                    records = posix.snapshot()
                    values.update(tokens(posix.descendants(records, process.pid)))
                process.kill(); process.wait(timeout=5)
                gone(values)
            finally:
                if process.poll() is None:
                    process.kill(); process.wait(timeout=5)
    check('abrupt_owner_death', owner_death)
    check('nested_owner_death', lambda: owner_death(True))

    def completion():
        for code in (0, 7):
            worker = out / ('exit-%d.py' % code)
            worker.write_text(gate + '\nraise SystemExit(%d)\n' % code)
            tree, log, process = start('exit-%d' % code, worker, limit=1)
            try:
                assert process.wait(timeout=20) == code
                tree.stop()
                assert tree.counts()[0] == 0
            finally:
                tree.close(); log.close()
    check('completion_and_nonzero_exit', completion)

    def cap():
        worker = out / 'budget.py'
        worker.write_text(script_header + '''
try:
    p=subprocess.Popen([sys.executable,'-I','-B','-c','import time;time.sleep(60)'],
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
except OSError:
    print('KERNEL_CAP_REFUSED',flush=True)
else:
    time.sleep(60)
''')
        tree, log, process = start('budget', worker, limit=1)
        try:
            code = process.wait(timeout=20)
            text = (out / 'budget.log').read_text()
            if os.name == 'nt':
                assert code == 0 and 'KERNEL_CAP_REFUSED' in text
                results['process_budget'] = 'Windows kernel refusal'
            else:
                assert code != 0 and 'process budget exceeded' in text
                results['process_budget'] = 'Linux monitored abort (not instantaneous kernel refusal)'
            tree.stop()
            assert tree.counts()[0] == 0
        finally:
            tree.close(); log.close()
    check('process_budget', cap)

    def spawn():
        # Execute the actual exporter pool function with stdlib fixture tasks.
        # This checks platform spawn/ownership without pretending to test FITS.
        source = (viewer / 'External_RenderImages.py').read_text(encoding='utf-8')
        nodes = ast.parse(source).body
        parts = [ast.get_source_segment(source, n) for n in nodes if
                 isinstance(n, (ast.FunctionDef, ast.ClassDef)) and
                 n.name in ('HiddenSpawnAPI', 'export_projections')]
        worker = out / 'pool.py'
        worker.write_text('''import multiprocessing,os,time,sys,json
from pathlib import Path
image=None
BATCH_TIMEOUT=10
def open_scalar_array(path): pass
def export(i,proj,directory,storage): return proj+'-'+str(i)
class parmap:
    @staticmethod
    def map_async(function,batch,proj,directory,storage,pm_pool,pm_chunksize):
        return pm_pool.starmap_async(function,[(i,proj,directory,storage) for i in batch],chunksize=pm_chunksize)
''' + '\n\n'.join(parts) + '''
if __name__=='__main__':
    from worker_bootstrap import wait_for_start
    assert wait_for_start()
    result=export_projections('unused',Path(sys.argv[1]),(3,4,5),2,{'XY':[0,1,2]})
    assert result=={'XY':['XY-0','XY-1','XY-2']},result
    Path(sys.argv[1]).write_text(json.dumps(result))
''', encoding='utf-8')
        request = dict(operation='export', workers=2)
        expected_limit = 3 if os.name == 'nt' else 4
        assert policy.process_limit(request) == expected_limit
        result = out / 'pool-result.json'
        tree, log, process = start('pool', worker, [result], limit=policy.process_limit(request))
        try:
            assert process.wait(timeout=35) == 0, (out / 'pool.log').read_text()
            assert json.loads(result.read_text()) == {'XY': ['XY-0', 'XY-1', 'XY-2']}
            match = re.search(r'Worker PIDs: (.*)', (out / 'pool.log').read_text())
            assert match and len(match[1].split(',')) == 2
            tree.stop()
            assert tree.counts()[0] == 0
        finally:
            tree.close(); log.close()
    check('exporter_spawn_with_stdlib_tasks', spawn)

    def abandoned():
        assert client.process_token(os.getpid()) not in (None, 'unknown')
        parent = client.helper('work_paths').directory('Jobs') / 'display-animation'
        parent.mkdir()
        current = client.process_token(os.getpid())
        for name, token in (('active', current), ('stale-identity', 'not-current')):
            directory = parent / name
            directory.mkdir()
            for child in ('config', 'transient'):
                (directory / child).mkdir()
            (directory / 'keep.txt').write_text('Preserve job evidence')
            publish(directory / 'owner.json', dict(job=str(directory), pid=os.getpid(), process_token=token))
        client.cleanup_abandoned_jobs()
        assert (parent / 'active/transient').is_dir()
        assert not (parent / 'stale-identity/transient').exists()
        assert (parent / 'stale-identity/keep.txt').is_file()
        assert json.loads((parent / 'stale-identity/result.json').read_text())['status'] == 'Abandoned'
        # Explicitly uninspectable process identity must remain conservative.
        unknown = parent / 'unknown'
        unknown.mkdir(); (unknown / 'transient').mkdir()
        publish(unknown / 'owner.json', dict(job=str(unknown), pid=os.getpid(), process_token='earlier-token'))
        with patch.object(client, 'process_token', return_value='unknown'):
            client.cleanup_abandoned_jobs()
        assert (parent / 'active/transient').is_dir() and (unknown / 'transient').is_dir()
    check('animation_identity_and_abandoned_cleanup', abandoned)

    def discovery():
        with patch.dict(os.environ, FRELLED_BLENDER=str(args.blender)):
            assert client.blender_binary() == args.blender.resolve()
        with patch.dict(os.environ, FRELLED_BLENDER=str(out / 'absent-blender')):
            try:
                client.blender_binary()
            except ValueError:
                pass
            else:
                raise AssertionError('Explicit invalid Blender silently fell back')
    check('animation_explicit_executable', discovery)

    def linux_identity_parser():
        posix = load('posix_parser_probe', viewer / 'posix_process_tree.py')
        fields = ['R', '10', '123', '123'] + ['0'] * 15 + ['98765']
        record = '123 (name with ) and spaces) ' + ' '.join(fields)
        def read(path, *args, **kwargs):
            return 'boot-identity\n' if path.name == 'boot_id' else record
        with patch.object(Path, 'read_text', read):
            assert posix.proc_record(123)['start'] == '98765'
            assert posix.process_token(123) == 'boot-identity:98765'
        with patch.object(Path, 'read_text', side_effect=PermissionError()):
            assert posix.process_token(123) == 'unknown'
        with patch.object(Path, 'read_text', side_effect=FileNotFoundError()):
            assert posix.process_token(123) is None
    check('linux_proc_identity_parser_and_conservative_errors', linux_identity_parser)

    def supervisor_signal():
        marker = out / 'signal-pids.json'
        tree, log, process = start('supervisor-signal', sleeper, [marker])
        try:
            values = tokens(wait_file(marker, process))
            process.terminate(); process.wait(timeout=10)
            gone(values)
        finally:
            tree.close(); log.close()
    if sys.platform.startswith('linux'):
        check('supervisor_sigterm_cleanup', supervisor_signal)
    else:
        results['skipped'].append('supervisor_sigterm_cleanup (Linux-only)')
    (out / 'checks.json').write_text(json.dumps(results, indent=2), encoding='ascii')
    print(json.dumps(results, indent=2))
    return int(bool(results['failures']))


if __name__ == '__main__':
    raise SystemExit(main())
