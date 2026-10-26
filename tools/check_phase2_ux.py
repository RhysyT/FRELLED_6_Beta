"""Focused checks for the final phase-2 UI refinements and descending contours."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('phase2-ux')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import (mapping, isosurfaces, isosurface_science, flux_contour_science,
                    flux_contours, map_legend, project_folder, regions)
viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
checks = []

def check(condition, message):
    assert condition, message
    checks.append(message)

def rejects(function, message):
    try:
        function()
    except ValueError:
        checks.append(message)
    else:
        raise AssertionError(message)

iso = scene.frelled_mapping.isosurfaces
check(iso.display == iso.iso_display == 'TRANSPARENT', 'Fresh isosurfaces default to transparent in backend and UI')
check(all(getattr(scene.frelled_mapping, key).display == 'OPAQUE'
          for key in ('flux', 'peak', 'segmentation', 'survey')), 'Other product display defaults stay opaque')
iso.iso_display = 'OPAQUE'
check(iso.display == 'OPAQUE' and iso['display'] == 0, 'Explicit opaque isosurface choice is retained')
iso.property_unset('display')
check(iso.display == 'TRANSPARENT', 'Unsetting display restores the isosurface default')
for cls in (viewer.analysis.FRELLED_PT_analysis_coordinates, viewer.queries.FRELLED_PT_queries,
            viewer.fits_export.FRELLED_PT_fits_operations, viewer.spectrum_ui.FRELLED_PT_spectra):
    check('DEFAULT_CLOSED' in cls.bl_options, cls.bl_label+' is default-closed')
check(scene.frelled_spectrum.status == '', 'Fresh spectral status is empty')
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
viewer.runtime.configure_view(area)
check(area.spaces.active.shading.type == 'MATERIAL', 'Empty viewer starts in Full data shading')
scene['frelled_dataset'] = 'test-saved-choice'
area.spaces.active.shading.type = 'WIREFRAME'
viewer.runtime.configure_view(area)
check(area.spaces.active.shading.type == 'WIREFRAME', 'Configured data viewer preserves its saved shading choice')
del scene['frelled_dataset']

cube = np.broadcast_to(np.arange(9, dtype=float), (4, 7, 9)).copy()
path = OUT/'ramp.fits'
fits.writeto(path, cube, fits.Header({'CTYPE3': 'VRAD', 'CUNIT3': 'm/s',
    'CRPIX3': 1., 'CRVAL3': 1000., 'CDELT3': 1000.}), overwrite=True)
scene.frelled_analysis.filepath = str(path)
project_folder.set_directory(scene, str(OUT/'project'))
owner = regions.create(bpy.context, 'UX_001', 'CUBOID', (4.5, 2., 3.5), np.diag((9., 4., 7.)))
for ob in scene.objects: ob.select_set(False)
owner.select_set(True)
bpy.context.view_layer.objects.active = owner

for key, scale in (('PEAK_CONTOURS', 1.), ('FLUX_CONTOURS', 4.)):
    p = getattr(scene.frelled_mapping, key.lower())
    p.scaling = 'ACTUAL'; p.minimum = 4*scale; p.maximum = scale
    p.contour_spacing = 'MULTIPLY'; p.factor = .5; p.contour_colour_by = 'LEVEL'
    scene.frelled_mapping.product = key
    check(not mapping.validation(key, p), key+' accepts decreasing positive levels')
    check(bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'}, key+' operator generates descending contours')
    ob = flux_contours.objects(scene, key)[0]
    check(np.allclose(ob['frelled_contour_levels'], [4*scale, 2*scale, scale]), key+' has expected descending values')
    check(np.allclose(flux_contours.level_fraction(np.array([4, 2, 1])*scale,
        (4*scale, scale), 'MULTIPLY'), [0, .5, 1]), key+' uses the full logarithmic colour range')
    coll = next(c for c in map_legend.collections(scene) if map_legend.source(scene, c) == ob)
    check(np.allclose(coll['frelled_legend_endpoints'], [4*scale, scale]), key+' legend retains descending endpoints')
    check(not np.allclose(ob.data.materials[0].diffuse_color, ob.data.materials[-1].diffuse_color), key+' endpoint colours differ')
    p.scaling = 'NORMALISED'; p.minimum = .5; p.maximum = .125
    result = flux_contour_science.extract(path, [[0,0,0],[9,7,4]], key, p,
        mapping.check_mesh_budget, '1420.40575 MHz', 'DEFAULT')
    check(np.allclose([v for v, _ in result['contours']], [4*scale, 2*scale, scale]), key+' normalised descending values are correct')
    check(np.allclose(flux_contours.level_fraction([4*scale, 2*scale, scale],
        (4*scale, scale), 'MULTIPLY', 'NORMALISED', result), [0,.5,1]), key+' normalised colours are correct')

p = scene.frelled_mapping.peak_contours
for factor, maximum in ((0., .125), (1., .125), (2., .125), (-.5, .125), (.5, 0.), (.5, -.1)):
    p.factor = factor; p.maximum = maximum
    check(bool(mapping.validation('PEAK_CONTOURS', p)), f'Invalid descending settings rejected: factor={factor}, maximum={maximum}')
    rejects(lambda: isosurface_science.levels(p, 0, 8, 'contour'), 'Science rejects invalid descending settings')
p.scaling = 'ACTUAL'; p.minimum = 1; p.maximum = 4; p.factor = 2
check(isosurface_science.levels(p, 0, 8, 'contour') == [1,2,4], 'Ascending multiplication is retained')
p.minimum = p.maximum = 2; p.factor = 1
check(isosurface_science.levels(p, 0, 8, 'contour') == [2], 'Single level ignores unused factor')
p.minimum = 4; p.maximum = 1; p.factor = .999999
rejects(lambda: isosurface_science.levels(p, 0, 8, 'contour'), '4096-level budget stops near-unity descending factors')
p.spacing = 'ADD'
check(bool(mapping.validation('PEAK_CONTOURS', p)), 'Descending linear levels remain rejected')
iso.minimum = 4; iso.maximum = 1; iso.spacing = 'MULTIPLY'; iso.factor = .5
check(bool(mapping.validation('ISOSURFACES', iso)), 'Isosurface level rules are unchanged')
iso.minimum = 1; iso.maximum = 4; iso.spacing = 'ADD'; iso.step = 1
iso.property_unset('display')
check(isosurfaces.generate(bpy.context) == 1, 'Default isosurface generation runs')
surfaces = isosurfaces.objects(scene)
check(len(surfaces) == 4 and all(ob['frelled_isosurface_display'] == 'TRANSPARENT' for ob in surfaces),
      'Generated surfaces use transparent shading by default')
check(all(ob.data.materials[0].surface_render_method == 'BLENDED' for ob in surfaces),
      'Generated surfaces use blended transparency')
check(iso.bl_rna.properties['display'].default == 'TRANSPARENT', 'Native reset default is transparent')

exec(compile((ROOT/'FRELLED 6/viewer/launch_keymap.py').read_text(), 'launch_keymap.py', 'exec'))
check(bpy.context.window_manager.keyconfigs.active.name == 'Blender_27x', 'Launcher selects bundled Blender 2.7 keymap')
check(not bpy.context.preferences.use_preferences_save, 'Launcher disables preference autosaving')
iso.iso_display = 'OPAQUE'
saved = OUT/'settings.blend'
check_save(filepath=str(saved))
bpy.ops.wm.open_mainfile(filepath=str(saved))
check(bpy.context.scene.frelled_mapping.isosurfaces.display == 'OPAQUE', 'Explicit opaque setting survives save/reopen')
template = ROOT/'FRELLED 6/FRELLED_v6.0.0_dev.blend'
bpy.ops.wm.open_mainfile(filepath=str(template))
check(not bpy.context.scene.frelled_analysis.filepath and not bpy.context.scene.frelled_project.directory,
      'Updated master template retains empty analysis and project settings')
check(all(space.shading.type == 'MATERIAL' for screen in bpy.data.screens for space in
    [area.spaces.active for area in screen.areas if area.type == 'VIEW_3D']), 'Updated master stores Full data shading')
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks), checks=checks), indent=2))
print('PHASE2 UX CHECKS PASSED:', len(checks), flush=True)
