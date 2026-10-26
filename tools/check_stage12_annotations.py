"""Bounded Blender checks for region annotations and numerical beam geometry."""
from regression_paths import input_fits as check_input
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Annotations checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
import viewer
from viewer import region_annotations as ann, regions, figures, saving, project_folder, panel_help

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def selected(*objects):
    for ob in list(bpy.context.selected_objects):
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0] if objects else None

viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
p = scene.frelled_annotations
project_folder.set_directory(scene, str(OUT/'Project'))
scene.cursor.location = (16, 2, 16)
first = regions.add(bpy.context)
second = regions.add(bpy.context)
selected(first)
first.name = 'AnnotationOwner_001'
second.name = 'OtherOwner_001'
header = fits.Header()
for i, (ctype, unit, val, pix, delta) in enumerate([
        ('RA---TAN', 'deg', 150., 16.5, -1/3600),
        ('DEC--TAN', 'deg', 30., 16.5, 2/3600),
        ('FREQ', 'Hz', 1.4e9, 1., 1e4)], 1):
    for key, value in [('CTYPE',ctype), ('CUNIT',unit), ('CRVAL',val), ('CRPIX',pix), ('CDELT',delta)]:
        header[key+str(i)] = value
header['BMAJ'], header['BMIN'], header['BPA'] = 12/3600, 6/3600, 30
counter = 0
def source(h):
    global counter
    counter += 1
    path = OUT/f'beam-{counter}.fits'
    fits.PrimaryHDU(np.zeros((5,32,32), dtype=np.float32), h).writeto(path, overwrite=True)
    scene.frelled_analysis.filepath = str(path)

source(header)
expected = np.array([[-6, -6*np.cos(np.pi/6)], [6*np.cos(np.pi/6), -1.5]])
basis = ann.beam_basis(scene)
check('Beam vectors account for unequal reversed pixels and north-through-east PA', np.allclose(basis, expected, atol=1e-5))
rotated = header.copy()
rotated['PC1_1'], rotated['PC1_2'] = 0., -1.
rotated['PC2_1'], rotated['PC2_2'] = 1., 0.
source(rotated)
check('Rotated spatial WCS is included in beam conversion',
      np.allclose(ann.beam_basis(scene), np.array([[0,1],[-1,0]]) @ expected, atol=1e-5))
for key in ('BMAJ', 'BMIN'):
    partial = header.copy()
    del partial[key]
    source(partial)
    # Recover full vectors in sky degrees to check circularity despite unequal pixels.
    sky = np.diag([-1/3600, 2/3600]) @ ann.beam_basis(scene)
    check('Only '+('minor' if key == 'BMAJ' else 'major')+' axis falls back to a circle',
          np.allclose(np.linalg.norm(sky, axis=0), partial['BMIN' if key == 'BMAJ' else 'BMAJ'], atol=1e-8))
partial = header.copy()
del partial['BPA']
source(partial)
check('Missing beam angle defaults to north', np.allclose(ann.beam_basis(scene), [[0,-6],[6,0]], atol=1e-5))
invalid = header.copy()
del invalid['BMAJ']; del invalid['BMIN']
source(invalid)
before = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials))
p.kind = 'BEAM'
try:
    ann.add(bpy.context)
    raise AssertionError('Missing beam was accepted')
except ValueError:
    pass
check('Missing both beam axes fails without creating resources', before == (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials)))
bad_wcs = header.copy()
del bad_wcs['CTYPE1']; del bad_wcs['CTYPE2']
source(bad_wcs)
try:
    ann.add(bpy.context)
    raise AssertionError('Missing angular WCS was accepted')
except ValueError:
    pass
check('Unavailable sky-to-pixel conversion fails clearly', len(ann.objects(scene)) == 0)
source(header)

created = {}
for kind, _, _ in ann.TYPES:
    p.kind = kind
    p.scale = 1
    before_selected = set(bpy.context.selected_objects)
    assert bpy.ops.frelled.annotation(action='ADD') == {'FINISHED'}
    ob = ann.objects(scene)[-1]
    created[kind] = ob
    check(kind+' creates editable selectable geometry at the cursor and preserves region selection',
          ob.type == ('FONT' if kind == 'TEXT' else 'MESH') and not ob.hide_select and
          np.allclose(ob.location, scene.cursor.location) and set(bpy.context.selected_objects) == before_selected and
          ob.get('frelled_annotation_region') == first)
    if ob.type == 'MESH':
        coords = np.array([v.co[:] for v in ob.data.vertices])
        check(kind+' has faces and finite nonzero thickness',
              len(ob.data.polygons) > 0 and np.isfinite(coords).all() and np.ptp(coords, axis=0)[2] > 0)

ring = created['BEAM'].data
coords = np.array([v.co[:] for v in ring.vertices]).reshape(128,8,3).mean(axis=1)
sky = coords[:,:2] @ np.diag([-1/3600, 2/3600])
angle = np.pi/6
unrotated = sky @ np.array([[np.sin(angle),np.cos(angle)],[np.cos(angle),-np.sin(angle)]])
check('Beam mesh centreline has requested angular diameters and an open centre',
      np.allclose(np.ptp(unrotated,axis=0), [12/3600,6/3600], atol=1e-7) and
      all(len(face.vertices) == 4 for face in ring.polygons))
line = np.array([v.co[:] for v in created['BEAM_LINE'].data.vertices]).reshape(2,8,3).mean(axis=1)
check('Beam line uses full major-axis vector', np.allclose(line[1,:2]-line[0,:2], basis[:,0], atol=1e-5))

