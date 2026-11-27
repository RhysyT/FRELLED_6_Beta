"""Small real-Pandoc integration checks for the documentation exporter."""
import argparse
import base64
import json
from pathlib import Path
import tempfile

from export_manual import Exporter, HtmlReferences, PROFILE, MARKER, LEGACY_MARKER, digest, find_pandoc
from build_release import delivery_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pandoc')
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    pandoc = find_pandoc(args.pandoc)
    args.work.mkdir(parents=True, exist_ok=True)
    checks = []
    def check(label, condition):
        assert condition, label
        checks.append(label)
        print('PASS: ' + label)

    with tempfile.TemporaryDirectory(prefix='fixture-', dir=args.work) as temp:
        root = Path(temp)
        assert root.resolve().is_relative_to(args.work.resolve())
        assert len(str(root / 'Application/docs/HTML_manual/manual/Space page.html')) < 240
        app = root / 'Application'
        docs = app / 'docs'
        manual, help_dir, guides = docs / 'manual', docs / 'help', docs / 'guides'
        for path in (manual, help_dir, guides, app / 'examples'):
            path.mkdir(parents=True)
        (manual / 'frelled-manual.css').write_text('body { color: #123456; }\n')
        (manual / 'pixel.png').write_bytes(base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aMesAAAAASUVORK5CYII='))
        (manual / 'index.md').write_text('''# Home

[Help](../help/intro.md#help)
[Guide](../guides/guide.md?view=full#guide)
[Space](Space%20page.md#space)
[External](https://example.invalid/page.md?view=full#part)
[Download](../../examples/run.py)

Paragraph immediately before a list.
- First immediate item
- Second immediate item

`[literal](../help/intro.md)`

![Pixel](pixel.png)

<a href="../help/intro.md#help">Raw HTML help link</a>
''', encoding='utf-8')
        (manual / 'Space page.md').write_text('# Space\n\n[Back](index.md)\n')
        (help_dir / 'intro.md').write_text('# Help\n\n[Back](../manual/index.md)\n')
        (help_dir / 'unlinked.md').write_text('# Unlinked help\n')
        (guides / 'guide.md').write_text('# Guide\n')
        (guides / 'unlinked.md').write_text('# Unlinked guide\n')
        (docs / 'extra.md').write_text('# Extra\n')
        (app / 'examples/run.py').write_text('print("download example")\n')
        original = {p: digest(p) for p in app.rglob('*') if p.is_file()}
        output = root / 'Output with spaces'
        report = Exporter(pandoc, output, docs, app, PROFILE).export()
        home = (output / 'manual/index.html').read_text(encoding='utf-8')
        refs = HtmlReferences()
        refs.feed(home)
        urls = [url for tag, url in refs.references if tag == 'a']
        check('All guide/help/manual pages are exported, including unlinked guides', report['pages'] == 6 and
              (output / 'help/unlinked.html').is_file() and (output / 'guides/unlinked.html').is_file())
        check('Unlinked internal reports are excluded', not (output / 'extra.html').exists())
        check('Relative links preserve query strings, fragments and encoded spaces',
              '../help/intro.html#help' in urls and '../guides/guide.html?view=full#guide' in urls and
              'Space%20page.html#space' in urls)
        check('External Markdown URLs are unchanged', 'https://example.invalid/page.md?view=full#part' in urls)
        check('Code examples keep their literal Markdown paths', '[literal](../help/intro.md)' in home)
        check('Raw HTML links are converted', urls.count('../help/intro.html#help') == 2)
        check('A list immediately after a paragraph becomes real list items',
              '<li>First immediate item</li>' in home and '<li>Second immediate item</li>' in home)
        check('CSS and image pixels are embedded', 'color: #123456' in home and
              any(tag == 'img' and url.startswith('data:image/png;base64,') for tag, url in refs.references))
        check('Linked downloads are copied and remapped', '_downloads' in '\n'.join(urls) and
              (output / '_downloads/examples/run.py').read_bytes() == (app / 'examples/run.py').read_bytes())
        check('All source documents, CSS, images and downloads remain byte-identical',
              all(digest(p) == before for p, before in original.items()))
        check('Generated site has no unresolved local files or headings', report['warnings'] == [])
        check('Only index.html is a top-level file', {p.name for p in output.iterdir() if p.is_file()} == {'index.html'})
        selected = delivery_inputs(output, None)
        check('Release input selection reads nested diagnostics without shipping them',
              len(selected) == len(report['files']) and not any('.frelled-html-export' in p for p in selected))
        (output / LEGACY_MARKER).write_text(json.dumps(report))
        (output / MARKER).unlink()
        check('Release input selection still accepts older exports', delivery_inputs(output, None) == selected)
        obsolete = output / 'obsolete.html'
        obsolete.write_text('Former generated report')
        previous = dict(report, files=report['files'] + ['obsolete.html'])
        (output / LEGACY_MARKER).write_text(json.dumps(previous))
        notes = output / '_notes/keep.txt'; notes.parent.mkdir(); notes.write_text('Preserve')
        (manual / 'Space page.md').write_text('# Space\n\nUpdated content\n')
        (help_dir / 'unlinked.md').unlink()
        refreshed = Exporter(pandoc, output, docs, app, PROFILE).export()
        check('Reruns overwrite current HTML content', 'Updated content' in (output / 'manual/Space page.html').read_text())
        check('Reruns remove only stale generated files', not obsolete.exists() and
              not (output / 'help/unlinked.html').exists() and notes.read_text() == 'Preserve')
        check('Repeated inventories omit diagnostics and unmanaged files', MARKER not in refreshed['files'] and
              LEGACY_MARKER not in refreshed['files'] and '_notes/keep.txt' not in refreshed['files'])
        check('Legacy root diagnostics move into a subdirectory', (output / MARKER).is_file() and
              {p.name for p in output.iterdir() if p.is_file()} == {'index.html'})
        internal = docs / 'HTML_manual'
        Exporter(pandoc, internal, docs, app, PROFILE).export()
        again = Exporter(pandoc, internal, docs, app, PROFILE).export()
        check('The default source-adjacent output can be regenerated without auditing its own files',
              again['warnings'] == [] and (internal / 'index.html').is_file())
        (guides / 'guide.md').write_text('# Guide\n\n[Internal report](../extra.md)\n')
        excluded = Exporter(pandoc, output, docs, app, PROFILE).export()
        check('Links cannot pull internal reports into the user manual',
              any('excluded internal document' in warning for warning in excluded['warnings']) and
              not (output / '_downloads/docs/extra.html').exists())
        sentinel = root / 'sentinel.txt'; sentinel.write_text('Keep')
        (output / MARKER).write_text(json.dumps(dict(excluded, files=['../sentinel.txt'])))
        try:
            Exporter(pandoc, output, docs, app, PROFILE).export()
            raise AssertionError('Escaping stale inventory accepted')
        except ValueError as exc:
            check('Stale-file cleanup refuses paths outside its output', 'escapes' in str(exc) and sentinel.read_text() == 'Keep')
        try:
            Exporter(pandoc, manual / 'generated', docs, app, PROFILE).export()
            raise AssertionError('Source-tree output was allowed')
        except ValueError as exc:
            check('Outputs inside source input folders are refused', 'separate' in str(exc))
    (args.work / 'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2) + '\n')
    print(f'RESULT: {len(checks)} checks passed')


if __name__ == '__main__':
    main()
