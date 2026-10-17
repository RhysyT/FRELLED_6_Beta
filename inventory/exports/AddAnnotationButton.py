# Add annotation button

# Script executed by : FRELLEDFigures.py

import bpy
import math

FP = bpy.data.scenes['Blender Data'].figures_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Ensure annotations will actually be visible !
AP.show_labels = True

# Get list of currently selected objects, so we can restore them later
selectedobs = bpy.context.selected_objects

# We'll need a single region selected for this to work
reglist = selectedregions()
if len(reglist) > 1:
    print('Error ! To add annotations, one and only one region must be selected.')
    popup('Error ! To add annotations, one and only one region must be selected.','Too many regions selected !')

if len(reglist) == 0:
    print('Error ! Adding annotations requires a single selected region.')
    popup('Error ! To add annotations, one and only one region must be selected.','No regions selected !')
    
if len(reglist) == 1:
    # Name of the region is used when naming its annotations
    regname = str(reglist[0].name).split('_Region')[0]
    
    # Creating annotations is a two-step process. First create the object, then name it and give it materials.
    
    # Text labels
    if FP.annotation_menu == 'text':         
        # Initially give it a dummy name. We'll set this properly later on.
        TextOb = bpy.data.curves.new(type="FONT",name='Placeholder')
        AnnotationOb = bpy.data.objects.new('Placeholder',TextOb)
        # Set the text displayed
        AnnotationOb.data.body = FP.annotation_text
        # Need to have only the annotation object selected for the some other steps
        bpy.ops.object.select_all(action='DESELECT')
        AnnotationOb.select = True
        # Have to link the object to the current scene
        currentscene = bpy.context.scene
        currentscene.objects.link(AnnotationOb)
        # Weirdly, we also have to set its position. I don't know why it doesn't appear at the cursor location, but it just 
        # doesn't (possibly it's not visible when created ?)
        # Fist we get the 3D cursor postion    
        for thing in bpy.context.window.screen.areas:
            if thing.type == 'VIEW_3D':
                space = thing 
        cpos = space.spaces[0].cursor_location
        
        AnnotationOb.location[0] = cpos[0]
        AnnotationOb.location[1] = cpos[1]
        AnnotationOb.location[2] = cpos[2]

        # And also rotate it to align with the XY-view
        AnnotationOb.rotation_euler[0] = math.radians(90.0)
        AnnotationOb.rotation_euler[1] = 0.0
        AnnotationOb.rotation_euler[2] = 0.0
        
        # For later naming and materials - all created annotations must be be called by the same Blender parameter
        thisob = AnnotationOb


    # For creating a beam use a torus. This has the advantage of being visible in 3D, easily scalable, and with the beam size
    # corresponding to the mid-position. Can also use a line, which is sometimes better for figures
    if FP.annotation_menu == 'beam' or FP.annotation_menu == 'linebeam':                
        print('Attempting to retrieve beam parameters from header, assuming position angle is in degrees if elliptical...')
        # First read in the beam parameters from the header
        fitsheadname = getheadername()
        fitshead = open(fitsheadname,'r')
        bmaj = None
        bmin = None
        bpa = None
        for line in fitshead:
            # Beam units seem to be in WCS units. Easier to use pixel values, so get the CDELT1. I have no clue what to do if 
            # CDELT2 is different, so let's ignore that silly possibility except to give the user a warning
            if 'CDELT1' in line:
                pixscale = abs(float(line.split('=')[1]))
            if 'CDELT2' in line:
                cd2 = abs(float(line.split('=')[1]))
            if 'BMAJ' in line:
                bmaj = abs(float(line.split('=')[1]))
            if 'BMIN' in line:
                bmin = abs(float(line.split('=')[1]))          
            if 'BPA' in line:
                bpa = float(line.split('=')[1])
        
        fitshead.close()
      
        # Now that the pixel scale has been checked from the X/RA axis, confirm that this is the same for the Y/Dec 
        # axis :
        if cd2 != pixscale:
            print('WARNING ! Different pixel scales for X/Y axes. Using the X-axix (RA) value.')
            
        # Check for any prolems with the beam parameters
        if bmaj == None:
            print('WARNING ! Beam parameters not found in FITS header, creating a circle of diameter 5 pixels.')
            popup('WARNING ! Beam parameters not found in FITS header, creating a circle of diameter 5 pixels.','Beam not found !')
            bmaj = 5.0
            pixscale = 1.0
        if bmaj != None and bmin == None:
            print('Minor axis not found, assuming circular beam...')
            bmin = bmaj
        if bpa == None:
            print('Position angle not found, assuming 0 degrees rotation...')
            bpa = 0.0
                                
        # Rescale to pixels
        bmaj = bmaj/pixscale
        bmin = bmin/pixscale
        
        # Add the beam mesh
        # 1) Torus. Add the torus. Note that major and minor radii here refer to the size and thickness of the torus, NOT the
        # major and minor axes. Object scale is not affected and thus is 1.0 by default. We need to use a large number of 
        # segments to ensure the mid-point within the ring is exactly at radius 0.5, so the scaling we apply will be correct
        # Set the thickness to be a fixed fraction of the beam diameter (already scaled to pixels)
        if FP.annotation_menu == 'beam':
            bthick = bmin*0.005
            bpy.ops.mesh.primitive_torus_add(major_segments=100, minor_segments=100, major_radius=0.5, minor_radius=bthick)
        # 2) Line
        if FP.annotation_menu == 'linebeam':
            bpy.ops.mesh.primitive_plane_add()                                
        
        # The newly-created object will be selected by default
        thisob = bpy.context.selected_objects[0]
        
        # Unlike text, we don't need to name the object yet, but we do need to scale and rotate it
        # Unlike regions, both scale and dimensions are already 1.0, so we just have to set the scale to the dimensions we 
        # want
        # For elliptical beams set the minor axis as well
        if FP.annotation_menu == 'beam':
            thisob.scale[0] = bmaj
            thisob.scale[1] = bmin
        # For line beams the scaling works in the usual way, so half the major axis to get the diameter correct. For the line
        # thickness just use a fixed fraction that looks nice
        if FP.annotation_menu == 'linebeam':
            # When setting dimensions in-script, need to update the scene to ensure the changes are really applied
            thisob.dimensions[0] = bmaj
            bpy.context.scene.update()
            thisob.dimensions[1] = bmaj/100.0
            bpy.context.scene.update()
                    
        # Lock the scaling so the user can't mess stuff up
        thisob.lock_scale[0], thisob.lock_scale[1], thisob.lock_scale[2] = True, True, True           

        # Rotate to align with the XY-view
        thisob.rotation_euler[0] = math.radians(90.0)
        thisob.rotation_euler[1] = 0.0
        thisob.rotation_euler[2] = 0.0
        
        # Rotate to position angle of beam...
        thisob.rotation_euler[1] = math.radians(bpa)
        print('Warning, rotation if beam is elliptical is still experimental ! Use with caution !')

        # Finally, alter the menu scaling parameter so the user can read off the scale. This won't cause recursion since the 
        # setannscale_func (called by changing annotation_scale) doesn't affect lines or beams        
        FP.annotation_scale = bmaj    
        
    
    # Circles follow the same procedure as the beam, except that the size is fixed                  
    if FP.annotation_menu == 'circle':
        # Add the torus. Note that major and minor radii here refer to the size and thickness of the torus, NOT the major and 
        # minor axes. Object scale is not affected and thus is 1.0 by default. We need to use a large number of segments to 
        # ensure the mid-point within the ring is exactly at radius 0.5, so the scaling we apply will be correct
        # Simplest solution is just to scale up the whole circle later on, so using a constant thickness ratio, i.e.
        # a fixed initial value
        cthick = 0.005
        bpy.ops.mesh.primitive_torus_add(major_segments=100, minor_segments=100, major_radius=0.5, minor_radius=cthick)
        
        # The newly-created object will be selected by default
        thisob = bpy.context.selected_objects[0]
        
        # Leave scale as default 1, will be set properly later

        # Rotate to align with the XY-view
        thisob.rotation_euler[0] = math.radians(90.0)
        thisob.rotation_euler[1] = 0.0
        thisob.rotation_euler[2] = 0.0               
        
    
    # To add a box-like structure, we'll add a plane and give it a wireframe modifer
    if FP.annotation_menu == 'box':
        bpy.ops.mesh.primitive_plane_add()
        
        # The newly-created object will be selected (and active) by default
        thisob = bpy.context.selected_objects[0]
        
        # Add the wireframe modifier and set the thickness
        bpy.ops.object.modifier_add(type='WIREFRAME')
        bpy.context.object.modifiers['Wireframe'].thickness = 0.005               

        # Rotate to align with the XY-view
        thisob.rotation_euler[0] = math.radians(90.0)
        thisob.rotation_euler[1] = 0.0
        thisob.rotation_euler[2] = 0.0                 
    
    # A cross can just be two planes. A plus will be the same. An arrow can be a single plane plus a three-point circle
    # Plus signs and crosses can be created with two orthogonal planes. The only difference is that the cross should be 
    # rotated by 45 degrees. 
    if FP.annotation_menu == 'plus' or FP.annotation_menu == 'cross':
        bpy.ops.mesh.primitive_plane_add()
        
        # The newly-created object will be selected (and active) by default
        thisob = bpy.context.selected_objects[0]
        
        # Give it a decent size ratio (will be scaled properly later, only the ratio is important here)
        thisob.scale[1] = 1.0
        thisob.scale[0] = 0.05
          
        # Create a copy
        bpy.ops.object.duplicate(linked=0,mode='TRANSLATION')
        
        # The newly-created object will be selected (and active) by default
        newob = bpy.context.selected_objects[0]
        
        # Rotate it
        newob = bpy.context.selected_objects[0]
        newob.rotation_euler[0] = 0.0
        newob.rotation_euler[1] = 0.0
        newob.rotation_euler[2] = math.radians(90.0) 
        
        # The duplication will make the new object selected and active and deselect the original. Reselect it :
        thisob.select = True     
        
        # Now we can joing the selected objects together :
        bpy.ops.object.join() 
        
        # Set rotation depending on whether it's a cross or a plus sign
        if FP.annotation_menu == 'cross':
            thisob = bpy.context.selected_objects[0]
            print(thisob.name)
            thisob.rotation_euler[0] = math.radians(90.0)
            thisob.rotation_euler[1] = math.radians(45.0)
            thisob.rotation_euler[2] = 0.0

        if FP.annotation_menu == 'plus':
            thisob = bpy.context.selected_objects[0]
            thisob.rotation_euler[0] = math.radians(90.0)
            thisob.rotation_euler[1] = 0.0
            thisob.rotation_euler[2] = 0.0 
                                                  
    
    # Create an arrow with a plane plus a three-point circle                           
    if FP.annotation_menu == 'arrow':
        # First the tail
        bpy.ops.mesh.primitive_plane_add()
        
        # The newly-created object will be selected (and active) by default
        arrowtailob = bpy.context.selected_objects[0]
        
        # Scale to a standard aspect ratio (overall scaling is set later)
        arrowtailob.dimensions[1] = 1.0
        arrowtailob.dimensions[0] = 0.1
                        
        # Now the head - a filled 3-point circle (no need to rotate it, will be aligned correctly by default)
        bpy.ops.mesh.primitive_circle_add(vertices=3, fill_type='TRIFAN')
        
        arrowheadob = bpy.context.selected_objects[0]
    
        # BUG WHEN CREATING CIRCLE PRIMITIVES. Have to set all dimensions at once, not individually
        arrowheadob.dimensions = [0.5, 0.5, 0.5]

        # Need to shift arrowhead to be at the end of the tail. Since it was created at the cursor position we need to know 
        # this :
        for thing in bpy.context.window.screen.areas:
            if thing.type == 'VIEW_3D':
                space = thing 
        cpos = space.spaces[0].cursor_location
        
        # Tail scale is always 1.0
        arrowheadob.location[1] = cpos[1] + 1.0
        
        # Join the objects
        arrowtailob.select = True
        bpy.ops.object.join()
        
        thisob = bpy.context.selected_objects[0]
       
        # Rotate to align with the XY-view
        thisob.rotation_euler[0] = math.radians(90.0)
        thisob.rotation_euler[1] = 0.0
        thisob.rotation_euler[2] = 0.0

                     
    # Set scaling, as long as the object is not the beam (size determined explicitly from FITS header)
    if FP.annotation_menu != 'beam' and FP.annotation_menu != 'linebeam':
        # Because we made the object from scaled objects, we need to apply scaling, otherwise rescaling it won't work as 
        # expected
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        thisob.scale[0] = FP.annotation_scale
        thisob.scale[1] = FP.annotation_scale
        thisob.scale[2] = FP.annotation_scale
        
        
    # Name the object. Syntax will be REGIONNAME_NNN_ANNOTATIONTYPE_NNN.
    annoprefix = FP.annotation_menu
    annonumber = 1
    while bpy.data.objects.get(regname+'_'+annoprefix+'_'+str(annonumber).zfill(3)) is not None:
        annonumber = annonumber + 1
    thisob.name = regname+'_'+annoprefix+'_'+str(annonumber).zfill(3)
    
    
    # Give the annotation the material. First check if it exists :
    annmat = bpy.data.materials.get(thisob.name)
    # If it doesn't, create it
    if annmat == None:
        annmat = bpy.data.materials.new(thisob.name)
    # Set it to be shadeless and of the colour specified in the box
    annmat.use_shadeless = True
    annmat.diffuse_color = FP.annotation_colour
    
    # Remove all materials from the object, just in case something went wrong
    thisob.data.materials.clear() 
    # Assign the correct material   
    thisob.data.materials.append(annmat)


    # Move to layer 9  
    thisoblayers = [False]*20
    thisoblayers[9] = True
    if thisob is not None:
        thisob.layers = thisoblayers
    
    
# Restore the objects to their original selection state
bpy.ops.object.select_all(action='DESELECT')
for ob in selectedobs:
    ob.select = True  