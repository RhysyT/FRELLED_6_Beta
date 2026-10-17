"""Refresh only the prototype's embedded switcher and check menu registration.

Run in background Blender with the M33 prototype already open.
"""
from pathlib import Path
from types import SimpleNamespace
import bpy

root = Path(__file__).resolve().parents[1]
target = root / 'feasibility/m33_materials/M33_Eevee_5.2.1.blend'
assert Path(bpy.data.filepath).resolve() == target.resolve()
assert bpy.context.scene.get('m33_material_test')
source = (target.parent / 'collection_switcher.py').read_text(encoding='utf-8')
counts = tuple(len(getattr(bpy.data, name)) for name in ('objects', 'meshes', 'materials', 'images'))
menu_key = '_m33_material_test_switcher_menu'
for repeat in range(2):
    exec(compile(source, 'collection_switcher.py', 'exec'), {'__name__': '__main__'})
    callback = bpy.app.driver_namespace[menu_key]
    callbacks = bpy.types.VIEW3D_MT_view.draw._draw_funcs
    assert sum(f.__name__ == 'draw_switching_menu' for f in callbacks) == 1
    entries = []
    layout = SimpleNamespace(separator=lambda: None, operator=entries.append)
    callback(SimpleNamespace(layout=layout), bpy.context)
    assert entries == ['view3d.m33_start_switching', 'view3d.m33_stop_switching']
    for identifier in entries:
        category, name = identifier.split('.')
        assert getattr(getattr(bpy.ops, category), name).get_rna_type()

state = {'active': True}
bpy.app.driver_namespace['_m33_material_test_switcher'] = state
assert bpy.ops.view3d.m33_stop_switching() == {'FINISHED'}
assert not state['active']
embedded = bpy.data.texts['collection_switcher.py']
embedded.clear()
embedded.write(source)
embedded.use_module = True
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
assert bpy.data.texts['collection_switcher.py'].as_string() == source
assert counts == tuple(len(getattr(bpy.data, name)) for name in ('objects', 'meshes', 'materials', 'images'))
print('PASS: both menu commands registered; rerun leaves one callback; stop works; embedded script saved and reopened; asset counts unchanged:', counts)
