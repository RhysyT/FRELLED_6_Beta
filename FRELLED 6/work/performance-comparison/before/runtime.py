"""Session-only UI setup and orbit polling; saved user preferences are untouched."""
import json
from pathlib import Path
import bpy
from bpy.app.handlers import persistent
from mathutils import Vector
from . import geometry, jobs


def frame_cube(scene, shape):
    for window in bpy.context.window_manager.windows:
        if window.scene != scene:
            continue
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_location = (0,0,0)
                region.view_distance = max(shape)*.01*1.75
                area.spaces.active.shading.type = 'MATERIAL'


def configure_view(area):
    space = area.spaces.active
    space.show_region_toolbar = False
    space.show_region_tool_header = False
    space.show_region_header = False
    space.show_region_ui = True
    space.show_gizmo = False
    space.shading.type = 'MATERIAL' if bpy.context.scene.get('frelled_dataset') else 'SOLID'
    space.shading.use_scene_world = space.shading.use_scene_lights = True
    space.shading.background_type = 'VIEWPORT'
    space.shading.background_color = (0,0,0)
    space.shading.studiolight_background_alpha = 1
    overlay = space.overlay
    overlay.show_overlays = overlay.show_outline_selected = True
    overlay.show_floor = overlay.show_axis_x = overlay.show_axis_y = overlay.show_axis_z = False
    overlay.show_cursor = overlay.show_extras = overlay.show_text = False
    space.clip_start = .001
    space.clip_end = 10000
    region = next(r for r in area.regions if r.type == 'UI')
    with bpy.context.temp_override(area=area, region=region):
        if region.alignment != 'LEFT':
            bpy.ops.screen.region_flip()
    try:
        region.active_panel_category = 'FITS Display'
    except (RuntimeError, AttributeError):
        pass  # Region panels need their first draw before selecting the category.


def tick():
    jobs.poll_job()
    for window in bpy.context.window_manager.windows:
        scene = window.scene
        if not scene.get('frelled_viewer'):
            continue
        areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
        if areas and scene.get('frelled_dataset'):
            area = max(areas, key=lambda a:a.width*a.height)
            direction = area.spaces.active.region_3d.view_rotation @ Vector((0,0,1))
            projection = geometry.choose_projection(direction, scene.get('frelled_projection'))
            geometry.apply_projection(scene, projection, direction[geometry.AXES[projection]] < 0)
        for area in areas:
            area.tag_redraw()
    return .15


def setup():
    for window in bpy.context.window_manager.windows:
        if window.scene.get('frelled_viewer'):
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    with bpy.context.temp_override(window=window):
                        configure_view(area)
                elif area.type == 'DOPESHEET_EDITOR' and area.ui_type == 'TIMELINE':
                    area.spaces.active.show_region_channels = False
            scene = window.scene
            if scene.get('frelled_manifest'):
                manifest = json.loads(scene['frelled_manifest'])
                missing = any(not Path(p).is_file() for paths in manifest['projections'].values() for p in paths)
                scene.frelled.status = ('Missing cached images. Reload the FITS file.' if missing
                                        else 'Loaded ' + Path(manifest['source']).name)
                geometry.set_appearance(scene)
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=.15)


@persistent
def before_load(_):
    jobs.cancel_job()


@persistent
def after_load(_):
    if not bpy.app.background:
        bpy.app.timers.register(setup, first_interval=.5)
