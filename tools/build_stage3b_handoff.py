"""Build a self-contained ASCII file with checksummed maintained runtime sources."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import zlib

REPO = Path(__file__).resolve().parents[1]
NAMES = [
    'viewer/process_tree.py', 'viewer/posix_process_tree.py',
    'viewer/runtime_locations.py', 'viewer/worker_bootstrap.py',
    'viewer/worker_config.py', 'viewer/work_paths.py', 'viewer/External_RenderImages.py',
    'frelled_animation/client.py', 'frelled_animation/recipe.py',
]


def build():
    files = {}
    for name in NAMES + ['tools/check_stage3b_lifecycle.py']:
        path = REPO / name if name.startswith('tools/') else REPO / 'FRELLED 6' / name
        text = path.read_text(encoding='utf-8')
        ast.parse(text, filename=name)
        files[name] = dict(source=text, sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
    payload = base64.b64encode(zlib.compress(json.dumps(dict(files=files)).encode(), 9)).decode('ascii')
    source = (REPO / 'tools/stage3b_offline_probe.py').read_text(encoding='ascii')
    marker = "PAYLOAD = ''  # Replaced by build_stage3b_handoff.py in the delivery copy only."
    assert source.count(marker) == 1
    literal = 'PAYLOAD = (\n' + '\n'.join(
        '    ' + repr(payload[i:i+100]) for i in range(0, len(payload), 100)) + '\n)'
    source = source.replace(marker, literal)
    ast.parse(source, feature_version=(3, 8))
    target = REPO / 'docs/phase6-installation/stage3b/FRELLED_Linux_Stage3B.txt'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.encode('ascii'))
    print('Built ASCII handoff:', target, '(%d bytes)' % target.stat().st_size)
    return target


if __name__ == '__main__':
    build()
