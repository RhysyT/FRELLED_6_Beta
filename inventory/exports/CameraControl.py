# Control the cameras. Depending on the input parameters, this can create a new camera or edit an existing one. Camera 
# settings can be automatic or user-defined. If a named region is supplied, then the camera will be named accordingly and 
# positions will be set in relation to the region. If no region is supplied, it will use the whole cube.

import bpy
import numpy
import imp

# Script imported as function(s) in ActivateRegionCameraButton.py; AnimatecamFunc.py; CamerapropsFunc.py; FRELLEDFigures.py

# Internal script imported as function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props
# FP is set later, otherwise the Figures script (which imports this one) will not run as this will trigger update functions


# Function to either create a new camera, update the parameters of an existing one, or just retrieve the GUI values for 
# display when switching to an existing camera
# Takes as input the region name and the operation to perform (createcam, updatecam, or updategui)
def cameratools(regname, operation):
    
    # 0) Generic operations of the script that need to be done regardless    
    FP = bpy.data.scenes['Blender Data'].figures_props
	
    # Specify the names of the camera and its empties we'll be using, based on the provided region name and target type. These
    # will be used both for checking the objects already exist and naming them if they do not.
    if FP.camtarget == 'cube':
        cameraname = 'MainCube_Camera'
        mainempnme = 'MainCube_MainEmpty'
        rotempname = 'MainCube_RotEmpty'
    if FP.camtarget =='region' and regname != 'None':
        cameraname = regname.split('_Region')[0]+'_Camera'
        mainempnme = regname.split('_Region')[0]+'_MainEmpty'
        rotempname = regname.split('_Region')[0]+'_RotEmpty'
		
    # Try and get the camera and its two empties
    canupdate = True
    camera = bpy.data.objects.get(cameraname)
    MainEmpty = bpy.data.objects.get(mainempnme)
    PivotEmpty = bpy.data.objects.get(rotempname)
    
    # If any don't exist, set a flag that update mode not possible
    if (camera is None) or (MainEmpty is None) or (PivotEmpty is None):
        # If the user requested update mode but the camera or its empties do not exist, theoretically we could switch to
        # update mode here and create the camera rig on the fly. In practise this was found to be extremely complicated so
        # it's easier and safer to just warn the user
        if operation == 'updatecam':
            print('ERROR : cannot update camera.')
            canupdate = False
        	
    # Next, check if the cube has already been imported by checking for the existence of the axes in the current scene. If it
    # hasn't, then we won't proceed.
    viewmode = bpy.context.scene.name
    cubeoutline = bpy.data.objects.get(bpy.context.scene.name+'WholeCubeAxes_Outline')
    cubeimported = False
    if cubeoutline is not None:
        cubeimported = True
		
    if cubeimported == False:
        print('Data not loaded ! Please import the data before trying to visualise it.')
        # Disable the "Image edit mode" button (active.simpleregcam operator) from trying to switch to the active camera view
        FP.enableview = False
        popup('Need to load data before creating a camera !', 'No data !')
		
    # Get the region object, provided it actually exists (bit redundant since this will have been checked externally, but no 
    # harm in it either)
    regob = None
    if regname is not 'None':
        regob = bpy.data.objects.get(regname)
        if regob is None:
            print('Requested region not found !')
            # Disable the "Image edit mode" button (active.simpleregcam operator) from trying to switch to the active camera
            # view
            FP.enableview = False			
            popup('Region not found !', 'No region !')
		
    # If we want to use the whole cube, use the region outline as the object provided the cube has been imported
    if regname == 'None' and cubeimported == True:
        regob = cubeoutline
		
			
    # Get the currently selected objects (just so we can restore this later, as we'll need to deselect everything)
    currentselection = bpy.context.selected_objects
	

    # Two main operations of the script : create the camera, or just update an existing camera. Both will only proceed as long
    # as the cube has already been imported. A third possibility is that we're just updating the GUI values.
    # 1) Creating a new camera
    if operation == 'createcam' and cubeimported == True:
        # Ensure the cameras will be visible
        AP.show_cameras = True
        
        # Delete the existing camera and its empties if any of them already exist (easiest to start from scratch)
        if camera is not None:
            camera.name = '****'
            bpy.context.scene.objects.unlink(camera)            

        if MainEmpty is not None:
            MainEmpty.name = '****'
            bpy.context.scene.objects.unlink(MainEmpty)

        if PivotEmpty is not None:
            PivotEmpty.name = '****'
            bpy.context.scene.objects.unlink(PivotEmpty)        

    	
        # Add a new camera - automatically deselcts everything else
        #bpy.ops.object.camera_add()
        #camera = bpy.context.selected_objects[0]
        # BUGGED ! Unable to figure out why, but the above code creates a camera of zero size and the parenting gets messed
        # up. Maybe something context-related but unsure. Solution is to copy a pre-made camera instead. See also 
        # AnimatecamFunc.py and Minor Bugs 4.txt
        # Get the existing camera and copy it
        master_camera = bpy.data.objects['MasterCamera']
        # First copy the OBJECT data. By itself this will make a linked copy of the CAMERA data
        camera = master_camera.copy()
        # ... but we want an independent version of the camera data, so now we explicitly specify to copy the camera data as
        # well
        camera.data = master_camera.data.copy()
        # Now the camera data of our copy will be independent and editable !
        
        
        # Rename the camera object and data
        camera.name = cameraname
        camera.data.name = cameraname
        
        # Link it to the scene
        bpy.context.scene.objects.link(camera)
        
        # Make it selectable and visible (original Master camera is neither of these things, to help avoid accidents)
        camera.hide = False
        camera.hide_render = False
        camera.hide_select = False        
   	
        # Position the camera to be face-on either to the currently selected region (or the main cube outline)
        camera.location[0] = regob.location[0]
        camera.location[1] = -regob.dimensions[1]/2.0	# Using dimensions avoids need to check for z-axis stretching
        camera.location[2] = regob.location[2]
		
        camera.rotation_euler[0] = numpy.radians(90.0)
        camera.rotation_euler[1] = numpy.radians(0.0)
        camera.rotation_euler[2] = numpy.radians(0.0)
		
		
        # Add a new empty, automatically deslects everything else	
        bpy.ops.object.empty_add(type='PLAIN_AXES')
        MainEmpty = bpy.context.selected_objects[0]
        MainEmpty.name = mainempnme
			
        bpy.ops.object.empty_add(type='PLAIN_AXES')
        PivotEmpty = bpy.context.selected_objects[0]
        PivotEmpty.name = rotempname
		
		
        # Position the empties at the centre of the region
        MainEmpty.location[0] = regob.location[0]
        MainEmpty.location[1] = regob.location[1]
        MainEmpty.location[2] = regob.location[2]
		
        PivotEmpty.location[0] = regob.location[0]
        PivotEmpty.location[1] = regob.location[1]
        PivotEmpty.location[2] = regob.location[2]
        
        # Place the camera and its empties on the camera layer
        camlayers = [False]*20
        camlayers[16] = True
        camera.layers = camlayers
        MainEmpty.layers = camlayers
        PivotEmpty.layers = camlayers
		
        bpy.context.scene.update()

		
        # NOTE - ALL THIS PARENTING BELOW IS BUGGED.
        # Unclear what's going on. It seems to be that the parenting operation doesn't work immediately following the bpy.ops 
        # routines to create the objects. Therefore the solution is to have the parenting done within the updatecam section 
        # (below), which is called separately.
        # NOTE 2 - For reasons unknown, depsite much investigation, it appears to be impossible to get this routine to set up
        # the parenting in one single operation. The workaround is to have this called again at the start of animatecam_func 
        # by way of camprops_func. The camprops_func invokes this subroutine in updatecam mode and it works. Animatecam_func
        # does the same thing but it doesn't work. It's utterly baffling, but this solution at least works as expected ! 
        
        # Parent the pivot to the main. Matrix inversion just means that parenting doesn't apply any transformation
        #PivotEmpty.parent = MainEmpty
        #PivotEmpty.matrix_parent_inverse = MainEmpty.matrix_world.inverted()
        
        # There is some strange Blender bug with the above code - works fine for regular objects but not for empties. Have to 
        # use an alternative approach :
        # Deselect everything
        #bpy.ops.object.select_all(action='DESELECT') # OPERATOR IS NOT RELIABLE, HAVE TO DO THIS MANUALLY !
        for ob in bpy.data.objects:
            ob.select = False   
        # Select the empties
        MainEmpty.select = True
        PivotEmpty.select = True
        # Make the Main active
        bpy.context.scene.objects.active = MainEmpty
        # Now we can parent it in a special way that doesn't transform its location
        bpy.ops.object.parent_set(type='OBJECT')
        bpy.context.scene.update()
		
        # Parent the camera to the pivot, by the same method
        #camera.parent = PivotEmpty
        #camera.matrix_parent_inverse = PivotEmpty.matrix_world.inverted()
        #bpy.ops.object.select_all(action='DESELECT')
        for ob in bpy.data.objects:
            ob.select = False
        PivotEmpty.select = True        
        camera.select = True
        bpy.context.scene.objects.active = PivotEmpty
        bpy.ops.object.parent_set(type='OBJECT')   
        
        bpy.context.scene.update()    
      
        # Set it to be an orthographic camera by default, with the scale set from the GUI for now
        camdata = bpy.data.cameras[camera.name]
        camdata.type = 'ORTHO'
        
        # Regardless of the GUI FOV, set the camera FOV automatically to something vaguely sensible (same as the case for
        # setting it to zero)
        camdata.ortho_scale = max(regob.dimensions[0], regob.dimensions[2])               
        FP.cam_fov = camdata.ortho_scale
        
        # Set clipping
        camdata.clip_start = 0.01
		# Set the clipping using the cube outline object, rather than the region object, since we'll always want to see the
		# whole data set
        camdata.clip_end = max(cubeoutline.dimensions[0], cubeoutline.dimensions[1], cubeoutline.dimensions[2]) * 2.0      
		
        # Make the camera active
        bpy.context.scene.camera = camera

        bpy.context.scene.update()
		
    
    # 2) Updating an existing camera. By default the parmaters will be set to the simple values suitable for figures. We may 
    # need to update them according to the GUI, if the user requested it
    if operation == 'updatecam' and cubeimported == True and canupdate == True and FP.updatecam == True:
        camera = bpy.data.objects.get(cameraname)
        camdata = bpy.data.cameras[camera.name]
        MainEmpty = bpy.data.objects.get(mainempnme)
        PivotEmpty = bpy.data.objects.get(rotempname)

        # Check that Pivot is parented to Main empty, and if not, do the parenting (this is the same as the code in section 1, but here
        # it actually works) :
        if PivotEmpty.parent == None or PivotEmpty.parent != MainEmpty:
            # Deselect everything, make inactive
            for ob in bpy.data.objects:
                ob.select = False
            bpy.context.scene.objects.active = None  
            # Select the empties
            MainEmpty.select = True
            PivotEmpty.select = True
            # Make the Main active
            bpy.context.scene.objects.active = MainEmpty
            # Now we can parent it in a special way that doesn't transform its location
            bpy.ops.object.parent_set(type='OBJECT')
            bpy.context.scene.update()
            
        # Check that Camera is parented to Pivot, and if not, do the parenting (same method as above) :
        if camera.parent == None or camera.parent != PivotEmpty:
            for ob in bpy.data.objects:
                ob.select = False           
            bpy.context.scene.objects.active = None
            PivotEmpty.select = True        
            camera.select = True
            bpy.context.scene.objects.active = PivotEmpty
            bpy.ops.object.parent_set(type='OBJECT')

        
        if FP.cammode == 'ortho':
            camdata.type = 'ORTHO'
            camdata.ortho_scale = FP.cam_fov
            # If the FOV is 0, use the longest X or Z dimension of the object (don't use Y, this is velocity and not at all
            # relevant for this)
            if FP.cam_fov == 0.0:
                camdata.ortho_scale = max(regob.dimensions[0], regob.dimensions[2])                
                # Update the GUI so the user can alter things more easily
                FP.cam_fov = camdata.ortho_scale
                
        if FP.cammode == 'persp':
            camdata.type = 'PERSP'
            camdata.lens_unit = 'FOV'
            camdata.angle = numpy.radians(FP.cam_fov)
                
        MainEmpty.location[0] = regob.location[0] + FP.target_shiftx
        MainEmpty.location[1] = regob.location[1] + FP.target_shiftz
        MainEmpty.location[2] = regob.location[2] + FP.target_shifty 

        # If we rotate in the wrong order, things can get screwed up. Easiest solution is to set the rotation of the main
        # empty to control the azimuth and then pivot to set the altitude, which keeps the two rotations independent
        MainEmpty.rotation_euler[0] = 0.0
        MainEmpty.rotation_euler[1] = 0.0
        MainEmpty.rotation_euler[2] = -numpy.radians(FP.cam_az)

        PivotEmpty.rotation_euler[0] = -numpy.radians(FP.cam_alt)
        PivotEmpty.rotation_euler[1] = 0.0
        PivotEmpty.rotation_euler[2] = 0.0            
            
            
    	# Make the camera active. Switching to the camera view is done elsewhere.
        bpy.context.scene.camera = camera


    # 3) We just need to update the GUI values. This will happen if we press "Enable" or "Image Edit Mode" rather than
    # altering any property values. With FP.updatecam == False, GUI values can be set without altering camera or empties
    if operation == 'updategui' and canupdate == True and FP.updatecam == False:
        camera = bpy.data.objects.get(cameraname)
        camdata = bpy.data.cameras[camera.name]
        MainEmpty = bpy.data.objects.get(mainempnme)
        PivotEmpty = bpy.data.objects.get(rotempname)

		# Set perspective/ortho mode in GUI and GUI camera angle or scale
        if	camdata.type == 'ORTHO':
            FP.cammode = 'ortho'
            FP.cam_fov = camdata.ortho_scale	
        if camdata.type == 'PERSP':
            FP.cammode = 'persp'
            FP.cam_fov = numpy.degrees(camdata.angle)  # Don't convert radians/degrees, Blender does this automatically			

        # Set the shift and rotation in the GUI	
        FP.target_shiftx = MainEmpty.location[0] - regob.location[0] 
        FP.target_shiftz = MainEmpty.location[1] - regob.location[1] 
        FP.target_shifty = MainEmpty.location[2] - regob.location[2]

        # Have to have positive values of azimuth in the GUI
        FP.cam_az = abs(numpy.degrees(MainEmpty.rotation_euler[2]))
        FP.cam_alt = -numpy.degrees(PivotEmpty.rotation_euler[0])
        
        # Get the scaling from any scale component of the main empty        
        FP.regcam_scale = MainEmpty.scale[0]
        
        bpy.context.scene.update()

        # Restore the default behaviour (i.e. altering GUI alters values)
        FP.updatecam = True          

    	# Make the camera active. Switching to the camera view is done elsewhere.
        bpy.context.scene.camera = camera
          
        
    # Restore original selection
    bpy.ops.object.select_all(action='DESELECT')
    for ob in currentselection:
        ob.select = True				