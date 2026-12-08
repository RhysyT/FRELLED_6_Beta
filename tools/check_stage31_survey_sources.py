"""Offline source policy, native properties, field messages and rendered opacity.

Use isolated BLENDER_USER_CONFIG and FRELLED_WORK_DIR. --gui captures the panel.
"""
import json
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError, HTTPError
from urllib.parse import parse_qs

import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from mathutils import Vector
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import work_paths, survey_sources as sources, survey_worker as worker
from viewer import survey_backups as backup, surveys, image_repository as repository

from regression_paths import isolated_job
OUT = isolated_job('s31-source-controls')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT/'management.json')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(OUT/'Repository')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--gui' in sys.argv:
    # Keep earlier tall panels out of the affected-panel capture only.
    viewer.project_management.FRELLED_PT_project_management.poll = classmethod(lambda cls, context: False)
    viewer.recreation.FRELLED_PT_recreation.poll = classmethod(lambda cls, context: False)
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup): bpy.app.timers.unregister(viewer.runtime.setup)
s = bpy.context.scene
s['frelled_viewer'] = True
checks = []


def check(value, label):
    assert value, label
    checks.append(label)


p = bpy.context.window_manager.frelled_survey_mirrors
check(all(sources.choices().values()), 'New users start with every source enabled')
p.cds_main = False
check(not sources.choices()['cds_main'], 'Native checkbox persists the source choice')
sources.opening(9)
check(not p.cds_main, 'Ordinary openings preserve unchecked sources')
repository.settings(enabled=False)
repository.settings(openings=9)
check(not repository.record_opening() and p.cds_main and repository.settings()['openings']==10,
      'Real tenth-opening counter resets choices even when storage warnings are off')
p.fix_sources = True
p.cds_main = False
sources.failed(['cds_secondary'])
repository.settings(openings=19)
repository.record_opening()
check(not p.cds_main and p.cds_secondary, 'Fix sources preserves choices on failure and tenth opening')
p.fix_sources = False
sources.failed(['cds_secondary'])
check(not p.cds_secondary, 'Automatic outage disables an unfixed source')
p.cds_secondary = True
check(p.cds_secondary, 'An unavailable source can be re-enabled manually')
cls = viewer.survey_mirrors.FRELLED_PT_survey_mirrors
check(cls.bl_order == viewer.safety_limits.FRELLED_PT_safety_limits.bl_order+1 and
      'DEFAULT_CLOSED' in cls.bl_options, 'Panel is collapsed by default immediately after Safety limits')
check(viewer.panel_help.PAGES['survey_mirrors'][1] == 'management-survey-mirrors.md', 'Panel has its own help route')
check(bool((ROOT/'FRELLED 6/docs/help/management-survey-mirrors.md').read_text(encoding='utf-8').strip()), 'Panel help file contains text')
tip = viewer.ui.FRELLED_OT_job.description(bpy.context, SimpleNamespace(operation='auto'))
check(tip == 'Load the data using recommended automatic settings. Usually gives better results when run in 3D mode.', 'Load data tooltip matches both requested sentences')

w = WCS(naxis=3)
w.wcs.ctype = ['RA---TAN', 'DEC--TAN', 'FREQ']
w.wcs.crpix = [4.5,4.5,1]
w.wcs.crval = [143.,21.,1.4e9]
w.wcs.cdelt = [-1/60,1/60,1e4]
source = OUT/'source.fits'
fits.writeto(source, np.ones((2,8,8), dtype='f4'), w.to_header())


def request(name, family='SDSS', rgb=True, band=None, bounds=None):
    directory = OUT/name
    directory.mkdir()
    entry = viewer.survey_catalog.CATALOG[family]
    product = dict(survey=family, hips=entry['root']+'/'+(entry['rgb'] if rgb else band),
                   native=entry['native'], rgb=rgb, variant=name)
    return directory, dict(source=str(source), cache=str(directory/'cache'), product=product,
        max_side=32, enabled_sources={key: True for key,_ in sources.SOURCES},
        regions=[dict(bounds=bounds or [[0,0,0],[8,8,2]])])


def fake_backup(provider, product, grid, *args):
    return dict(source=provider, grid=grid)


directory, req = request('no-cds')
req['enabled_sources'].update(cds_main=False, cds_secondary=False)
with patch.object(worker,'fetch',side_effect=AssertionError('Disabled CDS contacted')), patch.object(backup,'cutout',side_effect=fake_backup) as call:
    result = worker.run(req,directory)
