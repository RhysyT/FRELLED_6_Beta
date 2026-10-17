# Add a new region at the current cursor coordinates

# Script exectuted by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import CheckRegionName
imp.reload(CheckRegionName)
from CheckRegionName import checkname

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# Disable the AutoMasking script
maskchecks = CP.check_masks
CP.check_masks = False

# Get the basic parameters we'll need
regprefix = AP.region_prefix    # Naming prefix
usercount = AP.region_count     # Naming suffix (count)
regshape  = AP.region_shape     # Shape of region
        
# Chek the naming prefix is okay
nameisokay = True
nameisokay = checkname('regular')
if nameisokay == False:
    popup('Sorry, that name causes problems ! Please call your region something else - see console for details.','Naming error !')
    print('A region name may not contain any of the following strings :')
    print('1)  "RegionWire"')
    print('2)  "RegionSolid"')
    print('3)  "Region"')
    print('4)   Underscores : "_"')
    print('5)  "Renzogram"')
    print('6)  "FluxMap"')
    print('7)  "RGB"')
    print('8)  "VelocityMap"')
    print('9)  "IntegratedFluxContours"')
    print('10) "PeakFluxMap"')
    print('11) "PeakFluxContours"')
    print('12) "Empty"')
    print('13) "3D"')
    print('14) "2D"')
    print('15) "XY"')
    print('16) "XZ"')
    print('17) "ZY"')
    print('18) "SpecialCubes"')
    print('19) "Image"')
    print('20) "heightfield"')

