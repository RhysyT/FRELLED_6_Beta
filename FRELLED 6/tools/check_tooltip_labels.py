"""Check registration of deliberately untitled icon-only tooltip operators."""
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import viewer
from viewer import ui
viewer.register()
assert bpy.ops.frelled.add_volume.get_rna_type().name==''
assert bpy.ops.frelled.volume_list.get_rna_type().name==''
prop=bpy.context.scene.frelled.bl_rna.properties['additional_filepath']
print('PATH_NAME',repr(prop.name),'DESCRIPTION',repr(prop.description))
assert prop.name==''
print('TOOLTIP_LABELS_PASSED')
