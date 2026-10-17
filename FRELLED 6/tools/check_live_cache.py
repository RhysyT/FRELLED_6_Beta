"""Small export/cache failures, transfer math, shader renders and save persistence."""
from pathlib import Path
import json
import math
import os
import shutil
import sys
import time
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/live-controls'
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import cache, geometry, transfer
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
source = OUT / 'source.fits'
shutil.copy2(ROOT/'work/viewer-checks/science/asymmetric.fits', source)
scene.frelled.filepath = str(source)
scene.frelled.data_min = 0
scene.frelled.data_max = 100

def finish():
    deadline = time.monotonic() + 60
    while viewer.jobs.active and time.monotonic() < deadline:
        viewer.jobs.poll_job()
        time.sleep(.01)
    assert not viewer.jobs.active
    assert not scene.frelled.status.startswith('Error'), scene.frelled.status

viewer.jobs.start_job(scene, 'export')
finish()
original_token = scene['frelled_dataset']
manifest = json.loads(scene['frelled_manifest'])
directory = Path(manifest['projections']['XY'][0]).parent
png = directory / 'XY_00000.png'
mtime = png.stat().st_mtime_ns
scene.frelled.opacity = .3  # Material changes must not invalidate exported images.
scene.frelled.brightness = .2
viewer.jobs.start_job(scene, 'export')
assert viewer.jobs.active['process'] is None
finish()
assert scene['frelled_dataset'] != original_token
assert png.stat().st_mtime_ns == mtime
assert len([o for o in scene.objects if o.get('frelled_owner')]) == 3
# Cached replacement cancellation retains the displayed dataset and disk images.
token = scene['frelled_dataset']
viewer.jobs.start_job(scene, 'export')
viewer.jobs.poll_job()
viewer.jobs.cancel_job()
assert scene['frelled_dataset'] == token and png.exists()
req = json.loads((directory/'request.json').read_text())
assert cache.find(directory.parent, req)
changed = dict(req, settings=dict(req['settings'], log=True))
assert cache.find(directory.parent, changed) is None
changed = dict(req, exporter='future exporter')
assert cache.find(directory.parent, changed) is None
stat = source.stat()
os.utime(source, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
changed = dict(req, source_identity=cache.identity(source))
assert cache.find(directory.parent, changed) is None
# Truncate only this test's own image, verify rejection, restore it exactly.
contents = png.read_bytes()
try:
    png.write_bytes(contents[:30])
    assert cache.find(directory.parent, req) is None
finally:
    png.write_bytes(contents)

assert transfer.coordinates(dict(low=1, high=5, log=False), 2, 4) == (.25, .75)
lo, hi = transfer.coordinates(dict(low=.001, high=1, log=True), .01, .1)
assert abs(lo-1/3) < 1e-12 and abs(hi-2/3) < 1e-12
lo, hi = transfer.coordinates(dict(low=-2, high=6, log=True), -1, 2)
assert 0 < lo < hi < 1

# Render one scalar through the actual shared Eevee shader, including alpha.
geometry.dispose_dataset(token)
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene['frelled_dataset'] = 'live-render-test'
scene['frelled_manifest'] = json.dumps(dict(source=str(source), settings=dict(low=1., high=5., log=False)))
geometry.reset_live_range(scene)
scene.frelled.opacity = 1
scene.frelled.brightness = 0
scene.frelled.contrast = 1
group = geometry.appearance_group('live-render-test', scene.frelled)
mat = bpy.data.materials.new('Live control render check')
mat.use_nodes = True
mat.surface_render_method = 'BLENDED'
mat.node_tree.nodes.clear()
node = mat.node_tree.nodes.new('ShaderNodeGroup'); node.node_tree = group
node.inputs['Scalar'].default_value = .25
output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(node.outputs[0], output.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=2)
bpy.context.object.data.materials.append(mat)
cam = bpy.data.cameras.new('Camera')
ob = bpy.data.objects.new('Camera', cam); scene.collection.objects.link(ob)
ob.location = (0,0,2); cam.type = 'ORTHO'; cam.ortho_scale = 2
scene.camera = ob
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 1
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 16
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '32'
rendered = {}

def render(name, expected_rgb, expected_alpha):
    geometry.set_appearance(scene)
    path = OUT / (name + '.exr')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixel = list(image.pixels[(8*16+8)*4:(8*16+8)*4+4])
    bpy.data.images.remove(image)
    rendered[name] = pixel
    assert abs(pixel[3] - expected_alpha) < .003, (name, pixel, expected_alpha)
    # OpenEXR stores premultiplied scene-linear RGB.
    assert abs(pixel[0] - expected_rgb * expected_alpha) < .003, (name, pixel, expected_rgb)

render('neutral', .25, .25)
scene.frelled.brightness = .25
render('brightness_alpha', .5, .5)
scene.frelled.affect_transparency = False
render('brightness_colour_only', .5, .25)
scene.frelled.affect_transparency = True
scene.frelled.brightness = 0
scene.frelled.contrast = 2
render('contrast_black', 0, 0)
scene.frelled.contrast = 1
scene.frelled['live_high'] = 3.
render('range', .5, .5)
scene.frelled.clip_alpha = .6
render('range_clipped', .5, 0)
scene.frelled.clip_alpha = 0
scene.frelled.brightness = 1
node.inputs['Scalar'].default_value = 0
render('empty_stays_empty', 1, 0)
scene.frelled.brightness = 0
scene['frelled_manifest'] = json.dumps(dict(source=str(source), settings=dict(low=.001, high=1., log=True)))
geometry.reset_live_range(scene)
scene.frelled['live_low'] = .01
scene.frelled['live_high'] = .1
node.inputs['Scalar'].default_value = .5
render('log_range', .5, .5)
scene['frelled_manifest'] = json.dumps(dict(source=str(source), settings=dict(low=1., high=5., log=False)))
geometry.reset_live_range(scene)
scene.frelled['live_high'] = 3.
scene.frelled.brightness = .1
scene.frelled.contrast = 1.3
scene.frelled.affect_transparency = False
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'live-controls.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'live-controls.blend'), use_scripts=False)
scene = bpy.context.scene
assert abs(scene.frelled.brightness-.1) < 1e-6
assert abs(scene.frelled.contrast-1.3) < 1e-6
assert scene.frelled.affect_transparency is False and scene.frelled['live_high'] == 3
(OUT/'checks.json').write_text(json.dumps(dict(cache_hit=True, cache_cancel=True,
    invalidation=['settings', 'exporter', 'source timestamp', 'truncated PNG'],
    linear_log_math=True, renders=rendered, save_reopen=True), indent=2))
print('LIVE_CACHE_CHECKS_PASSED', rendered, flush=True)
