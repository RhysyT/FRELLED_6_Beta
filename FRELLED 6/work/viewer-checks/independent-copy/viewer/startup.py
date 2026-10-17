"""Embedded verbatim in the blend; external source remains authoritative."""
import sys
from pathlib import Path
import bpy

# Prefer scripts beside the opened blend (or an ancestor for saved subfolders).
root = next((p for p in Path(bpy.data.filepath).resolve().parents
             if (p / 'viewer/__init__.py').is_file()), None)
if root is None:
    root = Path(bpy.context.scene.get('frelled_code_root', ''))
    if not (root / 'viewer/__init__.py').is_file():
        raise RuntimeError('Keep this FRELLED blend beside its viewer directory.')
previous = sys.modules.get('viewer')
if previous and Path(previous.__file__).resolve().parent != root / 'viewer':
    previous.unregister()
    for name in list(sys.modules):
        if name == 'viewer' or name.startswith('viewer.'):
            del sys.modules[name]
if str(root) in sys.path:
    sys.path.remove(str(root))
sys.path.insert(0, str(root))
import viewer
viewer.register()
bpy.context.scene['frelled_code_root'] = str(root)
