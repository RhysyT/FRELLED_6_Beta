"""Prepare one verified Ubuntu cursor library for a private native-Qt retest."""
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import struct
import tarfile
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / 'Beta Release Testing'
FILENAME = 'libxcb-cursor0_0.1.1-4ubuntu1_amd64.deb'
URL = 'https://archive.ubuntu.com/ubuntu/pool/universe/x/xcb-util-cursor/' + FILENAME
METADATA = 'https://packages.ubuntu.com/jammy/amd64/libxcb-cursor0/download'
EXPECTED = 'c9b5d1ad4af57397b1bd77e0a92750e34419def134c0282a0836ae9efc07cf64'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ar_members(data):
    if data[:8] != b'!<arch>\n':
        raise ValueError('Not a Debian ar archive')
    result, offset = {}, 8
    while offset < len(data):
        header = data[offset:offset+60]
        if len(header) != 60 or header[58:] != b'`\n':
            raise ValueError('Invalid ar member header')
        name = header[:16].decode('ascii').strip().rstrip('/')
        size = int(header[48:58])
        value = data[offset+60:offset+60+size]
        if len(value) != size or name in result:
            raise ValueError('Invalid ar member size/name')
        result[name] = value
        offset += 60 + size + size % 2
    return result


def elf_info(data):
    if data[:6] != b'\x7fELF\x02\x01':
        raise ValueError('Expected little-endian ELF64')
    header = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    if header[1] != 62:
        raise ValueError('Expected AMD64 machine type')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, header[5] + i*header[10])
                for i in range(header[11])]
    dynamic = next(s for s in sections if s[1] == 6)
    strings = sections[dynamic[6]]
    text = data[strings[4]:strings[4]+strings[5]]
    def string(at):
        return text[at:text.index(b'\0', at)].decode('ascii')
    needed, soname = [], None
    for offset in range(dynamic[4], dynamic[4]+dynamic[5], 16):
        tag, value = struct.unpack_from('<qQ', data, offset)
        if tag == 1: needed.append(string(value))
        if tag == 14: soname = string(value)
    versions = sorted({v.decode() for v in re.findall(rb'GLIBC_\d+\.\d+(?:\.\d+)?', data)},
                      key=lambda v: tuple(map(int, v[6:].split('.'))))
    return dict(elf_class=64, machine='AMD64', soname=soname, needed=needed, glibc_versions=versions)


def unpack(data):
    members = ar_members(data)
    assert members['debian-binary'] == b'2.0\n'
    control_name = next(n for n in members if n.startswith('control.tar'))
    data_name = next(n for n in members if n.startswith('data.tar'))
    with tarfile.open(fileobj=io.BytesIO(members[control_name]), mode='r:*') as archive:
        member = next(m for m in archive.getmembers() if m.name.lstrip('./') == 'control')
        control = archive.extractfile(member).read().decode('utf-8')
    with tarfile.open(fileobj=io.BytesIO(members[data_name]), mode='r:*') as archive:
        binary = next(m for m in archive.getmembers() if m.name.endswith('/libxcb-cursor.so.0.0.0'))
        copyright_ = next(m for m in archive.getmembers() if m.name.endswith('/libxcb-cursor0/copyright'))
        assert binary.isfile() and copyright_.isfile()
        library = archive.extractfile(binary).read()
        notice = archive.extractfile(copyright_).read()
    assert 'Package: libxcb-cursor0\n' in control and 'Version: 0.1.1-4ubuntu1\n' in control
    assert 'Architecture: amd64\n' in control
    info = elf_info(library)
    assert info['soname'] == 'libxcb-cursor.so.0'
    assert max(tuple(map(int, v[6:].split('.'))) for v in info['glibc_versions']) <= (2, 31)
    return library, notice, control, info


def build():
    cache = ROOT / 'Downloads/native-linux'; cache.mkdir(parents=True, exist_ok=True)
    deb = cache / FILENAME
    if not deb.is_file() or digest(deb.read_bytes()) != EXPECTED:
        with urllib.request.urlopen(URL, timeout=45) as response:
            data = response.read()
        assert len(data) == 10538 and digest(data) == EXPECTED, 'Ubuntu checksum/size mismatch'
        deb.write_bytes(data)
    data = deb.read_bytes(); assert digest(data) == EXPECTED
    library, notice, control, info = unpack(data)
    folder = ROOT / 'Stage3D/FRELLED_Linux_Stage3D_Cursor'
    folder.mkdir(parents=True, exist_ok=True)
    files = {}
    def put(name, value):
        path = folder / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(value)
        files[name] = dict(sha256=digest(value), size=len(value))
    put('RUN_CURSOR_TEST.py', (REPO / 'tools/stage3d_cursor_runner.py').read_bytes())
    put('README.txt', (REPO / 'docs/phase6-installation/stage3d/CURSOR_INSTRUCTIONS.txt').read_bytes())
    put('lib/libxcb-cursor.so.0', library)
    put('licenses/libxcb-cursor0/copyright', notice)
    put('packages/' + FILENAME, data)
    put('package-control.txt', control.encode('utf-8'))
    manifest = dict(schema=1, target='linux-x64', candidate_qt='6.9.3', files=files,
        qt_manifest_sha256=json.loads((REPO / 'docs/phase6-installation/stage3d/evidence/linux-x64-bundle.json').read_text())['manifest_sha256'],
        package=dict(name='libxcb-cursor0', version='0.1.1-4ubuntu1', architecture='amd64',
            url=URL, metadata_url=METADATA, sha256=EXPECTED, bytes=len(data), elf=info),
        scope='One private cursor library and native Qt retest. No system package installation or pin change.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    path = ROOT / 'Packages/FRELLED_Linux_Stage3D_Cursor.zip'
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name in [*files, 'manifest.json']:
            archive.write(folder / name, folder.name + '/' + name)
    receipt = dict(path=str(path), bytes=path.stat().st_size, sha256=digest(path.read_bytes()),
        manifest_sha256=digest((folder/'manifest.json').read_bytes()), package=manifest['package'])
    output = ROOT / 'Stage3D/Results'
    (output/'cursor-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='ascii')
    (output/'cursor-bundle.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='ascii')
    print(json.dumps(receipt,indent=2))
    return folder, path


if __name__ == '__main__':
    build()
