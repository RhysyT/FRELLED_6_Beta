# Loads sequential display files and renders the output

# Script executed by : MainSetup.py

import bpy
import os
import imp

# Internal scripts imported as functions
import AutoFindProjection
imp.reload(AutoFindProjection)
from AutoFindProjection import getprojection

import ViewActiveCam
imp.reload(ViewActiveCam)
from ViewActiveCam import viewfromcamera

import ThreeDViewAuto
imp.reload(ThreeDViewAuto) 
from ThreeDViewAuto import update_layers

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props
FP = bpy.data.scenes['Blender Data'].figures_props

# Get the directory where the Blender file is
blenddir = bpy.path.abspath("//")

# Assume isosurfaces should not be animated - this is checked later
FP.doisos = False

# Check if the master animation file exists, and if it does, if it contains valid animation data
doanimation = False
displayfiles = []
animcount = 0
if os.path.isfile(blenddir+'/AnimationDisplayFiles/AnimationControl.txt') == True:
	#print('Found main animation file. Checking if anything to animate...')
	animationfile = open(blenddir+'/AnimationDisplayFiles/AnimationControl.txt','r')
		
	for line in animationfile:
		# Remove carriage returns
		fixedline = line.splitlines()[0]
		
		# Skip comments
		if '#' in fixedline:
			continue
		
		# Count the number of times the animation status was set. This allows to err on the side of caution, and only actually
		# do the animation if the status was set once and only once to ON
		if 'ANIMATION=' in fixedline:
			animcount = animcount + 1
		
		# Enable animation only if explicitly set 
		if 'ANIMATION=ON' in fixedline:
			doanimation = True
		if 'ANIMATION=OFF' in fixedline:
			doanimation = False		
		if 'ANIMATION' not in fixedline:
			displayfiles.append(fixedline)
			
	animationfile.close()

# Just in case the user was playing silly buggers, disable animation if the status was set multiple times, or if no files were
# actually found	
if animcount > 1 or len(displayfiles) == 0:
	doanimation = False	


# Determine whether we should animate isosurfaces or not. First, check that an object called WholeCube exists :
wholecube = bpy.data.objects.get('WholeCube_001_RegionWire')
# If it does, check that the map type is set to isosurfaces :
if wholecube is not None:
	# If the map type is isosurfaces, check the first two display files and see if any of the contour parameters are different :
	if  AP.map_type == 'iso':
		firstdispfile = open(blenddir+'/AnimationDisplayFiles/'+displayfiles[0],'r')
		for line in firstdispfile:
			if 'Contour minimum value' in line:
				mincont = line.split('=')[1].splitlines()[0]
			if 'Contour step value' in line:
				contstp = line.split('=')[1].splitlines()[0]			
			if 'Contour maximum value' in line:
				maxcont = line.split('=')[1].splitlines()[0]
			if 'Contour thickness value' in line:
				conthik = line.split('=')[1].splitlines()[0]
		firstdispfile.close()

		secondispfile = open(blenddir+'/AnimationDisplayFiles/'+displayfiles[1],'r')		
		for line in secondispfile:
			if 'Contour minimum value' in line:
				newmincont = line.split('=')[1].splitlines()[0]
			if 'Contour step value' in line:
				newcontstp = line.split('=')[1].splitlines()[0]			
			if 'Contour maximum value' in line:
				newmaxcont = line.split('=')[1].splitlines()[0]
			if 'Contour thickness value' in line:
				newconthik = line.split('=')[1].splitlines()[0]
		secondispfile.close()	
		
		# If any of the parameters are different, then we should animate the isosurfaces
		if (newmincont != mincont) or (newcontstp != contstp) or (newmaxcont !=	maxcont) or (newconthik != conthik):
			FP.doisos = True
				
												
# In the specific case where we only animate the camera and nothing else, we can greatly increase efficiency by only exporting
# projections as needed. For this we need checks to ensure that FITS file, projections, and data values remain constant
# Previous FITS file
oldfits = None
projlist = []
oldproj = None
olddmin = None
olddmax = None
oldmindcol = None
oldmaxdcol = None
oldsecdmin = None
oldsecdmax = None
oldsecolmin = None
oldsecolmax = None
# Simple parameters to control whether we need to do the import and/or export or not. This is evaluated every frame by 
# checking if any of the above parameters have changed. Separate since although we will always need to import if we export, we
# may can sometimes import projections which have already been exported
doexport = False
doimport = False

