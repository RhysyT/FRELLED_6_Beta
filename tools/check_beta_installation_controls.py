"""Version-choice policy and generated setup entry points, without rebuilding kits."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


paths = load('work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
paths_root = REPO.parent/'Beta Release Testing/OS1'
os.environ['FRELLED_WORK_DIR'] = str(paths_root)
OUT = paths.job('ins')
assert len(str(OUT/'Windows setup/Install_FRELLED.cmd')) < 240
builder = load('builder', REPO/'tools/build_release.py')
setup = load('setup', REPO/'tools/release/bootstrap.py')
profile = load('profile', REPO/'FRELLED 6/launch_profile.py')
blender = REPO.parent/'blender-5.2.1-windows-x64/blender.exe'
checks = {}
report = dict(passed=False, checks=checks)


def check(name, condition):
    checks[name] = bool(condition)
    assert condition, name


def refuses(name, action, fragment):
    try:
        action()
    except (ValueError, RuntimeError) as exc:
        check(name, fragment in str(exc))
    else:
        raise AssertionError(name)


try:
    env = profile.environment(OUT/'baseline')
    record = {'platform': 'windows-x64'}
    with patch('builtins.input', side_effect=AssertionError('Unexpected baseline prompt')):
        baseline_log = setup.validate_blender(blender, env, record)
    check('real_tested_blender_needs_no_confirmation', Path(baseline_log).is_file())
    rows = [line.split('=', 1)[1] for line in Path(baseline_log).read_text().splitlines()
            if line.startswith('FRELLED_BASELINE=')]
    baseline = json.loads(rows[0])
    controlled_log = OUT/'controlled-baseline.log'

    def versions(**updates):
        actual = dict(baseline, **updates)
        controlled_log.write_text('FRELLED_BASELINE='+json.dumps(actual)+'\n')

    with patch.object(setup, 'invoke', return_value=str(controlled_log)):
        for name, updates in (
            ('blender', {'blender': [5, 3, 0]}),
            ('python', {'python': [3, 14, 0]}),
            ('stock_libraries', {'numpy': '2.4.0', 'OpenImageIO': '3.2.0.0'})):
            versions(**updates)
            output = io.StringIO()
            with patch('builtins.input', return_value='yes') as prompt, contextlib.redirect_stdout(output):
                setup.validate_blender(blender, env, record)
            check(name+'_warns_and_accepts', prompt.call_count == 1 and 'Warning:' in output.getvalue()
                  and 'tested:' in output.getvalue())
        for answer in ('n', '', 'unexpected'):
            versions(blender=[6, 0, 0])
            with patch('builtins.input', return_value=answer), contextlib.redirect_stdout(io.StringIO()):
                refuses('decline_'+repr(answer), lambda: setup.validate_blender(blender, env, record), 'cancelled')
        for failure in (EOFError, KeyboardInterrupt):
            with patch('builtins.input', side_effect=failure), contextlib.redirect_stdout(io.StringIO()):
                refuses('cancel_'+failure.__name__, lambda: setup.validate_blender(blender, env, record), 'cancelled')
        versions(python_prefix=str(OUT/'foreign-python'))
        refuses('unrelated_python_still_rejected', lambda: setup.validate_blender(blender, env, record), 'supplied')
        refuses('wrong_platform_still_rejected', lambda: setup.validate_blender(blender, env, {'platform': 'linux-x64'}), 'operating system')
    with patch.object(setup, 'invoke', side_effect=RuntimeError('Missing required library')), patch('builtins.input') as prompt:
        refuses('real_probe_failure_still_errors', lambda: setup.validate_blender(blender, env, record), 'Missing required')
        check('real_probe_failure_does_not_ask_to_ignore_error', not prompt.called)

    kit = OUT/'Windows setup'; kit.mkdir()
    builder.wrappers(kit, 'windows-x64')
    # This records wrapper argv and returns controlled exit codes. No extension
    # install, native package import or normal preference access occurs here.
    (kit/'bootstrap.py').write_text(
        'import json,os,sys\nfrom pathlib import Path\n'
        'Path(__file__).with_name("argv.json").write_text(json.dumps(sys.argv[1:]))\n'
        'raise SystemExit(int(os.environ.get("FRELLED_TEST_EXIT", "0")))\n')
    shell_env = dict(os.environ, FRELLED_BLENDER=str(blender))
    for script, success_text in (('Install_FRELLED', True), ('Prepare_Development', True),
                                 ('Start_FRELLED', False), ('Remove_FRELLED', False)):
        for status in (0, 7):
            shell_env['FRELLED_TEST_EXIT'] = str(status)
            command = 'cmd.exe /d /s /c ""'+str(kit/(script+'.cmd'))+'" --profile "profile with spaces""'
            result = subprocess.run(command, env=shell_env, capture_output=True, text=True, timeout=30)
            (OUT/(script+'-'+str(status)+'.log')).write_text(result.stdout+result.stderr)
            check(script+'_exit_'+str(status), result.returncode == status)
            check(script+'_completion_'+str(status), ('Installation complete' in result.stdout) == (success_text and status == 0))
            check(script+'_args_'+str(status), json.loads((kit/'argv.json').read_text())[-2:] == ['--profile', 'profile with spaces'])
    check('windows_scripts_use_crlf', all(b'\n' not in p.read_bytes().replace(b'\r\n', b'') for p in kit.glob('*.cmd')))
    ps_command = "$env:FRELLED_BLENDER = '"+str(blender).replace("'", "''")+"'; .\\Install_FRELLED.cmd"
    shell_env['FRELLED_TEST_EXIT'] = '0'
    powershell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(powershell), '-NoProfile', '-Command', ps_command], cwd=kit,
                            env=shell_env, capture_output=True, text=True, timeout=30)
    check('powershell_example_executes', result.returncode == 0 and 'Installation complete' in result.stdout)

    # Git's POSIX shell exercises the .sh files on Windows. A future-version
    # stand-in has a different resource series AND a different Python filename.
    sh = Path('C:/Program Files/Git/usr/bin/sh.exe')
    unix = OUT/'Linux setup'; unix.mkdir()
    builder.wrappers(unix, 'linux-x64')
    fake_blender = unix/'Blender future/blender'; fake_blender.parent.mkdir()
    fake_blender.write_text('#!/bin/sh\nprintf "%s\\n" "Blender 9.7.2"\n', newline='\n')
    fake_python = fake_blender.parent/'9.7/python/bin/python3.15'; fake_python.parent.mkdir(parents=True)
    fake_python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$FRELLED_TEST_ARGS"\nexit "$FRELLED_TEST_EXIT"\n', newline='\n')
    for file in (fake_blender, fake_python): file.chmod(0o755)
    posix = lambda p: '/'+p.drive[0].lower()+p.as_posix()[2:]
    shell_env.update(FRELLED_BLENDER=posix(fake_blender), FRELLED_TEST_ARGS=posix(unix/'argv.txt'),
                     PATH=str(sh.parent)+';'+os.environ.get('PATH', ''))
    for script, success_text in (('Install_FRELLED', True), ('Prepare_Development', True),
                                 ('Start_FRELLED', False), ('Remove_FRELLED', False)):
        for status in (0, 7):
            shell_env['FRELLED_TEST_EXIT'] = str(status)
            result = subprocess.run([str(sh), str(unix/(script+'.sh')), '--profile', 'profile with spaces'],
                                    env=shell_env, capture_output=True, text=True, timeout=15)
            (OUT/('sh-'+script+'-'+str(status)+'.log')).write_text(result.stdout+result.stderr)
            check('sh_'+script+'_exit_'+str(status), result.returncode == status)
            check('sh_'+script+'_completion_'+str(status), ('Installation complete' in result.stdout) == (success_text and status == 0))
            check('sh_'+script+'_args_'+str(status), (unix/'argv.txt').read_text().splitlines()[-2:] == ['--profile', 'profile with spaces'])
    check('linux_scripts_use_lf', all(b'\r' not in p.read_bytes() for p in unix.glob('*.sh')))

    # Observe launch argv and the dependency probe without opening a GUI. Both
    # backend choices must survive in the profile, with no backend flag supplied.
    launch = OUT/'launch-profile'
    launch_env = profile.environment(launch)
    config = launch/'resources/config/userpref.blend'; config.write_bytes(b'backend preference fixture')
    version = f'python{sys.version_info.major}.{sys.version_info.minor}'
    managed = Path(launch_env['BLENDER_USER_EXTENSIONS'])/'.local/lib'/version/'site-packages'
    managed.mkdir(parents=True)
    for backend in ('OPENGL', 'VULKAN'):
        config.write_bytes(backend.encode())
        with patch.object(profile.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='{"passed":true}', stderr='')) as probe, \
             patch.object(profile.subprocess, 'call', return_value=0) as viewer_call:
            check(backend+'_launch_ok', profile._run(blender, profile=launch, extension_module='bl_ext.frelled_local.frelled') == 0)
        check(backend+'_preference_preserved', config.read_bytes() == backend.encode())
        argv = viewer_call.call_args.args[0]
        check(backend+'_no_backend_override', not any('backend' in str(a).lower() for a in argv))
        dependency_argv = probe.call_args.args[0]
        check(backend+'_bundled_python_and_site', dependency_argv[0] == sys.executable and str(managed) in dependency_argv)

    for target in ('windows-x64', 'linux-x64'):
        readme = builder.setup_readme('review', target, 'developer.zip', 'https://example.invalid/developer',
                                     html_manual=True, sample_fits=True)
        (OUT/('README-'+target+'.txt')).write_text(readme)
        check(target+'_readme_both_windows_shells', 'Command Prompt' in readme and 'Windows PowerShell' in readme
              and '.\\Install_FRELLED.cmd' in readme)
    report['passed'] = True
    print('INSTALLATION_CONTROLS', len(checks), 'checks passed; outputs', OUT, flush=True)
finally:
    (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
