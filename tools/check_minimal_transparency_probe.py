"""Audit the saved diagnostic and review its actual Eevee/window output."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--gui', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
folder = Path(bpy.data.filepath).parent
output = folder / 'checks'
output.mkdir(exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
expected = {f'{v}_{p}_{n:03d}_planes': (v, p, n)
            for v in ('A', 'B') for p, n in (('XY', 80), ('XZ', 270), ('ZY', 300))}
assert set(bpy.data.scenes.keys()) == set(expected)
assert not bpy.data.images and not bpy.data.texts
assert not bpy.utils.blend_paths(absolute=True)
assert not any(k == 'viewer' or k.startswith('bl_ext.frelled_local.frelled') for k in sys.modules)
records = []
for name, (variant, projection, count) in expected.items():
    scene = bpy.data.scenes[name]
    assert not scene.get('frelled_viewer')
    meshes = [o for o in scene.objects if o.type == 'MESH']
    assert len(meshes) == 1
    ob, = meshes
    mesh = ob.data
    assert len(mesh.polygons) == count and len(mesh.vertices) == count * 4
    assert all(len(p.vertices) == 4 for p in mesh.polygons)
    assert len(mesh.materials) == (count if variant == 'A' else 1)
    assert all(p.material_index == (p.index if variant == 'A' else 0) for p in mesh.polygons)
    assert scene.render.engine == 'BLENDER_EEVEE'
    assert not scene.eevee.use_shadows and scene.eevee.taa_samples == 0
    assert tuple(scene.cursor.location) == (0, 0, 0)
    # Check actual saved coordinates along each plane's normal against M33's grid.
    normal, step, half_span = {'XY': (1, 3.75, 150), 'XZ': (2, 1, 135), 'ZY': (0, 1, 150)}[projection]
    for poly in mesh.polygons:
        positions = [mesh.vertices[i].co[normal] for i in poly.vertices]
        assert all(abs(value - (poly.index * step - half_span)) < 1e-5 for value in positions)
    for mat in mesh.materials:
        assert mat.surface_render_method == 'BLENDED' and mat.use_transparency_overlap
        assert not mat.use_transparent_shadow and not mat.use_backface_culling
        assert sorted(n.bl_idname for n in mat.node_tree.nodes) == sorted([
            'ShaderNodeBsdfTransparent', 'ShaderNodeEmission', 'ShaderNodeMixShader', 'ShaderNodeOutputMaterial'])
        mix = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeMixShader')
        assert abs(mix.inputs[0].default_value - 0.02) < 1e-6
    records.append({'scene': name, 'planes': count, 'materials': len(mesh.materials), 'passed': True})
report = {'passed': True, 'scenes': records, 'images': len(bpy.data.images),
          'texts': len(bpy.data.texts), 'external_paths': bpy.utils.blend_paths(absolute=True),
          'blender': bpy.app.version_string}
if not args.gui:
    for name in ('A_XY_080_planes', 'B_XY_080_planes', 'A_ZY_300_planes', 'B_ZY_300_planes'):
        scene = bpy.data.scenes[name]
        scene.render.filepath = str(output / (name + '.png'))
        bpy.ops.render.render(write_still=True, scene=name)
    # First-run/splash preparation is saved only to the asserted isolated profile.
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
    (output / 'audit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('MINIMAL_TRANSPARENCY_AUDIT_PASS ' + json.dumps({'scenes': len(records), 'rendered_checks': 4}), flush=True)
else:
    import gpu
    started = time.monotonic()

    def finish():
        try:
            window = bpy.context.window
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            assert area.spaces.active.shading.type == 'MATERIAL'
            assert window.scene.name == 'A_XY_080_planes'
            with bpy.context.temp_override(window=window, area=area):
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
            if time.monotonic() - started < 12:
                return 0.5
            bpy.ops.screen.screenshot(filepath=str(output / 'viewer.png'))
            report['gpu'] = {'renderer': gpu.platform.renderer_get(),
                             'vendor': gpu.platform.vendor_get(), 'version': gpu.platform.version_get(),
                             'backend': gpu.platform.backend_type_get()}
            report['active_scene'] = window.scene.name
            (output / 'gui.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            print('MINIMAL_TRANSPARENCY_GUI_PASS', flush=True)
        except Exception:
            import traceback
            traceback.print_exc()
            (output / 'gui-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None

    bpy.app.timers.register(finish, first_interval=2)
