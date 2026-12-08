"""Prepare selected GitHub release assets and a static manual without publishing."""
import argparse
import html
import importlib.util
import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'


def changelog_page(data):
    text = html.escape(data.decode('utf-8-sig'))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>FRELLED changelog</title><style>'
        'body{max-width:76ch;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui,sans-serif;'
        'color:#20252b;background:#fafafa}a{color:#145fa3}pre{white-space:pre-wrap;overflow-wrap:anywhere;'
        'font:inherit}</style></head><body><nav><a href="index.html">FRELLED manual</a> · '
        '<a href="Changelog.txt">Plain text</a></nav><h1>FRELLED changelog</h1><pre>' +
        text + '</pre></body></html>\n').encode('utf-8')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--manual', type=Path, required=True)
    parser.add_argument('--sample', type=Path, required=True)
    parser.add_argument('--job', required=True)
    args = parser.parse_args()
    assert args.job.isalnum() and len(args.job) <= 8
    build = args.build.resolve(strict=True)
    assert build.is_relative_to(TESTING.resolve())
    builder = load('public_builder', ROOT / 'tools/build_release.py')
    os.environ['FRELLED_WORK_DIR'] = str(TESTING / 'R49')
    paths = load('public_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    out = paths.directory(args.job)
    assert not list(out.iterdir()), 'Preserve the earlier publication preparation'
    receipt = json.loads((build / 'build.json').read_text())
    version = receipt['version']
    tag = 'v' + version
    base = 'https://github.com/RhysyT/FRELLED_6_Beta/releases/download/' + tag + '/'
    assets = []
    for row in receipt['artifacts']:
        if row['filename'].endswith('-developer.zip') or row['filename'].startswith('frelled-'):
            path = build / 'packages' / row['filename']
            assert builder.sha(path) == row['sha256'] and path.stat().st_size == row['bytes']
            assets.append(dict(row, path=str(path), url=base + path.name))
    assert {r['filename'] for r in assets} == {
        'frelled-' + version + '-windows-x64.zip',
        'frelled-' + version + '-linux-x64.zip',
        'FRELLED-' + version + '-developer.zip'}
    manual = builder.delivery_inputs(args.manual, None)
    assert {n:r['sha256'] for n,r in manual.items()} == {
        n:h for n,h in receipt['delivery_inputs'].items() if n.startswith('HTML_Manual/')}
    site = out / 'site'
    offline = out / ('FRELLED-' + version + '-manual')
    site.mkdir()
    offline.mkdir()
    for name, row in manual.items():
        relative = Path(name).relative_to('HTML_Manual')
        for folder in (site, offline):
            target = folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(row['path'], target)
            assert builder.sha(target) == row['sha256']
    (site / '.nojekyll').write_bytes(b'')
    manual_zip = out / (offline.name + '.zip')
    row = builder.archive(offline, manual_zip)
    assets.append(dict(row, path=str(manual_zip), url=base + manual_zip.name))
    sample = args.sample.resolve(strict=True)
    assert sample.name == 'M33.fits'
    sample_before = builder.sha(sample)
    sample_out = out / 'M33.fits'
    shutil.copyfile(sample, sample_out)
    assert builder.sha(sample_out) == sample_before == builder.sha(sample)
    assets.append(dict(filename=sample_out.name, bytes=sample_out.stat().st_size,
                       sha256=sample_before, path=str(sample_out), url=base + sample_out.name))
    changelog = build / 'extension-windows-x64/Changelog.txt'
    assert builder.sha(changelog) == receipt['delivery_inputs']['Changelog.txt']
    changelog_out = out / 'Changelog.txt'
    shutil.copyfile(changelog, changelog_out)
    assert builder.sha(changelog_out) == receipt['delivery_inputs']['Changelog.txt']
    (site / 'Changelog.txt').write_bytes(changelog_out.read_bytes())
    (site / 'changelog.html').write_bytes(changelog_page(changelog_out.read_bytes()))
    assets.append(dict(filename=changelog_out.name, bytes=changelog_out.stat().st_size,
                       sha256=builder.sha(changelog_out), path=str(changelog_out), url=base + changelog_out.name))
    for file in (ROOT / 'README.md', ROOT / 'FRELLED 6/docs/manual/index.md', ROOT / 'FRELLED 6/docs/manual/install-general.md'):
        text = file.read_text(encoding='utf-8')
        assert 'GIVE LINK' not in text and base in text, file
    sums = out / 'SHA256SUMS.txt'
    sums.write_text(''.join(r['sha256'] + '  ' + r['filename'] + '\n' for r in assets), encoding='ascii', newline='\n')
    source_lock = json.loads((build / 'source/tools/release/third_party_sources.json').read_text())['sources']
    source_links = '\n'.join('- [' + r['component'] + '](' + r['url'] + ')' for r in source_lock)
    notes = ('# FRELLED ' + version + '\n\n'
        'A beta release for Windows x64 and Linux x64, developed and tested with Blender 5.2.1 LTS.\n\n'
        '## Installation and manual\n\n'
        'The extension ZIP for your operating system installs through Blender: "Edit" → "Preferences" → '
        '"Get Extensions" → top-right menu → "Install from Disk". Keep the ZIP intact. '
        'FRELLED activates and asks for a working folder. Blender is a separate download.\n\n'
        '- [Windows extension](' + base + 'frelled-' + version + '-windows-x64.zip)\n'
        '- [Linux extension](' + base + 'frelled-' + version + '-linux-x64.zip)\n'
        '- [Online manual](https://RhysyT.github.io/FRELLED_6_Beta/)\n'
        '- [Offline manual ZIP](' + base + 'FRELLED-' + version + '-manual.zip)\n'
        '- [Optional M33 FITS example](' + base + 'M33.fits)\n'
        '- [Matching developer/source ZIP](' + base + 'FRELLED-' + version + '-developer.zip)\n\n'
        '[Changelog](https://RhysyT.github.io/FRELLED_6_Beta/changelog.html) describes the changes in each release.\n\n'
        'Each extension includes the offline manual. Blender\'s "Help" menu opens that installed copy '
        'and provides "Report a FRELLED issue", linking to this repository\'s issues. Standard Blender '
        'Help entries remain available. M33 is a separate optional download.\n\n'
        '## Included changes\n\n'
        'Direct GPU is now the default 3D renderer, with Standard accumulation and Maximum, Minimum, '
        'Mean, Median and Sum intensity methods. Eevee remains available and handles 2D and simultaneous '
        'multi-volume/component display. This beta also improves map visibility and slider control, '
        'camera Altitude adjustment, movie-folder setup, blackground drawing and the initial '
        'working-folder popup. Includes the animation-worker preview repair found by the full regression run.\n\n'
        '## Source and licences\n\n'
        'Original FRELLED code is GPL-3.0-or-later. Dependencies retain their original terms and notices. '
        'The developer ZIP supplies the matching FRELLED source and build tools. Exact corresponding '
        'upstream sources for the bundled Qt libraries are available here:\n\n' + source_links + '\n\n'
        'Verified copies are retained as a fallback if upstream access becomes unavailable. '
        'Component versions, source hashes and notices are included in the extension.\n\n'
        'SHA256SUMS.txt records hashes for the six downloads above. Source checkpoint: `' + receipt['source_revision'] + '`.\n')
    (out / 'release-notes.md').write_text(notes, encoding='utf-8', newline='\n')
    builder.write(out / 'publication.json', dict(schema=1, version=version, tag=tag,
        source_revision=receipt['source_revision'], assets=assets, checksum_file=str(sums),
        release_notes=str(out / 'release-notes.md'), site=str(site), site_files=builder.inventory(site),
        sample_original=str(sample), sample_original_sha256=sample_before, upstream_sources=source_lock))
    print(json.dumps(dict(output=str(out), assets=len(assets), site_files=len(builder.inventory(site)), tag=tag)))


if __name__ == '__main__':
    main()
