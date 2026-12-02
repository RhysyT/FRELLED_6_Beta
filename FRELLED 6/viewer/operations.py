"""Shared busy state for FRELLED panel controls."""
import bpy
from functools import wraps

_synchronous = False
message = ''


def busy():
    from . import renderer_transition
    from . import project_management, image_recovery
    from . import particle_jobs, particle_runtime
    from . import jobs, modes, surveys, query_import, catalogue_queries, spectrum_ui, navigation, camera_animation, display_animation
    return bool(_synchronous or renderer_transition.busy() or project_management._moving or project_management.busy() or image_recovery.active or particle_jobs.active or particle_runtime.busy or jobs.active or modes.active_build or surveys.active or query_import.active or
                catalogue_queries.active or spectrum_ui.busy() or navigation._lookup or
                camera_animation._recording is not None or display_animation.active is not None or bpy.app.is_job_running('RENDER'))


def blocking(text, context_index=1, when=None):
    """Paint the disabled panels before a blocking scientific operation starts."""
    def decorate(function):
        @wraps(function)
        def run(*args, **kwargs):
            global _synchronous, message
            if when is not None and not when(*args, **kwargs):
                return function(*args, **kwargs)
            context = args[context_index] if len(args) > context_index else kwargs['context']
            previous = _synchronous, message
            _synchronous, message = True, text
            try:
                if not bpy.app.background and context.window:
                    context.window.cursor_set('WAIT')
                    for area in context.screen.areas: area.tag_redraw()
                    from . import progress
                    progress.draw_window()
                return function(*args, **kwargs)
            finally:
                _synchronous, message = previous
                if not bpy.app.background and context.window:
                    context.window.cursor_set('DEFAULT')
                    for area in context.screen.areas: area.tag_redraw()
        return run
    return decorate


def cancellation(operator, kwargs):
    return operator in {'frelled.cancel', 'frelled.cancel_inspection', 'frelled.particle_cancel', 'frelled.spectrum_cancel', 'frelled.cancel_camera_animation', 'frelled.cancel_display_animation', 'frelled.cancel_image_recovery'} or (
        (operator, kwargs.get('text')) in {
            ('frelled.mapping_placeholder', 'Cancel download'),
            ('frelled.query_placeholder', 'Cancel import'),
            ('frelled.catalogue_action', 'Cancel catalogue job')})
