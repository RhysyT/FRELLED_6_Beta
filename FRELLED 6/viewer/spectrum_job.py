"""Contained M6 worker and durable lifecycle helpers. No Blender imports."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import types

if __package__ in (None, ''):
    package = types.ModuleType('viewer'); package.__path__ = [str(Path(__file__).parent)]
    sys.modules['viewer'] = package; __package__ = 'viewer'


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(path)


def read_status(directory):
    try:
        return json.loads((Path(directory)/'job-status.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def print_reports(status, reported):
    """Forward each finished region's measurements once to Blender's terminal."""
    for region in status.get('regions', []):
        if region['id'] in reported:
            continue
        report = region.get('terminal_report')
        if report or region.get('status') == 'failed':
            print('\nMbspect: '+region['name'], flush=True)
            print(report or ('Analysis failed: '+region.get('error', 'Unknown error.')), flush=True)
            reported.add(region['id'])


def cleanup_pending(directory):
    """Roll back interrupted publications, then remove private staging folders."""
    directory = Path(directory).resolve()
    for stage in directory.glob('.pending-*'):
        if not stage.is_dir() or stage.is_symlink() or stage.resolve().parent != directory:
            continue
        manifest = stage/'publication.json'
        if manifest.exists():
            item = json.loads(manifest.read_text(encoding='utf-8'))
            for item in item if isinstance(item, list) else [item]:
                local, final = stage/item['filename'], Path(item['destination'])
                owned = local.exists() and final.exists() and os.path.samefile(local, final)
                backup = stage/item['backup'] if item.get('backup') else None
                if backup and backup.exists() and (owned or (item.get('delete') and not final.exists())):
                    os.replace(backup, final)
                elif owned:
                    final.unlink()
        shutil.rmtree(stage)


def region_paths(snapshot, target, directory):
    if 'output_root' not in snapshot:  # Reopen earlier M6 jobs without moving them.
        return directory/target['product_name'], None
    root = Path(snapshot['output_root'])/target['product_name']
    return root/'Diagnostics'/snapshot['run_id']/'analysis', root/'Results'


def finish_publication(final):
    """Committed science files live only in Results, not duplicated in Diagnostics."""
    manifest = final/'publication.json'
    if not manifest.exists():
        return
    items = json.loads(manifest.read_text(encoding='utf-8'))
    if isinstance(items, list):
        for item in items:
            (final/item['filename']).unlink(missing_ok=True)
            if item.get('backup'):
                (final/item['backup']).unlink(missing_ok=True)
        manifest.unlink()


def publish_science(stage, results, files, name):
    """Replace this region's current products with recoverable previous versions."""
    destinations = {p.name: p for p in files}
    owned = {name+'_mbspect.txt', name+'_logspec.txt', name+'.png', name+'.ps'}
    items = []
    for i, filename in enumerate(sorted(owned | set(destinations))):
        destination = results/filename
        if filename not in destinations and not destination.exists():
            continue
        item = dict(filename=filename, destination=str(destination), delete=filename not in destinations)
        if destination.exists():
            item['backup'] = f'.previous-{i}'
            os.link(destination, stage/item['backup'])
        items.append(item)
    write_json(stage/'publication.json', items)
    for i, item in enumerate(items):
        if item['delete']:
            Path(item['destination']).unlink()
        else:
            temporary = stage/f'.publish-{i}'
            os.link(stage/item['filename'], temporary)
            os.replace(temporary, item['destination'])
    return [item for item in items if not item['delete']]


def reconcile(directory, status, terminal='cancelled'):
    """Recover committed regions even if termination occurred between status writes."""
    directory = Path(directory)
    cleanup_pending(directory)
    known = {v['id']: v for v in (status or {}).get('regions', [])}
    snapshot = json.loads((directory/'job-request.json').read_text(encoding='utf-8'))
    for target in snapshot['targets']:
        final, results = region_paths(snapshot, target, directory)
        path = final/'status.json'
        if path.exists():
            result = json.loads(path.read_text(encoding='utf-8'))
            finish_publication(final)
            known[target['id']] = dict(id=target['id'], name=target['name'], directory=str(path.parent), **result)
        elif target['id'] not in known:
            known[target['id']] = dict(id=target['id'], name=target['name'], status=terminal,
                                      error='Job stopped before this region completed.')
    result = dict(status or {})
    result.update(status=terminal, regions=list(known.values()), total=len(snapshot['targets']))
    write_json(directory/'job-status.json', result)
    return result


