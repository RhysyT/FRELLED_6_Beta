# Set which layers must be visible. When setting the layers, at least one MUST be visible - if we don't do this it will fail.
# The solution is easy : set the list first, with at least one layer enabled, and then set the layers to use that list

# Alternatively we could set the visible layers directly and individually but this gets a bit awkward, e.g. :
##bpy.data.scenes['3D'].layers[0] = True
##bpy.data.scenes['3D'].layers[1:19] = [False for i in range(1,19)]	
# Note the last - we can set every value in the range [1:19] to a single entry, we have to specify a list. Which is bloody 
# annoying.

# In 2D mode, this script provides extra functionality, setting the location of the current visible plane based on the frame 
# number. It also adjusts the cursor position so that the cursor is always on the visible plane.

# In older versions of FRELLED (v <= 4.X), "dead zones" were possible if the view orientation was at the wrong angle. This was
# because it explicitly set the visible layer depending on the exact orientation, defaulting to an empty layer if it couldn't
# figure out the correct projection to display. The procedure here is much more robust. In effect it defaults to the previous
# (i.e. current) projection; that is, it only CHANGES the visible layers when it's able to determine exactly which projection
# should be visible.

# Updates for FRELLED v5.0.1 :
# - Increased the timer in the ModalViews script to 0.2 seconds. A longer polling interval stops it from executing the script
# too many times per second, which can cause a severe performance drop including with the graphical menus. 0.2 was found to be
# fast enough that there isn't much of a lag when the layers change as the viewer rotates
# - Changed the update of the view layers to only update those which are changed. Apparently, altering them all is much slower !
# - Minor change : "viewvector" values extracted only once
# - Minor change : this script now imported as a function by Modal Views
# The later two don't make much of a speed difference but they're good practise anyway.

# Script run by : ModalViews.py (called as a function); ScriptedAnimation.py

import bpy

