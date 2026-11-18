"""Exercise the explicit reopen/save recovery after profile/Blender relocation."""
def register(context_path):
    import importlib
    import json
    from pathlib import Path
    import time
    import traceback
    import bpy
    c = json.loads(Path(context_path).read_text())
    started = time.monotonic()
    def tick():
        try:
            state = bpy.app.driver_namespace.get('frelled_profile_state', {})
            if state.get('error'):
                raise RuntimeError(state['error'])
            if not state.get('opened'):
                assert time.monotonic() - started < 60
                return .5
            viewer = importlib.import_module('bl_ext.frelled_local.frelled.viewer')
            if (bpy.app.timers.is_registered(viewer.runtime.setup)
                    or not bpy.app.timers.is_registered(viewer.runtime.tick)):
                assert time.monotonic() - started < 60
                return .5
            assert Path(viewer.__file__).resolve() == Path(c['installation']) / 'viewer/__init__.py'
            assert bpy.context.scene.get('frelled_dataset')
            if c['save']:
                assert viewer.saving.save_project(c['project'], show_save_modified_images_dialog=False) == {'FINISHED'}
            content = Path(c['launcher']).read_text(encoding='utf-8')
            assert c['profile'] in content and c['blender'] in content
            result = dict(passed=True, installed_code=str(viewer.__file__), profile=c['profile'],
                          blender=c['blender'], supported_save=c['save'], launcher=c['launcher'])
        except Exception:
            result = dict(passed=False, error=traceback.format_exc())
        Path(c['result']).write_text(json.dumps(result, indent=2), encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(tick, first_interval=.5, persistent=True)
