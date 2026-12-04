"""Same-scene 2D/3D lifecycle, independent appearance and frame-driven slices."""
import json
import bpy
from bpy.app.handlers import persistent
from . import geometry, sampling, progress, spectral

DISPLAY_FIELDS = ('scheme', 'base_colour', 'brightness', 'contrast', 'opacity',
                  'clip_alpha', 'affect_transparency', 'log_scale', 'independent_colours',
                  'colour_log', 'colours_initialized', 'velocity_enabled', 'velocity_scheme', 'intensity_shading',
                  'velocity_intensity', 'velocity_intensity_saved')
TIMELINE_FIELDS = ('frame_start', 'frame_end', 'frame_current', 'frame_preview_start',
                   'frame_preview_end', 'use_preview_range', 'lock_frame_selection_to_range')
updating = False
_syncing = False
_rendering = set()
_manifests = {}
active_build = None
EEVEE_2D_MESSAGE = 'Switched to Eevee for 2D'


def current(scene):
    return scene.get('frelled_mode', '3D')


def manifest(scene):
    token = scene.get('frelled_dataset')
    if token not in _manifests:
        _manifests[token] = sampling.normalize(json.loads(scene['frelled_manifest']))
    return _manifests[token]


def forget(token):
    _manifests.pop(token, None)


def snapshot(scene):
    props = scene.frelled
    result = {k: getattr(props, k) for k in DISPLAY_FIELDS}
    result['base_colour'] = list(result['base_colour'])
    result.update({k: float(props[k]) for k in ('live_low', 'live_high', 'colour_low', 'colour_high') if k in props})
    return result


def stash(scene):
    from . import volumes
    volumes.stash(scene)
    banks = json.loads(scene.get('frelled_display_banks', '{}'))
    banks[current(scene)] = snapshot(scene)
    scene['frelled_display_banks'] = json.dumps(banks)
    return banks


def restore(scene, values):
    global updating
    updating = True
    try:
        scene.frelled.velocity_intensity = values.get('velocity_intensity', 'ACCUMULATION')
        scene.frelled.velocity_intensity_saved = values.get('velocity_intensity_saved', False)
        for name, value in values.items():
            if name in DISPLAY_FIELDS:
                setattr(scene.frelled, name, value)
            else:
                scene.frelled[name] = value
        from . import velocity
        velocity.ensure(scene.frelled)
    finally:
        updating = False


def ready(scene, mode):
    token = scene.get('frelled_dataset')
    return bool(token and {c.get('projection') for c in scene.collection.children
        if c.get('frelled_owner') == token and c.get('frelled_mode', '3D') == mode}
        == set(manifest(scene)['projections']))


def frames(scene):
    return json.loads(scene.get('frelled_slice_frames', '{}'))