check(result['results'][0]['source']=='SDSS SkyServer' and call.call_count==1, 'Disabled CDS is skipped before metadata and images')
sources.failed(['cds_main'])
surveys.progress(dict(scene=s,directory=directory))
check(not p.cds_main, 'Progress without failures preserves current source choices')

directory, req = request('all-disabled')
req['enabled_sources'] = dict.fromkeys(req['enabled_sources'],False)
try:
    with patch.object(worker,'fetch',side_effect=AssertionError('Network used')):
        worker.run(req,directory)
except worker.UserMessage as exc:
    check('Survey mirrors' in str(exc), 'No eligible enabled source gives an actionable message')
else: raise AssertionError('All disabled request succeeded')


def secondary(url, path, **kwargs):
    if 'alasky.cds.' in url:
        raise URLError('controlled offline main')
    q = parse_qs(url.split('?',1)[1])
    if 'ID' in q:
        Path(path).write_text(json.dumps([dict(ID=q['ID'][0], hips_order=10, hips_tile_format='png fits')]))
    else:
        Image.new('RGB',(int(q['width'][0]),int(q['height'][0])),(120,30,10)).save(path)


for fixed in (False,True):
    directory, req = request('secondary-'+str(fixed))
    req['fix_sources'] = fixed
    with patch.object(worker,'fetch',side_effect=secondary) as calls:
        result = worker.run(req,directory)
    main_calls = sum('alasky.cds.' in c.args[0] for c in calls.call_args_list)
    check(main_calls==(2 if fixed else 1), 'Fixed choices are retried, automatic failures are skipped: '+str(fixed))
    check(result['results'][0]['source']=='CDS secondary server', 'Enabled secondary succeeds: '+str(fixed))
    p.fix_sources = fixed
    p.cds_main = True
    surveys.progress(dict(scene=s,directory=directory))
    check(p.cds_main==fixed, 'Worker outage is relayed to native persistent checkbox: '+str(fixed))
p.fix_sources = False

for code, expected in ((404,False),(500,True),(429,True)):
    check(worker.offline(HTTPError('url',code,'test',{},None))==expected, 'HTTP availability classification '+str(code))
check(not worker.offline(ValueError('No coverage')), 'Coverage errors do not disable sources')
check(not worker.offline(PermissionError(13,'Access denied','file')), 'Local file errors do not disable remote sources')
wrapped = ValueError('SkyView retries failed')
wrapped.__cause__ = URLError('offline')
check(worker.offline(wrapped), 'Wrapped SkyView connection failure still marks an outage')

directory, req = request('multiple-regions',family='PANSTARRS')
req['enabled_sources'].update(cds_main=False,cds_secondary=False)
req['regions'] *= 2
def backup_outage(provider,*args):
    if provider=='STScI Pan-STARRS': raise URLError('controlled STScI outage')
    return fake_backup(provider,*args)
with patch.object(backup,'cutout',side_effect=backup_outage) as calls:
    result = worker.run(req,directory)
check([c.args[0] for c in calls.call_args_list]==['STScI Pan-STARRS','Legacy Surveys','Legacy Surveys'], 'Backup outage is skipped on later regions in the same request')

message = "Image not shown : STScI z/y images cannot be larger than 25'. Reduce the region size and try again."
for band in ('z','y'):
    directory, req = request('wide-'+band, family='PANSTARRS',rgb=False,band=band,bounds=[[0,0,0],[40,40,2]])
    req['enabled_sources'].update(cds_main=False,cds_secondary=False)
    worker.write_json(directory/'request.json',req)
    with patch('urllib.request.urlopen',side_effect=AssertionError('Field refusal must precede network')), patch.object(sys,'argv',[str(Path(worker.__file__)),str(directory)]):
        runpy.run_module('viewer.survey_worker',run_name='__main__')
    result = json.loads((directory/'result.json').read_text())
    check(result['message']==message, band+' field limit reaches exact public worker message')
    check(not json.loads((directory/'progress.json').read_text())['failed_sources'], band+' size refusal keeps STScI enabled')

