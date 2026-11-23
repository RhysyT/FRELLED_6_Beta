"""Focused Blender checks for the November pre-beta GUI refinements."""
import json
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'tools'))
from viewer import work_paths
OUT = work_paths.directory('minor')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import (ui, analysis, axes, regions, region_axes, figures, figure_export,
                    figure_blackground as black, camera_animation, saving, project_folder)
from regression_paths import input_fits

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
runpy.run_path(str(REPO/'FRELLED 6/viewer/launch_keymap.py'))
check('Launcher uses 5-degree steps and disables preference autosaving',
      bpy.context.preferences.view.rotation_angle == 5 and not bpy.context.preferences.use_preferences_save)

source = str(input_fits('M33.fits'))
scene.frelled.filepath = source
limit = ui.sparse_limit(scene.frelled)
check('Sparse limit is the longest FITS axis', limit == max(map(int, scene.frelled_analysis.source_shape.split(','))))
scene.frelled.sparse_factor = 2**30
check('Sparse entry clamps huge values to the longest axis', scene.frelled.sparse_factor == limit)
scene.frelled.sparse_factor = -1
check('Sparse entry clamps negative values to zero', scene.frelled.sparse_factor == 0)
scene.frelled.sparse_factor = 3
check('Sparse entry retains ordinary integers', scene.frelled.sparse_factor == 3)
from astropy.io import fits
small_source = OUT/'small.fits'
fits.writeto(small_source, np.zeros((2,3,4), dtype=np.float32), overwrite=True)
scene.frelled.sparse_factor = limit
scene.frelled.filepath = str(small_source)
check('Selecting a smaller display file immediately reduces the hard limit', scene.frelled.sparse_factor == 4)
scene.frelled_analysis.filepath = source
check('Independent Analysis file does not change the display sampling limit', scene.frelled.sparse_factor == 4)
scene.frelled.filepath = source
scene.frelled.sparse_factor = 3
assert analysis.redraw(scene), scene.frelled_analysis.status
shape = axes.model(scene)['shape']
target = regions.create(bpy.context, 'Blackground_001', 'CUBOID',
                        (shape[2]/2, shape[0]/2, shape[1]/2), np.diag([20, 12, 15]))
region_axes.generate(bpy.context)
coll = region_axes.collections(scene)[0]
old_appearance = list(coll['frelled_axes_appearance'])[:2]
scene.frelled_figures.preset = 'PRINT'
check('Print recolours existing and future region axes black without resizing',
      list(coll['frelled_axes_appearance']) == [*old_appearance, 0, 0, 0] and
      tuple(scene.frelled_mapping.axes.colour) == (0, 0, 0))
scene.frelled_figures.preset = 'SCREEN'
check('Screen recolours existing and future region axes white',
      list(coll['frelled_axes_appearance']) == [*old_appearance, 1, 1, 1] and
      tuple(scene.frelled_mapping.axes.colour) == (1, 1, 1))

cam = figure_export.create(bpy.context, target)
scene.camera = cam
cam.data.ortho_scale = 32
cam.data.frelled_image.width = cam.data.frelled_image.height = 256
scene.frelled_figures.preset = 'PRINT'
black.sync(scene)
check('Print enables an unselectable black backing by default',
      len(black.objects(scene)) == 1 and not black.objects(scene)[0].hide_render and black.objects(scene)[0].hide_select)
backing = black.objects(scene)[0]
check('Backing is shadeless black', tuple(next(n for n in backing.data.materials[0].node_tree.nodes
      if n.type == 'EMISSION').inputs['Color'].default_value) == (0, 0, 0, 1))

def fits_outline():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    points = black.vertices(cam, target, dg)
    inverse = cam.matrix_world.normalized().inverted()
    local = [inverse @ point for point in figure_export.corners(target)]
    expected = [world_to_camera_view(scene, cam, v) for v in figure_export.corners(target)]
    actual = [world_to_camera_view(scene, cam, cam.matrix_world.normalized() @ Vector(v)) for v in points]
    def extent(values):
        return [min(v.x for v in values), max(v.x for v in values),
                min(v.y for v in values), max(v.y for v in values)]
    return np.allclose(extent(expected), extent(actual), atol=1e-5) and all(
        z < min(v.z for v in local) for x,y,z in points)

