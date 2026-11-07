"""Small offline fixtures for Stage 26. Never allocate at the delivery limits."""
from pathlib import Path
import json
import subprocess
import sys

import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'FRELLED 6'))
import viewer
from viewer import (axes, coordinates, heightfields, mapping, panel_help, particle_io,
                    particle_runtime, particles, query_markers, query_combined, regions,
                    renzogram_science, safety_limits, segmentation, saving,
                    survey_science, vector_io, vector_runtime, work_paths)
from viewer import catalogue_queries, catalogue_worker, query_import
from viewer.safety_policy import CountLimit, identity

OUT = work_paths.directory('stage26-safety')
bpy.context.preferences.use_preferences_save = False
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
(OUT / 'Project').mkdir(exist_ok=True)
scene.frelled_project.directory = str(OUT / 'Project')
p = scene.frelled_safety
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def fails(name, callback, exception=ValueError):
    try:
        callback()
    except exception:
        report[name] = True
    else:
        raise AssertionError(name)


defaults = dict(mesh_vertices=1_000_000, point_cloud_voxels=1_000_000, segmentation_objects=1000,
                survey_pixels=4096, marker_objects=1000, particle_count=50_000_000)
soft_max = dict(mesh_vertices=10_000_000, point_cloud_voxels=10_000_000, segmentation_objects=10_000,
                survey_pixels=8192, marker_objects=10_000, particle_count=1_000_000_000)
check('defaults_and_apply', all(getattr(p, k) == v and getattr(p, k+'_apply') for k, v in defaults.items()))
check('soft_maxima', all(p.bl_rna.properties[k].soft_max == v for k, v in soft_max.items()))
check('height_default_and_soft_max', scene.frelled.height_limit and scene.frelled.height_vertices == 1_000_000
      and scene.frelled.bl_rna.properties['height_vertices'].soft_max == 10_000_000)
check('help_pages_available', all(
    any(kind == 'paragraph' and text and 'PLACEHOLDER' not in text
        for kind, text in panel_help.read_section(panel_help.PAGES[page][1]))
    for page in ('safety_limits', 'heightfields')))
check('height_reduction_and_disable', np.prod(heightfields.grid_size(20, 20, 16)) <= 16
      and heightfields.grid_size(20, 20, 0) == (20, 20))
p.mesh_vertices = 10
check('mesh_inclusive_boundary', mapping.check_mesh_budget([4, 6]) == 10)
fails('mesh_total_across_members', lambda: mapping.check_mesh_budget([6, 5]))
p.mesh_vertices_apply = False
check('mesh_disabled', mapping.check_mesh_budget([6, 5]) == 11)
p.mesh_vertices_apply = True

w = WCS(naxis=3)
w.wcs.ctype = ['RA---TAN', 'DEC--TAN', 'FREQ']
w.wcs.cunit = ['deg', 'deg', 'Hz']
w.wcs.crval = [23., 30., 1.42e9]
w.wcs.crpix = [4.5, 4.5, 1.]
w.wcs.cdelt = [-1/3600, 1/3600, 1e5]
header = w.to_header()
header['RESTFRQ'] = 1.42e9
cube = np.broadcast_to(np.arange(8, dtype='f4'), (4, 8, 8)).copy()
path = OUT/'ramp.fits'
fits.writeto(path, cube, header, overwrite=True)
scene.frelled_analysis.filepath = str(path)
axes.commit(scene, coordinates.build_model(str(path)))
box = [[0, 0, 0], [8, 8, 4]]
p.mesh_vertices = 20
fails('renzogram_cumulative_limit', lambda: renzogram_science.extract(path, box, 'ACTUAL', 2.5, mapping.check_mesh_budget))
p.mesh_vertices_apply = False
renzo = renzogram_science.extract(path, box, 'ACTUAL', 2.5, mapping.check_mesh_budget)
check('renzogram_disabled', len(renzo['channels']) == 4)
p.mesh_vertices_apply = True
p.mesh_vertices = defaults['mesh_vertices']

grid = survey_science.grid(path, box, .1, 4)
full = survey_science.grid(path, box, .1, 0)
check('survey_small_limit', max(grid['width'], grid['height']) <= 4)
check('survey_disabled_and_alignment', max(full['width'], full['height']) > 4
      and grid['alignment_error_pixels'] < .1 and full['alignment_error_pixels'] < .1)

