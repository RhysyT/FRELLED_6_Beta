# Rename the selected regions

# Script executed by : FRELLEDAnalysis.py

import bpy

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions
from GetRegList import unselectedregions
from GetRegList import getallregions

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# First, check that the new naming prefix is okay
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
    
# Only proceed if the new prefix is okay
if nameisokay == True:        
    # Get a list of all the regions we want to rename
    regionstorename = selectedregions()
    
    # And the list of unselected regions
    otherregions = unselectedregions()
    
    # It's possible that our renaming will cause a conflict with a region that's in our selected list, so our list to check
    # needs to comprise ALL regions
    allregions = regionstorename+otherregions
    
    # The new prefix we want to use
    newprefix = AP.region_prefix
    
    # By default, assume no naming conflict exists
    namingconflict = False
    
    currentviewmode = CP.viewmode
    
    print('Renaming regions with the new prefix. The count will attempt to start from the user\'s')
    print('value, or if not possible, from the lowest available value.')
    
    for ob in regionstorename:
        # Get its complete current name
        currentname = ob.name
        
        # Start with the counter being the user's specified value, unless it's zero - must start from 1
        usercount = AP.region_count
        if usercount == 0:
            usercount = 1
        
        int(currentname.split('_')[1])
        
        # Its proposed new name will be the new prefix combined with the current counter value
        newname = newprefix+'_'+str(usercount).zfill(3)+'_RegionWire'
        
        # Check if an object already exists with the suggested name
        if bpy.data.objects.get(newname) is not None:
            namingconflict = True
            
            # Increase the count until a slot is found
            while namingconflict == True:
                usercount = usercount + 1
                namingconflict = False  # Assume the new value is good, then check all the regions (while statement is
                # evaluated at the start).
                for obj in allregions:
                    if obj.name == newprefix+'_'+str(usercount).zfill(3)+'_RegionWire':
                        namingconflict = True
                # If there are no conflicts, the while loop will now cease
                
        # We can now rename the object
        if namingconflict == False:
            ob.name = newprefix+'_'+str(usercount).zfill(3)+'_RegionWire'
                
            # Also rename the corresponding Solid region
            solidobj = bpy.data.objects[currentname.split('_RegionWire')[0]+'_RegionSolid']
            solidobj.name = newprefix+'_'+str(usercount).zfill(3)+'_RegionSolid'
            
            # We should also try and rename all the components (maps, annotations etc.)
            oldnamebase = currentname.split('_RegionWire')[0]
            for obj in bpy.data.objects:
                # Most components have names which start directly with e.g. Name_001
                if obj.name.startswith(oldnamebase):
                    restofname = obj.name.split(oldnamebase)[1]
                    newname = newprefix+'_'+str(usercount).zfill(3)+restofname
                    obj.name = newname
                    
                # Axes names start with the viewing mode
                if obj.name.startswith(currentviewmode+oldnamebase):      
                    restofname = obj.name.split(str(currentviewmode+oldnamebase))[1]
                    newname = currentviewmode+newprefix+'_'+str(usercount).zfill(3)+restofname
                    obj.name = newname  