"""Exercise internal maps, optional histories and independent exports offline."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
from viewer import work_paths

OUT = work_paths.job('stage31-casual-analysis')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
import viewer
from viewer import regions, mapping, project_folder, flux_sum, maps

viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup):
    bpy.app.timers.unregister(viewer.runtime.setup)
scene = bpy.context.scene
scene['frelled_viewer'] = True
checks = []


def check(value, message):
    assert value, message
    checks.append(message)


# A small deterministic cube provides crossings for every geometry family.
z, y, x = np.indices((8, 8, 8))
data = 10*np.exp(-((x-3.5)**2+(y-3.5)**2+(z-3.5)**2)/5)
header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
    CRPIX1=4., CRPIX2=4., CRPIX3=1., CRVAL1=23., CRVAL2=31., CRVAL3=20000.,
    CDELT1=-.01, CDELT2=.01, CDELT3=2000., CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s',
    BUNIT='Jy/beam', RESTFRQ=1.42040575e9, BMAJ=.04, BMIN=.02))
source = OUT/'source.fits'
fits.writeto(source, data, header)
scene.frelled_analysis.filepath = str(source)
scene.frelled.spectral_stretch = 1
owner = regions.create(bpy.context, 'Casual_001', 'CUBOID', (4, 4, 4), np.diag((6, 6, 6)))
mask = np.zeros_like(data, dtype=np.int16)
mask[2:6, 2:6, 2:6] = 1
fits.writeto(OUT/'mask.fits', mask, header)
scene.frelled_mapping.segmentation.filepath = str(OUT/'mask.fits')
np.savetxt(OUT/'vectors.txt', [[3, 3, 3, 1, 1, 1], [4, 4, 4, 1, 0, 0]])
owner.frelled_vectors.filepath = str(OUT/'vectors.txt')
for key in ('FLUX_CONTOURS', 'PEAK_CONTOURS', 'ISOSURFACES'):
    props = getattr(scene.frelled_mapping, key.lower())
    props.scaling = 'NORMALISED'
    props.minimum = .3
    props.maximum = .7
    props.step = .2
scene.frelled_mapping.renzogram.scaling = 'NORMALISED'
scene.frelled_mapping.renzogram.level = .5


def select_owner():
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    owner.select_set(True)
    bpy.context.view_layer.objects.active = owner


def generate(key):
    select_owner()
    scene.frelled_mapping.product = key
    check(bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'},
          key+' generates '+('with' if scene.frelled_project.directory else 'without')+' a project')
    check(any(ob.get('frelled_mapping_product') == key for ob in scene.objects),
          key+' has generated Blender objects')


def finish(kind):
    (OUT/(kind+'-checks.json')).write_text(json.dumps(dict(count=len(checks), checks=checks), indent=2))
    (work_paths.root()/('stage31-casual-'+kind+'-latest.txt')).write_text(str(OUT))
    print('STAGE31 CASUAL '+kind.upper()+' CHECKS PASSED:', len(checks), 'Evidence:', OUT, flush=True)


if '--gui' not in sys.argv:
    keys = [key for key in mapping.SPEC if key != 'SURVEY']
    for key in keys:
        generate(key)
        check(not scene.frelled_project.directory and not project_folder._pending,
              key+' neither assigns a project nor queues setup')
        check('history could not' not in scene.frelled_mapping.status.lower(), key+' has no missing-history warning')
    select_owner()
    for action in ('CUBES', 'ARBITRARY', 'RECALCULATE'):
        check(bpy.ops.frelled.mapping_placeholder(action=action) == {'FINISHED'}, action+' works without a project')
    check(owner.get('frelled_flux_result'), 'Flux results remain stored on the region')
    check(not list(OUT.rglob('*_maps.json')), 'Casual operations create no history JSON files')
    check(all(ob.data.materials[0].node_tree.nodes['Map'].image.packed_file for ob in maps.objects(scene)),
          'All four image maps remain packed inside Blender')
    select_owner()
    snapshot = flux_sum.result_snapshot(bpy.context)
    check(Path(flux_sum.results_path(snapshot, scene)).parent == Path.home(),
          'Unsaved casual flux export defaults to the home folder')
    check(regions.default_directory(scene) == Path.home(), 'Fresh casual region export defaults to the home folder')
    export = OUT/'chosen-export'
    export.mkdir()
    check(bpy.ops.frelled.region_export(directory=str(export)) == {'FINISHED'} and len(list(export.glob('*.txt'))) == 3,
          'Region export writes the explicitly selected directory without a project')
    check(bpy.ops.frelled.flux_results_save(filepath=str(export/'flux.txt'), snapshot=json.dumps(snapshot)) == {'FINISHED'}
          and (export/'flux.txt').is_file(), 'Flux export writes the explicitly selected file without a project')
    check(not scene.frelled_project.directory and not project_folder._pending, 'Neither export declares a project')
    project = project_folder.set_directory(scene, str(OUT/'explicit-project'), adopt=False)
    check(not (project/'Regions').exists(), 'Declaring a project does not backfill casual histories')
    history = project/'Regions/Casual_001_maps.json'
    for key in keys:
        before = len(json.loads(history.read_text())['history']) if history.exists() else 0
        generate(key)
        check(len(json.loads(history.read_text())['history']) == before+1, key+' appends one project history entry')
    select_owner()
    for action in ('CUBES', 'ARBITRARY', 'RECALCULATE'):
        before = len(json.loads(history.read_text())['history'])
        check(bpy.ops.frelled.mapping_placeholder(action=action) == {'FINISHED'} and
              len(json.loads(history.read_text())['history']) == before+1, action+' retains project history')
    check(regions.default_directory(scene) == project/'Regions' and
          Path(flux_sum.results_path(snapshot, scene)).parent == project/'Regions',
          'Both exports default to project Regions when assigned')
    check(bpy.ops.frelled.region_export() == {'FINISHED'} and (project/'Regions/BlenderMask_000.txt').exists(),
          'Region export uses the assigned project default')
    check(all(entry['state'] == 'completed' for entry in json.loads(history.read_text())['history']),
          'Project map histories retain completed operation records')
    finish('background')
    viewer.unregister()
else:
    window = bpy.context.window
    state = dict(phase='maps', export=0)
    exports = ('region_export', 'flux_results_save')

    def tick():
        try:
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                if state['phase'] == 'maps':
                    generate('AXES')
                    generate('FLUX_CONTOURS')
                    generate('FLUX')
                    select_owner()
                    flux_sum.calculate(bpy.context, 'CUBES')
                    check(not project_folder._pending and not scene.frelled_project.directory,
                          'Native internal analysis creates no project prompt')
                    state['phase'] = 'open'
                elif state['phase'] == 'open':
                    getattr(bpy.ops.frelled, exports[state['export']])('INVOKE_DEFAULT')
                    state['phase'] = 'browser'
                elif state['phase'] == 'browser':
                    browsers = [w for w in bpy.context.window_manager.windows
                                if any(a.type == 'FILE_BROWSER' for a in w.screen.areas)]
                    check(browsers and not project_folder._pending, exports[state['export']]+' opens its own chooser directly')
                    browser = next(a for a in browsers[0].screen.areas if a.type == 'FILE_BROWSER')
                    check(Path(os.fsdecode(browser.spaces.active.params.directory)) == Path.home(),
                          exports[state['export']]+' chooser starts in the home folder')
                    with bpy.context.temp_override(window=browsers[0]):
                        bpy.ops.screen.screenshot(filepath=str(OUT/(exports[state['export']]+'.png')))
                    browsers[0].event_simulate(type='ESC', value='PRESS')
                    browsers[0].event_simulate(type='ESC', value='RELEASE')
                    state['phase'] = 'closed'
                else:
                    check(not any(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas)
                          and not scene.frelled_project.directory and not project_folder._pending,
                          'Cancelling '+exports[state['export']]+' leaves no project or pending setup')
                    state['export'] += 1
                    if state['export'] == len(exports):
                        check(not list(OUT.rglob('*_maps.json')), 'Native casual analysis creates no histories')
                        finish('gui')
                        bpy.ops.wm.quit_blender()
                        return None
                    state['phase'] = 'open'
            return .5
        except Exception:
            (OUT/'gui-error.txt').write_text(traceback.format_exc())
            (work_paths.root()/'stage31-casual-gui-error-latest.txt').write_text(str(OUT))
            traceback.print_exc()
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=1)