owner = regions.create(bpy.context, 'SafetyRegion_001', 'CUBOID', (4, 2, 4), np.diag((8, 4, 8)))
mask = np.zeros((4, 8, 8), dtype='f4')
mask[1, 2, 2] = 7
mask[2, 5, 5] = 101
mask_path = OUT/'masks.fits'
fits.writeto(mask_path, mask, header, overwrite=True)
scene.frelled_mapping.segmentation.filepath = str(mask_path)
p.segmentation_objects = 1
fails('segmentation_requires_choice', lambda: segmentation.generate(bpy.context), safety_limits.ObjectLimit)
check('no_partial_segmentation', not segmentation.objects(scene))
segmentation.generate(bpy.context, object_mode='SEPARATE')
check('segmentation_separate_override', len(segmentation.objects(scene)) == 2)
segmentation.generate(bpy.context, object_mode='COMBINED')
combined = segmentation.objects(scene)[0]
check('segmentation_one_object', len(segmentation.objects(scene)) == 1 and len(combined.data.materials) == 2
      and set(poly.material_index for poly in combined.data.polygons) == {0, 1})
scene.frelled_mapping.segmentation.seg_display = 'TRANSPARENT'
scene.frelled_mapping.segmentation.seg_opacity = .4
check('segmentation_combined_opacity', all(abs(m.node_tree.nodes['View opacity'].inputs[0].default_value-.4) < 1e-6
      for m in combined.data.materials))
p.segmentation_objects_apply = False
segmentation.generate(bpy.context)
check('segmentation_disabled_separate', len(segmentation.objects(scene)) == 2)

sky = w.celestial.pixel_to_world(3., 3.).icrs
rows = [dict(name='Object '+str(i), ra=float(sky.ra.deg), dec=float(sky.dec.deg), redshift=None,
             provider='NED', object_type='G', catalogue_id=str(i), row_key=str(i)) for i in range(3)]
field = dict(ra=float(sky.ra.deg), dec=float(sky.dec.deg), radius=.02, redshift_range=None)
style = dict(marker='CIRCLE', colour=[1., .5, .2], marker_size=1., text_size=.5, label_position='RIGHT')
entries = [(owner, box, field)]
p.marker_objects = 2
fails('markers_require_choice', lambda: query_markers.commit(scene, entries, [rows], style), safety_limits.ObjectLimit)
check('no_partial_markers', not query_markers.collections(scene))
query_markers.commit(scene, entries, [rows], style, 'COMBINED')
coll = query_markers.collections(scene)[0]
ob = list(coll.objects)[0]
check('markers_single_mesh_and_rows', len(coll.objects) == 1 and len(ob.data.vertices) > 0 and len(query_combined.rows(coll)) == 3)
with_labels = len(ob.data.vertices)
coll['frelled_query_labels_hidden'] = True
query_markers.update(scene, coll)
check('combined_labels_toggle', 0 < len(ob.data.vertices) < with_labels)
coll['frelled_query_hidden'] = True
query_markers.update(scene, coll)
check('combined_both_hidden', len(ob.data.vertices) == 0)
coll['frelled_query_labels_hidden'] = False
query_markers.update(scene, coll)
check('combined_labels_independent', len(ob.data.vertices) > 0)
coll['frelled_query_hidden'] = False
coll['frelled_query_marker_size'] = 2.
coll['frelled_query_label_position'] = 'ABOVE'
query_markers.update(scene, coll)
check('combined_appearance_and_size', len(ob.data.vertices) > 0)
query_markers.remove(coll)
query_markers.commit(scene, entries, [rows], style, 'SEPARATE')
check('markers_separate_override', query_markers.object_count(query_markers.collections(scene)[0]) == 3)
query_markers.action(bpy.context, 'DELETE')
p.marker_objects_apply = False
query_markers.commit(scene, entries, [rows], style)
check('markers_disabled', query_markers.object_count(query_markers.collections(scene)[0]) == 3)
query_markers.action(bpy.context, 'DELETE')
p.marker_objects_apply = True
other = regions.create(bpy.context, 'SafetyRegion_002', 'CUBOID', (4, 2, 4), np.diag((8, 4, 8)))
fails('markers_total_across_selected_regions', lambda: query_markers.commit(scene,
    entries+[(other, box, field)], [rows[:2], rows[:2]], style), safety_limits.ObjectLimit)
for selected in bpy.context.selected_objects:
    selected.select_set(False)
owner.select_set(True)
bpy.context.view_layer.objects.active = owner
# Exercise the actual basic cache and advanced offline worker with a lowered cap.
job = dict(scene=scene, entries=entries, directory=work_paths.job('stage26-basic'), appearance=style,
           request=dict(source=identity(path), providers=['NED'], settings={}))
query_import.commit(job, [rows], 'COMBINED')
check('basic_query_combined_cache', len(query_markers.collections(scene)[0].objects) == 1
      and len(scene.frelled_catalogues.sessions) == 1)