def update_layers():
    # Only do anything if the toggle is enabled
    if bpy.data.scenes['Blender Data'].custom_props.use_modal_views == True:

        # Additionally, only do anything if the 3D view is visible
        space = None

        for thing in bpy.context.window.screen.areas:
            if thing.type == 'VIEW_3D':
                space = thing
                
        if space is not None:

            viewmatrix = space.spaces[0].region_3d.view_matrix
                     
            viewvector2 = viewmatrix[2]
            
            # Vectors for evaluating the orientation of the view. Marginally more efficient to extract them here rather than
            # repeatedly through the code (doesn't alter actual performance though)
            vv0 = viewvector2[0]
            vv1 = viewvector2[1]
            vv2 = viewvector2[2]            

            # The scene name will be either 3D or 2D.
            scn = bpy.context.scene
            mode = scn.name

            # Set a list of projections that are available to view. In practise this will be found by getting the layers of the 
            # objects "3DProj" and "2DProj". Here just set it manually
            #useproj = ['XY','XZ','ZY']
            # We'll also need to use a set order to simplify the array check later. Let it be :
            # XY, XZ
            # XY, ZY
            # XZ, ZY
            # XY, XZ, ZY

            # Get projection list based on marker empties
            useproj = []
            for proj in ['XY','XZ','ZY']:
                try:
                    thisemp = bpy.data.objects[mode+'Use'+proj]
                    if 'XY' in thisemp.name:
                        if thisemp.layers[0] == True:
                            useproj.append('XY')
                            
                    if 'XZ' in thisemp.name:
                        if thisemp.layers[1] == True:
                            useproj.append('XZ')
                    
                    if 'ZY' in thisemp.name:
                        if thisemp.layers[2] == True:
                            useproj.append('ZY')                
                except:
                    pass
                
                
            # Create a list of the layers. Since this is just a list, there's no problem setting every entry to be False to begin 
            # with. Then for each individual case we can set the single layer we need to activate.
            # The list will only be altered when the appropriate number of projections are found, so there's no need to keep 
            # reseting it.
            viewlayers = [False]*20 
            # Layer 4 will hold regions and layer 5 the axes. These should always be visible.
            viewlayers[3] = True
            
            # Layer 9 is a safety axis : at least one layer must be visible, otherwise Blender will ignore the list
            viewlayers[9] = True
            
            # Other objects depend on user toggle. Get the analysis properites for easier readability
            AP = bpy.data.scenes['Blender Data'].analysis_props
            
            # Region and main axis
            if AP.hide_main_axes == True:
                viewlayers[4] = False
            if AP.hide_main_axes == False:
                viewlayers[4] = True
            
            # Region axes
            if AP.show_axes == True:
                viewlayers[3] = True
            if AP.show_axes == False:
                viewlayers[3] = False
                
            # Flux maps
            if AP.show_fmaps == True:
                viewlayers[5] = True
            if AP.show_fmaps == False:
                viewlayers[5] = False  
                
            # Flux contours
            if AP.show_fconts == True:
                viewlayers[6] = True
            if AP.show_fconts == False:
                viewlayers[6] = False
                
            # Renzograms
            if AP.show_renzo == True:
                viewlayers[7] = True
            if AP.show_renzo == False:
                viewlayers[7] = False 
                
            # Velocity maps
            if AP.show_vmap == True:
                viewlayers[8] = True
            if AP.show_vmap == False:
                viewlayers[8] = False
                
            # Annotations
            if AP.show_labels == True:
                viewlayers[9] = True
            if AP.show_labels == False:
                viewlayers[9] = False
                            
            # Velocity dispersion maps
            if AP.show_vdmap == True:
                viewlayers[13] = True
            if AP.show_vdmap == False:
                viewlayers[13] = False
                
            # SDSS maps
            if AP.show_sdss == True:
                viewlayers[14] = True
            if AP.show_sdss == False:
                viewlayers[14] = False 
                
            # Isosurfaces
            if AP.show_iso == True:
                viewlayers[15] = True
            if AP.show_iso == False:
                viewlayers[15] = False 
                
            # Camera rigs
            if AP.show_cameras == True:
                viewlayers[16] = True
            if AP.show_cameras == False:
                viewlayers[16] = False 

            # Point clouds
            if AP.show_points == True:
                viewlayers[17] = True
            if AP.show_points == False:
                viewlayers[17] = False 
                
            
            # If FITS file disabled, disable the FITS layers
            if AP.show_fits == False:
                viewlayers[0] = False
                viewlayers[1] = False
                viewlayers[2] = False
                viewlayers[10] = False
                viewlayers[11] = False
                viewlayers[12] = False


            # If FITS file enabled, set the appropriate layers
            if AP.show_fits == True:
                # Cases of only a single projection chosen 
                if useproj == ['XY']: 
                           
                    if (vv1 < 0.0) :      
                        viewlayers[0] = True
                        
                    if (vv1 >= 0.0):
                        viewlayers[10] = True

                if useproj == ['XZ']:
                    
                    if vv2 > 0.0:
                        viewlayers[11] = True
                        
                    if vv2 <= 0.0:
                        viewlayers[1] = True
                       
                if useproj == ['ZY']:
                    
                    if (vv0 > 0.0) :
                        viewlayers[12] = True
                                        
                    if (vv0 <= 0.0) :
                        viewlayers[2] = True
                 
                           
                # Now we need to figure out the case of multiple projections. We're only ever going to show a single layer at a 
                # time (exception will be case of VR, but that's some way down the road).

                # Cases where two projections are enabled. The structure of each of these is slightly different, since the viewing
                # angles can conflict in different ways. So the procedure to test what's visible is not universal.
                if useproj == ['XY','XZ']:
                    # Conditions for viewing the XY plane - only if at a low angle (close to view 1)
                    if (vv1 <= -0.7071) and (vv2 < 0.7071):   
                        viewlayers[0] = True
                    if (vv1 >= 0.7071) and (vv2 < 0.7071):      
                        viewlayers[10] = True
                        
                    # Universal conditions for viewing the XZ plane (overhead or underneath)
                    if vv2 >= 0.7071:
                        viewlayers[11] = True
                        
                    if vv2 <= -0.7071:
                        viewlayers[1] = True
                    
                    # If too much at a 'sideways'angle to the XY plane, show the XZ instead, even if at a low angle    
                    if (-0.7071 < vv1 < 0.7071) and (vv2 > 0.0): 
                        viewlayers[11] = True
                    if (-0.7071 < vv1 < 0.7071) and (vv2 < 0.0): 
                        viewlayers[1] = True
                    
                if useproj == ['XY','ZY']:    
                    # Show the XY plane if close to face-on, regardless of other conditions
                    if vv1 < -0.7071:
                        viewlayers[0] = True
                        
                    if vv1 >= 0.7071:
                        viewlayers[10] = True
                    
                    # If outside the optimal zone for XY, show the ZY projections    
                    if (-0.7071 <= vv1 <= 0.7071) and vv0 > 0:
                        viewlayers[12] = True
                        
                    if (-0.7071 <= vv1 <= 0.7071) and vv0 <= 0:
                        viewlayers[2] = True
                              
                if useproj == ['XZ','ZY']: 
                 
                    # If overhead, view XZ plane regardless of other conditions
                    if vv2 > 0.7071:
                        viewlayers[11] = True
                        
                    if vv2 < -0.7071:
                        viewlayers[1] = True
                        
                    # If at lower angles, view the ZY plane
                    if (-0.7071 <= vv2 <= 0.7071) and vv0 > 0:
                        viewlayers[12] = True
                        
                    if (-0.7071 <= vv2 <= 0.7071) and vv0 < 0:
                        viewlayers[2] = True
                        
                    # Ideally, when close to view 1, show the XZ plane instead of ZY         


                # Finally the case of using all three projections
                if useproj == ['XY','XZ','ZY']:
                    
                    # XY, FRONT VIEW
                    if vv1 <= -0.7071:          # Close to XY
                        if vv2 < 0.7071:        # Not close to XZ
                            if vv0 < 0.7071:    # Not close to ZY
                                viewlayers[0] = True
                    
                    # XY, REVERESE VIEW    
                    if vv1 >= 0.7071:
                        if  vv2 < 0.7071:
                            if vv0 < 0.7071:
                                viewlayers[10] = True
                    
                    
                    # XZ, FRONT VIEW            
                    if vv1 > -0.7071:           # Not close to XY     
                        if vv2 < -0.7071:       # Close to XZ
                            if vv0 < 0.7071:    # Not close to ZY
                                viewlayers[1] = True   

                    # XZ, REVERSE VIEW
                    if vv1 > -0.7071:
                        if vv2 > 0.7071:
                            if vv0 < 0.7071:
                                viewlayers[11] = True
                     
                                
                    # ZY FRONT VIEW            
                    if vv1 > -0.7071:           # Not close to XY     
                        if vv2 < 0.7071:        # Not close to XZ
                            if vv0 < -0.7071:   # Close to ZY
                                viewlayers[2] = True  

                    # ZY REVERSE VIEW            
                    if vv1 > -0.7071:
                        if vv2 < 0.7071:
                            if vv0 > 0.7071:
                                viewlayers[12] = True
                                
                    
                    # If no projection has been set, we're in a dead zone. Arbitrarily use the XY projection case, since all will
                    # give equally good results here
                    if viewlayers[0] == False and viewlayers[1] == False and viewlayers[2] == False:
                        if viewlayers[10] == False and viewlayers[11] == False and viewlayers[12] == False:
                            if (vv1 < 0.0) :      
                                viewlayers[0] = True
                        
                            if (vv1 >= 0.0):
                                viewlayers[10] = True    
                                                       
                         
            # Now we can set which layers should be visible. Only update the CHANGED layers, not the whole 
            # layer list, as this is much faster !
            current_layers = list(bpy.data.scenes[mode].layers)
            for i in range(20):
                if viewlayers[i] != current_layers[i]:
                    bpy.data.scenes[mode].layers[i] = viewlayers[i]  


            # In 2D mode, animate the visible plane based on its slice number. Also fix the cursor position to be at the current 
            # slice location. No need to worry about FITS visibility in 2D mode, except that if it's disabled, we don't need to
            # set or contrain the frame
            if mode == '2D' and bpy.data.scenes['Blender Data'].analysis_props.show_fits == True:
                
                # Get the current cursor position
                cpx = bpy.context.scene.cursor_location[0]
                cpy = bpy.context.scene.cursor_location[1]
                cpz = bpy.context.scene.cursor_location[2]
                
                # Get the stretch factor using the scaling from one of the empties
                xyemp = bpy.data.objects[mode+'XYEmpty']
                stretchfactor = xyemp.scale[1]
                
                if 'XY' in useproj:
                    if viewlayers[0] == True or viewlayers[10] == True:
                        # Override the 3D setting - 2D doesn't have reverse images
                        viewlayers[0] = True
                        viewlayers[10] = False
                        bpy.data.scenes[mode].layers = viewlayers
                        
                        vslice = bpy.data.objects['Image_XY_'+mode+'_000']
                        
                        # Get the maximum number of slices from the texture
                        tex = bpy.data.textures['Image_XY_'+mode+'_000']
                        maxslices = tex.image_user.frame_duration
                        
                        curframe = bpy.context.scene.frame_current
                        
                        if curframe <= maxslices:
                            vslice.location[1] = curframe
                        if curframe > maxslices:
                            vslice.location[1] = maxslices
                            
                        # Set the cursor position. Since in this projection the whole image moves according to the frame and 
                        # stretch factor, we have to account for this - not necessary for the other cases, where the user can see
                        # the position directly.
                        # We only need to do this if the image plane is actually visible
                        if vslice.hide == False:          
                            bpy.context.scene.cursor_location = (cpx,curframe*stretchfactor,cpz)
                        

                if 'XZ' in useproj:
                    if viewlayers[1] == True or viewlayers[11] == True:
                        # Override the 3D setting - 2D doesn't have reverse images
                        viewlayers[1] = True
                        viewlayers[11] = False
                        bpy.data.scenes[mode].layers = viewlayers
                        
                        vslice = bpy.data.objects['Image_XZ_'+mode+'_000']
                        
                        # Get the maximum number of slices from the texture
                        tex = bpy.data.textures['Image_XZ_'+mode+'_000']
                        maxslices = tex.image_user.frame_duration
                        
                        curframe = bpy.context.scene.frame_current
                        
                        if curframe <= maxslices:
                            vslice.location[2] = bpy.context.scene.frame_current
                        if curframe > maxslices:
                            vslice.location[2] = maxslices
                            
                        # Set the cursor position, if the image plane is visible.
                        if vslice.hide == False:                 
                            bpy.context.scene.cursor_location = (cpx,cpy,curframe)
                        
                            
                if 'ZY' in useproj:
                    if viewlayers[2] == True or viewlayers[12] == True:
                        # Override the 3D setting - 2D doesn't have reverse images
                        viewlayers[2] = True
                        viewlayers[12] = False
                        bpy.data.scenes[mode].layers = viewlayers
                        
                        vslice = bpy.data.objects['Image_ZY_'+mode+'_000']
                        
                        # Get the maximum number of slices from the texture
                        tex = bpy.data.textures['Image_ZY_'+mode+'_000']
                        maxslices = tex.image_user.frame_duration
                        
                        curframe = bpy.context.scene.frame_current
                        
                        if curframe <= maxslices:
                            vslice.location[0] = bpy.context.scene.frame_current
                        if curframe > maxslices:
                            vslice.location[0] = maxslices
                            
                        # Set the cursor position, if the image plane is visible
                        if vslice.hide == False:                  
                            bpy.context.scene.cursor_location = (curframe,cpy,cpz)
             
             
                # Now that the correct layers have been set, we can also set the frame range. We can get these from the textures, 
                # making provision for the case where the projection hasn't been imported
                tex = None
                bpy.data.scenes['2D'].frame_start = 1
                # XY
                if viewlayers[0] == True:
                    tex = bpy.data.textures['Image_XY_2D_000']
                    bpy.data.scenes['2D'].frame_end = tex.image_user.frame_duration
                    
                #XZ
                if viewlayers[1] == True:
                    tex = bpy.data.textures['Image_XZ_2D_000']
                    bpy.data.scenes['2D'].frame_end = tex.image_user.frame_duration
                #ZY
                if viewlayers[2] == True:
                    tex = bpy.data.textures['Image_ZY_2D_000']
                    bpy.data.scenes['2D'].frame_end = tex.image_user.frame_duration
                    
                # Now that the frame limit has set, if the current frame exceeds it, set it to the mid-value
                if tex is not None:
                    if bpy.data.scenes['2D'].frame_current > bpy.data.scenes['2D'].frame_end:
                        bpy.data.scenes['2D'].frame_current = int(tex.image_user.frame_duration/2.0)
                        
                # If the texture has not been imported, just set it to frame 1 - it doesn't matter since there's nothing to see
                # anyway
                if tex is None:
                    bpy.data.scenes['2D'].frame_current = 1
                
                # Lock the timeline so the user can't click outside the frame window (can still use the keyboard though)
                bpy.data.scenes['2D'].lock_frame_selection_to_range = True
                
                # If the current frame parameter has been set, set the current frame to this value
                if AP.thisframe != 'None':
                    bpy.data.scenes['2D'].frame_current = int(AP.thisframe)
                    # Set the parameter back to None so it will only update when the buttons are pressed
                    AP.thisframe = 'None'