"""Commit the verified static manual to gh-pages without changing the checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'
REMOTE = 'https://github.com/RhysyT/FRELLED_6_Beta.git'


def git(*args, env=None, cwd=ROOT, text=None):
    result = subprocess.run(['git', *args], cwd=cwd, env=env, input=text,
                            capture_output=True, encoding='utf-8', check=True)
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publication', type=Path, required=True)
    parser.add_argument('--push', action='store_true')
    args = parser.parse_args()
    publication = args.publication.resolve(strict=True)
    assert publication.is_relative_to(TESTING.resolve())
    record = json.loads(publication.read_text(encoding='utf-8'))
    site = Path(record['site']).resolve(strict=True)
    assert site.is_relative_to(publication.parent)
    actual = {p.relative_to(site).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
              for p in site.rglob('*') if p.is_file()}
    assert actual == record['site_files']
    assert '.nojekyll' in actual and 'manual/index.html' in actual
    assert git('remote', 'get-url', 'origin') == REMOTE
    remote = git('ls-remote', '--heads', 'origin', 'gh-pages')
    parent = remote.split()[0] if remote else None
    if parent:
        git('fetch', 'origin', 'refs/heads/gh-pages')
        assert git('rev-parse', 'FETCH_HEAD') == parent, 'The remote manual changed during preparation'
    index = publication.parent / 'manual.index'
    assert not index.exists(), 'Preserve the previous publication index'
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    prefix = ('--git-dir=' + str(ROOT / '.git'), '--work-tree=' + str(site))
    git(*prefix, 'read-tree', '--empty', env=env, cwd=site)
    git(*prefix, 'add', '--all', '--force', '--', '.', env=env, cwd=site)
    tree = git(*prefix, 'write-tree', env=env, cwd=site)
    assert set(git('ls-tree', '-r', '--name-only', tree).splitlines()) == set(actual)
    commit = git('commit-tree', tree, *(['-p', parent] if parent else []),
                 text='Publish manual for ' + record['tag'] + '\n\nSource: ' + record['source_revision'] + '\n')
    result = dict(tag=record['tag'], source_revision=record['source_revision'],
                  commit=commit, parent=parent, tree=tree, files=len(actual), pushed=False)
    receipt = publication.parent / 'manual-commit.json'
    assert not receipt.exists(), 'Preserve the previous publication receipt'
    receipt.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    if args.push:
        git('push', 'origin', commit + ':refs/heads/gh-pages')
        assert git('ls-remote', '--heads', 'origin', 'gh-pages').split()[0] == commit
        result['pushed'] = True
        receipt.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