if doanimation == True:
    print('Proceeding with batch animation...')
	
    # Initially we do want to produce the FITS header file and draw the axes. If the user doesn't want to see them they can
    # disable their display, but it's safest to draw them once in case they want them to be shown
    CP.do_headeraxes = True
	
    for displayfile in displayfiles:
        # Get the display file for each frame and set the file path				
        CP.display_filename = displayfile
        CP.display_filepath = blenddir+'/AnimationDisplayFiles/'+displayfile
		
        # Apply the settings
        bpy.ops.load.displayfile()
                    				
        # Although the projection may have been set in the display file, better to use the built-in script to determine which
        # projection to use. Also guarantees that we only need to do one projection, which is significant for optimisation. So
        # first disable everything :
        CP.e_xy = False
        CP.e_xz = False
        CP.e_zy = False
        CP.i_xy = False
        CP.i_xz = False
        CP.i_zy = False
		
        # Find the best projection to use for the current viewing angle. Don't set it to import or export just yet - we need
        # to check if we really need it or not first
        projection = getprojection()
		
        bpy.context.scene.update()
		
					
        # Now check if all the parameters are constant, and if so, enable the export/import
        if oldfits != CP.fullfilename:
            doexport = True
        if olddmin != CP.dmin:
            doexport = True
        if olddmax != CP.dmax:
            doexport = True
        if oldmindcol != CP.dcmin:
            doexport = True
        if oldmaxdcol != CP.dcmax:
            doexport = True
        if oldsecdmin != CP.mdmin:
            doexport = True
        if oldsecdmax != CP.mdmax:
            doexport = True
        if oldsecolmin != CP.dcmin:
            doexport = True
        if oldsecolmax != CP.dcmax:
            doexport = True
        if oldproj != projection:
            doimport = True
		
        # If the export is still disabled, we still need to check if the current projection has already been done or not
        if doexport == False:
            if projection not in projlist:
                doexport = True
                
        # Finally, check we do actually want to show the FITS file (might not, e.g. for animating isosurfaces)
        if AP.show_fits == False:
            doexport = False
				
        # Now we can set the export status of the projection. Only need to enable the one we'll use since all others already
        # disabled. We both export and import this projection, since it's been changed
        if doexport == True:
            if projection == 'XY':
                CP.e_xy = True
                CP.i_xy = True
            if projection == 'XZ':
                CP.e_xz = True
                CP.i_xz = True
            if projection == 'ZY':
                CP.e_zy = True
                CP.i_zy = True
				
        # But it can also happen that we don't need to export (because we did it already) but do need to import :
        if doexport == False and doimport == True:
            if projection == 'XY':
                CP.i_xy = True
            if projection == 'XZ':
                CP.i_xz = True
            if projection == 'ZY':
                CP.i_zy = True			
					
        # If we either exported or imported the data, use the standard loading procedure. If we didn't need to do either, then
        # no need to load in the data - we've already got what we need on screen
        if doexport == True or doimport == True:	
            bpy.ops.load.data()

        # If the settings support animating the isosurfaces, regenerate them
        if FP.doisos == True:
            exec(bpy.data.texts['GenerateIsos.py'].as_string())
			
        # Ensure we're viewing from the active camera
        viewfromcamera()
						
        bpy.context.scene.update()
        # Manually execute the viewing script, more reliable than running the modal background script
        # exec(bpy.data.texts['ThreeDViewAuto.py'].as_string())
        update_layers()

		
        # Set the render file based on the current frame
        frame = bpy.context.scene.frame_current

        # Do the render, according to the designated rendering mode
        # 1) OpenGL rendering
        if FP.rendermode == 'opengl':
            # Use "invoke default" to ensure it doesn't render in the background, hence forcing the viewpoint to update 
            # correctly
            bpy.ops.render.opengl(write_still = True)
        
        # 2) Standard Blender internal render engine    
        if FP.rendermode == 'full':
            bpy.ops.render.render(write_still = True)       
		

        # Disable creating the header and drawing the axes. This is done here at the end of the loop so they both get created
        # initially
        CP.do_headeraxes = False
		
        # Append the projection we have used to the list
        projlist.append(projection)
		
        # Set the current data values to be the old parameters
        oldfits = CP.fullfilename
        olddmin = CP.dmin
        olddmax = CP.dmax
        oldmindcol = CP.dcmin
        oldmaxdcol = CP.dcmax
        oldsecdmin = CP.mdmin
        oldsecdmax = CP.mdmax
        oldsecolmin = CP.dcmin
        oldsecolmax = CP.dcmax
        oldproj = projection
		
        # Reset the export/import flags
        doexport = False
        doimport = False
		
		
    # Disable animation for future loading !
    print('Animation complete ! Disabling animation, look in the AnimationControl.txt files to re-enable.')
    animationfile = open(blenddir+'/AnimationDisplayFiles/AnimationControl.txt','w')
    animationfile.write('# List here all the display files to animate, or just "ANIMATION=OFF" to disable batch animation'+'\n')
    animationfile.write('# Lines starting with "#" are treated as comments and ignored'+'\n')
    animationfile.write('ANIMATION=OFF'+'\n')
	
    # Still list all the files the user had originally, in case they want to re-render for some reason (e.g. if animation was
    # aborted)
    for displayfile in displayfiles:
        animationfile.write(str(displayfile)+'\n')
	
    animationfile.close()
	
    # Re-enable header and axes in cases the user needs to redraw them
    CP.do_headeraxes = True