def run(directory):
    from .spectrum_controls import build_request
    from .spectrum_worker import run_request, graphical_preview
    directory = Path(directory).resolve()
    request_path = directory/'job-request.json'
    snapshot = json.loads(request_path.read_text(encoding='utf-8'))
    from . import fits_headers
    override = snapshot.get('header_override')
    fits_headers.provider = lambda path: override if override and path == override['identity'][0] else None
    targets = snapshot['targets']; entries = []
    status = dict(status='running', total=len(targets), completed=0, current='', regions=[])
    write_json(directory/'job-status.json', status)
    for i, target in enumerate(targets):
        status['current'] = target['name']
        write_json(directory/'job-status.json', status)
        stage = directory/f'.pending-{i:04d}'
        final, results_directory = region_paths(snapshot, target, directory)
        count = len(entries)
        try:
            identity = Path(snapshot['source']).stat()
            if (identity.st_size, identity.st_mtime_ns) != (snapshot['source_size'], snapshot['source_mtime_ns']):
                raise ValueError('The spectral analysis FITS file changed after the job was submitted.')
            payload, adapter = build_request(snapshot, target)
            outcome = run_request(payload, request_path, stage, save_mode=snapshot['save_mode'],
                ages_directory=stage, plot_mode=snapshot['settings']['plot_mode'],
                plot_directory=stage, graphical_entries=entries,
                output_name=target['product_name'] if results_directory else None)
            outcome['adapter'] = adapter
            plot = outcome.get('plotting', {}).get('path')
            publications = []
            if outcome['status'] == 'complete' and results_directory:
                results_directory.mkdir(parents=True, exist_ok=True)
                from .spectrum_outputs import hidden_key
                hidden_key(results_directory.parent, target)
                science_files = [Path(p) for p in outcome.get('products', []) if Path(p).suffix == '.txt']
                if plot:
                    science_files.append(Path(plot))
                publications = publish_science(stage, results_directory, science_files, target['product_name'])
            elif outcome['status'] == 'complete' and plot:
                destination = Path(snapshot['plot_directory'])/Path(plot).name
                write_json(stage/'publication.json', dict(filename=Path(plot).name, destination=str(destination)))
                # Atomic, exclusive publication. The private hard link lets cancellation
                # prove ownership without ever deleting a pre-existing plot.
                os.link(plot, destination)
                outcome['plotting']['path'] = str(destination)
            outcome['request'] = payload
            outcome['region_bounds'] = target['bounds']
            if 'coordinate_reference' in snapshot:
                outcome['coordinate_reference'] = snapshot['coordinate_reference']
            outcome.update(source_size=snapshot['source_size'], source_mtime_ns=snapshot['source_mtime_ns'])
            if results_directory:
                outcome['results_directory'] = str(results_directory)
            substitutions = [(str(stage/item['filename']), item['destination']) for item in publications]
            substitutions.append((str(stage), str(final)))
            def relocated(value):
                for old, new in substitutions:
                    value = value.replace(json.dumps(old)[1:-1], json.dumps(new)[1:-1])
                return value
            # Relocation must also be reflected in native provenance and status.
            for path in stage.glob('*.json'):
                if path.name == 'publication.json':
                    continue
                content = path.read_text(encoding='utf-8')
                if results_directory and path.name.endswith('_provenance.json'):
                    provenance = json.loads(content)
                    provenance['products'] = [str(results_directory/Path(p).name) for p in provenance['products']]
                    provenance.update(results_directory=str(results_directory), region=target['name'], run_id=snapshot['run_id'])
                    content = json.dumps(provenance, indent=2, allow_nan=False)+'\n'
                path.write_text(relocated(content), encoding='utf-8')
            outcome = json.loads(relocated(json.dumps(outcome)))
            write_json(stage/'status.json', outcome)
            final.parent.mkdir(parents=True, exist_ok=True)
            stage.rename(final)
            finish_publication(final)
            # Keep the region and settings visible when multiple previews exist.
            for entry in entries[count:]:
                entry.options.comment = snapshot['settings']['comment']
                entry.result.metadata['job_label'] = directory.name
                if results_directory:
                    entry.result.metadata['results_directory'] = str(results_directory)
        except Exception as exc:
            del entries[count:]
            cleanup_pending(directory)
            outcome = dict(status='failed', error=str(exc))
        status['regions'].append(dict(id=target['id'], name=target['name'], directory=str(final), **outcome))
        status['completed'] = i+1
        write_json(directory/'job-status.json', status)
    status.update(status='partial_failure' if any(r['status'] != 'complete' for r in status['regions']) else 'complete', current='')
    write_json(directory/'job-status.json', status)
    if snapshot['settings']['plot_mode'].startswith('graphical'):
        graphical_preview(entries, Path(snapshot['plot_directory']), directory)
    return int(status['status'] != 'complete')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--contained', action='store_true')
    args = parser.parse_args()
    if args.contained and not wait_for_start():
        raise RuntimeError('Worker was not assigned to its owning process group.')
    try:
        return run(args.directory)
    except Exception as exc:
        status = reconcile(args.directory, read_status(args.directory), 'failed')
        status['error'] = str(exc); write_json(args.directory/'job-status.json', status)
        raise


if __name__ == '__main__':
    raise SystemExit(main())
