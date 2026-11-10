"""Focused project-folder routing, README preservation and blend-persistence checks."""
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
from datetime import datetime
import json
import shutil
import sys
import time
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('project-folder')/datetime.now().strftime('%Y%m%d-%H%M%S')
OUT.mkdir(parents=True)
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import project_folder as project, regions, region_history, flux_sum, spectrum_ui

checks = []
def check(value, message):
    assert value, message
    checks.append(message)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled.filepath = str(check_input('AGESM33_Smaller.fits'))
scene.frelled_analysis.filepath = str(check_input('AGESM33_Smaller.fits'))
check(not scene.frelled_project.directory, 'Selecting FITS files does not choose a project')
owner = regions.create(bpy.context, 'Project_001', 'CUBOID', np.array([20.,20.,20.]), np.diag([1.,1.,1.]))
owner.select_set(True); bpy.context.view_layer.objects.active = owner
check(not scene.frelled_project.directory, 'Creating a region does not choose a project')
check(bpy.ops.frelled.mapping_placeholder(action='CUBES') == {'FINISHED'} and 'frelled_flux_result' in owner,
      'Casual flux calculation runs without declaring a project')
check(not scene.frelled_project.directory and not (OUT/'Regions').exists(),
      'Casual flux calculation creates no project or history folder')
root = project.set_directory(scene, str(OUT/'First project'))
readme = root/'README.txt'
check(readme.exists() and str(check_input('AGESM33_Smaller.fits')) in readme.read_text(), 'Project creation records the existing FITS source')
notes = b'\nMy notes: retain these exact bytes.\r\n'
with readme.open('ab') as stream: stream.write(notes)
before = readme.read_bytes()
scene.frelled_analysis.filepath = str(check_input('NGC2903_CO_21_p2_SN.fits'))
after = readme.read_bytes()
check(after.startswith(before) and b'NGC2903_CO_21_p2_SN.fits' in after[len(before):], 'An additional Analysis FITS is appended without rewriting user notes')
scene.frelled.filepath = str(check_input('NGC2903_CO_21_p2_SN.fits'))
project.update_readme(scene)
check(readme.read_bytes() == after, 'Repeated use of the same FITS file does not duplicate the README entry')
scene.frelled.additional_filepath = str(check_input('AGESM33_Smaller_SoFiaMask.fits'))
check(b'AGESM33_Smaller_SoFiaMask.fits' in readme.read_bytes(), 'An additional Display FITS updates the README immediately')
scene.frelled_analysis.filepath = str(check_input('AGESM33_Smaller.fits'))
scene.frelled.filepath = str(check_input('AGESM33_Smaller.fits'))
check(bpy.ops.frelled.mapping_placeholder(action='CUBES') == {'FINISHED'}, 'Flux calculation runs with a selected project')
check((root/'Regions/Project_001_maps.json').is_file(), 'Flux history goes into the project Regions folder')
check(regions.default_directory(scene) == root/'Regions', 'Region export defaults to the project Regions folder')
paths = regions.export(bpy.context, root/'Regions')
check(all(p.parent == root/'Regions' and p.is_file() for p in paths), 'Region masks and catalogue are written inside the project')
check(bpy.ops.frelled.region_export() == {'FINISHED'} and (root/'Regions/BlenderMask_001.txt').is_file(), 'Region export without an explicit destination also uses the project')
payload = spectrum_ui.snapshot(bpy.context, 'quick')
check(Path(payload['output_root']) == root/'Mbspect' and Path(payload['plot_directory']) == root, 'Mbspect and plot destinations use the same project')
scene.frelled_spectrum.plot_mode = 'none'
spectrum_ui.start(bpy.context, 'quick')
job = spectrum_ui.active
deadline = time.monotonic()+30
while job['process'].poll() is None and time.monotonic() < deadline:
    time.sleep(.1)
check(job['process'].poll() == 0, 'A Quick Mbspect worker completes in the selected project')
spectrum_ui.poll_job()
status = json.loads((job['directory']/'job-status.json').read_text())
check(status['status'] == 'complete' and job['directory'].is_relative_to(root/'Mbspect'), 'Mbspect job records and products are routed into the project')
snapshot = flux_sum.result_snapshot(bpy.context)
check(Path(flux_sum.results_path(snapshot, scene)).parent == root/'Regions', 'Flux text export defaults to the project Regions folder')
text_path = root/'Regions/Project_001_SumFlux.txt'
check(bpy.ops.frelled.flux_results_save(filepath=str(text_path), snapshot=json.dumps(snapshot)) == {'FINISHED'} and text_path.exists(), 'Flux ASCII export writes the project destination')
second = project.set_directory(scene, str(OUT/'Second project'))
region_history.write_records(scene, [owner.name], 'maps', 'Routing check', {})
check((second/'Regions/Project_001_maps.json').exists() and (root/'Regions/Project_001_maps.json').exists(), 'Changing project routes future history without moving previous files')
saved = second/'viewer.blend'
check_save(filepath=str(saved))
check(project.directory(scene)==second, 'The first project save preserves the live project directory')
bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False)
scene = bpy.context.scene
check(project.directory(scene) == second, 'The project folder survives save and reopen')
moved = OUT/'Moved project'
shutil.copytree(second, moved)
bpy.ops.wm.open_mainfile(filepath=str(moved/'viewer.blend'), load_ui=False)
scene = bpy.context.scene
check(project.directory(scene) == moved, 'The relative folder link follows a moved project')
scene.frelled_project.directory = str(OUT/'Missing project')
try:
    project.output_directory(scene, 'Regions')
except ValueError:
    check(not (OUT/'Missing project').exists(), 'An unavailable project is not silently recreated or redirected')
scene.frelled_project.directory = ''
for ob in bpy.context.selected_objects: ob.select_set(False)
bare = regions.create(bpy.context, 'Bare_001', 'CUBOID', np.array([20.,20.,20.]), np.diag([1.,1.,1.]))
bare.select_set(True); bpy.context.view_layer.objects.active = bare
check(bpy.ops.frelled.region(action='RENAME') == {'FINISHED'} and not scene.frelled_project.directory, 'Renaming an ordinary region does not require a project')
check(not project._pending, 'Background checks leave no pending UI continuations')
viewer.unregister()
check(not hasattr(bpy.types.Scene, 'frelled_project'), 'Project registration cleans up on unregister')
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks), checks=checks), indent=2))
(OUT.parent/'latest-run.txt').write_text(str(OUT))
print('PROJECT CHECKS PASSED:', len(checks), 'Evidence:', OUT)
