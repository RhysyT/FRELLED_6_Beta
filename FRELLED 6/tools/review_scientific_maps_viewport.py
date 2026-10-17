"""Disposable visible Material Preview review for stacked scientific maps."""
from pathlib import Path
import math
import sys

import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/scientific-maps'
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import maps, regions

viewer.register()
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)

header = fits.Header({'BUNIT':'Jy/beam', 'CTYPE3':'VRAD', 'CUNIT3':'m/s',
                      'CRPIX3':1., 'CRVAL3':1000., 'CDELT3':2000.})
spectral = np.arange(1, 5, dtype=float)[:, None, None]
factor = np.array([[1., 2.], [3., np.nan], [0., 4.]])
path = OUT/'viewport-moments.fits'; fits.writeto(path, spectral*factor[None], header, overwrite=True)
scene.frelled.spectral_stretch = 2.; scene.frelled_analysis.filepath = str(path)
owner = regions.create(bpy.context, 'Map_review_001', 'CUBOID', (1,4,1.5), np.diag((2,8,3)))

for key, palette, opacity, bounds in (
        ('FLUX', 'GREY', .65, (-1.253/80.,77.295/80.)),
        ('PEAK', 'jet', .50, (1.,0.))):
    scene.frelled_mapping.product = key
    p = getattr(scene.frelled_mapping, key.lower())
    p.map_scaling = 'NORMALISED'; p.map_minimum, p.map_maximum = bounds
    p.map_image_palette = palette; p.map_display = 'TRANSPARENT'; p.map_opacity = opacity
    maps.generate(bpy.context, key)
    owner.select_set(True); bpy.context.view_layer.objects.active = owner

owner.hide_viewport = owner.hide_render = True
owner.visible_camera = False

# Contrasting opaque plane behind both maps in the Front view.
mesh = bpy.data.meshes.new('Map review backdrop')
mesh.from_pydata([(0,10,0),(2,10,0),(2,10,3),(0,10,3)], [], [(0,1,2,3)])
backdrop = bpy.data.objects.new('Opaque blue backdrop', mesh); scene.collection.objects.link(backdrop)
mat = bpy.data.materials.new('Opaque blue backdrop'); mat.use_nodes = True
surface = next(node for node in mat.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
surface.inputs['Base Color'].default_value = (.02,.08,.3,1)
surface.inputs['Emission Color'].default_value = (.02,.08,.3,1); surface.inputs['Emission Strength'].default_value = 1.
mesh.materials.append(mat)

for ob in scene.objects: ob.select_set(ob.get('frelled_scientific_map', False))
scene.render.engine = 'BLENDER_EEVEE'; scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'viewport-review.blend'))

# A bounded Eevee image provides a durable visual check even in background mode.
camera_data = bpy.data.cameras.new('Map review camera')
camera = bpy.data.objects.new('Map review camera', camera_data); scene.collection.objects.link(camera)
camera.location = (1.5, -4., 1.5); camera.rotation_euler = (math.pi/2, 0, 0)
camera_data.type = 'ORTHO'; camera_data.ortho_scale = 3.3; scene.camera = camera
scene.render.film_transparent = False
scene.render.resolution_x = 768; scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = str(OUT/'viewport-review.png')
owner.visible_camera = False
bpy.ops.render.render(write_still=True)

def arrange():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != 'VIEW_3D': continue
            area.spaces.active.shading.type = 'MATERIAL'
            region = next((region for region in area.regions if region.type == 'WINDOW'), None)
            if region:
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.view3d.view_axis(type='FRONT', align_active=False)
                    bpy.ops.view3d.view_selected(use_all_regions=False)
            area.tag_redraw()
    return None

bpy.app.timers.register(arrange, first_interval=.8)
print('SCIENTIFIC_MAP_VIEWPORT_READY', flush=True)