# Only proceed if we don't use a protected string
if nameisokay == True:
    # Cannot start from 0, that's reserved for selecting all regions/annotations
    if usercount == 0:
        usercount = 1
    
    
    # First thing's first : add the appropriate mesh at the cursor coordinates
    # Deselect everything
    bpy.ops.object.select_all(action='DESELECT')       
    # Add meshes used for ordinary regions. We'll need to get this object in memory for later handling. The bpy.ops 
    # automatically selects the created object and deselcts everything else, so use that
    # (Code to add non-regions has been moved to the Figures menu)
    if regshape == 'cuboid' or regshape == 'wholecube':
        bpy.ops.mesh.primitive_cube_add()
        thisob = bpy.context.selected_objects[0]
    if regshape == 'sphere':
        bpy.ops.mesh.primitive_ico_sphere_add()
        thisob = bpy.context.selected_objects[0]
    if regshape == 'cone':
        bpy.ops.mesh.primitive_cone_add()
        thisob = bpy.context.selected_objects[0]
    if regshape == 'cylinder':   
        bpy.ops.mesh.primitive_cylinder_add()
        thisob = bpy.context.selected_objects[0] 
    if regshape == 'monkey':
        bpy.ops.mesh.primitive_monkey_add()
        thisob = bpy.context.selected_objects[0]

            
    # NAME THE REGION
    # The user-specified prefix is fixed, but the count must be automatic. To keep regions and maps completely separate, the 
    # naming convention will be Name_XXX_Region
    # First create a list of all regions (wireframe only, so numbers will be correct)
    Regions = []
    existingregions = getallregions()
    for ob in existingregions:
        if regprefix in ob.name and '_RegionWire' in ob.name:
            Regions.append(ob)
            
    # Trivial case : if there are no existing regions, there cannot be a naming conflict
    if len(Regions) == 0:
        namingconflict = False
        
    # If there are existing regions, we need to check if any have a naming conflict
    if len(Regions) > 0:
        namingconflict = False
        for ob in Regions:
            if ob.name == regprefix+'_'+str(usercount).zfill(3)+'_RegionWire':
                namingconflict = True
    
    # If there is a conflict, increment the counter until there isn't. The loop is evaluated at the point of the "while" 
    # statement, so we can set the condition to be false inside the loop and it will still continue
    #currentcount = usercount
    while namingconflict == True:
        usercount = usercount + 1
        namingconflict = False  # Assume the new value is good, then check all the regions.
        for ob in Regions:
            if ob.name == regprefix+'_'+str(usercount).zfill(3)+'_RegionWire':
                namingconflict = True
            # If there are no conflicts, the while loop will now cease
                
    # If there's no naming conflict, go ahead and name the region.
    if namingconflict == False:
        thisob.name = regprefix+'_'+str(usercount).zfill(3)+'_RegionWire'
   
    
    # GIVE THE REGION A MATERIAL (shadeless wire, so won't obscure view when rendering)
    obmat = bpy.data.materials.new(name=thisob.name)
    obmat.use_shadeless = True
    obmat.type = 'WIRE'
    obmat.diffuse_color = AP.region_colour
                    
    thisob.data.materials.append(obmat)

           
    # SCALE THE REGION
    # By default, scale is 1.0 and dimensions are 2.0. More convenient to have them both 1.0. First scale the object down :
    thisob.scale[0] = 0.5
    thisob.scale[1] = 0.5
    thisob.scale[2] = 0.5
    
    # Now apply this new scale, i.e. set it to be 1.0 without changing the dimensions
    bpy.ops.object.transform_apply(scale = True)
    
    # In practise a scale of 1 is annoyingly small, so let's make the thing be 5 pixels in all dimensions
    thisob.scale[0] = 5.0
    thisob.scale[1] = 5.0
    thisob.scale[2] = 5.0
    
    # Special case. If the user uses the prefix "WholeCube", make it the same size as the cube
    if regprefix == 'WholeCube':
        sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
        thisob.scale[0] = sizex
        thisob.scale[1] = sizez*stretchfac
        thisob.scale[2] = sizey
        
        # We also need to set the position of this object, because (unlike other regions) it makes no sense for it to be 
        # anywhere outside the data
        thisob.location[0] = sizex / 2.0
        thisob.location[1] = (sizez*stretchfac)/2.0
        thisob.location[2] = sizey / 2.0  
        
        # We should also set the colour to be white, otherwise it can hide the axes during rendering
        AP.region_colour = [1.0,1.0,1.0]       
     
     
    # Link it to both 3D and 2D scenes. It will already be linked to the current scene so just do the other one
    currentscene = bpy.context.scene
    
    if currentscene.name == '2D':
        otherscene = bpy.data.scenes['3D']
    if currentscene.name == '3D':
        otherscene = bpy.data.scenes['2D']
        
    otherscene.objects.link(thisob)
    otherscene.update()
    
    # Set layers on both scenes. No need to deselect the objects when adding them; we want them to be selected so the user can
    # interact with them
    thisoblayers = [False]*20
    thisoblayers[4] = True
    thisob.layers = thisoblayers
    
    bpy.context.screen.scene = otherscene
    thisob.layers = thisoblayers
    bpy.context.screen.scene = currentscene
 
    
    # Default region draw type is X-ray wire, to ensure visibility
    thisob.draw_type = 'WIRE'
    thisob.show_x_ray = True
    
    # Duplicate object, storing the original so we can ensure it's selected afterwards
    bpy.ops.object.select_all(action='DESELECT')
    thisob.select = True
    bpy.ops.object.duplicate()
    oldob = thisob
    
    # The duplicate object will be used as the solid version
    thisob = bpy.context.selected_objects[0]
    thisob.name = thisob.name.split('Wire')[0]+'Solid'
    
    # Give it a new material so it will display as solid in the rendered view as well. Don't set type, will be surface by
    # default
    obmat = bpy.data.materials.new(name=thisob.name)
    obmat.use_shadeless = True
    obmat.diffuse_color = AP.region_colour
    
    # Remove all materials from the selected active object (should be okay since duplication automatically deselects
    # everything else)
    bpy.context.object.data.materials.clear()
    
    # Now we can give it the solid material               
    thisob.data.materials.append(obmat)
    
    # Set its draw type
    thisob.draw_type = 'SOLID'
    thisob.show_x_ray = False
    # Parent it to the old object - user will only interact with the wireframe version
    thisob.parent = oldob
    # Matrix inversion so that the duplicate object keeps its position
    thisob.matrix_parent_inverse = oldob.matrix_world.inverted()
    
    # Link it to the other scene
    otherscene.objects.link(thisob)
    otherscene.update()
    
    # Switch scenes and back to enforce the update
    bpy.context.screen.scene = otherscene
    bpy.context.screen.scene = currentscene
    
    # Make the solid object unselectable and unselected. Make the wireframe object active and selected    
    oldob.select = True
    bpy.context.scene.objects.active = oldob
    thisob.select = False
    thisob.hide_select = True 
    
    # Restore the original auto hide parameter
    CP.check_masks = maskchecks
    
    # Force a wireframe display if using WholeCube, otherwise nothing will be visible
    if regprefix == 'WholeCube':
        bpy.ops.wireregion.button()