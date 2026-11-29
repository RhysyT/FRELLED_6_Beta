"""Launch the isolated VC1 map-arithmetic experiment (no viewer changes)."""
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
    parser.add_argument('--engine', choices=('direct', 'eevee', 'direct-extra'), default='direct')
    parser.add_argument('--neutral', action='store_true')
    parser.add_argument('--axes', nargs='+', choices=('XY','XZ','ZY'), default=['XY','XZ','ZY'])
    parser.add_argument('--pixel-sizes', nargs='+', type=int, choices=(1,2), default=[1,2])
    parser.add_argument('--views', nargs='+', choices=('face','oblique'), default=['face','oblique'])
    parser.add_argument('--eevee-frames', type=int, default=4)
    args = parser.parse_args()
    if Path(args.job).name != args.job or args.job in ('.', '..'):
        raise ValueError('Expected a simple job name')
    root = REPO.parent / 'Beta Release Testing/MS' / args.job
    if root.exists():
        raise FileExistsError(root)
    longest = root / 'w/Jobs/export' / ('a'*32) / ('b'*64) / 'ZY_001542.png'
    assert len(str(longest)) < 240
    spec = importlib.util.spec_from_file_location('probe_profile', REPO / 'FRELLED 6/launch_profile.py')
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)
    env = profile.environment(root / 'p')
    env.update(FRELLED_WORK_DIR=str(root / 'w'), FRELLED_MAP_PROBE_ROOT=str(root))
    if not 1 <= args.eevee_frames <= 30:
        raise ValueError('Expected 1 to 30 frames per Eevee block')
    env.update(FRELLED_MAP_PROBE_NEUTRAL=str(int(args.neutral)),
               FRELLED_MAP_PROBE_AXES=','.join(args.axes),
               FRELLED_MAP_PROBE_PIXELS=','.join(map(str,args.pixel_sizes)),
               FRELLED_MAP_PROBE_VIEWS=','.join(args.views),
               FRELLED_MAP_PROBE_EEVEE_FRAMES=str(args.eevee_frames))
    if args.engine == 'direct-extra':
        env['FRELLED_MAP_PROBE_EXTRA'] = '1'
    blender = REPO.parent / 'blender-5.2.1-windows-x64/blender.exe'
    command = [str(blender), '--factory-startup', '--disable-autoexec', '--window-geometry',
               '40', '40', '1200', '850', '--python-exit-code', '1', '--python',
               str(REPO / ('tools/probe_map_shader_eevee.py' if args.engine == 'eevee' else 'tools/probe_map_shader.py'))]
    print('Job:', root, 'Expected longest path:', len(str(longest)), flush=True)
    start = time.monotonic()
    with (root / 'run.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        print('Task-owned Blender PID:', process.pid, flush=True)
        try:
            process.wait(timeout=1200)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=30)
            raise
    paths = [p for p in root.rglob('*') if p.is_file()]
    budget = dict(exit_code=process.returncode, seconds=time.monotonic()-start,
                  bytes=sum(p.stat().st_size for p in paths),
                  longest_path=max(map(lambda p: len(str(p)), paths)),
                  expected_path_sample=len(str(longest)), pid=process.pid)
    (root / 'budget.json').write_text(json.dumps(budget, indent=2)+'\n')
    print(json.dumps(budget), flush=True)
    report = json.loads((root / 'w/map-shader/report.json').read_text())
    if process.returncode or not report['passed']:
        raise RuntimeError(report.get('error') or 'Native probe failed')
    print('Passed:', len(report['checks']), 'checks;', len(report['timings']), 'timing cases')


if __name__ == '__main__':
    main()
