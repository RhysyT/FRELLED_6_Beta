"""Prepare only this demo session before Blender reads its blend file."""
import sys
import bpy


def prepare():
    preferences=bpy.context.preferences
    preferences.use_preferences_save=False
    disabled=[]
    for addon in list(preferences.addons):
        name=addon.module
        entry=sys.modules.get(name+'.extension_entry')
        recognised=(name.startswith('bl_ext.') and name.rsplit('.',1)[-1]=='frelled')
        recognised=recognised or bool(entry and getattr(entry,'ISSUES_URL','')=='https://github.com/RhysyT/FRELLED_6_Beta/issues')
        if recognised:
            try:
                result=bpy.ops.preferences.addon_disable(module=name)
                if result!={'FINISHED'}:
                    raise RuntimeError('Could not suspend FRELLED startup for the projection demo.')
                disabled.append(name)
            finally:
                # FRELLED teardown may restore the session's earlier autosave flag.
                preferences.use_preferences_save=False
    print('PROJECTION_SESSION '+repr(disabled),flush=True)
    return disabled


if __name__=='__main__': prepare()
