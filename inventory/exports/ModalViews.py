# Run the layer-selecting script continuously in the background.

# Script executed by : FRELLEDAnalysis.py
# Script run by : FRELLEDDeveloper.py; MainSetup.py

import bpy
import imp

# Internal script imported as a function
import ThreeDViewAuto
imp.reload(ThreeDViewAuto) 
from ThreeDViewAuto import update_layers


class ModalTimerOperator(bpy.types.Operator):
    """Operator which runs its self from a timer"""
    bl_idname = "wm.modal_timer_operator"
    bl_label = "Modal Timer Operator"

    def modal(self, context, event):
        # Cancel the operator if the escape key is pressed
        if event.type in {'ESC'}:
            self.cancel(context)
            return {'CANCELLED'}
        
        # Also cancel if a property is set from within the Developer tab
        # Only do this check of the developer properties have been set up
        if bpy.data.scenes['Blender Data'].get('develop_props') is not None:
            if bpy.data.scenes['Blender Data'].develop_props.modrun == False:
                self.cancel(context)
                return {'CANCELLED'}            

        # Running the AutoView script as a function ought to be marginally faster, but I preserve the regular code below just
        # in case it causes extra problems
        update_layers()
        
        #text = bpy.data.texts['ThreeDViewAuto.py']
        #ctx = bpy.context.copy()
        #ctx['edit_text'] = text
        #bpy.ops.text.run_script(ctx)

        return {'PASS_THROUGH'}

    def execute(self, context):
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.2, context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def cancel(self, context):
        wm = context.window_manager
        wm.event_timer_remove(self._timer)

def register():
    global ModalTimerOperator
    bpy.utils.register_class(ModalTimerOperator)

def unregister():
    bpy.utils.unregister_class(ModalTimerOperator)


if __name__ == "__main__":
    register()
    bpy.ops.wm.modal_timer_operator()
