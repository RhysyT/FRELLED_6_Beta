"""Export user documentation to a repeatable HTML manual without editing sources."""
import argparse
from collections import deque
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit

REPO = Path(__file__).resolve().parents[1]
APPLICATION = REPO / 'FRELLED 6'
DOCS = APPLICATION / 'docs'
PROFILE = Path(__file__).with_name('manual_html.yaml')
MARKER = '_meta/.frelled-html-export.json'
LEGACY_MARKER = '.frelled-html-export.json'
SOURCE_DIRS = ('guides', 'help', 'manual')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_pandoc(explicit=None):
    if explicit and not Path(explicit).expanduser().is_file():
        raise ValueError('The requested Pandoc executable does not exist: ' + explicit)
    candidates = [explicit, os.environ.get('FRELLED_PANDOC')]
    if os.name == 'nt':
        for base in (Path.home() / 'Programs',
                     Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'Programs',
                     Path(os.environ.get('ProgramFiles', 'C:/Program Files'))):
            candidates.append(base / 'Zettlr/resources/pandoc.exe')
    else:
        candidates.append(Path('/opt/Zettlr/resources/pandoc'))
    candidates.append(shutil.which('pandoc'))
    for candidate in candidates:
        if candidate and Path(candidate).expanduser().is_file():
            return Path(candidate).expanduser().resolve()
    raise ValueError('Pandoc was not found. Supply --pandoc with the executable path, '
                     'or set FRELLED_PANDOC. Zettlr includes a copy in its resources folder.')


def default_output():
    return DOCS / 'HTML_manual'


def user_document(path, docs):
    return any(path.is_relative_to(docs / name) for name in SOURCE_DIRS)


def walk_nodes(value):
    if isinstance(value, dict):
        if 't' in value:
            yield value
        for child in value.values():
            yield from walk_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_nodes(child)


def local_target(source, url):
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    # Browser URLs use forward slashes. Resolve encoded spaces/Unicode on disk.
    return (source.parent / unquote(parts.path)).resolve()


def output_relative(path, docs=DOCS, application=APPLICATION):
    path = path.resolve()
    if user_document(path, docs):
        relative = path.relative_to(docs)
    elif path.is_relative_to(application):
        relative = Path('_downloads') / path.relative_to(application)
    else:
        raise ValueError('Linked file lies outside the application: ' + str(path))
    return relative.with_suffix('.html') if path.suffix.lower() == '.md' else relative


def relative_url(source_output, target_output, original):
    parts = urlsplit(original)
    relative = Path(os.path.relpath(target_output, source_output.parent)).as_posix()
    return urlunsplit(('', '', quote(relative, safe='/'), parts.query, parts.fragment))