def frame_for(scene, projection):
    n = len(manifest(scene)['projections'][projection])
    return max(1, min(n, frames(scene).get(projection, max(1, (n+1)//2))))


def remember(scene, projection, frame):
    values = frames(scene)
    if values.get(projection) != frame:
        values[projection] = frame
        scene['frelled_slice_frames'] = json.dumps(values)


def pause(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene and window.screen.is_animation_playing:
            with bpy.context.temp_override(window=window):
                bpy.ops.screen.animation_cancel(restore_frame=False)


def enter_timeline(scene):
    if 'frelled_3d_timeline' not in scene:
        state = {k: getattr(scene, k) for k in TIMELINE_FIELDS}
        state['lock_interface'] = scene.render.use_lock_interface
        scene['frelled_3d_timeline'] = json.dumps(state)
    scene.render.use_lock_interface = True


def leave_timeline(scene):
    if 'frelled_3d_timeline' in scene:
        state = json.loads(scene['frelled_3d_timeline'])
        for key in TIMELINE_FIELDS:
            setattr(scene, key, state[key])
        scene.render.use_lock_interface = state['lock_interface']
        del scene['frelled_3d_timeline']


def sync_slice(scene):
    """Called before frame evaluation; image and voxel-centre position agree."""
    global _syncing
    if _syncing or current(scene) != '2D' or not ready(scene, '2D'):
        return
    _syncing = True
    try:
        projection = scene.get('frelled_projection', 'XY')
        paths = manifest(scene)['projections'][projection]
        n = len(paths)
        frame = max(1, min(n, int(scene.frame_current)))
        from . import camera_animation
        period = camera_animation.rotation_period(scene)
        limit = camera_animation.timeline_end(scene, period) if period else n
        for key, value in (('frame_start', 1), ('frame_end', limit), ('use_preview_range', False),
                           ('lock_frame_selection_to_range', True)):
            if camera_animation._recording is None and getattr(scene, key) != value:
                setattr(scene, key, value)
        if not period and camera_animation._recording is None and scene.frame_current != frame:
            scene.frame_current = frame
        token = scene['frelled_dataset']
        coll = next(c for c in scene.collection.children if c.get('frelled_owner') == token
                    and c.get('frelled_mode') == '2D' and c.get('projection') == projection)
        ob = coll.objects[0]
        if ob.get('frelled_frame') != frame or scene.get('frelled_slice_error'):
            from . import volumes
            items = {v['id']:v for v in volumes.entries(scene)}
            # Resolve every image before changing any binding, so a missing
            # source cannot leave a partly updated overlay visible.
            bindings=[]
            for mat in ob.data.materials:
                item=items.get(mat.get('frelled_volume_id'), next(iter(items.values())) if len(items)==1 else None)
                image = geometry.dataset_image(item['source_token'] if item else token,
                    item['manifest']['projections'][projection][frame-1] if item else paths[frame-1], scene=scene)
                tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
                bindings.append((tex,image))
            for tex,image in bindings:
                if tex.image != image:tex.image = image
            ob['frelled_frame'] = frame
            spectral.transform(ob, projection, '2D', manifest(scene), scene.frelled.spectral_stretch)
            spectral.coordinates(ob, projection, '2D', manifest(scene))
        from . import heightfields
        heightfields.update(scene, ob, projection, manifest(scene))
        remember(scene, projection, frame)
        if scene.get('frelled_slice_error'):
            del scene['frelled_slice_error']
            progress.status(scene, '2D slice available')
        geometry.apply_projection(scene, projection, False)
        from . import navigation
        navigation.lock_cursor_to_slice(scene)
    except Exception as exc:
        scene['frelled_slice_error'] = True
        progress.status(scene, 'Slice unavailable', str(exc))
        geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), False)
    finally:
        _syncing = False


def project(scene, projection, negative=False):
    if scene.as_pointer() in _rendering:
        return
    if scene.get('frelled_dataset') and projection not in manifest(scene)['projections']:
        projection = next(iter(manifest(scene)['projections']))
    if scene.get('frelled_negative') != negative:
        scene['frelled_negative'] = negative
    previous = scene.get('frelled_projection', 'XY')
    from . import volumes
    if current(scene) == '2D' and not volumes.multiple(scene) and scene.frelled.height_lock and scene.get('frelled_dataset') and previous in manifest(scene)['projections']:
        projection = previous
    if current(scene) == '2D' and ready(scene, '2D'):
        if previous != projection:
            remember(scene, previous, max(1, min(len(manifest(scene)['projections'][previous]), scene.frame_current)))
            scene['frelled_projection'] = projection
            from . import camera_animation
            if not camera_animation.rotation_period(scene):
                scene.frame_set(frame_for(scene, projection))
        sync_slice(scene)
    else:
        geometry.apply_projection(scene, projection, negative)


def finish_mode_change(scene, previous, renderer, status_before):
    """Keep the 3D renderer preference while 2D always uses native Eevee."""
    from . import direct_gpu, volumes
    target = current(scene)
    message = status_before
    if previous == '3D' and target == '2D':
        scene['frelled_3d_renderer'] = renderer
        scene['frelled_3d_gpu_approximate_colour'] = bool(scene.get('frelled_gpu_approximate_colour'))
    if target == '2D':
        if renderer == 'GPU':
            scene['frelled_3d_status'] = status_before
            scene.frelled_encoding.renderer = 'EEVEE'
            message = EEVEE_2D_MESSAGE
    elif previous == '2D':
        if message == EEVEE_2D_MESSAGE:
            message = scene.get('frelled_3d_status', 'Ready')
        desired = scene.get('frelled_3d_renderer', renderer)
        reason = direct_gpu.settings_reason(scene) if desired == 'GPU' else ''
        if reason:
            scene.frelled_encoding.renderer = 'EEVEE'
            message = reason
        else:
            if desired == 'GPU' and scene.get('frelled_3d_gpu_approximate_colour'):
                scene['frelled_gpu_approximate_colour'] = True
            scene.frelled_encoding.renderer = desired
    if target == '3D':
        volumes.enforce_blink(scene)
        from . import renderer_return
        renderer_return.request(scene)
    if message in ('2D view ready', '3D view ready'):
        message = 'Ready'
    if not scene.get('frelled_slice_error'):
        progress.status(scene, message)
    return message


def commit_mode(scene, target, status_before=None):
    from . import direct_gpu
    direct_gpu.clear_scene(scene)
    previous = current(scene)
    renderer = scene.frelled_encoding.renderer
    status_before = scene.frelled.status if status_before is None else status_before
    banks = stash(scene)
    destination = banks.get(target, snapshot(scene))
    scene['frelled_mode'] = target
    restore(scene, destination)
    stash(scene)
    from . import volumes
    volumes.mark_mode_colour(scene)
    geometry.set_appearance(scene)
    if target == '2D':
        enter_timeline(scene)
        scene.frame_set(frame_for(scene, scene.get('frelled_projection', 'XY')))
        sync_slice(scene)
    elif previous == '2D':
        leave_timeline(scene)
    from . import volumes, components
    item = components.main(scene, volumes.entries(scene)) if components.enabled(scene) else volumes.active(scene)
    if item:
        from .analysis import set_display_path
        set_display_path(scene, item['manifest']['source'])
    geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative', False)))
    finish_mode_change(scene, previous, renderer, status_before)


def request_mode(scene, target):
    global active_build
    from . import jobs
    if target not in ('2D', '3D'):
        raise ValueError('Unknown viewing mode')
    from . import components, volumes
    if components.enabled(scene, target) and len(volumes.entries(scene))>2:
        raise ValueError('Remove extra FITS files before returning to 3D Multi component.')
    if jobs.active or active_build or bpy.app.is_job_running('RENDER'):
        raise ValueError('Wait for the current operation to finish')
    if target == current(scene):
        return
    pause(scene)
    if not scene.get('frelled_dataset'):
        previous, renderer = current(scene), scene.frelled_encoding.renderer
        scene['frelled_mode'] = target
        finish_mode_change(scene, previous, renderer, scene.frelled.status)
        return
    volumes.prepare_mode_colour(scene, target)
    from . import image_variants
    if image_variants.request_mode(scene, target):
        return
    if target == '3D':
        from . import loading_shortcuts
        if loading_shortcuts.is_2d_preview(scene):
            if not loading_shortcuts.restore_preview_3d(scene):
                scene['frelled_2d_preview'] = True
                commit_mode(scene, target)
                progress.status(scene, '3D axes only', 'No matching 3D images are available.')
            return
    if ready(scene, target):
        commit_mode(scene, target)
        return
    active_build = dict(scene=scene, target=target, status_before=scene.frelled.status,
        builder=geometry.build_cube(scene, manifest(scene), scene['frelled_dataset'], mode=target))
    progress.status(scene, 'Preparing ' + target + ' view')


def poll():
    global active_build
    if not active_build or bpy.app.is_job_running('RENDER'):
        return
    job = active_build
    try:
        progress.status(job['scene'], next(job['builder']))
    except StopIteration:
        active_build = None
        commit_mode(job['scene'], job['target'], job['status_before'])
        from . import gpu_preparation
        gpu_preparation.views(job['scene'])
    except Exception as exc:
        active_build = None
        progress.status(job['scene'], 'View preparation failed', str(exc))


def cancel():
    global active_build
    job, active_build = active_build, None
    if job:
        job['builder'].close()
        progress.status(job['scene'], 'Cancelled', 'Previous view retained.')


def loaded(scene):
    """Called after a replacement dataset commits, without changing its mode."""
    scene.frelled.spectral_stretch = spectral.cube_factor(manifest(scene)['shape'])
    spectral.apply(scene)
    settings = manifest(scene)['settings']
    available = manifest(scene)['projections']
    if scene.get('frelled_projection') not in available:
        scene['frelled_projection'] = next(iter(available))
    banks = json.loads(scene.get('frelled_display_banks', '{}'))
    for values in banks.values():
        values.update(live_low=settings['low'], live_high=settings['high'],
                      colour_low=settings['low'], colour_high=settings['high'])
    scene['frelled_display_banks'] = json.dumps(banks)
    scene['frelled_transfer_controls'] = 1
    geometry.reset_live_range(scene)
    stash(scene)
    scene['frelled_slice_frames'] = '{}'
    if 'frelled_slice_error' in scene:
        del scene['frelled_slice_error']
    geometry.set_appearance(scene)
    if current(scene) == '2D':
        enter_timeline(scene)
        scene.frame_set(frame_for(scene, scene.get('frelled_projection', 'XY')))
        sync_slice(scene)
    geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), False)


def ensure_renderer(scene):
    """Apply the mode policy to empty viewers as well as loaded projects."""
    if current(scene) == '2D' and scene.frelled_encoding.renderer == 'GPU':
        if 'frelled_3d_renderer' not in scene:
            scene['frelled_3d_renderer'] = 'GPU'
        scene['frelled_3d_gpu_approximate_colour'] = bool(scene.get('frelled_gpu_approximate_colour'))
        scene['frelled_3d_status'] = scene.frelled.status
        scene.frelled_encoding.renderer = 'EEVEE'
        progress.status(scene, EEVEE_2D_MESSAGE)
    if scene.frelled_encoding.renderer == 'GPU':
        scene.frelled['blink_mode'] = True


def reopen(scene):
    # Old collections/groups implicitly belong to 3D; no geometry rebuild.
    ensure_renderer(scene)
    if scene.frelled.velocity_enabled:
        restore(scene, snapshot(scene))
    if not scene.get('frelled_dataset'):
        return
    from . import volumes
    # Existing saved viewers inherited their transfer from the exported images.
    if not scene.get('frelled_transfer_controls'):
        settings = manifest(scene)['settings']
        values = snapshot(scene)
        values.update(log_scale=settings['log'], independent_colours=False, colour_log=settings['log'])
        restore(scene, values)
        banks = json.loads(scene.get('frelled_display_banks', '{}'))
        for bank in banks.values():
            bank.update(log_scale=settings['log'], independent_colours=False, colour_log=settings['log'])
        scene['frelled_display_banks'] = json.dumps(banks)
        scene['frelled_transfer_controls'] = 1
    banks = json.loads(scene.get('frelled_display_banks', '{}'))
    for bank in banks.values():
        bank.setdefault('velocity_enabled', False)
        bank.setdefault('velocity_scheme', 'jet')
        bank.setdefault('velocity_intensity', 'ACCUMULATION')
        bank.setdefault('velocity_intensity_saved', False)
    scene['frelled_display_banks'] = json.dumps(banks)
    stash(scene)
    # Upgrade inactive groups too, using each mode's saved settings. This does
    # not enter its timeline or change which objects are visible.
    original_mode, original_values = current(scene), snapshot(scene)
    banks = json.loads(scene.get('frelled_display_banks', '{}'))
    try:
        for mode in ('3D', '2D'):
            if ready(scene, mode):
                scene['frelled_mode'] = mode
                values = dict(original_values, velocity_enabled=False, velocity_scheme='jet')
                values.update(banks.get(mode, {}))
                restore(scene, values)
                geometry.set_appearance(scene)
    finally:
        scene['frelled_mode'] = original_mode
        restore(scene, original_values)
    spectral.upgrade(scene)
    geometry.set_appearance(scene)
    if current(scene) == '2D':
        enter_timeline(scene)
        sync_slice(scene)
    volumes.ensure(scene)
    if volumes.exclusive(scene) and volumes.multiple(scene):
        volumes.prefer_visible(volumes.entries(scene), scene.get('frelled_active_volume'))
        volumes.write(scene, volumes.entries(scene))
    volumes.refresh_rows(scene)
    volumes.update_all(scene)


def clear():
    from . import axes
    axes.clear()
    from . import heightfields
    heightfields._samples.clear()
    from . import volumes
    volumes._cached.clear()
    _manifests.clear()
    _rendering.clear()
    geometry.clear_image_lookup()


@persistent
def frame_change(scene, depsgraph=None):
    if scene.get('frelled_viewer'):
        sync_slice(scene)


@persistent
def before_save(_):
    from . import jobs
    if jobs.active:
        jobs.cancel_job()
    # A staged mode shares the live dataset token. Saving it halfway through
    # would otherwise leave incomplete collections masquerading as ready.
    if active_build:
        scene = active_build['scene']
        cancel()
        progress.status(scene, 'Preparation cancelled', 'Preparing view cancelled before saving; previous view retained.')
    for scene in bpy.data.scenes:
        if scene.get('frelled_viewer') and scene.get('frelled_dataset'):
            geometry.set_appearance(scene)
            from . import display_parameters
            display_parameters.pack(scene)
            stash(scene)


@persistent
def render_init(scene):
    from . import view_clipping
    view_clipping.suspend(scene)
    if scene.get('frelled_dataset'):
        geometry.set_appearance(scene)
    if scene.get('frelled_viewer') and current(scene) == '2D':
        _rendering.add(scene.as_pointer())
        sync_slice(scene)
    from . import axes
    axes.render_view(scene)


@persistent
def render_end(scene):
    from . import view_clipping
    view_clipping.resume(scene)
    _rendering.discard(scene.as_pointer())
    from . import axes
    axes.update(scene)


HANDLERS = (('frame_change_pre', frame_change), ('save_pre', before_save),
            ('render_init', render_init), ('render_complete', render_end), ('render_cancel', render_end))


def register():
    for name, callback in HANDLERS:
        if callback not in getattr(bpy.app.handlers, name):
            getattr(bpy.app.handlers, name).append(callback)


def unregister():
    cancel()
    for name, callback in HANDLERS:
        handlers = getattr(bpy.app.handlers, name)
        if callback in handlers:
            handlers.remove(callback)
    clear()
