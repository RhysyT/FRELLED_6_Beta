"""Cancellable particle reads. Blender and GPU work stay on the main thread."""
import atexit
import json
from pathlib import Path

import bpy
import numpy as np

from . import particle_io, particle_runtime, work_paths
from .process_tree import ProcessTree

active = None


def release(job, stop=False):
    try:
        if stop:
            job['tree'].stop()
    finally:
        job['tree'].close()
        job['log'].close()
        # Only these job-owned intermediates are disposable. Keep diagnostic logs.
        for name in ('rows.npy', 'request.json', 'result.json'):
            (job['directory'] / name).unlink(missing_ok=True)


def cancel(*, remove_component=False):
    global active
    if active is None:
        return
    job, active = active, None
    try:
        release(job, stop=True)
    finally:
        if remove_component:
            from . import particle_tracking
            try:
                settings = job['scene'].frelled_particles
                for index, component in enumerate(settings.components):
                    if component.uid == job['uid']:
                        particle_tracking.stop(component)
                        particle_runtime.unload(component)
                        settings.components.remove(index)
                        settings.index = max(0, min(settings.index - (settings.index > index),
                                                    len(settings.components) - 1))
                        break
            except ReferenceError:
                pass
        particle_runtime.redraw()


atexit.register(cancel)


def start(component, *, reset_columns=False, frame=False, approved_paths=None):
    global active
    if active is not None:
        return False
    from . import safety_limits
    directory = work_paths.job('particle-load')
    arguments = [bpy.path.abspath(component.filepath), component.animation_source == 'SEQUENCE',
                 component.particles_per_frame, component.start_frame, component.end_frame,
                 safety_limits.limit(component.id_data, 'particle_count'), approved_paths]
    (directory / 'request.json').write_text(json.dumps(dict(arguments=arguments,
        frame=component.id_data.frame_current)), encoding='utf-8')
    tree = ProcessTree(1)
    log = (directory / 'worker.log').open('w', encoding='utf-8')
    try:
        python = Path(bpy.app.binary_path).parent / f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
        process = tree.start([str(python), '-B', str(Path(__file__).with_name('particle_worker.py')),
                              str(directory)], log, hide_window=True)
    except Exception:
        tree.close()
        log.close()
        raise
    active = dict(scene=component.id_data, uid=particle_runtime.key(component)[1], directory=directory,
                  tree=tree, process=process, log=log, reset_columns=reset_columns, frame=frame, approved_paths=approved_paths)
    if reset_columns:
        # A newly chosen path must never label the previous file's geometry,
        # including when the new read is cancelled before it finishes.
        particle_runtime.unload(component)
    if not bpy.app.timers.is_registered(poll):
        bpy.app.timers.register(poll, first_interval=.1)
    particle_runtime.redraw()
    return True


def poll():
    global active
    if active is None:
        return None
    job = active
    if job['process'].poll() is None:
        return .1
    try:
        component = next((c for c in job['scene'].frelled_particles.components if c.uid == job['uid']), None)
        if component is None:
            return None
        result_path = job['directory'] / 'result.json'
        if not result_path.exists():
            raise ValueError('Particle loading failed. See ' + str(job['directory'] / 'worker.log'))
        result = json.loads(result_path.read_text(encoding='utf-8'))
        if 'limit' in result:
            from . import safety_limits
            from .safety_policy import identity
            approved = list(job.get('approved_paths') or []) + [identity(result['limit']['path'])]
            # Release this worker before accepting a retry from the dialog.
            safety_limits.choose(job['scene'], result['error'],
                lambda _: start(component, reset_columns=job['reset_columns'],
                                frame=job['frame'], approved_paths=approved),
                cancel=lambda: setattr(component, 'status', 'Particle loading cancelled.'))
            component.status = result['error']
            return None
        if 'error' in result:
            raise ValueError(result['error'])
        source = particle_io.Source.__new__(particle_io.Source)
        source.__dict__.update(result['state'])
        source.path = Path(source.path)
        if source.files is not None:
            source.files = {int(k): Path(v) for k, v in source.files.items()}
        source.__dict__[result['array_key']] = np.load(job['directory'] / 'rows.npy', allow_pickle=False)
        if particle_runtime.load(component, reset_columns=job['reset_columns'], source=source):
            if job['frame']:
                from .particles import frame_component
                frame_component(job['scene'], component)
            if not bpy.app.background:
                bpy.ops.ed.undo_push(message='Load particle source')
    except (OSError, ValueError, TypeError, ReferenceError) as exc:
        if 'component' in locals() and component is not None:
            from . import particle_tracking
            particle_tracking.stop(component)
            particle_runtime.unload(component)
            component.status = str(exc)
    finally:
        active = None
        release(job)
        particle_runtime.redraw()
    return None
