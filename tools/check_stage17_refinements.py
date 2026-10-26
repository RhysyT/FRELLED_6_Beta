"""Focused Stage 17 axes, font and spectral presentation checks."""
from regression_paths import input_fits as check_input
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage17 refinements')
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import axes, analysis, regions, region_axes, figures
from viewer.spectrum_controls import manual_masks
from viewer.spectrum_plot import format_number, measurement_description, PlotOptions, PlotEntry, make_figure
from viewer.spectrum_science import SpectrumRequest, extract_spectrum

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def select(*objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0] if objects else None

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled_analysis.filepath = str(check_input('M33.fits'))
check('M33 main axes draw', analysis.redraw(scene))
a = regions.create(bpy.context, 'StageA_001', 'CUBOID', (150,80,135), np.diag((120,80,100)))
b = regions.create(bpy.context, 'StageB_001', 'CUBOID', (110,70,100), np.diag((50,40,60)))
select(a, b)
region_axes.generate(bpy.context)
coll = next(c for c in region_axes.collections(scene) if c['frelled_mapping_region'] == a)
other = next(c for c in region_axes.collections(scene) if c['frelled_mapping_region'] == b)
check('New region axes default to XY', 'frelled_region_axes_layout' not in coll and 'frelled_region_axes_layout' not in other)

# Downgrade one snapshot to the saved format used before Stage 17.
old = json.loads(coll['frelled_region_axes_model'])
old['projections'] = {'XY': old['projections']['XY']}
coll['frelled_region_axes_model'] = json.dumps(old)
select(a)
for projection, direction in [('XZ', (0,0,1)), ('ZY', (-1,0,0)), ('XY', (0,-1,0))]:
    axes.set_view(scene, Vector(direction))
    with patch.object(axes, 'capture_view'):
        result = bpy.ops.frelled.redraw_axes()
    check(projection+' selected redraw operator', result == {'FINISHED'} and json.loads(coll['frelled_region_axes_layout'])[0] == projection)
    check(projection+' unselected region keeps XY', 'frelled_region_axes_layout' not in other)
    science = json.loads(coll['frelled_region_axes_model'])
    entries = axes.layout(science, projection, json.loads(coll['frelled_region_axes_layout'])[1], projection)
    check(projection+' has enough label objects', sum('axes_label' in ob for ob in coll.objects) >= len(entries))
check('Older snapshot retains original extent after upgrade', np.allclose(science['shape'], old['shape']))
axes.set_view(scene, Vector((0,0,1)))
select()
with patch.object(axes, 'capture_view'):
    bpy.ops.frelled.redraw_axes()
check('No selected regions leaves their layout alone', json.loads(coll['frelled_region_axes_layout'])[0] == 'XY')
select(a)
with patch.object(axes, 'capture_view'):
    bpy.ops.frelled.redraw_axes()
region_axes.update(scene)
check('Appearance updates retain redrawn region orientation', json.loads(coll['frelled_region_axes_layout'])[0] == 'XZ')

# Construct two RA rows whose horizontal labels do not overlap, but one row
# leaves less than one zero of space. The other row must rotate with it.
labels = []
for row in range(2):
    for index in range(2):
        curve = bpy.data.curves.new('Spacing label', 'FONT')
        curve.body = '00'; curve.align_x = curve.align_y = 'CENTER'
        ob = bpy.data.objects.new('Spacing label', curve)
        scene.collection.objects.link(ob)
        ob.rotation_mode = 'QUATERNION'
        item = dict(title=False, ra=True, axis=0, edge_id=row, anchor=[0,row*4,0],
                    rotation=[1,0,0,0], outward=[0,0,1 if row else -1])
        labels.append((ob, item))
scene.view_layers[0].update()
probe = labels[0][0]
width = probe.dimensions.x
probe.data.body = '0'; scene.view_layers[0].update(); zero = probe.dimensions.x
probe.data.body = '00'
for gap in (.5, 1.5):
    for index, (ob, item) in enumerate(labels):
        ob.rotation_quaternion = Quaternion((1,0,0,0))
        ob.data.align_x = ob.data.align_y = 'CENTER'
        item['anchor'][0] = (index % 2)*(width+zero*(gap if index < 2 else 2))
    axes.place_labels(scene, labels, .1, 1)
    rotated = [abs((ob.rotation_quaternion @ Vector((1,0,0))).x) < .1 for ob, item in labels]
    check('One crowded RA row rotates both rows' if gap < 1 else 'Both rows stay horizontal with sufficient clearance',
          all(rotated) if gap < 1 else not any(rotated))
check('Spacing probe restores label text', all(ob.data.body == '00' for ob, item in labels))
for ob, item in labels:
    curve = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.curves.remove(curve)

figures.load_font(scene, 'C:/Windows/Fonts/arial.ttf')
check('Custom font applies to all scene text', all(ob.data.font == scene.frelled_figures.font for ob in scene.objects if ob.type == 'FONT'))
scene.frelled_figures.font_error = 'Deliberate stale error'
check('Internal font reset operator finishes', bpy.ops.frelled.figure_font_reset() == {'FINISHED'})
p = scene.frelled_figures
check('Reset clears font path, source and errors', not p.font and not p.font_path and not p.font_source and not p.font_error)
check('Reset restores all four font styles on all text', all(getattr(ob.data, key).filepath == '<builtin>'
    for ob in scene.objects if ob.type == 'FONT' for key in ('font','font_bold','font_italic','font_bold_italic')))
curve = bpy.data.curves.new('New default text', 'FONT')
check('New text uses the internal font after reset', curve.font.filepath == '<builtin>')
bpy.data.curves.remove(curve)
check('Width tooltip includes position fitting', 'flux reconstruction and position fitting' in scene.frelled_spectrum.bl_rna.properties['width'].description)
check('Empty mask remains empty', manual_masks(scene.frelled_spectrum.manual_masks) == [])

for number, expected in [(11330., '11,330'), (-11330., '-11,330'), (1e6, '1,000,000'),
                         (.001, '0.001'), (0., '0'), (12.3456, '12.35')]:
    check('Readable number '+str(number), format_number(number) == expected)
check('Large numbers use scientific notation', 'e' in format_number(1e7))
check('Small numbers retain significant precision', float(format_number(1.234e-5)) == 1.234e-5)

from astropy.io import fits
x = np.arange(80)
data = np.broadcast_to((.1+5*np.exp(-.5*((x-40)/5)**2))[:,None,None], (80,3,3)).copy()
source = OUT/'spectrum.fits'
header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=2., CRPIX2=2., CRPIX3=1.,
    CRVAL1=20., CRVAL2=30., CRVAL3=100000., CDELT1=-.01, CDELT2=.01,
    CDELT3=5000., RESTFRQ=1420405750., BUNIT='JY/BEAM', BMAJ=.06, BMIN=.06))
fits.writeto(source, data, header, overwrite=True)
result = extract_spectrum(SpectrumRequest(str(source), position=(1,1), widths=(3,3),
    convention='channel', weighting='average', baseline_enabled=False, profile=(20,60)))
result.measurements['widths']['maximised']['50']['centre'] = 11330.
check('Printed line centre uses grouped decimal', 'Line centre (max): 11,330' in measurement_description(result))
entry = PlotEntry('Stage 17 presentation', result, PlotOptions())
figure = make_figure(entry)
figure.savefig(OUT/'spectrum.png', dpi=130)
ax = figure.axes[0]
check('Graph tick formatter uses natural numbers', ax.xaxis.get_major_formatter()(11330, 0) == '11,330')
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'{len(checks)} checks passed. Evidence: {OUT}', flush=True)
