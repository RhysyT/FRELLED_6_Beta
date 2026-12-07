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
                region.view_location = spectral.centre(shape, scene.frelled.spectral_stretch)
                region.view_distance = spectral.extent(shape, scene.frelled.spectral_stretch)*1.75
                if first_import:
                    area.spaces.active.shading.type = 'MATERIAL'


def material_view(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D': area.spaces.active.shading.type = 'MATERIAL'


def configure_view(area):
    from . import blender_controls
    space = area.spaces.active
    if not bpy.context.scene.get('frelled_dataset'):
        space.shading.type = 'MATERIAL'
    space.show_region_toolbar = True
    space.show_region_tool_header = blender_controls.standard_tools
    space.show_region_header = blender_controls.standard_tools
    space.show_region_ui = True
    space.show_gizmo = False
    space.shading.use_scene_world = space.shading.use_scene_lights = True
    space.shading.background_type = 'VIEWPORT'
    from . import figures
    figures.configure_view(bpy.context.scene, space)
    space.shading.wireframe_color_type = 'OBJECT'
    space.shading.studiolight_background_alpha = 1
    overlay = space.overlay
    overlay.show_overlays = overlay.show_outline_selected = True
    overlay.show_cursor = True
    overlay.show_extras = False
    overlay.show_text = True
    space.clip_start = .001
    space.clip_end = 10000
    region = next(r for r in area.regions if r.type == 'UI')
    with bpy.context.temp_override(area=area, region=region):
        if region.alignment != 'LEFT':
            bpy.ops.screen.region_flip()
    navigation_region = next(r for r in area.regions if r.type == 'TOOLS')
    with bpy.context.temp_override(area=area, region=navigation_region):
        if navigation_region.alignment != 'RIGHT':
            bpy.ops.screen.region_flip()
    try:
        region.active_panel_category = 'FITS Display'
    except (RuntimeError, AttributeError):
        pass  # Region panels need their first draw before selecting the category.


_live_ranges = {}
_view_states = {}
_cursor_surface_original = None
_auto_perspective_original = None


def configure_navigation():
    global _auto_perspective_original
    inputs = bpy.context.preferences.inputs
    if _auto_perspective_original is None:
        _auto_perspective_original = inputs.use_auto_perspective
    inputs.use_auto_perspective = False


def restore_navigation():
    global _auto_perspective_original
    if _auto_perspective_original is not None:
        bpy.context.preferences.inputs.use_auto_perspective = _auto_perspective_original
        _auto_perspective_original = None


def configure_cursor():
    global _cursor_surface_original
    if _cursor_surface_original is None:
        _cursor_surface_original = bpy.context.preferences.edit.use_mouse_depth_cursor
    bpy.context.preferences.edit.use_mouse_depth_cursor = False
    bpy.app.debug_wm = False
    from . import interactions
    interactions.configure_cursor_bindings()


def restore_cursor():
    global _cursor_surface_original
    if _cursor_surface_original is not None:
        bpy.context.preferences.edit.use_mouse_depth_cursor = _cursor_surface_original
        _cursor_surface_original = None
_action_colours = None


def configure_action_colours():
    """Two dark greens for actions. ui_style selects native neutral/state styles."""
    global _action_colours
    preferences = bpy.context.preferences
    if _action_colours is None:
        interface = preferences.themes[0].user_interface
        colours = interface.wcol_tool
        _action_colours = ({key: tuple(getattr(colours, key))
                            for key in ('inner', 'inner_sel', 'text', 'text_sel')},
                           tuple(interface.wcol_menu_item.inner),
                           preferences.use_preferences_save)
        preferences.use_preferences_save = False
        # Rhys prefers filled grey controls even though the shared menu-item
        # theme also gives top-bar menu entries grey backgrounds.
        interface.wcol_menu_item.inner = tuple(colours.inner)
        colours.inner = (.141, .341, .204, 1)
        colours.inner_sel = (.220, .533, .325, 1)
        colours.text = colours.text_sel = (1, 1, 1)


def restore_action_colours():
    global _action_colours
    if _action_colours is not None:
        interface = bpy.context.preferences.themes[0].user_interface
        colours = interface.wcol_tool
        saved, menu_inner, autosave = _action_colours
        for key, value in saved.items():
            setattr(colours, key, value)
        interface.wcol_menu_item.inner = menu_inner
        bpy.context.preferences.use_preferences_save = autosave
        _action_colours = None


def configure_timeline(window, area):
    """Match the reviewed timeline: usable body about 1.8 times its header."""
    if bpy.app.background:
        return
    region = next((r for r in area.regions if r.type == 'WINDOW'), None)
    header = next((r for r in area.regions if r.type == 'HEADER'), None)
    minimum = round(1.8 * header.height) if header else round(42 * bpy.context.preferences.system.ui_scale)
    if region and region.height < minimum:
        x, y = area.x + area.width // 2, area.y + area.height
        delta = minimum - region.height
        with bpy.context.temp_override(window=window, area=None, region=None):
            if not bpy.ops.screen.area_move.poll():
                # Blender caches the mouse's active screen region independently
                # of context overrides. Two native swaps restore the editor
                # contents and clear that cache before any intervening redraw.
                if bpy.ops.screen.area_swap(cursor=(x, y)) != {'FINISHED'}:
                    return
                bpy.ops.screen.area_swap(cursor=(x, y))
            bpy.ops.screen.area_move(x=x, y=y, delta=delta)


def request_appearance(scene):
    if modes.updating:
        return
    if bpy.app.background:
        geometry.set_appearance(scene)
    else:
        _live_ranges.pop(scene.as_pointer(), None)


def appearance_signature(scene):
    p = scene.frelled
    return (scene.get('frelled_dataset'), scene.get('frelled_active_volume'), modes.current(scene),
            *(p.get(k) for k in ('live_low', 'live_high', 'colour_low', 'colour_high')),
            p.scheme, tuple(p.base_colour), p.opacity, p.clip_alpha, p.brightness, p.contrast,
            p.affect_transparency, p.log_scale, p.independent_colours, p.colour_log,
            p.velocity_enabled, p.velocity_scheme)


def tick():
    from . import camera_animation
    if camera_animation._recording is not None:
        return .05
    if gpu_preparation.drawing or bpy.app.is_job_running('RENDER'):
        return .05
    jobs.poll_job()
    modes.poll()
    for window in bpy.context.window_manager.windows:
        scene = window.scene
        if not scene.get('frelled_viewer'):
            continue
        from . import ui
        ui.sync_clip_alpha(scene)
        from . import interactions
        if interactions._cursor_config != bpy.context.window_manager.keyconfigs.active.name:
            interactions.configure_cursor_bindings()
        from . import blender_controls
        areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
        changed = False
        if blender_controls.live_updates:
            from . import navigation
            navigation.lock_cursor_to_slice(scene)
            navigation.sync_cursor(scene)
            from . import region_axes
            region_axes.sync_orphans(scene)
            from . import region_annotations
            region_annotations.sync_orphans(scene)
            from . import figure_export
            figure_export.sync(scene)
            from . import particle_clipping
            particle_clipping.sync(scene)
            from . import particle_runtime
            particle_runtime.update_scene(scene)
            from . import query_markers
            query_markers.sync_orphans(scene)
            from . import surveys
            for ob in surveys.objects(scene): surveys.visible(scene, ob)
            from . import maps
            maps.update(scene)
            from . import flux_sum
            flux_sum.update(scene)
            from . import flux_contours
            flux_contours.update(scene)
            from . import renzograms
            renzograms.update(scene)
            from . import isosurfaces
            isosurfaces.update(scene)
            from . import segmentation
            segmentation.update(scene)
            from . import axes
            axes.sync_wholecube_selection(scene)
            signature = appearance_signature(scene)
            changed = _live_ranges.get(scene.as_pointer()) != signature
            if changed:
                geometry.set_appearance(scene)
                _live_ranges[scene.as_pointer()] = appearance_signature(scene)
            from . import figures
            figures.sync(scene, areas)
            if areas:
                from . import view_clipping
                view_clipping.sync(scene, max(areas,key=lambda a:a.width*a.height).spaces.active)
                from . import figure_preview
                area = max(areas, key=lambda a:a.width*a.height)
                with bpy.context.temp_override(window=window, area=area):
                    figure_preview.sync(scene, area.spaces.active, window.view_layer,
                                        bpy.context.evaluated_depsgraph_get())
        if blender_controls.view_updates:
            from . import component_visibility
            active = window.view_layer.objects.active
            editing_fits = (active is not None and active.mode == 'EDIT'
                            and component_visibility.category(active) == 'fits')
            if areas and scene.get('frelled_dataset') and not editing_fits:
                area = max(areas, key=lambda a:a.width*a.height)
                rotation = area.spaces.active.region_3d.view_rotation
                view_state = (scene.get('frelled_dataset'), modes.current(scene), tuple(rotation), scene.frelled.show_fits, scene.frelled.height_lock)
                if _view_states.get(scene.as_pointer()) != view_state:
                    direction = rotation @ Vector((0,0,1))
                    from . import axes
                    axes.set_view(scene, direction)
                    projection = geometry.choose_projection(direction, scene.get('frelled_projection'),
                        modes.manifest(scene)['projections'])
                    modes.project(scene, projection, direction[geometry.AXES[projection]] < 0)
                    _view_states[scene.as_pointer()] = view_state
                elif scene.get('frelled_slice_error'):
                    # Retain recovery when a missing 2D image is restored while stationary.
                    modes.sync_slice(scene)
            elif areas and scene.get('frelled_axes_token'):
                from . import axes
                area = max(areas, key=lambda a:a.width*a.height)
                axes.set_view(scene, area.spaces.active.region_3d.view_rotation @ Vector((0,0,1)))
        # Blender redraws on interaction; request redraw only for actual changes.
        if changed or jobs.active or modes.active_build:
            for area in areas:
                area.tag_redraw()
    return .05


def setup():
    from . import project_assets
    project_assets.restore_all()
    from . import shared_images, project_management
    for scene in bpy.data.scenes:
        if scene.get('frelled_viewer'):
            shared_images.resolve(scene)
    project_management.startup()
    for window in bpy.context.window_manager.windows:
        if window.scene.get('frelled_viewer'):
            from . import ui
            modes.ensure_renderer(window.scene)
            ui.sync_clip_alpha(window.scene)
            configure_action_colours()
            configure_navigation()
            configure_cursor()
            # Session preference: keep textures allocated without saving userpref.
            bpy.context.preferences.system.texture_time_out = 0
            bpy.context.preferences.view.show_statusbar_stats = True
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    with bpy.context.temp_override(window=window):
                        configure_view(area)
                elif area.type == 'DOPESHEET_EDITOR' and area.ui_type == 'TIMELINE':
                    area.spaces.active.show_region_channels = False
                    configure_timeline(window, area)
            scene = window.scene
            from . import figures
            figures.apply(scene)
            from . import regions
            regions.apply_stretch(scene)
            from . import map_layers
            map_layers.adopt_saved(scene)
            regions.refresh_wire_colours(scene)
            from . import query_markers
            query_markers.update_all(scene)
            from . import analysis
            analysis.ensure(scene)
            if scene.get('frelled_manifest'):
                manifest = json.loads(scene['frelled_manifest'])
                from . import volumes
                manifests = [v['manifest'] for v in volumes.entries(scene)] or [manifest]
                missing = [p for m in manifests for paths in m['projections'].values() for p in paths if not shared_images.available(p)]
                notice = modes.current(scene)=='2D' and scene.frelled.status==modes.EEVEE_2D_MESSAGE
                progress.status(scene, 'Cached images missing' if missing else
                    modes.EEVEE_2D_MESSAGE if notice else 'Loaded ' + Path(manifest['source']).name)
                if missing:
                    progress.console(f'{len(missing)} exported images missing. Use Project management to recover them.')
                modes.reopen(scene)
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=.15)


