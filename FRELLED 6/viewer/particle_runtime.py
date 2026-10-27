"""Per-component particle sources, frame updates and viewport lifecycle."""
from uuid import uuid4

import bpy
from bpy.app.handlers import persistent
import numpy as np

from . import palettes, particle_clipping, particle_io, particle_render, particle_tracking, transfer, vector_render

entries = {}
busy = False
handle = None


def key(component):
    if not component.uid:
        component.uid = uuid4().hex
    return (component.id_data.as_pointer(), component.uid)


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def release(entry):
    for name in ('renderer', 'vector_renderer'):
        if entry.get(name):
            try:
                entry[name].close()
            except ReferenceError:
                pass
        entry[name] = None


def unload(component):
    entry = entries.pop(key(component), None)
    if entry:
        release(entry)
    component.loaded = False
    component.particle_count = 0
    component.vector_status = ''
    redraw()


def load(component, *, reset_columns=False, apply_timeline=True):
    global busy
    if busy:
        return False
    busy = True
    try:
        from . import particles
        if reset_columns:
            particles.set_columns(component, [])
            component.sequence_start = component.sequence_end = 0
        source = particle_io.Source(bpy.path.abspath(component.filepath),
            component.animation_source == 'SEQUENCE', component.particles_per_frame,
            component.start_frame, component.end_frame)
        if reset_columns or [c.name for c in component.columns] != source.names:
            particles.set_columns(component, source.names, image=source.image)
        if source.files is None:
            component.start_frame, component.end_frame = source.start, source.end
        else:
            component.sequence_start, component.sequence_end = source.start, source.end
        unload(component)
        entries[key(component)] = {'source': source, 'renderer': None, 'stamp': None}
        component.loaded = True
        component.status = source.warning
        rows = source.frame(component.id_data.frame_current)
        packed(component, rows)
        component.particle_count = len(rows)
        update(component, force=True)
        if not component.particle_count:
            raise ValueError(component.status or 'No particles are available.')
        if apply_timeline:
            particles.apply_range(component, source.start, source.end)
        return True
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        particle_tracking.stop(component)
        unload(component)
        component.status = str(exc)
        return False
    finally:
        busy = False
        redraw()


def normalised_column(values, logarithmic=False, *, constant=.5):
    """Map a frame's property range with the same shifted log transfer as FITS."""
    low, high = float(values.min()), float(values.max())
    if low == high:
        return np.full(len(values), constant)
    scalar = (values-low)/(high-low)
    if logarithmic:
        scalar = transfer.remap(scalar, {'low': low, 'high': high, 'log': False},
                                low, high, True)
    return scalar


def packed(component, rows):
    """Input pixels map (x,y,z) -> (x,z*stretch,y), with world-space radii."""
    data = np.empty((len(rows), 8), dtype='f4')
    data[:, :3] = rows[:, [0, 2, 1]]
    data[:, 1] *= component.id_data.frelled.spectral_stretch
    if component.size_source == 'CUSTOM':
        data[:, 3] = component.size
    else:
        data[:, 3] = rows[:, int(component.size_source.split('_')[1])-1] * component.size_multiplier
    if (data[:, 3] < 0).any():
        raise ValueError('Particle radii must be non-negative.')
    if component.colour_source == 'CUSTOM':
        data[:, 4:7] = component.colour
    else:
        values = rows[:, int(component.colour_source.split('_')[1])-1]
        t = normalised_column(values, component.colour_log)
        stops = palettes.table(component.colour_scheme)
        for channel in range(3):
            data[:, 4+channel] = np.interp(t, np.linspace(0, 1, len(stops)), stops[:, channel])
    if component.opacity_source == 'CUSTOM':
        data[:, 7] = component.opacity
    else:
        values = rows[:, int(component.opacity_source.split('_')[1])-1]
        opacity = normalised_column(values, component.opacity_log, constant=1.)
        data[:, 7] = np.clip(opacity * component.opacity_multiplier, 0, 1)
    if not np.isfinite(data).all():
        raise ValueError('Particle positions, radii or appearance values exceed the supported numeric range.')
    return data


def packed_vectors(component, rows):
    if rows.shape[1] < 6:
        raise ValueError('Vector display needs at least six columns: x, y, z, dx, dy, dz.')
    data = np.asarray(rows[:, [0, 2, 1, 3, 5, 4]], dtype='f4').copy()
    data[:, [1, 4]] *= component.id_data.frelled.spectral_stretch
    if not np.isfinite(data).all():
        raise ValueError('Vector positions or directions exceed the supported numeric range.')
    return data


def update_vectors(component, entry, rows):
    component.vector_status = ''
    if component.vector_enabled:
        try:
            data = packed_vectors(component, rows)
            if entry.get('vector_renderer') is None:
                entry['vector_renderer'] = vector_render.GPUVectors(data)
            else:
                entry['vector_renderer'].update(data)
            entry['vector_data'] = data
            return
        except ValueError as exc:
            component.vector_status = str(exc)
    if entry.get('vector_renderer'):
        entry['vector_renderer'].close()
    entry['vector_renderer'] = None
    entry.pop('vector_data', None)


