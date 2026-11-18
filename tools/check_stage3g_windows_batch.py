"""Reproduce Windows generated-batch parsing with a harmless recording target."""
import json
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[1]


def main():
    assert os.name == 'nt'
    parent = REPO.parent / 'Beta Release Testing/Stage3G/Jobs'
    job = Path(tempfile.mkdtemp(prefix='batch-', dir=parent)).resolve()
    spec = importlib.util.spec_from_file_location('project_launchers', REPO / 'FRELLED 6/viewer/project_launchers.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    launcher = module.write(job / "Profile's 50% & sky \u03b1.blend", job / 'Installation', windows=True, profile=job / 'Profile')
    content = launcher.read_text(encoding='utf-8')
    fake = job / 'record.cmd'
    fake.write_bytes(b'@echo off\r\n>"%FRELLED_BATCH_CAPTURE%" echo %FRELLED_ISOLATED%\r\nexit /b 0\r\n')
    lines = content.splitlines()
    for i,line in enumerate(lines):
        if line.startswith('set "FRELLED_LAUNCHER='):
            lines[i] = 'set "FRELLED_LAUNCHER='+str(fake)+'"'
        elif line.startswith('if not exist "%FRELLED_LAUNCHER%"'):
            lines[i] = 'if not exist "%FRELLED_LAUNCHER%" set "FRELLED_LAUNCHER='+str(fake)+'"'
    text = '\n'.join(lines)+'\n'
    results = {}
    for name, newline in (('LF','\n'),('CRLF','\r\n')):
        script = job / (name+"_Profile's 50% & sky \u03b1.cmd")
        script.write_bytes(text.replace('\n',newline).encode('utf-8'))
        capture = job / (name+'.txt')
        env = dict(os.environ, FRELLED_BATCH_CAPTURE=str(capture))
        env.pop('FRELLED_ISOLATED', None)
        p = subprocess.run('cmd.exe /d /s /c ""'+str(script)+'""', env=env, capture_output=True, timeout=10)
        results[name] = dict(exit_code=p.returncode, captured=capture.read_text().strip() if capture.exists() else None,
            output=(p.stdout+p.stderr).decode('utf-8',errors='replace'))
    (job / 'checks.json').write_text(json.dumps(results,indent=2)+'\n',encoding='ascii')
    print(json.dumps(dict(job=str(job),results=results),indent=2))
    assert results['LF']['captured'] is None and results['LF']['exit_code'] != 0
    assert results['CRLF']['captured'] == '1' and results['CRLF']['exit_code'] == 0


if __name__ == '__main__':
    main()
