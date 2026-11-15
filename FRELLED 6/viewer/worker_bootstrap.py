"""Private standalone entry point. Never import the Blender viewer initializer."""
import argparse
from pathlib import Path
import runpy
import site
import sys

_started = False
site_paths = ()


def wait_for_start():
    """Read the owning job's handshake once, also supporting direct worker use."""
    global _started
    if not _started:
        _started = sys.stdin.buffer.readline() == b'FRELLED_START\n'
    return _started


def main():
    global site_paths
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', action='append', default=[])
    parser.add_argument('worker', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.worker or args.worker[0] != '--' or len(args.worker) < 2:
        parser.error('Expected -- SCRIPT [ARGUMENTS]')
    script, *arguments = args.worker[1:]
    # ProcessTree appends this flag. Do not execute wheel .pth files or worker
    # imports until Windows has assigned this very process to its owning job.
    if '--contained' in arguments and not wait_for_start():
        raise RuntimeError('Worker containment handshake was not received.')
    site_paths = tuple(Path(directory) for directory in args.site)
    for directory in site_paths:
        if not directory.is_dir():
            raise FileNotFoundError('Managed dependency directory was not found: ' + str(directory))
        site.addsitedir(str(directory))
    script = Path(script).resolve(strict=True)
    # Spawn copies this prepared sys.path to pool children. run_path retains the
    # real worker as __main__.__file__, so multiprocessing reimports that script.
    sys.path.insert(0, str(script.parent))
    sys.argv = [str(script), *arguments]
    runpy.run_path(str(script), run_name='__main__')


if __name__ == '__main__':
    # Worker gates share the already-read handshake without changing stdin.
    sys.modules['worker_bootstrap'] = sys.modules[__name__]
    main()
