# Creates the master version of the camera rig. This is then copied when needed to create on-the-fly camera setups (problems
# with both creating cameras and parenting during the scripts, hence this incovenient workaround).

# Needs to be run from the 3D scene. Other scripts will copy the rig and also link the copies to the appropriate scene.

# Standalone script not called by any of the others. Must be run manually.

import bpy

# Disable modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False

# Go to layer 19
viewlayers = [False]*20
viewlayers[19] = True
bpy.data.scenes['3D'].layers = viewlayers

# Create the camera
bpy.ops.object.camera_add()
master_camera = bpy.context.selected_objects[0]
master_camera.name = 'MasterCamera'

# Create the master positional empty
bpy.ops.object.empty_add(type='PLAIN_AXES')
master_mainemp = bpy.context.selected_objects[0]
master_mainemp.name = 'Master_MainEmpty'

# Create the master rotational empty
bpy.ops.object.empty_add(type='PLAIN_AXES')
master_rotemp = bpy.context.selected_objects[0]
master_rotemp.name = 'Master_RotEmpty'

# Deselect everything, deactivate everything
for ob in bpy.data.objects:
	ob.select = False	
bpy.context.scene.objects.active = None


# Parent the camera to the rotational empty
master_rotemp.select = True        
master_camera.select = True
bpy.context.scene.objects.active = master_rotemp
bpy.ops.object.parent_set(type='OBJECT')   

bpy.context.scene.update()  


# Deselect everything, deactivate everything
for ob in bpy.data.objects:
	ob.select = False	
bpy.context.scene.objects.active = None


# Parent the rotation empty to the main empty, by the same method
master_mainemp.select = True        
master_rotemp.select = True
bpy.context.scene.objects.active = master_mainemp
bpy.ops.object.parent_set(type='OBJECT')   

bpy.context.scene.update() 


# Now disable selection and visibility of the three objects
for ob in [master_camera, master_mainemp, master_rotemp]:
    ob.select = False
    ob.hide = True
    ob.hide_select = True
    ob.hide_render = True

bpy.context.scene.objects.active = None    

# Finally restore modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False

