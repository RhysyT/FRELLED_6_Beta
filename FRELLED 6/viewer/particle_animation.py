"""Particle endpoint appearance and frame application for display animations."""
from pathlib import Path

import bpy

from . import particle_runtime as runtime, particles

READER = ('filepath', 'animation_source', 'particles_per_frame', 'start_frame', 'end_frame')
FIXED = ('name', 'visible', 'mode', 'display_method', 'opacity_source', 'colour_source',
         'size_source', 'colour_scheme', 'opacity_log', 'colour_log',
         'enable_display_controls', 'display_independent_colours', 'vector_enabled')


def snapshot(scene):
    from .animation_setup import properties
    from . import cache
    result = {}
    for component in scene.frelled_particles.components:
        if not component.loaded:
            continue
        uid = runtime.key(component)[1]
        fixed = properties(component, READER + FIXED)
        fixed['filepath'] = str(Path(bpy.path.abspath(component.filepath)).resolve())
        source = runtime.entries[runtime.key(component)]['source']
        paths = source.files.values() if source.files is not None else [source.path]
        result[uid] = dict(fixed=fixed, sources={str(path): cache.identity(path) for path in paths},
            cuts={k: v for k, v in component.items() if k.startswith(('display_live_', 'display_colour_'))},
            opacity=component.opacity if component.opacity_source == 'CUSTOM' else component.opacity_multiplier,
            colour=list(component.colour),
            size=component.size if component.size_source == 'CUSTOM' else component.size_multiplier)
    selected = particles.active(scene)
    active = selected.uid if selected and selected.uid in result else next(iter(result), None)
    return result, active


def apply(scene, state):
    expected = state.get('particles')
    if expected is None:
        return  # Earlier animation packages retain their saved-scene behaviour.
    for component in scene.frelled_particles.components:
        if component.uid not in expected:
            runtime.unload(component)
            continue
        item = expected[component.uid]
        fixed = item['fixed']
        entry = runtime.entries.get(runtime.key(component))
        changed = not entry or any(getattr(component, k) != fixed[k] for k in READER)
        previous, runtime.busy = runtime.busy, True
        try:
            for key in READER:
                setattr(component, key, fixed[key])
        finally:
            runtime.busy = previous
        if changed and not runtime.load(component, apply_timeline=False):
            raise ValueError('Could not load particle component "'+fixed['name']+'": '+component.status)
        previous, runtime.busy = runtime.busy, True
        try:
            for key in FIXED:
                setattr(component, key, fixed[key])
            for key, value in item.get('cuts', {}).items():
                component[key] = value
            setattr(component, 'opacity' if component.opacity_source == 'CUSTOM' else 'opacity_multiplier', item['opacity'])
            component.colour = item['colour']
            setattr(component, 'size' if component.size_source == 'CUSTOM' else 'size_multiplier', item['size'])
        finally:
            runtime.busy = previous
        runtime.entries[runtime.key(component)]['animation_frame'] = state['frame']
        runtime.update(component)
        if component.visible and not component.particle_count:
            raise ValueError('Could not display particle component "'+fixed['name']+'": '+component.status)
    missing = set(expected) - {c.uid for c in scene.frelled_particles.components}
    if missing:
        raise ValueError('The prepared scene is missing particle components: '+', '.join(sorted(missing)))


def capture(context, cam):
    """Shared FITS/particle frame capture, retained for both animation callers."""
    from . import offscreen_capture
    return offscreen_capture.capture(context, cam)