for kind, altitude, azimuth in [('ORTHO', 0, 0), ('ORTHO', 25, 37), ('PERSP', 25, 37)]:
    cam.data.type = kind
    cam.data.frelled_animation.altitude = altitude
    cam.data.frelled_animation.azimuth = azimuth
    bpy.context.view_layer.update()
    black.sync(scene)
    check(f'{kind} at {altitude}/{azimuth} fits region silhouette behind all corners', fits_outline())
cam.data.frelled_image.enable_blackground = False
check('Checkbox disables backing immediately', backing.hide_render)
scene.frelled_figures.preset = 'SCREEN'
scene.frelled_figures.preset = 'PRINT'
check('User Print override survives preset switching', backing.hide_render and not cam.data.frelled_image.enable_blackground)
cam.data.frelled_image.enable_blackground = True
scene.frelled_figures.preset = 'SCREEN'
check('Screen suppresses backing even with Print checkbox enabled', backing.hide_render)
scene.frelled_figures.preset = 'PRINT'

# Render a translucent red data proxy inside the region. Black must be behind
# the data, with white outside the region. This tests real Eevee compositing.
cam.data.type = 'ORTHO'
cam.data.frelled_animation.altitude = cam.data.frelled_animation.azimuth = 0
bpy.context.view_layer.update()
cam.data.ortho_scale = 32
figure_export.dimensions(scene, cam)
for c in [axes.collection(scene), coll]:
    c.hide_render = True
regions.collection(scene).hide_render = True
regions.display(target, 'WIRE')
mesh = bpy.data.meshes.new('Translucent data proxy')
mesh.from_pydata([(-5,0,-3),(5,0,-3),(5,0,3),(-5,0,3)], [], [(0,1,2,3)])
data = bpy.data.objects.new(mesh.name, mesh)
scene.collection.objects.link(data)
data.location = target.location
mat = bpy.data.materials.new(mesh.name)
mat.use_nodes = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
nodes.clear()
emission, transparent = nodes.new('ShaderNodeEmission'), nodes.new('ShaderNodeBsdfTransparent')
emission.inputs['Color'].default_value = (1,0,0,1)
mix, output = nodes.new('ShaderNodeMixShader'), nodes.new('ShaderNodeOutputMaterial')
mix.inputs[0].default_value = .5
links.new(transparent.outputs[0], mix.inputs[1])
links.new(emission.outputs[0], mix.inputs[2])
links.new(mix.outputs[0], output.inputs['Surface'])
mesh.materials.append(mat)
scene.render.engine = 'CYCLES' if '--cycles' in sys.argv else 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'

def render(name):
    scene.render.filepath = str(OUT/(name+'.png'))
    with black.capture(scene, cam):
        bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(scene.render.filepath).convert('RGB'))

image = render('print-blackground')
check('Rendered region has black behind data and white outside',
      image[128, 190].max() < 5 and image[128, 245].min() > 245)
check('Translucent data remains visible over black', image[128,128,0] > 100 and image[128,128,1:].max() < 5)
cam.data.frelled_image.enable_blackground = False
plain = render('print-no-blackground')
check('Unchecked option restores white within region and behind translucent data',
      plain[128,190].min() > 245 and plain[128,128,1:].min() > 100)

cam.data.frelled_image.enable_blackground = True
project_folder.set_directory(scene, str(OUT/'Project'))
saved = OUT/'Project/minor.blend'
assert saving.save_project(str(saved)) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
scene = bpy.context.scene
cam = scene.camera
black.sync(scene)
check('Backing and checkbox survive save/reopen', cam.data.frelled_image.enable_blackground and
      len(black.objects(scene)) == 1 and not black.objects(scene)[0].hide_render)
target = cam.get('frelled_camera_region')
figure_export.remove_owner(target)
check('Clear camera removes owned backing and mesh', not black.objects(scene) and not figure_export.cameras(scene))
viewer.unregister()
check('Viewer unregisters after new feature lifecycle', not hasattr(bpy.types.Camera, 'frelled_image'))
(OUT/'checks.json').write_text(json.dumps({'passed':len(checks), 'checks':checks}, indent=2)+'\n')
print(f'RESULT: {len(checks)} passed', flush=True)
