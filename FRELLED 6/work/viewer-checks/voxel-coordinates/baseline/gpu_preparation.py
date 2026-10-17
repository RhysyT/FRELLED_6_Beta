"""Bounded GPU preparation for loaded images and the real viewport."""
import time
import bpy
from mathutils import Vector
from . import progress

# Viewport redraws can invoke application timers. Never re-enter the loader.
drawing = False


def viewport(scene):
    if bpy.app.background:
        return None
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            areas = [area for area in window.screen.areas if area.type == 'VIEW_3D']
            if areas:
                area = max(areas, key=lambda area: area.width * area.height)
                region = next((region for region in area.regions if region.type == 'WINDOW'), None)
                if region:
                    return window, area, region
    return None


def textures(scene, token, images=None):
    """Upload only existing owned images, yielding between small cancellable batches."""
    context = viewport(scene)
    if context is None:
        return
    import gpu
    window, area, region = context
    if images is None:
        images = [image for image in bpy.data.images if image.get('frelled_owner') == token]
    started = time.perf_counter()
    try:
        for index, image in enumerate(images, 1):
            with bpy.context.temp_override(window=window, area=area, region=region):
                gpu.texture.from_image(image)  # Shares Blender's texture; no duplicate image.
            if index % 8 == 0 or index == len(images):
                yield f'Preparing GPU textures: {index}/{len(images)}'
    except Exception as exc:
        progress.console('GPU texture preparation incomplete; normal loading remains available: ' + str(exc))
        return
    progress.console(f'GPU textures prepared: {len(images)} in {time.perf_counter()-started:.2f} s')


def draw(window, area, region):
    with bpy.context.temp_override(window=window, area=area, region=region):
        area.tag_redraw()
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)


def views(scene):
    """Prime native Eevee draw state, then restore the imported view exactly."""
    global drawing
    context = viewport(scene)
    if context is None or drawing or not scene.frelled.show_fits:
        return
    from . import geometry, modes
    window, area, region = context
    space = area.spaces.active
    if space.shading.type not in ('MATERIAL', 'RENDERED') or scene.render.engine != 'BLENDER_EEVEE':
        return  # Respect plain/wireframe displays and other render engines.
    axes = list(modes.manifest(scene)['projections'])
    projection = scene.get('frelled_projection', axes[0])
    view = space.region_3d
    rotation = view.view_rotation.copy()
    perspective = view.view_perspective
    location, distance = view.view_location.copy(), view.view_distance
    stacks = [c.objects[0].data for c in scene.collection.children
              if c.get('frelled_owner') == scene['frelled_dataset']
              and c.get('frelled_mode', '3D') == '3D' and c.objects]
    orders = [(mesh, bool(mesh.get('reverse_order', False))) for mesh in stacks]
    selected = next((c for c in scene.collection.children
                     if c.get('frelled_owner') == scene['frelled_dataset'] and c.get('projection') == projection
                     and c.get('frelled_mode', '3D') == modes.current(scene)), None)
    negative = bool(selected.objects[0].data.get('reverse_order', False)) if selected else False
    started = time.perf_counter()
    progress.console('Preparing GPU views; Blender redraw timing lines below are diagnostic.')
    drawing = True
    completed = False
    try:
        view.view_location = (0, 0, 0)
        from . import spectral
        view.view_distance = spectral.extent(modes.manifest(scene)['shape'], scene.frelled.spectral_stretch) * 1.75
        view.view_perspective = 'ORTHO'
        # A first pass starts shader work; revisit each projection to submit it.
        for _ in range(2):
            for axis in axes:
                progress.status(scene, 'Preparing GPU view: ' + axis)
                geometry.apply_projection(scene, axis, False)
                direction = Vector((0, 0, 0)); direction[geometry.AXES[axis]] = 1
                view.view_rotation = direction.to_track_quat('Z', 'Y')
                draw(window, area, region)
        completed = True
    except Exception as exc:
        progress.console('GPU view preparation incomplete; normal viewing remains available: ' + str(exc))
    finally:
        try:
            view.view_rotation, view.view_perspective = rotation, perspective
            view.view_location, view.view_distance = location, distance
            geometry.apply_projection(scene, projection, negative)
            for mesh, reverse in orders:
                geometry.reverse_slots(mesh, reverse)
            draw(window, area, region)
        except Exception as exc:
            completed = False
            progress.console('GPU preparation restore redraw unavailable: ' + str(exc))
        finally:
            drawing = False
    if completed:
        progress.console('GPU views prepared: ' + ', '.join(axes) + f' in {time.perf_counter()-started:.2f} s')