@persistent
def before_load(_):
    from . import ui
    ui._clip_alpha_ui.clear()
    from . import queries
    queries.cancel_web()
    from . import figure_preview
    figure_preview.clear()
    from . import figures
    figures.clear()
    from . import view_clipping
    view_clipping.clear()
    from . import navigation
    navigation.clear()
    from . import surveys
    surveys.cancel()
    from . import query_import
    query_import.cancel()
    from . import catalogue_queries
    catalogue_queries.cancel()
    modes.cancel()
    jobs.cancel_job()
    modes.clear()
    _live_ranges.clear()
    _view_states.clear()
    progress._last_details.clear()
    progress.finish_line()


@persistent
def after_load(_):
    if bpy.app.background:
        for scene in bpy.data.scenes:
            if scene.get('frelled_viewer'):
                from . import regions
                regions.apply_stretch(scene)
                from . import map_layers
                map_layers.adopt_saved(scene)
                regions.refresh_wire_colours(scene)
                from . import query_markers
                query_markers.update_all(scene)
                modes.reopen(scene)
                regions.update_visibility(scene)
                from . import analysis
                analysis.ensure(scene)
                from . import figures
                figures.apply(scene)
    if not bpy.app.background:
        bpy.app.timers.register(setup, first_interval=.5)
