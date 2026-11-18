"""Installed resource exercise and real spectrum request from the saved tiny cube."""
import importlib
import json
import os
from pathlib import Path
import sys
import bpy
import addon_utils
import numpy as np
from astropy.io import fits
from astropy.table import Table

job, installation = map(Path, sys.argv[sys.argv.index('--') + 1:])
module = 'bl_ext.frelled_local.frelled'
bpy.context.preferences.use_preferences_save = False
extension = addon_utils.enable(module, default_set=False)
assert extension is not None
extension.before_load(None)
bpy.ops.wm.open_mainfile(filepath=str(job / 'Project/Science.blend'), use_scripts=True)
viewer = importlib.import_module(module + '.viewer')
assert Path(viewer.__file__).resolve() == installation / 'viewer/__init__.py'
html = importlib.import_module(module + '.viewer.catalogue_html')
table = Table(dict(name=['FRELLED test'], RA=[12.0], Dec=[30.0]))
manifest = dict(provider='VIZIER', table='test', mapping=dict(ra='RA', dec='Dec', name='name'))
target = Path(html.snapshot(job / 'html', table, manifest, dict(matched=[0], settings={}), table.colnames))
body = target.read_text(encoding='utf-8')
assert 'FRELLED test' in body and '__DISPLAY_SCRIPT__' not in body and '__PAYLOAD__' not in body
help_root = viewer.runtime_locations.resource('docs', 'help')
assert len(list(help_root.glob('*.md'))) == 33
assert all(p.read_text(encoding='utf-8').strip() for p in help_root.glob('*.md'))
scene = bpy.context.scene
for ob in scene.objects:
    ob.select_set(False)
region = viewer.regions.create(bpy.context, 'Plot_001', 'CUBOID', (5.5, 3.0, 4.5), np.diag([3., 6., 3.]))
region.select_set(True)
bpy.context.view_layer.objects.active = region
p = scene.frelled_spectrum
p.weighting = 'average'; p.width = 3; p.baseline_selection = 'NONE'
p.x_axis = 'CHANNEL'; p.x_auto = False; p.x_min = 1; p.x_max = 6
p.mask_auto = False; p.position_fit = False; p.hanning = '0'; p.pre_hanning = 0
p.plot_mode = 'graphical'
payload = viewer.spectrum_ui.snapshot(bpy.context, 'full')
payload['run_id'] = 'stage4b-' + job.name
plot = job / 'plot'; plot.mkdir()
viewer.spectrum_job.write_json(plot / 'job-request.json', payload)
with fits.open(job / 'cube.fits') as hdus:
    expected = np.mean(hdus[0].data[:, 3:6, 4:7].astype('f8'), axis=(1, 2))
(job / 'expected-spectrum.json').write_text(json.dumps(expected.tolist()), encoding='utf-8')
(job / 'resources.json').write_text(json.dumps(dict(passed=True, html=True, help_pages=33,
    spectrum_request=True, installation=str(installation))), encoding='utf-8')
