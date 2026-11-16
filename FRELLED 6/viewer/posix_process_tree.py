"""Linux worker ownership using a private supervisor and process groups.

No Blender or third-party imports. Linux's process budget is monitored, not the
instantaneous kernel refusal provided by Windows Job Objects. No per-user
RLIMIT_NPROC or system cgroup configuration is changed. macOS remains unverified.
"""
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time

INTERVAL = .02


def proc_record(pid):
    text = Path('/proc', str(pid), 'stat').read_text()
    fields = text[text.rfind(')') + 2:].split()
    return dict(pid=int(pid), state=fields[0], parent=int(fields[1]),
                group=int(fields[2]), start=fields[19])


def process_token(pid):
    try:
        record = proc_record(pid)
        if record['state'] == 'Z':
            return None
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        return boot + ':' + record['start']
    except (FileNotFoundError, ProcessLookupError):
        return None
    except (OSError, ValueError, IndexError):
        return 'unknown'


def snapshot():
    result = {}
    for path in Path('/proc').iterdir():
        if path.name.isdecimal():
            try:
                record = proc_record(path.name)
                result[record['pid']] = record
            except (OSError, ValueError, IndexError):
                continue
    return result


def descendants(records, parent):
    owned = {parent}
    while True:
        added = {pid for pid, r in records.items() if r['parent'] in owned} - owned
        if not added:
            return owned - {parent}
        owned.update(added)


