"""Small Eevee render of flux contours and their level colour bar."""
from pathlib import Path
import math
import sys

import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/flux-contours'
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import flux_contours, regions

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
yy, xx = np.mgrid[:16, :16]
plane = np.exp(-((xx-7.5)**2+(yy-7.5)**2)/24)
cube = np.stack([plane]*4)
path = OUT/'review.fits'
fits.writeto(path, cube, overwrite=True)
scene.frelled_analysis.filepath = str(path)
owner = regions.create(bpy.context, 'Contour_review_001', 'CUBOID',
                       (8, 2, 8), np.diag((16, 4, 16)))
props = scene.frelled_mapping.flux_contours
props.scaling = 'NORMALISED'; props.minimum = .2; props.maximum = .8; props.step = .2
props.palette = 'jet'; props.colour_by = 'LEVEL'; props.thickness = .12
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
owner.hide_viewport = owner.hide_render = True
owner.visible_camera = False
camera_data = bpy.data.cameras.new('Contour review camera')
camera = bpy.data.objects.new('Contour review camera', camera_data)
scene.collection.objects.link(camera)
camera.location = (10, -8, 8); camera.rotation_euler = (math.pi/2, 0, 0)
camera_data.type = 'ORTHO'; camera_data.ortho_scale = 24
scene.camera = camera
scene.render.engine = 'BLENDER_EEVEE'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.film_transparent = False
scene.world.color = (.08, .08, .08)
scene.render.resolution_x = 640; scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(OUT/'level-review.png')
bpy.ops.render.render(write_still=True)
props.colour_by = 'SPECTRAL'
flux_contours.apply(flux_contours.objects(scene, 'FLUX_CONTOURS')[0], props)
scene.render.filepath = str(OUT/'spectral-review.png')
bpy.ops.render.render(write_still=True)
owner.hide_viewport = owner.hide_render = False
owner.select_set(True); bpy.context.view_layer.objects.active = owner
props.colour_by = 'LEVEL'; props.spacing = 'MULTIPLY'
props.minimum = .1; props.maximum = .8; props.factor = 2.
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
owner.hide_viewport = owner.hide_render = True
scene.render.filepath = str(OUT/'multiply-review.png')
bpy.ops.render.render(write_still=True)
offset_path = OUT/'offset-review.fits'
fits.writeto(offset_path, cube+5, overwrite=True)
owner.hide_viewport = owner.hide_render = False
owner.select_set(True); bpy.context.view_layer.objects.active = owner
scene.frelled_analysis.filepath = str(offset_path)
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
owner.hide_viewport = owner.hide_render = True
scene.render.filepath = str(OUT/'normalised-multiply-review.png')
bpy.ops.render.render(write_still=True)
owner.hide_viewport = owner.hide_render = False
owner.select_set(True); bpy.context.view_layer.objects.active = owner
props.colour_by = 'SPECTRAL'; props.colour_range = 'GLOBAL'
second = regions.create(bpy.context, 'Contour_review_002', 'CUBOID',
                        (5, 1, 5), np.diag((8, 2, 8)))
second.select_set(True); bpy.context.view_layer.objects.active = second
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
owner.hide_viewport = owner.hide_render = True
second.hide_viewport = second.hide_render = True
owner.visible_camera = second.visible_camera = False
scene.render.filepath = str(OUT/'shared-spectral-review.png')
bpy.ops.render.render(write_still=True)
print('FLUX CONTOUR RENDERS WRITTEN')
