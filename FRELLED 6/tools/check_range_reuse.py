"""M33 and small synthetic range comparisons; no FPS measurement or other cube."""
from pathlib import Path
import json
import sys
import numpy as np
import bpy
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/colour-2d/ranges'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import geometry, transfer
from viewer.fits_data import select_cube, scale_cube
viewer.register()
scene = bpy.context.scene
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
cube, _ = select_cube(ROOT.parent / 'FRELLED_v5.0.2_reference/M33.fits')
cases = [('linear', .001, 1., .01, .1, False),
         ('positive-log', .001, 1., .01, .1, True),
         ('negative-log', -.1, 1., -.01, .1, True),
         ('narrow-linear', .001, 1., .05, .0501, False)]
report = {}
cam = bpy.data.cameras.new('Comparison camera')
ob = bpy.data.objects.new('Comparison camera', cam)
scene.collection.objects.link(ob)
ob.location = (0, 0, 2)
cam.type = 'ORTHO'; cam.ortho_scale = 3
scene.camera = ob
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 1
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.resolution_x = 300; scene.render.resolution_y = 270
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
scene.frelled.opacity = .2
scene.frelled.brightness = 0; scene.frelled.contrast = 1
panels = []

for name, a, b, low, high, log in cases:
    settings = dict(low=a, high=b, log=log)
    broad = scale_cube(cube[39:42], a, b, log)
    direct = scale_cube(cube[39:42], low, high, log)
    lo, hi = transfer.coordinates(settings, low, high)
    live = np.clip((broad.astype(float)/65535-lo)/(hi-lo), 0, 1)
    error = np.abs(live - direct.astype(float)/65535)
    grid = np.linspace(a, b, 100001).reshape(1, 1, -1)
    grid_live = np.clip((scale_cube(grid,a,b,log).astype(float)/65535-lo)/(hi-lo),0,1)
    grid_direct = scale_cube(grid,low,high,log).astype(float)/65535
    report[name] = dict(m33_max=float(error.max()), m33_mean=float(error.mean()),
                        synthetic_max=float(np.abs(grid_live-grid_direct).max()),
                        available_levels=65535*(hi-lo))
    # Non-neutral controls can revive values below live low, because the mask
    # remains anchored to the export's encoded zero. Document, do not change it.
    live_alpha = np.clip(live+.2,0,1)*(broad>0)
    direct_alpha = np.clip(direct.astype(float)/65535+.2,0,1)*(direct>0)
    report[name]['brightness_alpha_max'] = float(np.abs(live_alpha-direct_alpha).max())
    for mode in ('opaque', 'stack'):
        row = []
        for kind, encoded in [('fresh', direct), ('live', broad)]:
            token = name + mode + kind
            scene['frelled_dataset'] = token
            s = settings if kind == 'live' else dict(low=low,high=high,log=log)
            scene['frelled_manifest'] = json.dumps(dict(settings=s))
            geometry.reset_live_range(scene)
            scene.frelled['live_low'] = low; scene.frelled['live_high'] = high
            group = geometry.appearance_group(token, scene.frelled)
            geometry.set_appearance(scene)
            if mode == 'opaque':
                # Baseline-only proof: bypass the transparent mix in the OLD
                # graph without changing the authoritative implementation.
                emission = next(n for n in group.nodes if n.bl_idname == 'ShaderNodeEmission')
                output = next(n for n in group.nodes if n.bl_idname == 'NodeGroupOutput')
                group.links.new(emission.outputs[0], output.inputs['Shader'])
            for z in (range(3) if mode == 'stack' else [1]):
                path = OUT / f'{name}-{kind}-{z}.png'
                Image.fromarray(np.flipud(encoded[z]).copy()).save(path)
                mat = geometry.material(str(path), token, group, z)
                bpy.ops.mesh.primitive_plane_add(size=2, location=(0,0,z*.01))
                plane = geometry.owned(bpy.context.object, token)
                geometry.owned(plane.data, token)
                plane.scale = (1.5, 1.35, 1)
                plane.data.materials.append(mat)
            rendered = OUT / f'{name}-{mode}-{kind}.png'
            scene.render.filepath = str(rendered)
            bpy.ops.render.render(write_still=True)
            row.append(Image.open(rendered).convert('RGBA'))
            geometry.dispose_dataset(token)
        arr0, arr1 = [np.asarray(i).astype(float) for i in row]
        report[name][mode+'_rgba8_max'] = float(np.abs(arr0-arr1).max())
        report[name][mode+'_rgba8_mean'] = float(np.abs(arr0-arr1).mean())
        panel = Image.new('RGB',(600,296),'#202020')
        draw = ImageDraw.Draw(panel)
        draw.text((8,6),name+' / '+mode+' : fresh export | live range',fill='white')
        for i, im in enumerate(row):
            panel.paste(im,(300*i,26),im)
        panels.append(panel)
sheet = Image.new('RGB',(1200,296*4),'#202020')
for i,panel in enumerate(panels):
    sheet.paste(panel,((i%2)*600,(i//2)*296))
sheet.save(OUT/'comparison.png')
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('RANGE_COMPARISONS',json.dumps(report),flush=True)
