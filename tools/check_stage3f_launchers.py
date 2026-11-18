"""Exercise generated launcher quoting, relocation and preservation in real sh."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[1]


def main():
    spec = importlib.util.spec_from_file_location('project_launchers', REPO / 'FRELLED 6/viewer/project_launchers.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    parent = REPO.parent / 'Beta Release Testing/Stage3F/Jobs'
    parent.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='shell-', dir=parent))
    shell = Path('C:/Program Files/Git/usr/bin/sh.exe') if os.name == 'nt' else Path(shutil.which('sh'))
    assert shell.is_file()
    checks = {}

    def check(name, value):
        assert value, name
        checks[name] = True

    def unix(path):
        value = Path(path).resolve().as_posix()
        return '/'+value[0].lower()+value[2:] if os.name == 'nt' else value

    def canonical(value):
        if os.name == 'nt' and len(value) > 3 and value[0] == '/' and value[2] == '/':
            value = value[1]+':'+value[2:]
        return Path(value).resolve()

    source = job / "Install's 50% & sky α/FRELLED 6"
    source.mkdir(parents=True)
    for relative in ('Open_FRELLED_v6.0.0_dev.sh',):
        shutil.copyfile(REPO / 'FRELLED 6' / relative, source / relative)
    (source / 'viewer').mkdir()
    (source / 'viewer/launch_keymap.py').write_text('# test path only\n')
    (source / 'FRELLED_v6.0.0_dev.blend').write_bytes(b'fixture')
    shutil.copyfile(REPO / 'Open_FRELLED.sh', source.parent / 'Open_FRELLED.sh')
    fake = job / "Fake Blender's 50% & sky α"
    fake.write_text('#!/bin/sh\nprintf "%s\\0" "$@" > "$FRELLED_CAPTURE"\npwd -P > "$FRELLED_CWD"\nexit "${FRELLED_FAKE_EXIT:-0}"\n', newline='\n')
    fake.chmod(0o700)
    env = dict(os.environ, FRELLED_BLENDER=unix(fake), FRELLED_CAPTURE=unix(job / 'args.bin'), FRELLED_CWD=unix(job / 'cwd.txt'))
    if os.name == 'nt':
        # Directly starting Git's sh does not initialise its Unix tool PATH.
        env['PATH'] = '/usr/bin:/bin'

    def run(script, args=(), overrides=None):
        p = subprocess.run([str(shell), unix(script), *map(str, args)], env=dict(env, **(overrides or {})),
                           cwd=job, capture_output=True, text=True, timeout=15)
        return p

    def captured():
        return (job / 'args.bin').read_bytes().decode('utf-8').split('\0')[:-1]

    check('master shell syntax', subprocess.run([str(shell), '-n', str(source / 'Open_FRELLED_v6.0.0_dev.sh')]).returncode == 0)
    check('root launcher default template', run(source.parent / 'Open_FRELLED.sh').returncode == 0)
    argv = captured()
    check('explicit trust before blend', argv[0] == '--enable-autoexec' and canonical(argv[1]) == source / 'FRELLED_v6.0.0_dev.blend')
    check('session keymap argument', argv[2] == '--python' and canonical(argv[3]) == source / 'viewer/launch_keymap.py')
    check('source working directory', canonical((job / 'cwd.txt').read_text(encoding='utf-8').strip()) == source)
    project = job / "Project's 50% & sky α"
    project.mkdir()
    blend = project / "Viewer's 50% & sky α.blend"
    blend.write_bytes(b'fixture')
    launcher = module.write(blend, source, windows=False)
    check('generated shell syntax', subprocess.run([str(shell), '-n', str(launcher)]).returncode == 0)
    check('saved launcher shell dispatch', run(launcher).returncode == 0)
    check('saved filename passed literally', canonical(captured()[1]) == blend)
    check('nonzero Blender exit propagated', run(launcher, overrides={'FRELLED_FAKE_EXIT':'7'}).returncode == 7)
    check('missing Blender diagnosed', run(launcher, overrides={'FRELLED_BLENDER':unix(job / 'missing')}).returncode == 1)
    check('missing blend diagnosed', run(source / 'Open_FRELLED_v6.0.0_dev.sh', [unix(job / 'missing.blend')]).returncode == 1)
    # A copied project can still find the source installation through the fallback.
    moved = job / 'Moved project'; moved.mkdir()
    shutil.copyfile(blend, moved / blend.name)
    shutil.copyfile(launcher, moved / launcher.name)
    check('absolute source fallback after project move', run(moved / launcher.name).returncode == 0 and canonical(captured()[1]) == moved / blend.name)
    # Moving the whole tree preserves the relative source lookup.
    relocated = job / 'Relocated'
    relocated.mkdir()
    shutil.copytree(source.parent, relocated / source.parent.name)
    shutil.copytree(project, relocated / project.name)
    rel_project = relocated / project.name
    p = run(rel_project / launcher.name)
    check('relative source first after tree copy', p.returncode == 0 and canonical((job / 'cwd.txt').read_text(encoding='utf-8').strip()) == relocated / source.parent.name / 'FRELLED 6')
    # The isolated route must use bundled Python, and saved launchers must carry
    # their profile path literally instead of falling back to the normal viewer.
    shutil.copyfile(REPO / 'Start_FRELLED.sh', source.parent / 'Start_FRELLED.sh')
    fake_python = job / '5.2/python/bin/python3.13'
    fake_python.parent.mkdir(parents=True)
    fake_python.write_text('#!/bin/sh\nprintf "%s\\0" "$@" > "$FRELLED_CAPTURE"\nprintf "%s" "${FRELLED_PROFILE_DIR:-}" > "$FRELLED_PROFILE_CAPTURE"\n', newline='\n')
    fake_python.chmod(0o700)
    env['FRELLED_PROFILE_CAPTURE'] = unix(job / 'profile.txt')
    check('isolated source delegates through bundled Python', run(source.parent / 'Start_FRELLED.sh').returncode == 0 and captured()[:2] == ['-I','-B'])
    check('isolated source passes its profile client', canonical(captured()[2]) == source / 'launch_profile.py' and captured()[3] == '--blender')
    isolated_profile = job / "Profile's 50% & sky \u03b1"
    isolated = module.write(project / 'Isolated.blend', source, windows=False, profile=isolated_profile)
    (project / 'Isolated.blend').write_bytes(b'fixture')
    check('saved profile survives shell quoting literally', run(isolated).returncode == 0 and (job / 'profile.txt').read_text(encoding='utf-8') == str(isolated_profile))
    for windows, marker in ((False, module.POSIX_MARKER), (True, module.WINDOWS_MARKER)):
        suffix = '.cmd' if windows else '.sh'
        custom = project / ('Open_Custom'+suffix)
        custom.write_text('user-owned\n')
        fallback = module.write(project / 'Custom.blend', source, windows=windows)
        check('custom preserved '+suffix, custom.read_text() == 'user-owned\n' and fallback.name == 'Open_Custom_FRELLED'+suffix)
        fallback.write_text('other user-owned\n')
        try:
            module.write(project / 'Custom.blend', source, windows=windows)
        except ValueError:
            check('both custom names protected '+suffix, fallback.read_text() == 'other user-owned\n')
        else:
            raise AssertionError('Custom fallback overwritten')
    if os.name == 'nt':
        old = subprocess.check_output(['git', 'show', 'b775e8c:FRELLED 6/viewer/saving.py'], cwd=REPO).decode()
        function = next(n for n in ast.parse(old).body if isinstance(n, ast.FunctionDef) and n.name == 'write_launcher')
        namespace = dict(Path=Path, os=os, __file__=str(source / 'viewer/saving.py'), LAUNCHER_MARKER=module.WINDOWS_MARKER)
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<previous Windows writer>', 'exec'), namespace)
        old_path = namespace['write_launcher'](blend)
        old_content = old_path.read_bytes()
        new_path = module.write(blend, source, windows=True)
        new_content = new_path.read_bytes()
        check('Windows commands retained with native CRLF', old_path == new_path and
              old_content.replace(b'\r\n',b'\n') == new_content.replace(b'\r\n',b'\n') and
              b'\n' not in new_content.replace(b'\r\n',b''))
    report = dict(passed=True, checks=checks, job=str(job), shell=str(shell), scope='Real shell dispatch with a recording fake executable. Native Linux Blender is separate.')
    (job / 'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(passed=len(checks), job=str(job)), indent=2))


if __name__ == '__main__':
    main()
