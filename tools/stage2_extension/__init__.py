"""Disposable extension for dependency/lifecycle checks, not the FRELLED viewer."""
import bpy


class FRELLED_STAGE2_PT_probe(bpy.types.Panel):
    bl_idname = 'FRELLED_STAGE2_PT_probe'
    bl_label = 'FRELLED Stage 2 Packaging Probe'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FRELLED Test'

    def draw(self, context):
        self.layout.label(text='Disposable dependency prototype')


def register():
    bpy.utils.register_class(FRELLED_STAGE2_PT_probe)
    bpy.types.Scene.frelled_stage2_ready = bpy.props.BoolProperty(default=True)


def unregister():
    del bpy.types.Scene.frelled_stage2_ready
    bpy.utils.unregister_class(FRELLED_STAGE2_PT_probe)
