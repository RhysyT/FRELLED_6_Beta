# Scrolls all scripts to the top, positions the cursor at the start, and restores the script presented to the user as the
# MainSetup.py script. Have to run this manually, but this is still better than manually checking all scripts !

# Script SHOULD be executed by MainSetup.py, but can't get this to run correctly on startup

import bpy

# Iterate through all text blocks in Blender
for text_block in bpy.data.texts:
    # Check if the text block is open in the Text Editor
    if text_block.is_in_memory:    
        # Access the Text Editor space
        text_editor_space = bpy.context.space_data
        # Set the text block to the current one
        text_editor_space.text = text_block
        # Scroll to the top of the script
        bpy.ops.text.move(type='FILE_TOP')
        # Place the cursor at the start of the script
        bpy.ops.text.move(type='LINE_BEGIN')
    
# Reset to the Main Setup script
text_editor_space.text = bpy.data.texts.get('MainSetup.py')