session = scene.frelled_catalogues.sessions[0]
catalogue_queries.load_session(scene.frelled_catalogues, session)
request = catalogue_queries.evaluation_request(bpy.context)
answer = catalogue_worker.evaluate(work_paths.job('stage26-evaluate'), request)
check('advanced_worker_keeps_rows_above_limit', len(answer['reports'][0]['marker_rows']) == 3)
fails('advanced_query_requires_choice', lambda: catalogue_queries.staged_apply(scene, request, answer), safety_limits.ObjectLimit)
catalogue_queries.staged_apply(scene, request, answer, 'COMBINED')
check('advanced_query_combined', len(query_markers.collections(scene)) == 1
      and len(query_markers.collections(scene)[0].objects) == 1)

text = OUT/'particles_001.txt'
text.write_text('# X Y Z dx dy dz\n0 0 0 1 2 3\n1 1 1 2 3 4\n2 2 2 3 4 5\n')
table = OUT/'particles.fits'
fits.BinTableHDU.from_columns([fits.Column(name=n, format='D', array=np.arange(3)) for n in ('x', 'y', 'z', 'dx', 'dy', 'dz')]).writeto(table, overwrite=True)
for name, source in [('text', text), ('fits', table), ('image', path)]:
    fails('particle_'+name+'_preflight', lambda source=source: particle_io.Source(source, max_count=2), CountLimit)
    loaded = particle_io.Source(source, max_count=2, approved_paths=[identity(source)])
    check('particle_'+name+'_override', len(loaded.frame(1)) > 2)
fails('vectors_text_limit', lambda: vector_io.read_table(text, 2), CountLimit)
fails('vectors_fits_limit', lambda: vector_io.read_table(table, 2), CountLimit)
check('vectors_disabled', len(vector_io.read_table(table)) == 3)
sequence = particle_io.Source(text, sequence=True, max_count=3)
later = OUT/'particles_002.txt'
later.write_text(text.read_text()+'3 3 3 1 2 3\n')
sequence = particle_io.Source(text, sequence=True, max_count=3)
fails('later_sequence_file_guard', lambda: sequence.frame(2), CountLimit)
sequence.approved_paths.append(identity(later))
check('later_sequence_override', len(sequence.frame(2)) == 4)

bpy.ops.frelled.particle_add()
component = particles.active(scene)
component.display_method = 'NATIVE'
particle_runtime.busy = True
component.filepath = str(text)
particle_runtime.busy = False
p.particle_count = 2
check('runtime_particle_refusal', not particle_runtime.load(component) and not component.loaded)
check('runtime_particle_override', particle_runtime.load(component, approved_paths=[identity(text)]) and component.particle_count == 3)
owner.frelled_vectors.filepath = str(text)
fails('regional_vectors_guard', lambda: vector_runtime.generate(bpy.context), CountLimit)
check('regional_vectors_override', vector_runtime.generate(bpy.context, confirmed=True) == 1)
p.particle_count_apply = False
check('runtime_particle_disabled', particle_runtime.load(component) and component.particle_count == 3)

worker = work_paths.job('stage26-worker')
(worker/'request.json').write_text(json.dumps(dict(arguments=[str(text), False, 0, 0, 0, 2], frame=1)))
python = Path(bpy.app.binary_path).parent/'5.2/python/bin/python.exe'
result = subprocess.run([str(python), '-B', str(ROOT/'FRELLED 6/viewer/particle_worker.py'), str(worker)], capture_output=True, text=True)
answer = json.loads((worker/'result.json').read_text())
check('worker_refuses_before_array_output', result.returncode == 0 and answer['limit']['count'] == 3 and not (worker/'rows.npy').exists())

# Restore the delivery settings, then verify saved values and re-registration.
for key, value in defaults.items():
    setattr(p, key, value)
    setattr(p, key+'_apply', True)
scene.frelled.height_limit = True
scene.frelled.height_vertices = 1_000_000
segmentation.generate(bpy.context, object_mode='COMBINED')
saving.save_project(str(OUT/'Project'/'safety.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project'/'safety.blend'))
scene = bpy.context.scene
p = scene.frelled_safety
check('saved_delivery_defaults', all(getattr(p, k) == v and getattr(p, k+'_apply') for k, v in defaults.items()))
check('saved_combined_segmentation', len(segmentation.objects(scene)) == 1
      and len(segmentation.objects(scene)[0].data.materials) == 2)
coll = query_markers.collections(scene)[0]
coll.pop('frelled_query_combined_stamp', None)
query_markers.update(scene, coll)
check('saved_combined_markers', len(coll.objects) == 1 and len(query_combined.rows(coll)) == 3)
viewer.unregister()
viewer.register()
check('reregister_safety_settings', scene.frelled_safety.particle_count == 50_000_000)
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print('STAGE26_CHECKS', len(report), 'passed', str(OUT), flush=True)