class RawLinks(HTMLParser):
    """Transform real raw-HTML attributes, leaving code/text contents alone."""
    def __init__(self, transform):
        super().__init__(convert_charrefs=False)
        self.transform, self.parts = transform, []

    def start(self, tag, attrs, closing='>'):
        rendered = []
        for key, value in attrs:
            if value is not None and ((tag == 'a' and key == 'href') or
                                      (tag == 'img' and key == 'src')):
                value = self.transform(value, tag == 'img')
            rendered.append(key if value is None else key + '="' + html.escape(value, quote=True) + '"')
        self.parts.append('<' + tag + (' ' + ' '.join(rendered) if rendered else '') + closing)

    def handle_starttag(self, tag, attrs):
        self.start(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self.start(tag, attrs, ' />')

    def handle_endtag(self, tag):
        self.parts.append('</' + tag + '>')

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')

    def handle_comment(self, data):
        self.parts.append('<!--' + data + '-->')

    def handle_decl(self, decl):
        self.parts.append('<!' + decl + '>')


class HtmlReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.add(values['id'])
        key = 'href' if tag in ('a', 'link') else 'src' if tag in ('img', 'script') else None
        if key and values.get(key):
            self.references.append((tag, values[key]))


class Exporter:
    def __init__(self, pandoc, output, docs=DOCS, application=APPLICATION, profile=PROFILE):
        self.pandoc, self.output = Path(pandoc), Path(output).resolve()
        self.docs, self.application, self.profile = docs.resolve(), application.resolve(), profile.resolve()
        self.css = self.docs / 'manual/frelled-manual.css'
        self.documents, self.assets, self.hashes = {}, {}, {}
        self.warnings = set()
        self.rewritten = 0

    def remember(self, path):
        self.hashes.setdefault(path, digest(path))

    def run_pandoc(self, arguments, *, source, text=None):
        result = subprocess.run([str(self.pandoc), '--defaults', str(self.profile), *arguments],
                                input=text, capture_output=True, text=True, encoding='utf-8',
                                cwd=source.parent)
        if result.returncode:
            raise ValueError(f'Pandoc failed for {source.name}:\n{result.stderr.strip()}')
        if result.stderr.strip():
            self.warnings.add(source.name + ': ' + result.stderr.strip())
        return result.stdout

    def relative(self, path):
        return output_relative(path, self.docs, self.application)

    def output_path(self, relative):
        path = self.output / relative
        if path.resolve() == self.output or not path.resolve().is_relative_to(self.output):
            raise ValueError('Generated file escapes the HTML output folder: ' + str(relative))
        return path

    def transform_url(self, source, url, image=False):
        target = local_target(source, url)
        if target is None:
            return url
        # Missing targets still get the new extension, but remain visible in the
        # report. Never guess a different document or edit the original link.
        try:
            relative = self.relative(target)
        except ValueError:
            self.warnings.add(f'{source.relative_to(self.application)}: outside application: {url}')
            return url
        if ((target.suffix.lower() == '.md' or target.is_relative_to(self.docs))
                and not user_document(target, self.docs)):
            self.warnings.add(f'{source.relative_to(self.application)}: excluded internal document: {url}')
            return relative_url(self.relative(source), relative, url)
        if target.is_file() and target.suffix.lower() == '.md':
            if target not in self.documents:
                self.pending.append(target)
        elif target.is_file():
            self.remember(target)
            if image:
                # Pandoc embeds from this absolute source path. It must not look
                # for images beside a newly generated HTML page instead.
                return target.as_posix() + ('#' + urlsplit(url).fragment if urlsplit(url).fragment else '')
            self.assets[relative] = target
        rewritten = relative_url(self.relative(source), relative, url)
        if target.suffix.lower() == '.md' and rewritten != url:
            self.rewritten += 1
        return rewritten

    def collect(self):
        seeds = sorted({path for name in SOURCE_DIRS for path in (self.docs / name).rglob('*.md')})
        self.pending = deque(seeds)
        while self.pending:
            source = self.pending.popleft()
            if source in self.documents:
                continue
            self.remember(source)
            document = json.loads(self.run_pandoc(['--to=json', str(source)], source=source))
            self.documents[source] = document
            for node in walk_nodes(document):
                if node['t'] in ('Link', 'Image'):
                    node['c'][-1][0] = self.transform_url(source, node['c'][-1][0], node['t'] == 'Image')
                elif node['t'] in ('RawInline', 'RawBlock') and node['c'][0] == 'html':
                    parser = RawLinks(lambda url, image: self.transform_url(source, url, image))
                    parser.feed(node['c'][1])
                    parser.close()
                    node['c'][1] = ''.join(parser.parts)
        if not self.documents:
            raise ValueError('No guide, help or manual Markdown files were found.')

    def validate(self):
        parsed = {}
        for source in self.documents:
            path = self.output / self.relative(source)
            parser = HtmlReferences()
            parser.feed(path.read_text(encoding='utf-8'))
            parsed[path] = parser
        # The root entry page is checked too. Existing broken source links are
        # reported rather than blocking exports of beta placeholder content.
        entry = self.output / 'index.html'
        parser = HtmlReferences()
        parser.feed(entry.read_text(encoding='utf-8'))
        parsed[entry] = parser
        broken, leftover = [], []
        for source, parser in parsed.items():
            for tag, url in parser.references:
                parts = urlsplit(url)
                if parts.scheme or parts.netloc:
                    continue
                target = local_target(source, url) if parts.path else source
                description = f'{source.relative_to(self.output)} -> {url}'
                if parts.path.lower().endswith('.md'):
                    leftover.append(description)
                if not target.is_file():
                    broken.append(description)
                elif tag == 'a' and parts.fragment and target in parsed and unquote(parts.fragment) not in parsed[target].ids:
                    broken.append(description + ' (missing heading/anchor)')
        if leftover:
            raise ValueError('Unconverted Markdown links in generated HTML:\n' + '\n'.join(leftover))
        self.warnings.update(broken)
        return sum(len(parser.references) for parser in parsed.values())

    def export(self):
        if (self.application.is_relative_to(self.output) or
                (self.output.is_relative_to(self.application) and self.output != self.docs / 'HTML_manual')):
            raise ValueError('Within the application, use docs/HTML_manual as the output folder. Keep outputs separate from source folders.')
        previous = set()
        for marker in (MARKER, LEGACY_MARKER):
            path = self.output_path(marker)
            if path.is_file():
                previous.update(json.loads(path.read_text(encoding='utf-8'))['files'])
        # Validate all old inventory paths before any stale generated file can
        # be removed. Symlinks must not redirect writes/deletes into sources.
        for name in previous:
            self.output_path(name)
        if not self.css.is_file():
            raise ValueError('The manual stylesheet was not found: ' + str(self.css))
        # Include every source document/asset in the preservation audit, even if
        # an unlinked file will not be exported. No source is opened for writing.
        for name in SOURCE_DIRS:
            for path in (self.docs / name).rglob('*'):
                if path.is_file():
                    self.remember(path)
        self.remember(self.profile)
        self.collect()
        self.output.mkdir(parents=True, exist_ok=True)
        print(f'Exporting {len(self.documents)} pages using {self.pandoc}', flush=True)
        for source, document in self.documents.items():
            heading = next((n for n in document['blocks'] if n['t'] == 'Header'), None)
            title = (' '.join(n['c'] for n in walk_nodes(heading) if n['t'] == 'Str')
                     if heading else source.stem)
            target = self.output_path(self.relative(source))
            target.parent.mkdir(parents=True, exist_ok=True)
            self.run_pandoc(['--from=json', '--standalone', '--embed-resources',
                '--css', str(self.css), '--resource-path', str(source.parent),
                '--metadata', 'pagetitle=' + title, '--output', str(target)],
                source=source, text=json.dumps(document, ensure_ascii=False))
        for relative, source in self.assets.items():
            target = self.output_path(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        entry = self.output_path('index.html')
        entry.write_text('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<title>FRELLED manual</title><meta http-equiv="refresh" content="0; url=manual/index.html">'
            '<p><a href="manual/index.html">Open the FRELLED manual</a></p></html>\n', encoding='utf-8')
        references = self.validate()
        changed = [str(path) for path, before in self.hashes.items() if not path.is_file() or digest(path) != before]
        if changed:
            raise ValueError('Source files changed during export. Output must be reviewed:\n' + '\n'.join(changed))
        files = {'index.html', *(self.relative(path).as_posix() for path in self.documents),
                 *(path.as_posix() for path in self.assets)}
        for name in previous - files:
            path = self.output_path(name)
            if path.is_file():
                path.unlink()
        report = dict(schema=2, success=True, pandoc=str(self.pandoc),
            pandoc_version=subprocess.check_output([str(self.pandoc), '--version'], text=True).splitlines()[0],
            pages=len(self.documents), markdown_links_rewritten=self.rewritten,
            html_references_checked=references, source_files_unchanged=len(self.hashes),
            copied_assets=len(self.assets), warnings=sorted(self.warnings),
            source_directories=list(SOURCE_DIRS), files=sorted(files))
        marker = self.output_path(MARKER)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        self.output_path(LEGACY_MARKER).unlink(missing_ok=True)
        print(f'Exported {report["pages"]} pages. Checked {references} HTML references. '
              f'All {len(self.hashes)} source files are unchanged.', flush=True)
        if self.warnings:
            print(f'{len(self.warnings)} warning(s), recorded in {self.output / MARKER}', flush=True)
            for warning in sorted(self.warnings):
                print('WARNING: ' + warning, flush=True)
        print('Open: ' + str(entry), flush=True)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pandoc', help='Pandoc executable (Zettlr includes one)')
    parser.add_argument('--output', type=Path, help='HTML destination, updated on each run. Default: FRELLED 6/docs/HTML_manual')
    args = parser.parse_args()
    try:
        pandoc = find_pandoc(args.pandoc)
        output = args.output if args.output is not None else default_output()
        Exporter(pandoc, output).export()
    except (ValueError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print('Export failed: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
