"""A short actual editable-source startup check."""
def register(context_path):
    import json
    from pathlib import Path
    import sys
    import time
    import traceback
    import bpy
    context = json.loads(Path(context_path).read_text())
    started = time.monotonic()
    def tick():
        try:
            state = bpy.app.driver_namespace.get('frelled_profile_state', {})
            if state.get('error'):
                raise RuntimeError(state['error'])
            if not state.get('opened'):
                assert time.monotonic() - started < 60
                return .5
            viewer = sys.modules.get('viewer')
            assert viewer and viewer._registered
            if (bpy.app.timers.is_registered(viewer.runtime.setup)
                    or not bpy.app.timers.is_registered(viewer.runtime.tick)):
                assert time.monotonic() - started < 60
                return .5
            assert Path(viewer.__file__).resolve() == Path(context['source']) / 'viewer/__init__.py'
            assert 'bl_ext.frelled_local.frelled.viewer' not in sys.modules
            import astropy, scipy
            assert astropy.__version__ == '8.0.1' and scipy.__version__ == '1.18.1'
            result = dict(passed=True, source=str(viewer.__file__), editable_source=True,
                          managed_dependencies=True, no_competing_installed_viewer=True)
        except Exception:
            result = dict(passed=False, error=traceback.format_exc())
        Path(context['result']).write_text(json.dumps(result, indent=2), encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(tick, first_interval=.5, persistent=True)
