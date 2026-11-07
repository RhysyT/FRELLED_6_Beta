"""Masked spectrum scaling and direct isosurface threshold flux integration."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (flux_sum as flux, flux_sum_science as science, isosurfaces,
                    mapping, project_folder, regions, saving, work_paths)
from viewer.spectrum_science import SpectrumRequest, extract_spectrum
from viewer.spectrum_plot import (PlotEntry, PlotOptions, automatic_y_limits,
                                 draw_spectrum, intensity_scale, make_figure, y_limit_channels)

OUT = work_paths.directory('Stage29 analysis')
checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
point_limit = scene.frelled_safety
check('Point cloud voxels has a separate enabled million-voxel default', point_limit.point_cloud_voxels == 1_000_000 and point_limit.point_cloud_voxels_apply)
check('Point cloud voxel soft maximum is ten million', point_limit.bl_rna.properties['point_cloud_voxels'].soft_max == 10_000_000)
point_limit.point_cloud_voxels = 10_000_001
check('Point cloud soft maximum permits larger typed values', point_limit.point_cloud_voxels == 10_000_001)
point_limit.point_cloud_voxels = 1_000_000

# A contaminant one thousand times brighter than a profile masked for fitting.
x = np.arange(1, 41, dtype=float)
spectrum = 4*np.exp(-.5*((x-20)/2)**2)+.02*np.sin(x)
spectrum[4] = 4000
spectrum[16] = -2
path = OUT/'spectrum.fits'
fits.writeto(path, np.broadcast_to(spectrum[:, None, None], (40, 7, 7)),
             fits.Header(dict(BUNIT='K', CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
                 CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=4., CRPIX2=4., CRPIX3=1.,
                 CRVAL1=20., CRVAL2=30., CRVAL3=0., CDELT1=-.01, CDELT2=.01,
                 CDELT3=2000., RESTFRQ=1420405750.)), overwrite=True)
request = SpectrumRequest(str(path), position=(3, 3), convention='channel', weighting='average',
    masks=((2, 8), (14, 26)), profile=(15, 25), measure=False)
result = extract_spectrum(request)
before = copy.deepcopy(result)
entry = PlotEntry('Masked foreground and source profile', result, PlotOptions())
figure = make_figure(entry)
axes, _ = draw_spectrum(figure, entry)
scale, _unit = intensity_scale(result)
check('Masked contaminant does not dominate automatic y limits', 4 < axes.get_ylim()[1]/scale < 6)
check('Masked source profile is included in automatic y limits', y_limit_channels(x, result.metadata['request'])[19])
eligible = result.display[y_limit_channels(x, result.metadata['request'])]*scale
check('Negative profile feature determines the padded lower limit', np.isclose(axes.get_ylim()[0], eligible.min()-.1*np.ptp(eligible)))
check('Negative profile feature remains inside the visible range', axes.get_ylim()[0] < result.display[16]*scale)
check('Upper rule retains its previous headroom', automatic_y_limits([0, 0, 10])[1] == 11)
check('Negative minimum is honoured even with zero median absolute deviation', automatic_y_limits([-10, 0, 0]) == (-11, .1))
check('Flat data retain finite symmetric padding', np.allclose(automatic_y_limits([1, 1, 1]), (.9, 1.1)))
check('Inclusive mask endpoints are excluded outside the source profile', not y_limit_channels(x, result.metadata['request'])[1] and not y_limit_channels(x, result.metadata['request'])[7])
limits = axes.get_ylim()
axes, _ = draw_spectrum(figure, entry, replace(entry.options, masks=False, profile=False))
check('Hiding annotations does not change y limits', axes.get_ylim() == limits)
axes, _ = draw_spectrum(figure, entry, replace(entry.options, ylim=(-2, 5000)))
check('Manual y limits override masked autoscaling', axes.get_ylim() == (-2*scale, 5000*scale))
axes, _ = draw_spectrum(figure, entry)
figure.savefig(OUT/'masked-spectrum.png', dpi=140)
baseline_path = OUT/'baseline-spectrum.fits'
fits.writeto(baseline_path, np.broadcast_to((spectrum+20+.05*x)[:, None, None], (40, 7, 7)),
             fits.getheader(path), overwrite=True)
for subtract in (False, True):
    fitted = extract_spectrum(replace(request, source=str(baseline_path), baseline_enabled=True,
                                     baseline_degree=1, subtract_for_display=subtract))
    fitted_entry = PlotEntry('Baseline '+('subtracted' if subtract else 'retained'), fitted, PlotOptions())
    fitted_figure = make_figure(fitted_entry)
    fitted_axes, fitted_groups = draw_spectrum(fitted_figure, fitted_entry)
    plotted = fitted_groups['spectrum'][0].get_ydata()
    values = plotted[y_limit_channels(fitted.coordinates, fitted.metadata['request'])]
    check(('Subtracted' if subtract else 'Retained')+' baseline lower limit follows actual plotted values',
          np.isclose(fitted_axes.get_ylim()[0], values.min()-.1*np.ptp(values)))
    fitted_figure.savefig(OUT/('baseline-subtracted.png' if subtract else 'baseline-retained.png'), dpi=140)
check('Plotting does not change spectrum or masks', np.array_equal(result.display, before.display) and result.metadata == before.metadata)
reverse = dict(masks=((26, 14), (8, 2)), profile=(25, 15), spectral_range=(30, 10))
check('Descending intervals and visible x range are respected', np.array_equal(y_limit_channels(x, reverse), y_limit_channels(x[::-1], reverse)[::-1]) and not y_limit_channels(x, reverse)[4])
check('Fully masked data without a source profile has a finite fallback', automatic_y_limits(result.display[y_limit_channels(x, dict(masks=((1, 40),), profile=None))]) == (-.1, .1))

# A signed cube with finite boundaries, exact-threshold values and invalid samples.
data = np.arange(5*6*7, dtype='f8').reshape(5, 6, 7)-70
data[0, 0, 0], data[-1, -1, -1] = np.nan, np.inf
header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=4., CRPIX2=3., CRPIX3=1.,
    CRVAL1=20., CRVAL2=30., CRVAL3=0., CDELT1=-.01, CDELT2=.01, CDELT3=-2000.,
    RESTFRQ=1420405750., BUNIT='Jy/beam', BMAJ=.04, BMIN=.03))
path = OUT/'flux.fits'
fits.writeto(path, data, header, overwrite=True)
scene.frelled_analysis.filepath = str(path)
scene.frelled.spectral_stretch = 2.5
owner = regions.create(bpy.context, 'Threshold_001', 'CUBOID', (3.5, 5., 3.), np.diag((6., 10., 5.)))
bounds = [[.5, .5, 0.], [6.5, 5.5, 4.]]
level = 32.
expected = np.isfinite(data) & (data > level)
r, indices = science.extract(path, bounds, threshold=level, return_indices=True)
zyx = np.column_stack(np.nonzero(expected))
check('Threshold extraction selects exactly the expected original voxels', np.array_equal(indices, zyx[:, ::-1]))
check('Threshold flux sum matches independently selected finite values', r['raw_sum'] == float(data[expected].sum()))
check('Threshold spectral integral uses positive channel widths', np.isclose(r['spectral_integral'], 2*data[expected].sum()))
check('Threshold counts exclude equality and nonfinite values', r['voxel_count'] == int(expected.sum()) and r['nonfinite_voxels'] == 0 and r['minimum'] > level)
reference = science.extract(path, bounds, indices)
check('Threshold path retains standard beam correction', np.isclose(r['gaussian_integral'], reference['gaussian_integral']))
clipped = science.extract(path, [[1.5, 1.5, 1], [3.5, 3.5, 3]], threshold=level)
cut = data[1:4, 1:4, 1:4]
check('Parent bounds restrict the threshold sum', clipped['raw_sum'] == float(cut[np.isfinite(cut) & (cut > level)].sum()))
negative = science.extract(path, bounds, threshold=-50)
check('Negative isosurface thresholds preserve signed included flux', negative['raw_sum'] == float(data[np.isfinite(data) & (data > -50)].sum()))

def select(*objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.hide_set(False); ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1]

# A real generated surface carries its resolved physical intensity level.
select(owner)
p = scene.frelled_mapping.isosurfaces
p.scaling = 'ACTUAL'
p.minimum = p.maximum = level
isosurfaces.generate(bpy.context)
surface = next(ob for ob in scene.objects if ob.get('frelled_mapping_product') == 'ISOSURFACES' and 'frelled_isosurface_level' in ob)
select(surface)
with patch.object(flux, 'voxel_indices', side_effect=AssertionError('Threshold path used mesh containment')):
    check('Arbitrary operator accepts a selected isosurface without BVH containment', bpy.ops.frelled.mapping_placeholder(action='ARBITRARY') == {'FINISHED'})
cloud = flux.objects(scene)[0]
stored = json.loads(surface['frelled_flux_result'])
check('Isosurface sum uses its parent bounding box', stored['raw_sum'] == r['raw_sum'] and stored['bounds'] == bounds)
check('Generated editable voxel map belongs to the parent region', cloud.get('frelled_mapping_region') == owner and len(cloud.data.vertices) == int(expected.sum()))
check('Selected isosurface exposes its own labelled flux result', flux.result_snapshot(bpy.context)['results'][0]['result']['isosurface_level'] == level)
check('Automatic Arbitrary source snapshot includes the selected isosurface', flux.result_snapshot(bpy.context, regions_only=True, include_isosurfaces=True)['results'][0]['result']['isosurface_level'] == level)
select(cloud, surface)
stale = json.loads(cloud['frelled_flux_result'])
stale['raw_sum'] = -999
cloud['frelled_flux_result'] = json.dumps(stale)
snapshot = flux.result_snapshot(bpy.context, regions_only=True, include_isosurfaces=True)
check('Automatic isosurface report excludes stale selected voxel maps', len(snapshot['results']) == 1 and snapshot['results'][0]['result']['raw_sum'] == r['raw_sum'])
cloud['frelled_flux_result'] = json.dumps(stored)
select(owner, surface)
snapshot = flux.result_snapshot(bpy.context, regions_only=True)
check('Cubes reports still use only the selected region', len(snapshot['results']) == 1 and snapshot['results'][0]['name'] == owner.name)
select(surface)
check('Flux report identifies threshold and bounding box', any('values > 32' in line and 'parent region' in line for line in flux.report_lines(surface.name, stored)))
select(cloud)
flux.calculate(bpy.context, 'RECALCULATE')
check('Threshold voxel maps support ordinary edited-map recalculation', json.loads(cloud['frelled_flux_result'])['raw_sum'] == r['raw_sum'])
select(surface)
surface['frelled_isosurface_level'] = 1e12
old = {ob.as_pointer() for ob in flux.objects(scene)}
try:
    flux.calculate(bpy.context, 'ARBITRARY')
except ValueError as exc:
    check('Empty threshold selection keeps preceding maps', 'above the isosurface' in str(exc) and {ob.as_pointer() for ob in flux.objects(scene)} == old)
else:
    raise AssertionError('Empty threshold accepted')
surface['frelled_isosurface_level'] = level
second = surface.copy()
second.name = owner.name+' second isosurface'
second['frelled_isosurface_level'] = 70.
scene.collection.objects.link(second)
select(surface, second)
with patch.object(flux, 'voxel_indices', side_effect=AssertionError('Threshold path used mesh containment')):
    flux.calculate(bpy.context, 'ARBITRARY')
clouds = flux.objects(scene)
check('Multiple isosurface levels retain separate editable maps', len(clouds) == 2 and
      sorted(json.loads(ob['frelled_flux_result'])['isosurface_level'] for ob in clouds) == [32., 70.])
check('Each selected surface retains its own result', json.loads(surface['frelled_flux_result'])['raw_sum'] == r['raw_sum'] and
      json.loads(second['frelled_flux_result'])['raw_sum'] == float(data[np.isfinite(data) & (data > 70)].sum()))
old = {ob.as_pointer() for ob in clouds}
select(surface)
with patch.object(mapping, 'check_mesh_budget', side_effect=ValueError('test voxel budget')):
    try:
        flux.calculate(bpy.context, 'ARBITRARY')
    except ValueError:
        check('Threshold selection respects the voxel-map budget without deleting earlier maps', {ob.as_pointer() for ob in flux.objects(scene)} == old)
    else:
        raise AssertionError('Threshold selection ignored the voxel budget')
check('Arbitrary tooltip describes the implemented isosurface rule', 'parent region bounding box' in mapping.ACTION_HELP['ARBITRARY'])
point_limit.point_cloud_voxels = int(expected.sum())-1
try:
    flux.calculate(bpy.context, 'ARBITRARY')
except ValueError as exc:
    check('Actual point cloud limit failure preserves earlier maps', 'point cloud' in str(exc) and {ob.as_pointer() for ob in flux.objects(scene)} == old)
    check('Isosurface voxel-limit notification identifies the adjustable safety panel',
          'This limit can be adjusted in the "Safety limits" panel.' in str(exc))
else:
    raise AssertionError('Point cloud limit was ignored')
point_limit.point_cloud_voxels = 1
points, faces = flux.evaluated(bpy.context, owner)
try:
    flux.voxel_indices(points, faces, data.shape)
except ValueError as exc:
    check('Arbitrary region voxel-limit notification identifies the adjustable safety panel',
          'This limit can be adjusted in the "Safety limits" panel.' in str(exc))
else:
    raise AssertionError('Arbitrary region point cloud limit was ignored')
point_limit.mesh_vertices = 4
point_limit.point_cloud_voxels_apply = False
flux.calculate(bpy.context, 'ARBITRARY')
check('Disabled point limit allows voxel maps independently of surface vertices', len(flux.objects(scene)[0].data.vertices) == int(expected.sum()))
point_limit.point_cloud_voxels = int(expected.sum())
point_limit.point_cloud_voxels_apply = True
flux.calculate(bpy.context, 'ARBITRARY')
check('Point cloud limit includes its exact boundary', len(flux.objects(scene)[0].data.vertices) == point_limit.point_cloud_voxels)
try:
    mapping.check_mesh_budget([5])
except ValueError:
    check('Contour and surface vertex limit remains independent', True)
else:
    raise AssertionError('Surface limit was changed by the point cloud setting')
point_limit.point_cloud_voxels = 10_000_001
point_limit.point_cloud_voxels_apply = False
saving.save_project(filepath=str(OUT/'Project/voxel-limit.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/voxel-limit.blend'), use_scripts=False)
scene = bpy.context.scene
check('Point cloud value and Apply state survive save and reopen', scene.frelled_safety.point_cloud_voxels == 10_000_001 and not scene.frelled_safety.point_cloud_voxels_apply and scene.frelled_safety.mesh_vertices == 4)
viewer.unregister()
viewer.register()
check('Registration remains repeatable', hasattr(scene, 'frelled_mapping'))
(OUT/'checks.json').write_text(json.dumps(checks, indent=2))
print('STAGE29_ANALYSIS_PASSED', len(checks), flush=True)
