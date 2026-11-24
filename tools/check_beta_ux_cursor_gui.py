"""Measure native cursor clicks and exact unprojection at cube-sized scales."""
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

import bpy
import numpy as np
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Euler, Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import runtime, work_paths, interactions, navigation, modes, geometry

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/cursor')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT.parent/'resources/config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
runpy.run_path(str(REPO/'FRELLED 6/viewer/launch_keymap.py'))
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
main = bpy.context.window
area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
view = area.spaces.active.region_3d
report = {'measurements': [], 'checks': {}}
cases = [(scale, projection, near) for scale in (100., 500., 1500.)
         for projection in ('PERSP', 'ORTHO') for near in (.001, .1)]
phase = 0
case = 0
click = None


def exact_location(coord, depth):
    # Solve the two projection equations plus constant view-space depth in
    # float64, avoiding subtraction of two nearly equal world-space points.
    view_matrix = np.asarray(view.view_matrix, dtype=np.float64)
    matrix = np.asarray(view.perspective_matrix, dtype=np.float64)
    ndc = np.array((2*coord[0]/region.width-1, 2*coord[1]/region.height-1))
    rows = [matrix[i]-ndc[i]*matrix[3] for i in range(2)]
    z = float((view_matrix @ np.array((*depth, 1.)))[2])
    coefficients = np.array([rows[0][:3], rows[1][:3], view_matrix[2,:3]])
    rhs = np.array([-rows[0][3], -rows[1][3], z-view_matrix[2,3]])
    return np.linalg.solve(coefficients, rhs)


def run():
    global phase, case, click
    try:
        with bpy.context.temp_override(window=main, area=area, region=region):
            if case >= len(cases):
                report['checks']['surface_projection_disabled'] = not bpy.context.preferences.edit.use_mouse_depth_cursor
                report['checks']['cursor_on_clicked_pixel'] = all(m['click_error_pixels'] < .1 for m in report['measurements'])
                ordinary = bpy.data.scenes.new('Ordinary cursor scope')
                main.scene = ordinary
                report['checks']['ordinary_scene_uses_native_cursor'] = not interactions.FRELLED_OT_place_cursor.poll(bpy.context)
                main.scene = scene
                viewer.unregister()
                report['checks']['cursor_keymaps_removed'] = not interactions._cursor_keymaps
                report['checks']['clip_ui_cache_removed'] = not viewer.ui._clip_alpha_ui
                report['passed'] = all(report['checks'].values())
                (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
                print('CURSOR_ERRORS', [round(m['click_error_pixels'], 5) for m in report['measurements']], report['checks'], flush=True)
                bpy.ops.wm.quit_blender()
                return None
            scale, projection, near = cases[case]
            if phase == 0:
                for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
                area.spaces.active.shading.type = 'SOLID'
                area.spaces.active.clip_start = near
                area.spaces.active.clip_end = 10000
                view.view_rotation = Euler((1.05, .32, .5)).to_quaternion()
                view.view_location = Vector((scale*.5, scale*.3, scale*.5))
                view.view_distance = scale*1.75
                view.view_perspective = projection
                scene.cursor.location = view.view_location
                click = (int(region.width*.63), int(region.height*.62))
                area.tag_redraw()
            elif phase in (1, 3):
                if phase == 3:
                    click = (int(region.width*.42), int(region.height*.35))
                elif projection == 'PERSP':
                    saved_cursor = scene.cursor.location.copy()
                    saved_frame = scene.frame_current
                    token = 'cursor-slice-fixture'
                    modes._manifests[token] = dict(shape=[100,100,100],
                        indices={p:[0,10,20] for p in ('XY','XZ','ZY')})
                    scene['frelled_dataset'] = token
                    scene['frelled_mode'] = '2D'
                    scene.frame_current = 2
                    try:
                        for projection_name in ('XY','XZ','ZY'):
                            scene['frelled_projection'] = projection_name
                            point = navigation.clicked_location(bpy.context, click)
                            axis = geometry.AXES[projection_name]
                            projected = location_3d_to_region_2d(region, view, point)
                            report['checks'][f'slice_{scale}_{near}_{projection_name}'] = (
                                abs(point[axis]-10.) < 1e-4 and (projected-Vector(click)).length < .1)
                    finally:
                        scene.pop('frelled_dataset', None)
                        scene['frelled_mode'] = '3D'
                        scene['frelled_projection'] = 'XY'
                        scene.frame_current = saved_frame
                        scene.cursor.location = saved_cursor
                        modes.forget(token)
                report['exact'] = exact_location(click, scene.cursor.location)
                for kind, value in (('MOUSEMOVE', 'NOTHING'), ('LEFTMOUSE', 'PRESS'), ('LEFTMOUSE', 'RELEASE')):
                    main.event_simulate(type=kind, value=value, x=region.x+click[0], y=region.y+click[1])
            elif phase in (2, 4):
                projected = location_3d_to_region_2d(region, view, scene.cursor.location)
                error = (projected-Vector(click)).length
                exact = Vector(report.pop('exact'))
                projected_exact = location_3d_to_region_2d(region, view, exact)
                report['measurements'].append(dict(scale=scale, projection=projection, near=near,
                    click_error_pixels=error, exact_error_pixels=(projected_exact-Vector(click)).length,
                    actual=list(scene.cursor.location), exact=list(exact)))
                if phase == 4:
                    case += 1
                    phase = -1
            phase += 1
            return .15
    except Exception:
        report.pop('exact', None)
        report['failure'] = traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['failure'], flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run, first_interval=2.)