# Two separated, overlapping planes. Front pixels include alpha=0 and alpha=.4.
# A direct emission surface must cover the rear green plane in both halves.
for ob in list(s.objects): bpy.data.objects.remove(ob,do_unlink=True)
image = bpy.data.images.new('RGBA opacity fixture',width=8,height=8,alpha=True,float_buffer=True)
pixels = np.tile([1.,0.,0.,1.],(8,8,1)).astype('f4')
pixels[:,:4,3] = 0
pixels[:,4:,3] = .4
image.pixels.foreach_set(pixels.ravel())
image.update()
appearance = dict(brightness=1.,contrast=1.,opacity=.5,display='OPAQUE',palette='grey',invert=False)
mat = surveys.material(image,'opacity-fixture',True,appearance)


def plane(name,y,material):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-1,y,-1),(1,y,-1),(1,y,1),(-1,y,1)],[],[(0,1,2,3)])
    uv=mesh.uv_layers.new()
    for loop,coord in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): loop.uv=coord
    ob=bpy.data.objects.new(name,mesh)
    s.collection.objects.link(ob)
    mesh.materials.append(material)
    return ob


front=plane('Front survey RGBA',0,mat)
surveys.apply_appearance(front,appearance)
front['frelled_survey']='opacity-fixture'
front['frelled_map_plane']=True
del mat['frelled_survey_opacity_version']
output=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
mix=next(n for n in mat.node_tree.nodes if n.type=='MIX_SHADER')
mat.node_tree.links.new(mix.outputs[0],output.inputs['Surface'])
surveys.update(s)
check(output.inputs['Surface'].links[0].from_node.type=='EMISSION', 'Saved opaque material upgrades on scene setup')
front.hide_set(False)
front.hide_render=False
rear_mat=bpy.data.materials.new('Green rear map')
rear_mat.use_nodes=True
nodes=rear_mat.node_tree.nodes
nodes.clear()
em=nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value=(0,1,0,1)
out=nodes.new('ShaderNodeOutputMaterial')
rear_mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
plane('Rear band map',.5,rear_mat)
camera=bpy.data.objects.new('Test camera',bpy.data.cameras.new('Test camera'))
s.collection.objects.link(camera)
camera.location=(0,-6,0)
camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
camera.data.ortho_scale=2.5
s.camera=camera
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=8
s.render.resolution_x=s.render.resolution_y=128
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='Standard'
for mode in ('OPAQUE','TRANSPARENT','OPAQUE'):
    appearance['display']=mode
    surveys.apply_appearance(front,appearance)
    s.render.filepath=str(OUT/(mode.lower()+'.png'))
    bpy.ops.render.render(write_still=True)
    rgba=np.asarray(Image.open(s.render.filepath))
    left,right=rgba[64,40,:3],rgba[64,88,:3]
    if mode=='OPAQUE':
        check(left[1]<5 and right[1]<5, 'Opaque alpha-zero and partial-alpha pixels occlude the rear map')
    else:
        check(left[1]>240 and right[1]>100, 'Transparent restores image alpha and the opacity slider')

p.cds_main = False
viewer.unregister()
check(not hasattr(bpy.types.WindowManager,'frelled_survey_mirrors'), 'Unregister removes native source properties')
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup): bpy.app.timers.unregister(viewer.runtime.setup)
check(not bpy.context.window_manager.frelled_survey_mirrors.cds_main, 'Global choices survive unregister and register')
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
(work_paths.root()/'s31-sources-latest.txt').write_text(str(OUT))
print('STAGE31 SOURCE CONTROLS PASSED:',len(checks),'Evidence:',OUT,flush=True)

if '--gui' in sys.argv:
    # Show actual Management panel and shared heading/help button styles.
    state={'step':0}
    def capture():
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=window,area=area,region=region):
            if state['step']==0:
                area.spaces.active.show_region_ui=True
            elif state['step']==1:
                next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Management'
            elif state['step']==2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'mirrors-collapsed.png'))
                cls=viewer.survey_mirrors.FRELLED_PT_survey_mirrors
                bpy.utils.unregister_class(cls)
                cls.bl_idname='FRELLED_PT_survey_mirrors_review'
                cls.bl_options=set()
                bpy.utils.register_class(cls)
            else:
                bpy.ops.screen.screenshot(filepath=str(OUT/'mirrors-expanded.png'))
                bpy.ops.wm.quit_blender()
                return None
        state['step']+=1
        return 1.
    bpy.app.timers.register(capture,first_interval=1)