def bundled_python():
    spec = importlib.util.spec_from_file_location(
        '_frelled_runtime_locations', Path(__file__).with_name('runtime_locations.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.python_executable()


class ProcessTree:
    limit_enforcement = 'monitored'

    def __init__(self, process_limit):
        if not sys.platform.startswith('linux'):
            raise RuntimeError('Worker ownership currently supports Windows and Linux. macOS is pending native work.')
        if type(process_limit) is not int or process_limit < 1:
            raise ValueError('Process limit must be a positive integer.')
        self.limit = process_limit
        self.process = None
        self.diagnostic_log = None
        self.handle = True
        self.group = None
        self._seen = set()

    def start(self, command, log, *, hide_window=False, env=None):
        if self.process is not None or not self.handle:
            raise RuntimeError('A process tree can only be started once.')
        try:
            diagnostics = sys.modules.get('viewer.diagnostics')
            if diagnostics and diagnostics._showwarning is not None:
                env = dict(os.environ if env is None else env, FRELLED_DIAGNOSTIC_WORKER='1')
                self.diagnostic_log = str(log.name)
                diagnostics.watch_worker(self.diagnostic_log)
            self.process = subprocess.Popen(
                [str(bundled_python()), '-I', '-B', str(Path(__file__).resolve()), '--supervise', str(self.limit)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                start_new_session=True, close_fds=True, env=env)
            self.process.stdin.write((json.dumps([str(v) for v in command]) + '\n').encode())
            self.process.stdin.flush()
            with selectors.DefaultSelector() as ready:
                ready.register(self.process.stdout, selectors.EVENT_READ)
                if not ready.select(timeout=15):
                    raise RuntimeError('Linux worker supervisor did not become ready.')
            message = json.loads(self.process.stdout.readline())
            if 'error' in message:
                raise RuntimeError(message['error'])
            self.group = message['group']
            self._seen.add((self.group, message['start']))
            return self.process
        except BaseException:
            self.close()
            raise

    def counts(self):
        if not self.process:
            return 0, 0
        if self.process.poll() is not None:
            return 0, len(self._seen)
        records = snapshot()
        owned = descendants(records, self.process.pid)
        # The supervisor is infrastructure, not part of the worker budget.
        live = [r for pid, r in records.items() if pid in owned and r['state'] != 'Z']
        self._seen.update((r['pid'], r['start']) for r in live)
        return len(live), len(self._seen)

    def stop(self):
        if self.process and self.process.poll() is None:
            try:
                self.process.stdin.write(b'STOP\n')
                self.process.stdin.flush()
            except BrokenPipeError:
                pass
            self._wait()

    def _wait(self):
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            # A stalled supervisor must not make cancellation leave its workers
            # behind. Snapshot owned identities while it is still their parent.
            records = snapshot()
            for pid in descendants(records, self.process.pid):
                try:
                    if proc_record(pid)['start'] == records[pid]['start']:
                        os.kill(pid, signal.SIGKILL)
                except (FileNotFoundError, ProcessLookupError):
                    pass
            self.process.kill()
            self.process.wait(timeout=3)
            raise RuntimeError('Linux supervisor did not acknowledge cleanup. Workers were forcibly stopped.')

    def close(self):
        try:
            if self.process:
                if self.process.stdin and not self.process.stdin.closed:
                    self.process.stdin.close()
                self._wait()
                if self.process.stdout:
                    self.process.stdout.close()
        finally:
            self.handle = None
            diagnostics = sys.modules.get('viewer.diagnostics')
            if self.diagnostic_log and diagnostics:
                diagnostics.finish_worker(self.diagnostic_log)
                self.diagnostic_log = None


def supervise(limit):
    # Linux adopts orphaned grandchildren here so cleanup can reap them instead
    # of depending on the desktop/session's init process to handle zombies.
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    if libc.prctl(36, 1, 0, 0, 0):  # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), 'Could not enable worker subreaping')
    # The parent sends only this initial line until readiness is acknowledged.
    # Later EOF on the same pipe is the ownership signal.
    control = sys.stdin.buffer
    command = json.loads(control.readline())
    child = None
    owned_tokens = {}
    groups = set()
    outcome = 1

    def interrupted(number, frame):
        raise SystemExit(128 + number)

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)

    def refresh():
        records = snapshot()
        owned = descendants(records, os.getpid())
        for pid in owned:
            r = records[pid]
            owned_tokens[pid] = r['start']
            if r['group'] != os.getpgrp():
                groups.add(r['group'])
        return records, owned

    def reap(records):
        for pid, r in records.items():
            if r['parent'] == os.getpid() and (not child or pid != child.pid):
                try:
                    os.waitpid(pid, os.WNOHANG)
                except ChildProcessError:
                    pass

    def kill_owned():
        records, owned = refresh()
        # Kill groups only while a live owned member proves the group identity.
        # Never signal a group/PID solely from an old numerical identifier.
        for group in groups:
            if any(records[p]['group'] == group for p in owned):
                try:
                    os.killpg(group, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        for pid in owned:
            try:
                if proc_record(pid)['start'] == owned_tokens[pid]:
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except FileNotFoundError:
                pass

    try:
        child = subprocess.Popen(command + ['--contained'], stdin=subprocess.PIPE,
            stdout=sys.stderr, stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
        record = proc_record(child.pid)
        groups.add(record['group'])
        owned_tokens[child.pid] = record['start']
        print(json.dumps(dict(group=child.pid, start=record['start'])), flush=True)
        child.stdin.write(b'FRELLED_START\n')
        child.stdin.flush()
        child.stdin.close()
        with selectors.DefaultSelector() as events:
            events.register(control, selectors.EVENT_READ)
            while True:
                # A closed pipe means the launcher died or released this tree.
                if events.select(timeout=INTERVAL):
                    os.read(control.fileno(), 4096)
                    outcome = 1
                    break
                code = child.poll()
                records, owned = refresh()
                reap(records)
                active = sum(records[pid]['state'] != 'Z' for pid in owned)
                if active > limit:
                    print('FRELLED Linux process budget exceeded: %d > %d' % (active, limit), file=sys.stderr, flush=True)
                    outcome = 1
                    break
                if code is not None:
                    outcome = code if code >= 0 else 128 - code
                    break
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        deadline = time.monotonic() + 5
        while True:
            kill_owned()
            if child:
                child.poll()
            records, owned = refresh()
            reap(records)
            if not owned:
                break
            if time.monotonic() > deadline:
                raise RuntimeError('Timed out cleaning Linux worker descendants.')
            time.sleep(INTERVAL)
        if child:
            child.wait(timeout=1)
    return outcome


if __name__ == '__main__':
    try:
        raise SystemExit(supervise(int(sys.argv[2])))
    except Exception as exc:
        print(json.dumps(dict(error=type(exc).__name__ + ': ' + str(exc))), flush=True)
        raise
