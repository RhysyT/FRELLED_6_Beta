"""Render six axis views and compare to CPU alpha compositing of packed PNGs."""
import bpy
import json
import time
from pathlib import Path
import numpy as np
from PIL import Image
from mathutils import Vector

root = Path(__file__).resolve().parent.parent
out = root/'feasibility/m33_materials'
views = out/'review'
views.mkdir(exist_ok=True)
scene = bpy.context.scene
assert len(bpy.data.images) == 650
assert all(i.packed_file for i in bpy.data.images)
assert all(m.surface_render_method == 'BLENDED' for m in bpy.data.materials)
assert all(m.use_transparency_overlap and not m.use_backface_culling for m in bpy.data.materials)
scene.eevee.taa_render_samples = 1
scene.render.filter_size = 0.01
results = []
for projection, axis, count, shape in [('XY',2,80,(270,300)),('XZ',1,270,(80,300)),('ZY',0,300,(80,270))]:
    stack = np.stack([np.flipud(np.asarray(Image.open(out/'textures16'/'{}_{:03d}.png'.format(projection,i)))).astype(np.float64)/65535 for i in range(count)])
    for sign in (1,-1):
        for coll in bpy.data.collections:
            if coll.name.startswith('M33_'):
                coll.hide_render = coll.name != 'M33_'+projection
                coll.hide_viewport = coll.hide_render
        direction = Vector((0,0,0))
        direction[axis] = sign*6
        scene.camera.location = direction
        scene.camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
        height,width = shape
        scene.camera.data.ortho_scale = width*0.01
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        filename = views/'{}_{}.png'.format(projection,'positive' if sign>0 else 'negative')
        scene.render.filepath = str(filename)
        started = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        actual = np.asarray(Image.open(filename)).astype(np.float64)[:,:,:3]/255
        # Back to front over a black background, emission=s and alpha=s.
        expected = np.zeros(shape)
        for s in (stack if sign>0 else stack[::-1]):
            expected = s*s + expected*(1-s)
        right = scene.camera.rotation_euler.to_quaternion() @ Vector((1,0,0))
        up = scene.camera.rotation_euler.to_quaternion() @ Vector((0,1,0))
        u_axis,v_axis = {'XY':(0,1),'XZ':(0,2),'ZY':(1,2)}[projection]
        if right[u_axis] < 0:
            expected = np.fliplr(expected)
        if up[v_axis] > 0:
            expected = np.flipud(expected)
        expected = np.where(expected<=0.0031308,12.92*expected,1.055*np.power(expected,1/2.4)-0.055)
        error = np.abs(actual[:,:,0]-expected)
        record = dict(view=filename.name, seconds=time.perf_counter()-started,
                      mean_srgb_error=float(error.mean()), p99_srgb_error=float(np.percentile(error,99)),
                      max_srgb_error=float(error.max()), nonblack_pixels=int(np.count_nonzero(actual[:,:,0]>0)),
                      interpretation='Comparison includes raster sampling and display quantization; not exact image identity.')
        results.append(record)
        print('VIEW_CHECK', json.dumps(record),flush=True)

# A larger oblique preview for the user. This does not overwrite the saved blend.
scene.eevee.taa_render_samples = 64
scene.render.filter_size = 1.5
for coll in bpy.data.collections:
    if coll.name.startswith('M33_'):
        coll.hide_render = coll.name != 'M33_XY'
        coll.hide_viewport = coll.hide_render
scene.camera.location = (3.2,-4.5,6)
scene.camera.rotation_euler = (-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.ortho_scale = 4.2
scene.render.resolution_x = scene.render.resolution_y = 720
scene.render.filepath = str(views/'M33_oblique.png')
bpy.ops.render.render(write_still=True)
(out/'render-checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print('ALL_VIEWS_RENDERED', flush=True)
