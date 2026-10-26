"""Blender geometry adapter, operators, source protection and saved-state checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/fits-operations/blender'); OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import regions, fits_export as ui, fits_operations as science
viewer.register();check_setup_project()
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
source = OUT/'input.fits'
fits.writeto(source, np.arange(8*9*10, dtype=np.float32).reshape(8, 9, 10), overwrite=True)
scene.frelled.filepath = 'display-path-must-not-change.fits'
scene.frelled_analysis.filepath = str(source)
scene.frelled.spectral_stretch = 3.75
report = {}


def check(name, test):
    assert test, name
    report[name] = True


def choose(objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1] if objects else None


for shape in ('CUBOID', 'SPHERE', 'CYLINDER', 'CONE'):
    ob = regions.create(bpy.context, shape.title()+'_001', shape,
                        (5, 3*3.75, 4.5), np.diag([4, 4*3.75, 4]))
    ob.rotation_euler = (.13, .25, -.18)
    choose([ob]); bpy.context.view_layer.update()
    snapshot = ui.records(bpy.context, True)[0]
    centre = np.array(snapshot['centre']); basis = np.array(snapshot['basis'])
    actual_centre, actual_basis = regions.geometry(ob)
    expected_centre = actual_centre[[0, 2, 1]]; expected_centre[2] /= 3.75
    expected_basis = actual_basis[[0, 2, 1]]; expected_basis[2] /= 3.75
    check(shape+'_stretch_axis_adapter', np.allclose(centre, expected_centre) and np.allclose(basis, expected_basis))
    science.prepare_region(snapshot)

choose([ob])
# Applying mesh transforms must not lose the primitive's analytic geometry.
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
check('applied_transforms_analytic', ui.records(bpy.context, True)[0]['shape'] == 'CONE')
monkey = regions.create(bpy.context, 'Monkey_001', 'MONKEY', (5, 10, 4), np.diag([4, 4, 4]))
choose([monkey])
try:
    ui.records(bpy.context, True)
except ValueError as exc:
    check('open_monkey_actionable_error', 'closed' in str(exc))
else:
    check('closed_monkey_supported', True)

# An edited, closed cuboid falls back to the actual mesh, not its original shape.
edited = regions.create(bpy.context, 'Edited_001', 'CUBOID', (5, 12, 4), np.diag([4, 4, 4]))
edited.data.vertices[0].co.x += .4
choose([edited]); bpy.context.view_layer.update()
check('edited_closed_mesh_supported', ui.records(bpy.context, True)[0]['shape'] == 'MESH')
modifier = edited.modifiers.new('Unapplied test', 'BEVEL')
try:
    ui.records(bpy.context, True)
except ValueError as exc:
    check('unapplied_modifier_rejected', 'modifiers' in str(exc))
else:
    raise AssertionError('modifier must be rejected')
edited.modifiers.remove(modifier)

choose([ob, edited])
before = (scene.frelled_analysis.filepath, scene.frelled.filepath,
          tuple(item.name for item in bpy.context.selected_objects), tuple(scene.cursor.location))
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
masked = OUT/'masked.fits'
# Remove only this script's known, disposable output so the unconfirmed path is exercised.
masked.unlink(missing_ok=True)
check('mask_operator', bpy.ops.frelled.mask_fits(filepath=str(masked)) == {'FINISHED'})
for path in science.cubelet_paths(source, ui.records(bpy.context, False), OUT):
    path.unlink(missing_ok=True)
check('cubelet_operator', bpy.ops.frelled.make_fits(directory=str(OUT)) == {'FINISHED'})
check('batch_report', len(json.loads(scene['frelled_fits_export_result'])['completed']) == 2)
request = dict(operation='MASK', source=str(source), regions=ui.records(bpy.context, True), destination=str(masked))
check('confirmed_replacement_operator', bpy.ops.frelled.confirm_fits_export(
    request_json=json.dumps(request), existing_json=json.dumps([str(masked)])) == {'FINISHED'})
request['destination'] = str(source)
try:
    ui.execute_request(bpy.context, request, overwrite=True)
except ValueError:
    report['source_overwrite_rejected'] = True
else:
    raise AssertionError('source was not protected')
after = (scene.frelled_analysis.filepath, scene.frelled.filepath,
         tuple(item.name for item in bpy.context.selected_objects), tuple(scene.cursor.location))
check('inputs_selection_cursor_unchanged', before == after)
check('source_hash_unchanged', hashlib.sha256(source.read_bytes()).hexdigest() == source_hash)
choose([])
check('no_selection_disables_button', not bpy.ops.frelled.mask_fits.poll() and not bpy.ops.frelled.make_fits.poll())
choose([ob])
blend = OUT/'export-check.blend'
check_save(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend))
check('save_reopen_source_and_status', bpy.context.scene.frelled_analysis.filepath == str(source) and
      bool(bpy.context.scene.get('frelled_fits_export_status')))
viewer.unregister()
check('unregister_removes_panel', not hasattr(bpy.types, 'FRELLED_PT_fits_operations'))
viewer.register()
check('reregister_panel', hasattr(bpy.types, 'FRELLED_PT_fits_operations'))
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print(f'{len(report)} Blender FITS export checks passed.')
