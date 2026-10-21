"""python -m frelled_animation prepare CONFIG.json DESTINATION | run PACKAGE | validate PACKAGE"""
import argparse
import json
from pathlib import Path
import sys
from . import prepare, run, validate, export_display_files, prepare_display_files

parser = argparse.ArgumentParser(description='Prepare and render FRELLED image sequences.')
commands = parser.add_subparsers(dest='command', required=True)
p = commands.add_parser('prepare'); p.add_argument('config'); p.add_argument('destination')
p = commands.add_parser('validate'); p.add_argument('package')
p = commands.add_parser('export-displays', help='Write one readable file per frame.')
p.add_argument('package'); p.add_argument('directory'); p.add_argument('--format', choices=('txt','json'), default='txt')
p = commands.add_parser('prepare-displays', help='Prepare a new animation from per-frame display files.')
p.add_argument('package'); p.add_argument('directory'); p.add_argument('destination')
p = commands.add_parser('run'); p.add_argument('package'); p.add_argument('--overwrite', action='store_true')
p.add_argument('--start', type=int); p.add_argument('--end', type=int)
args = parser.parse_args()
job = None
try:
    if args.command == 'prepare':
        result = dict(success=True, package=str(prepare(json.loads(Path(args.config).read_text(encoding='utf-8')), args.destination)))
    elif args.command == 'validate': result = validate(args.package)
    elif args.command == 'export-displays':
        result = dict(success=True,directory=str(export_display_files(args.package,args.directory,format=args.format)))
    elif args.command == 'prepare-displays':
        result = dict(success=True,package=str(prepare_display_files(args.package,args.directory,args.destination)))
    else:
        if (args.start is None) != (args.end is None): parser.error('Supply both --start and --end.')
        job = run(args.package, args.overwrite, interval=(args.start,args.end) if args.start is not None else None)
        result = job.wait()
    print(json.dumps(result, indent=2))
    sys.exit(result.get('exit_code', 0 if result.get('success') else 1))
except KeyboardInterrupt:
    if job: job.cancel()
    print(json.dumps(dict(success=False, status='Cancelled', exit_code=2)))
    sys.exit(2)
except Exception as exc:
    print(json.dumps(dict(success=False, status='Failed', error=str(exc), exit_code=1)))
    sys.exit(1)
