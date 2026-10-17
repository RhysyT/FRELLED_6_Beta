"""Session-only UI setup and orbit polling; saved user preferences are untouched."""
import json
from pathlib import Path
import bpy
from bpy.app.handlers import persistent
from mathutils import Vector
from . import geometry, jobs, modes, progress, gpu_preparation, spectral


def configure_render_defaults(scene):
    """Rhys's accepted viewer defaults; used for new/updated development files."""
    scene.eevee.use_taa_reprojection = False
    scene.eevee.taa_samples = 0
    scene.eevee.taa_render_samples = 1
    scene.eevee.use_shadows = False
    scene.render.anisotropic_filter = 'FILTER_0'


def frame_cube(scene, shape, first_import=False):
    for window in bpy.context.window_manager.windows:
        if window.scene != scene:
            continue
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_location = (0,0,0)
                region.view_distance = spectral.extent(shape, scene.frelled.spectral_stretch)*1.75
                if first_import:
                    area.spaces.active.shading.type = 'MATERIAL'


def configure_view(area):
    space = area.spaces.active
    space.show_region_toolbar = False
    space.show_region_tool_header = False
    space.show_region_header = False
    space.show_region_ui = True
    space.show_gizmo = False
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


_live_ranges = {}
_view_states = {}


def request_appearance(scene):
    if modes.updating:
        return
    if bpy.app.background:
        geometry.set_appearance(scene)
    else:
        _live_ranges.pop(scene.as_pointer(), None)


def appearance_signature(scene):
    p = scene.frelled
    return (scene.get('frelled_dataset'), modes.current(scene),
            *(p.get(k) for k in ('live_low', 'live_high', 'colour_low', 'colour_high')),
            p.scheme, tuple(p.base_colour), p.opacity, p.clip_alpha, p.brightness, p.contrast,
            p.affect_transparency, p.log_scale, p.independent_colours, p.colour_log,
            p.velocity_enabled, p.velocity_scheme)


def tick():
    if gpu_preparation.drawing or bpy.app.is_job_running('RENDER'):
        return .05
    jobs.poll_job()
    modes.poll()
    for window in bpy.context.window_manager.windows:
        scene = window.scene
        if not scene.get('frelled_viewer'):
            continue
        signature = appearance_signature(scene)
        changed = _live_ranges.get(scene.as_pointer()) != signature
        if changed:
            geometry.set_appearance(scene)
            _live_ranges[scene.as_pointer()] = appearance_signature(scene)
        areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
        if areas and scene.get('frelled_dataset'):
            area = max(areas, key=lambda a:a.width*a.height)
            rotation = area.spaces.active.region_3d.view_rotation
            view_state = (scene.get('frelled_dataset'), modes.current(scene), tuple(rotation), scene.frelled.show_fits)
            if _view_states.get(scene.as_pointer()) != view_state:
                direction = rotation @ Vector((0,0,1))
                projection = geometry.choose_projection(direction, scene.get('frelled_projection'),
                    modes.manifest(scene)['projections'])
                modes.project(scene, projection, direction[geometry.AXES[projection]] < 0)
                _view_states[scene.as_pointer()] = view_state
            elif scene.get('frelled_slice_error'):
                # Retain recovery when a missing 2D image is restored while stationary.
                modes.sync_slice(scene)
        # Blender redraws on interaction; request redraw only for actual changes.
        if changed or jobs.active or modes.active_build:
            for area in areas:
                area.tag_redraw()
    return .05


def setup():
    for window in bpy.context.window_manager.windows:
        if window.scene.get('frelled_viewer'):
            # Session preference: keep textures allocated without saving userpref.
            bpy.context.preferences.system.texture_time_out = 0
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    with bpy.context.temp_override(window=window):
                        configure_view(area)
                elif area.type == 'DOPESHEET_EDITOR' and area.ui_type == 'TIMELINE':
                    area.spaces.active.show_region_channels = False
            scene = window.scene
            if scene.get('frelled_manifest'):
                manifest = json.loads(scene['frelled_manifest'])
                missing = [p for paths in manifest['projections'].values() for p in paths if not Path(p).is_file()]
                progress.status(scene, 'Cached images missing' if missing else 'Loaded ' + Path(manifest['source']).name)
                for path in missing:
                    progress.console('Missing image: ' + path)
                modes.reopen(scene)
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=.15)


@persistent
def before_load(_):
    modes.cancel()
    jobs.cancel_job()
    modes.clear()
    _live_ranges.clear()
    _view_states.clear()
    progress._last_details.clear()


@persistent
def after_load(_):
    if bpy.app.background:
        for scene in bpy.data.scenes:
            if scene.get('frelled_viewer'):
                modes.reopen(scene)
    if not bpy.app.background:
        bpy.app.timers.register(setup, first_interval=.5)
