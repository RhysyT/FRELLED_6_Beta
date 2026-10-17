"""Update the startup text without rebuilding the accepted screen layout."""
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[1]
path = root / 'FRELLED_v6.0.0_dev.blend'
bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
text = bpy.data.texts['FRELLED_startup.py']
text.clear()
text.write((root / 'viewer/startup.py').read_text(encoding='utf-8'))
text.use_module = True
bpy.context.scene['frelled_code_root'] = str(root)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