def update(component, force=False):
    entry = entries.get(key(component))
    if not entry:
        return
    if component.track:
        particle_tracking.sync(component.id_data)
    scene = component.id_data
    if not component.visible:
        release(entry)
        entry['stamp'] = None
        return
    stamp = (scene.frame_current, scene.frelled.spectral_stretch, component.mode, component.display_method,
             component.size_source, component.size, component.size_multiplier,
             component.colour_source, component.colour_scheme,
             tuple(component.colour), component.opacity, component.name, component.vector_enabled,
             component.opacity_source, component.opacity_multiplier,
             component.opacity_log, component.colour_log)
    if not force and stamp == entry['stamp']:
        return
    entry['stamp'] = stamp
    try:
        rows = entry['source'].frame(scene.frame_current)
        data = packed(component, rows)
        kind = (particle_render.QuadRenderer if component.mode == 'SPH' or component.display_method == 'GPU'
                else particle_render.NativeRenderer)
        if not isinstance(entry['renderer'], kind):
            release(entry)
            entry['renderer'] = kind(scene) if kind is particle_render.QuadRenderer else kind(scene, component.uid)
        if kind is particle_render.QuadRenderer:
            entry['renderer'].soft = component.mode == 'SPH'
        entry['renderer'].update(data)
        if kind is particle_render.NativeRenderer:
            entry['renderer'].ob.name = component.name
        entry['data'] = data
        if entry.get('position_stamp') != stamp[:2]:
            entry['position_bounds'] = (data[:, :3].min(axis=0), data[:, :3].max(axis=0))
            entry['position_stamp'] = stamp[:2]
        entry['bounds'] = particle_clipping.bounds(data, entry['position_bounds'])
        update_vectors(component, entry, rows)
        component.particle_count = len(rows)
        component.status = entry['source'].warning
    except (OSError, ValueError, TypeError, IndexError, RuntimeError) as exc:
        entry.pop('bounds', None)
        release(entry)
        component.particle_count = 0
        component.status = str(exc)
    redraw()


def update_scene(scene):
    if hasattr(scene, 'frelled_particles'):
        for component in scene.frelled_particles.components:
            update(component)


def changed(component, context):
    if not busy:
        update(component)
        redraw()


@persistent
def frame_changed(scene, *_):
    update_scene(scene)


def draw():
    scene = bpy.context.scene
    if not scene or bpy.context.region_data is None:
        return
    if particle_clipping.update_view(scene, bpy.context.space_data):
        bpy.context.area.tag_redraw()
    # Sharp GPU particles establish opaque depth before any fuzzy components.
    # Native points have already been drawn by Blender's viewport engine.
    for component in sorted(scene.frelled_particles.components, key=lambda c: c.mode == 'SPH'):
        entry = entries.get(key(component))
        if not entry or not component.visible:
            continue
        renderer = entry['renderer']
        if isinstance(renderer, particle_render.QuadRenderer):
            try:
                renderer.draw()
            except Exception as exc:
                component.status = f'GPU drawing failed: {exc}.'
                if component.mode == 'NBODY':
                    component.status += ' Try "Native".'
                release(entry)
    for component in scene.frelled_particles.components:
        entry = entries.get(key(component))
        renderer = entry.get('vector_renderer') if entry and component.visible and component.vector_enabled else None
        if renderer is not None:
            try:
                renderer.draw(component.vector_settings)
            except Exception as exc:
                component.vector_status = f'Vector drawing failed: {exc}.'
                renderer.close()
                entry['vector_renderer'] = None


def clear():
    particle_clipping.clear()
    for entry in entries.values():
        release(entry)
    entries.clear()


@persistent
def before_load(_):
    clear()


@persistent
def restore(_):
    clear()
    particle_tracking.reset()
    # Native buffers may be present in a saved blend or resurrected by undo.
    for ob in list(bpy.data.objects):
        if ob.get('frelled_nbody_runtime'):
            particle_render.remove_native(ob)
    for scene in bpy.data.scenes:
        if hasattr(scene, 'frelled_particles'):
            for component in scene.frelled_particles.components:
                if component.status == 'PLACEHOLDER: SPH loading follows in Stage 21.':
                    component.status = ''
                if component.loaded:
                    load(component, apply_timeline=False)


def register():
    global handle
    for handlers, callback in ((bpy.app.handlers.frame_change_post, frame_changed),
                               (bpy.app.handlers.load_pre, before_load),
                               (bpy.app.handlers.load_post, restore),
                               (bpy.app.handlers.undo_post, restore),
                               (bpy.app.handlers.redo_post, restore)):
        if callback not in handlers:
            handlers.append(callback)
    if not bpy.app.background and handle is None:
        handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')
    restore(None)


def unregister():
    global handle
    particle_tracking.shutdown()
    clear()
    if handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(handle, 'WINDOW')
        handle = None
    for handlers, callback in ((bpy.app.handlers.frame_change_post, frame_changed),
                               (bpy.app.handlers.load_pre, before_load),
                               (bpy.app.handlers.load_post, restore),
                               (bpy.app.handlers.undo_post, restore),
                               (bpy.app.handlers.redo_post, restore)):
        if callback in handlers:
            handlers.remove(callback)