p.kind = 'TEXT'
other_text = ann.add(bpy.context)
old_body = other_text.data.body
p.text = 'New text only'
check('Text entry does not change existing text', other_text.data.body == old_body)
selected(second)
foreign = ann.add(bpy.context)
selected(first)
p.colour = (.8,.2,.1)
p.scale = 3
check('Colour and scale affect all matching annotations of one owner only',
      all(np.allclose(ob.scale, (3,3,3)) and np.allclose(ob.color[:3], p.colour) for ob in [other_text, created['TEXT']]) and
      np.allclose(foreign.scale, (1,1,1)) and np.allclose(created['ARROW'].scale, (1,1,1)))
for selection in [(), (first,second)]:
    selected(*selection)
    p.scale = 4 + len(selection)
    check('No appearance edit with '+str(len(selection))+' selected regions', np.allclose(other_text.scale,(3,3,3)))
    try:
        ann.add(bpy.context)
        raise AssertionError('Invalid selection accepted')
    except ValueError:
        pass
selected(first)
p.scale = 3
new_text = ann.add(bpy.context)
check('New text uses current text, colour and scale', new_text.data.body == 'New text only' and
      np.allclose(new_text.scale,(3,3,3)) and np.allclose(new_text.color[:3],p.colour))
new_text.data.body = 'Manually edited'
first.name = 'RenamedOwner_001'
check('Region rename preserves ownership', new_text.get('frelled_annotation_region') == first)

selected(first, created['ARROW'], created['TEXT'])
assert bpy.ops.frelled.annotation(action='HIDE') == {'FINISHED'}
check('Hide affects selected annotations in viewport and renders',
      created['ARROW'].hide_get() and created['TEXT'].hide_render and not created['BEAM'].hide_render)
selected(second)
check('Hide toggle follows the selected region when switching owners', not ann.hidden(bpy.context))
selected(first)
check('Hidden annotations can be revealed again after switching owners', ann.hidden(bpy.context))
selected()
try:
    result = bpy.ops.frelled.annotation(action='HIDE')
except RuntimeError:
    result = {'CANCELLED'}
check('Reveal rejects missing parent selection and retains toggle state', result == {'CANCELLED'} and p.hidden)
selected(first)
assert bpy.ops.frelled.annotation(action='HIDE') == {'FINISHED'}
check('Reveal restores every annotation of the selected region',
      not p.hidden and all(not ob.hide_get() and not ob.hide_render for ob in ann.objects(scene)))
selected(created['PLUS'])
name = created['PLUS'].name
assert bpy.ops.frelled.annotation(action='DELETE') == {'FINISHED'}
check('Delete removes only selected annotations', name not in scene.objects and len(ann.objects(scene)) == 10)
selected(first)
p.kind = 'PLUS'
ann.add(bpy.context)
p.kind = 'TEXT'
figures.load_font(scene, 'C:/Windows/Fonts/arial.ttf')
check('Annotations use the packed Figures font', all(ob.data.font == scene.frelled_figures.font for ob in ann.objects(scene) if ob.type == 'FONT'))

# Save a visual inspection fixture, with all types arranged in a readable grid.
p.scale = 1
p.colour = (0,1,0)
for i, ob in enumerate(ann.objects(scene)):
    ob.location = ((i % 4)*8, 0, -(i//4)*8)
    if ob.type == 'FONT':
        ob.data.body = 'Text'
    ob.scale = (2,2,2) if ob['frelled_annotation'] not in {'BEAM','BEAM_LINE'} else (1,1,1)
scene.cursor.location = (0,0,0)
scene.frelled_analysis.filepath = str(check_input('M33.fits'))
camera_data = bpy.data.cameras.new('Annotation inspection camera')
camera = bpy.data.objects.new('Annotation inspection camera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (12,-60,-8)
camera.rotation_euler = (Vector((12,0,-8))-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 36
scene.render.resolution_x, scene.render.resolution_y = 1080, 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(OUT/'annotation-types.png')
scene.view_settings.view_transform = 'Standard'
for ob in regions.regions(scene):
    ob.hide_render = True
    regions.display(ob,'WIRE')
bpy.ops.render.render(write_still=True)
saved = OUT/'Project/annotations.blend'
assert saving.save_project(str(saved), show_save_modified_images_dialog=False) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
scene = bpy.context.scene
p = scene.frelled_annotations
check('Save/reopen preserves annotation geometry, settings and object ownership', len(ann.objects(scene)) == 11 and
      p.kind == 'TEXT' and all(ob.get('frelled_annotation_region') in regions.regions(scene) for ob in ann.objects(scene)))
first = scene.objects['RenamedOwner_001']
second = scene.objects['OtherOwner_001']
regions.remove(first)
check('Region delete cascades to its annotations without affecting another region',
      len(ann.objects(scene)) == 1 and ann.objects(scene)[0].get('frelled_annotation_region') == second)
bpy.data.objects.remove(second, do_unlink=True)
ann.sync_orphans(scene)
check('Native deletion cleanup removes orphan annotations', len(ann.objects(scene)) == 0)
check('Annotation help route exists', panel_help.PAGES['figures_annotations'][1] == 'figures-annotations.md')
viewer.unregister()
check('Unregister removes annotation settings', not hasattr(bpy.types.Scene,'frelled_annotations'))
viewer.register()
check('Annotation classes register again cleanly', hasattr(bpy.types.Scene,'frelled_annotations'))
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
