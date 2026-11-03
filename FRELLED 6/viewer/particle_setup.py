"""One optional particle component for standalone animation preparation."""
from pathlib import Path
import math

import numpy as np

from . import particles, particle_runtime as runtime

FIELDS = ('name', 'visible', 'mode', 'display_method', 'animation_source',
          'particles_per_frame', 'start_frame', 'end_frame', 'opacity_source',
          'colour_source', 'size_source', 'colour_scheme', 'opacity_log', 'colour_log',
          'enable_display_controls', 'display_independent_colours')
VALUES = ('opacity', 'colour', 'size')
RANGES = ('opacity_range', 'colour_range')


def create(scene, settings, frame):
    unknown = set(settings) - set(FIELDS + VALUES + RANGES + ('filepath',))
    if unknown:
        raise ValueError('Unknown particle setup setting: ' + ', '.join(sorted(unknown)))
    path = Path(settings['filepath']).expanduser().resolve()
    if not path.is_file():
        raise ValueError('Choose an existing particle source file: ' + str(path))
    component = scene.frelled_particles.components.add()
    scene.frelled_particles.index = len(scene.frelled_particles.components) - 1
    try:
        previous, runtime.busy = runtime.busy, True
        try:
            component.name = settings.get('name', path.stem)
            component.filepath = str(path)
            for key in ('animation_source', 'particles_per_frame', 'start_frame', 'end_frame'):
                if key in settings:
                    assign(component, key, settings[key])
        finally:
            runtime.busy = previous
        scene.frame_set(frame)
        # Discover column enums before applying explicit setup choices. The
        # automatic fourth-column radius can be invalid, while the table is valid.
        runtime.load(component, apply_timeline=False)
        if runtime.key(component) not in runtime.entries:
            raise ValueError(component.status)
        previous, runtime.busy = runtime.busy, True
        try:
            for key in FIELDS:
                if key in settings and key != 'visible':
                    assign(component, key, settings[key])
            for key, value in ((k, settings[k]) for k in VALUES if k in settings):
                if key == 'colour':
                    assign(component, key, value)
                else:
                    source = component.opacity_source if key == 'opacity' else component.size_source
                    assign(component, key if source == 'CUSTOM' else key + '_multiplier', value)
            rows = runtime.entries[runtime.key(component)]['source'].frame(frame)
            runtime.ensure_display_ranges(component, rows)
            for key, prefix in (('opacity_range', 'live'), ('colour_range', 'colour')):
                bounds = settings.get(key)
                if bounds is not None:
                    if not component.enable_display_controls:
                        raise ValueError('Particle ranges require enable_display_controls=True.')
                    if len(bounds) != 2 or not all(math.isfinite(v) for v in bounds):
                        raise ValueError('Particle ' + key + ' needs two finite numbers.')
                    for suffix, value in zip(('low', 'high'), bounds):
                        component[f'display_{prefix}_{suffix}'] = float(value)
        finally:
            runtime.busy = previous
        runtime.update(component, force=True)
        if not component.particle_count:
            raise ValueError(component.status)
        if 'visible' in settings:
            assign(component, 'visible', settings['visible'])
        return component
    except Exception:
        runtime.unload(component)
        scene.frelled_particles.components.remove(scene.frelled_particles.index)
        scene.frelled_particles.index = max(0, len(scene.frelled_particles.components) - 1)
        raise


def assign(component, key, value):
    prop = component.bl_rna.properties[key]
    if prop.type == 'BOOLEAN' and not isinstance(value, bool):
        raise ValueError('Particle ' + key + ' must be True or False.')
    if prop.type in ('FLOAT', 'INT'):
        values = value if prop.is_array else [value]
        if any(not math.isfinite(v) or not prop.hard_min <= v <= prop.hard_max for v in values):
            raise ValueError('Particle ' + key + ' is outside its supported range.')
        if prop.type == 'INT' and (isinstance(value, bool) or int(value) != value):
            raise ValueError('Particle ' + key + ' must be an integer.')
    setattr(component, key, value)


def region(context, component):
    from . import regions
    low, high = runtime.entries[runtime.key(component)]['bounds']
    # Include support radii and a small margin, including flat/single-point data.
    size = np.maximum(high - low, 1.) * 1.1
    name = regions.masks.free_name('Particles', 1, context.blend_data.objects)
    target = regions.create(context, name, 'CUBOID', (low + high) / 2, np.diag(size))
    regions.display(target, 'WIRE')
    target.hide_render = True
    return target
