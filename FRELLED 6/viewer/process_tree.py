"""Own one coordinator and its children; no Blender API imports.

The coordinator waits on stdin until assignment succeeds. The non-inheritable
job handle belongs to the launcher, so launcher death also stops children.
https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
"""
import ctypes as C
from ctypes import wintypes as W
import os
import subprocess
import sys
import time


class BasicLimits(C.Structure):
    _fields_ = [('ProcessTime', C.c_longlong), ('JobTime', C.c_longlong),
                ('Flags', W.DWORD), ('MinWorkingSet', C.c_size_t),
                ('MaxWorkingSet', C.c_size_t), ('ActiveProcesses', W.DWORD),
                ('Affinity', C.c_size_t), ('Priority', W.DWORD), ('Scheduling', W.DWORD)]


class ExtendedLimits(C.Structure):
    _fields_ = [('Basic', BasicLimits), ('IO', C.c_ulonglong * 6),
                ('ProcessMemory', C.c_size_t), ('JobMemory', C.c_size_t),
                ('PeakProcessMemory', C.c_size_t), ('PeakJobMemory', C.c_size_t)]


class Accounting(C.Structure):
    _fields_ = [('Times', C.c_longlong * 4), ('PageFaults', W.DWORD),
                ('TotalProcesses', W.DWORD), ('ActiveProcesses', W.DWORD),
                ('TerminatedProcesses', W.DWORD)]


class WindowsProcessTree:
    def __init__(self, process_limit):
        if os.name != 'nt':
            raise RuntimeError('Contained external export currently requires Windows')
        self.api = C.WinDLL('kernel32', use_last_error=True)
        declarations = {
            'CreateJobObjectW': ([C.c_void_p, W.LPCWSTR], W.HANDLE),
            'SetInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
            'QueryInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL),
            'AssignProcessToJobObject': ([W.HANDLE, W.HANDLE], W.BOOL),
            'TerminateJobObject': ([W.HANDLE, W.UINT], W.BOOL),
            'CloseHandle': ([W.HANDLE], W.BOOL),
        }
        for name, (args, result) in declarations.items():
            fn = getattr(self.api, name); fn.argtypes = args; fn.restype = result
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        self.process = None
        self.diagnostic_log = None
        limits = ExtendedLimits()
        limits.Basic.Flags = 0x2000 | 0x8  # KILL_ON_JOB_CLOSE | ACTIVE_PROCESS
        limits.Basic.ActiveProcesses = process_limit
        try:
            self._check(self.api.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)))
            verified = ExtendedLimits()
            self._check(self.api.QueryInformationJobObject(self.handle, 9, C.byref(verified), C.sizeof(verified), None))
            if verified.Basic.Flags != limits.Basic.Flags or verified.Basic.ActiveProcesses != process_limit:
                raise RuntimeError('Unable to verify exporter process containment')
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _check(ok):
        if not ok:
            raise C.WinError(C.get_last_error())

    def start(self, command, log, *, hide_window=False, env=None):
        try:
            diagnostics = sys.modules.get('viewer.diagnostics')
            if diagnostics and diagnostics._showwarning is not None:
                env = dict(os.environ if env is None else env, FRELLED_DIAGNOSTIC_WORKER='1')
                self.diagnostic_log = str(log.name)
                diagnostics.watch_worker(self.diagnostic_log)
            startup = None
            if hide_window:
                startup = subprocess.STARTUPINFO()
                startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startup.wShowWindow = 0
            self.process = subprocess.Popen(command + ['--contained'], stdin=subprocess.PIPE,
                                            stdout=log, stderr=subprocess.STDOUT, shell=False,
                                            creationflags=subprocess.CREATE_NO_WINDOW,
                                            startupinfo=startup, env=env)
            self._check(self.api.AssignProcessToJobObject(self.handle, int(self.process._handle)))
            self.process.stdin.write(b'FRELLED_START\n')
            self.process.stdin.flush()
            self.process.stdin.close()
            return self.process
        except BaseException:
            self.close()
            if self.process and self.process.poll() is None:
                self.process.kill(); self.process.wait(timeout=3)
            raise

    def counts(self):
        counts = Accounting()
        self._check(self.api.QueryInformationJobObject(self.handle, 1, C.byref(counts), C.sizeof(counts), None))
        return counts.ActiveProcesses, counts.TotalProcesses

    def stop(self):
        if not self.handle:
            return
        self._check(self.api.TerminateJobObject(self.handle, 1))
        if self.process:
            self.process.wait(timeout=3)
        deadline = time.monotonic() + 3
        while self.counts()[0]:
            if time.monotonic() >= deadline:
                raise RuntimeError('Timed out waiting for exporter children to exit')
            time.sleep(.02)

    def close(self):
        if self.handle:
            self._check(self.api.CloseHandle(self.handle))
            self.handle = None
        diagnostics = sys.modules.get('viewer.diagnostics')
        if self.diagnostic_log and diagnostics:
            diagnostics.finish_worker(self.diagnostic_log)
            self.diagnostic_log = None


if os.name == 'nt':
    ProcessTree = WindowsProcessTree
else:
    # This module is also loaded directly by the standalone animation client.
    # Load the sibling without importing the Blender-only viewer initializer.
    import importlib.util
    from pathlib import Path
    _spec = importlib.util.spec_from_file_location(
        '_frelled_posix_process_tree', Path(__file__).with_name('posix_process_tree.py'))
    _posix = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_posix)
    ProcessTree = _posix.ProcessTree
