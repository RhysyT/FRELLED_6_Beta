import subprocess,sys
assert sys.stdin.readline() == 'FRELLED_START\n'
try:
    child=subprocess.Popen([sys.executable,'-c','pass'],creationflags=subprocess.CREATE_NO_WINDOW)
except OSError as exc:
    print('CAP_ENFORCED',exc,flush=True)
else:
    child.wait()
    raise AssertionError('Job limit did not prevent an extra Python process')
