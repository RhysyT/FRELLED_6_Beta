# Special menu for import region file choices. CURRENTLY NOT USED - BLENDER DOES NOT WAIT FOR THE USER'S CHOICE, SEE
# "ESSENTIAL NOTES"

class ImportRegionsMenu(bpy.types.Menu):
    bl_idname = "Import_Region_Menu"
    bl_label = "Import regions from file"
    bl_options = {'REGISTER', 'UNDO'}

    def draw(self, context):
        print('Drawing box')
        layout = self.layout
        layout.prop(bpy.data.scenes['Blender Data'].analysis_props, 'importfile', expand=True)

        print(bpy.data.scenes['Blender Data'].analysis_props.importfile)