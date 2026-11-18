"""Package a self-contained native Mint exercise from completed release artifacts."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', required=True)
    parser.add_argument('--suffix', required=True)
    args = parser.parse_args()
    build = Path(args.build).resolve(strict=True)
    assert build.is_relative_to(TESTING.resolve()) and args.suffix.isalnum()
    result = json.loads((build / 'build.json').read_text())
    name = 'FRELLED_Linux_Stage4B_' + args.suffix
    folder = TESTING / 'B4' / name
    archive = TESTING / 'Packages' / (name + '.zip')
    assert not folder.exists() and not archive.exists(), 'Use a new suffix. Preserve previous handoffs.'
    folder.mkdir(parents=True)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    selected = [r for r in result['artifacts'] if r['filename'].endswith(('-linux-x64-setup.zip', '-developer.zip'))]
    assert len(selected) == 2
    for row in selected:
        source = build / 'packages' / row['filename']
        assert sha(source) == row['sha256']
        shutil.copyfile(source, folder / source.name)
    for source, destination in [('tools/check_release_package.py', 'RUN_PACKAGE_TEST.py'),
        ('tools/stage3m_observer.py', 'science_fixture.py'),
        ('tools/release/check_resources.py', 'checks/check_resources.py'),
        ('tools/release/check_spectrum.py', 'checks/check_spectrum.py'),
        ('tools/release/check_relocation.py', 'checks/check_relocation.py'),
        ('tools/release/check_developer.py', 'checks/check_developer.py')]:
        target = folder / destination; target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / source, target)
    setup = next(r['filename'] for r in selected if r['filename'].endswith('-setup.zip'))
    developer = next(r['filename'] for r in selected if r['filename'].endswith('-developer.zip'))
    instructions = ('FRELLED LINUX STAGE 4B - FINISHED PACKAGE CHECK\n\n'
        'This is self-contained. Earlier Stage 3 bundles, FITS data and a network connection are not needed.\n'
        'It requires the desktop session and the existing Blender executable below.\n'
        'To run it, extract the ZIP outside Blender, open a terminal in the extracted folder, then use:\n\n'
        'python3 RUN_PACKAGE_TEST.py --blender /home/rhys/Programs/blender-5.2.1-linux-x64/blender\n\n'
        'Blender and a spectrum window will open and close automatically. No clicks are required.\n'
        'The test creates a fresh profile and a tiny synthetic cube under this folder/Beta Release Testing.\n'
        'It exercises science/save/reopen, animation, native Qt/export/cancel, updates, removal/reinstall\n'
        'and editable-source startup. Normal preferences and the stock libraries are checked for preservation.\n'
        'The final output gives the job folder. To return evidence, copy its Return_Results.zip.\n'
        'Please retain earlier bundles/jobs and this new evidence. Nothing needs to be removed manually.\n\n'
        'Corresponding third-party sources are supplied separately with the matching release artifacts on\n'
        'the Windows machine. They are not needed to execute these checks. The user downloads are not published.\n')
    (folder / 'README.txt').write_text(instructions, encoding='ascii')
    files = {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}
    manifest = dict(schema=1, target='linux-x64', version=result['version'], source_revision=result['source_revision'], files=files)
    (folder / 'handoff.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    spec = importlib.util.spec_from_file_location('builder', ROOT / 'tools/build_release.py')
    builder = importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)
    receipt = builder.archive(folder, archive)
    receipt['manifest_sha256'] = sha(folder / 'handoff.json')
    (folder.parent / (name + '-receipt.json')).write_text(json.dumps(receipt, indent=2)+'\n', encoding='ascii')
    print(json.dumps(dict(path=str(archive), **receipt), indent=2))


if __name__ == '__main__':
    main()
