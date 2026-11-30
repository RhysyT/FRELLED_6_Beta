"""Launch the bounded Stage 39A native experiment with isolated resources."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

REPO = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--job', required=True)
    parser.add_argument('--kind', choices=('m33','composition','viewport','selection','integration','followup','memory','occlusion','opaque','depthcost','stage39c','blink'), default='m33')
    args = parser.parse_args()
    if Path(args.job).name != args.job or args.job in ('.', '..'):
        raise ValueError('Expected a simple job name')
    root = REPO.parent / 'Beta Release Testing/G39' / args.job
    if root.exists():
        raise FileExistsError(root)
    longest = root / 'w/Jobs/export' / ('a'*32) / ('b'*64) / 'ZY_000299.png'
    assert len(str(longest)) < 240, str(longest)
    spec = importlib.util.spec_from_file_location('stage39_profile', REPO / 'FRELLED 6/launch_profile.py')
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    env = profile.environment(root / 'p')
    profile.choose_workspace(root / 'p', root / 's')
    blender = REPO.parent / 'blender-5.2.1-windows-x64/blender.exe'
    env.update(FRELLED_WORK_DIR=str(root / 'w'), FRELLED_IMAGE_REPOSITORY=str(root / 'r'),
               FRELLED_BLENDER=str(blender), FRELLED_STAGE39_ROOT=str(root))
    env['FRELLED_STAGE39_SELECTION']='1' if args.kind=='selection' else '0'
    env['FRELLED_STAGE39_OPAQUE']='1' if args.kind=='opaque' else '0'
    # Prepare preferences before opening our trusted template. No normal profile access.
    setup = ("import bpy,os; from pathlib import Path; "
             "assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve(); "
             "bpy.context.preferences.use_preferences_save=False; "
             "bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()")
    with (root / 'setup.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(blender), '--background', '--factory-startup', '--disable-autoexec',
                        '--python-exit-code', '1', '--python-expr', setup], env=env, stdout=log,
                       stderr=subprocess.STDOUT, check=True, timeout=120)
    script={'m33':'check_stage39a.py','composition':'probe_stage39a_composition.py',
            'viewport':'review_stage39a_viewport.py','selection':'review_stage39a_viewport.py',
            'integration':'check_stage39b.py','followup':'check_stage39b_followup.py',
            'memory':'check_stage39b_memory.py','occlusion':'probe_stage39c_occlusion.py',
            'opaque':'probe_stage39c_occlusion.py','depthcost':'check_stage39c_cost.py',
            'stage39c':'check_stage39c.py','blink':'check_stage39_blink.py'}[args.kind]
    command = [str(blender), '--enable-autoexec', '--window-geometry', '40', '40', '1200', '900',
               *(['--enable-event-simulate'] if args.kind in ('integration','followup','blink') else []),
               '--python-exit-code', '1', '--python', str(REPO / 'tools' /
                   script)]
    stage='39' if args.kind=='blink' else ('39B' if args.kind in ('integration','followup','memory') else '39A')
    print('Stage '+stage+' job:', root, 'Expected path sample:', len(str(longest)), flush=True)
    with (root / 'run.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        print('Task-owned Blender PID:', process.pid, flush=True)
        started = time.monotonic()
        while process.poll() is None:
            if time.monotonic() - started > 900:
                process.terminate()
                raise TimeoutError('Stage 39A exceeded its 15 minute bound')
            time.sleep(2)
    total, measured = 0, 0
    for directory, _, names in os.walk(root):
        for name in names:
            path = Path(directory) / name
            total += path.stat().st_size
            measured = max(measured, len(str(path)))
    result = dict(exit_code=process.returncode, bytes=total, longest_path=measured,
                  expected_path_sample=len(str(longest)), seconds=time.monotonic()-started)
    (root / 'budget.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    report_path=root / ('w/stage39b/report.json' if args.kind in ('integration','followup','memory','depthcost','stage39c','blink') else 'w/stage39a/report.json')
    if not report_path.is_file():
        raise RuntimeError('Native Blender ended before writing its report. See '+str(root / 'run.log'))
    report = json.loads(report_path.read_text())
    if process.returncode or not report['passed']:
        raise RuntimeError(report.get('error') or 'Native process failed')
    if any((root/'p/temp').glob('*.crash.txt')):
        raise RuntimeError('Blender reported a native shutdown error. See '+str(root/'run.log'))
    print('Stage '+stage+' passed:', len(report['checks']), 'checks', flush=True)


if __name__ == '__main__':
    main()
