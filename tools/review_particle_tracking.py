"""Isolated viewport readback, interaction, undo and compact-panel evidence."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_tracking as tracking, runtime
from viewer import camera_animation as animation, figure_export, regions

OUT = work_paths.directory('Viewport')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
scene.frelled['spectral_stretch'] = 1.
region_object = regions.create(bpy.context, 'Tracking_001', 'CUBOID',
                               (120, 10, 60), np.diag((80., 80., 80.)))
region_object.select_set(True)
regions.display(region_object, 'WIRE')
bpy.context.view_layer.objects.active = region_object
cam = figure_export.create(bpy.context, region_object)
cam.data.frelled_animation.distance = 150
cam.data.frelled_animation.altitude = 30
cam.data.frelled_animation.azimuth = 25
rng = np.random.default_rng(74)
xyz = np.vstack((rng.normal(size=(1000, 3)) * (15, 9, 5) + (120, 60, 10),
                 np.full((100, 3), 1e5)))
source = OUT / 'halo.txt'
shift = np.array((10000, -5000, 20000))
np.savetxt(source, np.vstack((xyz, xyz + shift)))
bpy.ops.frelled.particle_add()
component = particles.active(scene)
component.name = 'Moving halo'
component['particles_per_frame'] = len(xyz)
component.filepath = str(source)
component.size = .8
component.colour = (.1, .65, 1.)
scene.frame_set(1)
runtime.setup()
checks = []
state = {'step': 0}
playback_errors = []


def check(label, value):
    assert value, label
    checks.append(label)


def projected_fraction(space, region):
    rows = xyz if scene.frame_current == 1 else xyz + shift
    visible = 0
    for point in rows[:, [0, 2, 1]]:
        projected = location_3d_to_region_2d(region, space.region_3d, Vector(point))
        visible += bool(projected is not None and 0 <= projected.x <= region.width
                        and 0 <= projected.y <= region.height)
    return visible / len(rows)


def centered(space, region):
    ob = tracking.tracker(particles.active(scene))
    xy = location_3d_to_region_2d(region, space.region_3d, ob.location)
    return xy is not None and abs(xy.x - region.width / 2) < 2 and abs(xy.y - region.height / 2) < 2


def playback_readback():
    if state['step'] != 8 or bpy.context.region_data is None:
        return
    component = particles.active(bpy.context.scene)
    ob = tracking.tracker(component)
    region = bpy.context.region
    xy = location_3d_to_region_2d(region, bpy.context.region_data, ob.location)
    playback_errors.append(float((xy - Vector((region.width / 2, region.height / 2))).length) if xy else 1e9)


def tick():
    global scene, cam
    try:
        scene = bpy.context.scene
        cam = figure_export.cameras(scene)[0]
        step = state['step']
        window = next(w for w in bpy.context.window_manager.windows if w.scene == scene)
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        space = area.spaces.active
        with bpy.context.temp_override(window=window, area=area, region=region):
            component = particles.active(scene)
            if step == 0:
                space.region_3d.view_perspective = 'PERSP'
                space.region_3d.view_rotation = Euler((1.1, 0, .4)).to_quaternion()
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
            elif step == 1:
                component.track = True
            elif step == 2:
                check('Hidden tracking empty projects at viewport centre', centered(space, region))
                fraction = projected_fraction(space, region)
                check('Initial perspective view encloses at least 90 percent', fraction >= .9)
                state['perspective_fraction'] = fraction
                bpy.ops.screen.screenshot(filepath=str(OUT / 'track-control.png'))
                previous = space.region_3d.view_rotation.copy()
                bpy.ops.view3d.view_orbit(type='ORBITRIGHT', angle=.25)
                check('Orbit operator remains available while tracking', space.region_3d.view_rotation != previous)
                distance = space.region_3d.view_distance
                bpy.ops.view3d.zoom(delta=1)
                check('Zoom operator remains available while tracking', space.region_3d.view_distance != distance)
                state['distance'] = space.region_3d.view_distance
                state['rotation'] = space.region_3d.view_rotation.copy()
                scene.frame_set(2)
            elif step == 3:
                check('Moved component remains centred after real viewport redraw', centered(space, region))
                check('Frame update preserves user orbit and zoom', space.region_3d.view_rotation == state['rotation'] and
                      space.region_3d.view_distance == state['distance'])
                bpy.ops.screen.screenshot(filepath=str(OUT / 'tracked-frame2.png'))
                component.track = False
                space.region_3d.view_perspective = 'ORTHO'
                component.track = True
            elif step == 4:
                check('Orthographic tracking remains centred', centered(space, region))
                fraction = projected_fraction(space, region)
                check('Initial orthographic view encloses at least 90 percent', fraction >= .9)
                state['orthographic_fraction'] = fraction
                # Isolate the existing camera panel for a readable screenshot.
                from viewer import figures, region_annotations, region_figures
                for cls in (figures.FRELLED_PT_figures, region_annotations.FRELLED_PT_annotations,
                            region_figures.FRELLED_PT_region_figures, figure_export.FRELLED_PT_figure_image):
                    bpy.utils.unregister_class(cls)
                cls = animation.FRELLED_PT_camera_animation
                bpy.utils.unregister_class(cls)
                cls.bl_options = set()
                bpy.utils.register_class(cls)
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
            elif step == 5:
                check('Camera target editing is disabled during tracking', tracking.camera_component(cam) == component)
                bpy.ops.screen.screenshot(filepath=str(OUT / 'camera-target-disabled.png'))
                component.track = False
                bpy.ops.ed.undo_push(message='Tracking off')
                component.track = True
                bpy.ops.ed.undo_push(message='Tracking on')
                bpy.ops.ed.undo()
            elif step == 6:
                component = particles.active(scene)
                check('Undo restores disabled tracking and removes tracker', not component.track and tracking.tracker(component) is None)
                bpy.ops.ed.redo()
            elif step == 7:
                component = particles.active(scene)
                check('Redo restores tracking without duplicate empties', component.track and
                      sum(ob.get(tracking.TAG) == component.uid for ob in scene.objects) == 1)
                check('Redo restores the current target position', centered(space, region))
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                scene.frame_set(1)
                bpy.ops.screen.animation_play()
            elif step == 8:
                bpy.ops.screen.animation_cancel(restore_frame=False)
                state['playback_frame'] = scene.frame_current
            elif step == 9:
                check('Timeline playback keeps the component centred on rendered frames', playback_errors and max(playback_errors) < 2)
                check('Viewport remains centred after playback stops', centered(space, region))
                state['playback_max_pixel_error'] = max(playback_errors)
                state['playback_draws'] = len(playback_errors)
                payload = {k: v for k, v in state.items() if k not in ('rotation', 'step')}
                payload.update(passed=len(checks), checks=checks)
                (OUT / 'checks.json').write_text(json.dumps(payload, indent=2))
                print(f'Particle tracking viewport: {len(checks)} checks passed', flush=True)
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for a in window.screen.areas:
            a.tag_redraw()
        return 1.5
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.types.SpaceView3D.draw_handler_add(playback_readback, (), 'WINDOW', 'POST_VIEW')
bpy.app.timers.register(tick, first_interval=3.)
