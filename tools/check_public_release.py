"""Verify published assets, upstream source access and the exact hosted manual."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publication', type=Path, required=True)
    args = parser.parse_args()
    publication = args.publication.resolve(strict=True)
    record = json.loads(publication.read_text(encoding='utf-8'))
    checks = []

    def check(name, passed):
        assert passed, name
        checks.append(name)

    release = json.loads(subprocess.check_output(['gh', 'api',
        'repos/RhysyT/FRELLED_6_Beta/releases/tags/' + record['tag']], encoding='utf-8'))
    check('versioned beta release is public', release['tag_name'] == record['tag'] and
          not release['draft'] and release['prerelease'])
    assets = {r['name']:r for r in release['assets']}
    expected = {r['filename']:r for r in record['assets']}
    sums = Path(record['checksum_file'])
    expected[sums.name] = dict(path=str(sums), bytes=sums.stat().st_size, sha256=sha(sums))
    check('published asset filenames match prepared selection', set(assets) == set(expected))
    for name, row in expected.items():
        check('GitHub asset size and SHA-256: ' + name,
              assets[name]['size'] == row['bytes'] and assets[name]['digest'] == 'sha256:' + row['sha256'])

    def reachable(url):
        with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=45) as response:
            return response.status == 200

    for source in record['upstream_sources']:
        check('upstream source download available: ' + source['filename'], reachable(source['url']))
    with ThreadPoolExecutor(max_workers=4) as pool:
        urls = [assets[n]['browser_download_url'] for n in expected]
        results = list(pool.map(reachable, urls))
    check('all published asset downloads respond successfully', all(results))

    base = 'https://RhysyT.github.io/FRELLED_6_Beta/'
    def hosted(item):
        name, digest = item
        if name == '.nojekyll':
            return True
        with urllib.request.urlopen(base + name, timeout=45) as response:
            return hashlib.sha256(response.read()).hexdigest() == digest

    with ThreadPoolExecutor(max_workers=4) as pool:
        matching = list(pool.map(hosted, record['site_files'].items()))
    check('all hosted manual files exactly match packaged HTML', all(matching))
    check('M33 original fixture unchanged', sha(Path(record['sample_original'])) == record['sample_original_sha256'])
    result = dict(passed=True, checks=checks, tag=record['tag'], release=release['html_url'],
                  manual=base, hosted_files=len(record['site_files'])-1,
                  assets={n:dict(bytes=r['size'], digest=r['digest'], url=r['browser_download_url']) for n,r in assets.items()})
    (publication.parent / 'online-verification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(passed=True, checks=len(checks), hosted_files=result['hosted_files'], release=result['release'])))


if __name__ == '__main__':
    main()
