"""Small real-Pandoc integration checks for the documentation exporter."""
import argparse
import base64
import json
from pathlib import Path
import tempfile

from export_manual import Exporter, HtmlReferences, PROFILE, digest, find_pandoc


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
        (guides / 'guide.md').write_text('# Guide\n\n[More](../extra.md)\n')
        (docs / 'extra.md').write_text('# Extra\n')
        (app / 'examples/run.py').write_text('print("download example")\n')
        original = {p: digest(p) for p in app.rglob('*') if p.is_file()}
        output = root / 'Output with spaces'
        report = Exporter(pandoc, output, docs, app, PROFILE).export()
        home = (output / 'manual/index.html').read_text(encoding='utf-8')
        refs = HtmlReferences()
        refs.feed(home)
        urls = [url for tag, url in refs.references if tag == 'a']
        check('All manual/help pages and recursively linked guides are exported', report['pages'] == 6 and
              (output / 'help/unlinked.html').is_file() and (output / 'extra.html').is_file())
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
        before = (output / 'manual/index.html').read_bytes()
        try:
            Exporter(pandoc, output, docs, app, PROFILE).export()
            raise AssertionError('Existing output was overwritten')
        except ValueError as exc:
            check('Existing exports are protected against overwrite', 'not empty' in str(exc) and
                  (output / 'manual/index.html').read_bytes() == before)
        try:
            Exporter(pandoc, manual / 'generated', docs, app, PROFILE).export()
            raise AssertionError('Source-tree output was allowed')
        except ValueError as exc:
            check('Outputs inside the application/source tree are refused', 'separate' in str(exc))
    (args.work / 'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2) + '\n')
    print(f'RESULT: {len(checks)} checks passed')


if __name__ == '__main__':
    main()
