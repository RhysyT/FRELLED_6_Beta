# Query NED for the selected region coordinates, opening the result in a web browser

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props 


# Call the function to get the spatial coordinate system from the FITS header file. This is needed to determine if the file
# even has a WCS. If it does, thereafter use the coordinate system specified in the GUI.
file_coordtype = getcoordsystype()

# "Type" can be 'EQUATORIAl', 'GALACTIC' or 'UNKNOWN'. If the latter, do not proceed as the queries will fail.
if file_coordtype == 'UNKNOWN':
    popup('File does not have a world coordinate system, query aborted !', "Unknown coordinate system !", 'ERROR')
    print('ERROR ! Coordinate system is of an unrecognised type. Only equatorial and galactic systems are currently supported.')

if file_coordtype != 'UNKNOWN':  
    coordtype = AP.coordsys     
    # Get list of selected regions
    reglist = selectedregions()
    
    # Get initial cursor position, so we can reset it when we're done
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing 
            
    ocx = space.spaces[0].cursor_location[0]
    ocy = space.spaces[0].cursor_location[1]
    ocz = space.spaces[0].cursor_location[2]
    
    # Array to hold the HTML code for each object
    htmllines = []
    
    # If no regions are selected, all we need is the cursor WCS. 
    useregions = True
    if len(reglist) == 0:
        print('No regions selected, using cursor coordinates...')
        nregs = 1
        useregions = False
        
    if useregions == True:
        nregs = len(reglist)

    # Print starting message if using multiple regions
    if nregs > 1:
        print('Generating HTML NED query file...')
    
    # Go through list of objects
    for i in range(nregs):
        if useregions == False:
            # Set "object" position to be that of the cursor
            ox = ocx
            oy = ocy
            oz = ocz
            # Set "object" size to be dummy values, they won't actually be used
            osx = 1.0
            osy = 1.0
            osz = 1.0
            wx = 1.0
            wy = 1.0
            
        # Otherwise get pixel coordinates of object
        if useregions == True:
            ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(reglist[i])
 
        # Get the world coordinates of the object. First set the cursor to the object position. No need to worry about Z/Y
        # order or stetching here - that's all handled by the WhereAmI script
        space.spaces[0].cursor_location[0] = ox
        space.spaces[0].cursor_location[1] = oy
        space.spaces[0].cursor_location[2] = oz
        
        # We can now use WhereAmI to find the world coordinates of the cursor, i.e. the current object
        exec(bpy.data.texts['WhereAmI.py'].as_string())
            
        # Get the decimal coordinate values   
        decmra  = AP.ralon
        decmdec = AP.dclat
        
        # If using equatorial coordinates, we need to convert RA to units of time instead of the (default) arc. Not needed for
        # galactic coordinates, for which NED can use arc directly
        if coordtype == 'equatorial':
            decmra = decmra / 15.0
                    
                        
        # Set the FOV. If user specifies a value, always use that. Unlike for the SDSS query, here the FOV values are in
        # arcminutes (SDSS uses arcseconds)
        if AP.ned_fov != 0:
            fov = AP.ned_fov
        
        # If zero and not using regions, use a sensible default (1.5')
        if AP.ned_fov == 0.0 and useregions == False:
            fov = 1.5  

        # If zero and using regions, use the object size
        if AP.ned_fov == 0.0 and useregions == True:              
            # If square, or x > y, use the x (RA) to define the FOV
            if osx >= osz:
                # Position the cursor at one side of the region along its x-axis
                space.spaces[0].cursor_location[0] = ox - (osx/2.0)
                # Get the current WCS
                exec(bpy.data.texts['WhereAmI.py'].as_string())
                decmramin  = AP.ralon
                
                # Repeat on the other side
                space.spaces[0].cursor_location[0] = ox + (osx/2.0)
                exec(bpy.data.texts['WhereAmI.py'].as_string())
                decmramax  = AP.ralon
                
                # Convert the RA range to arcminutes
                fov = abs(decmramax-decmramin)*60.0
                
            # If it's the y axis (Dec) which is larger, use that to set the FOV    
            if osx < osz:
                # Position the cursor at one side of the region along its y-axis
                space.spaces[0].cursor_location[0] = oz - (osz/2.0)
                # Get the current WCS
                exec(bpy.data.texts['WhereAmI.py'].as_string())
                decmdecmin = AP.dclat
                
                # Same again for the other size
                space.spaces[0].cursor_location[0] = oz + (osz/2.0)
                exec(bpy.data.texts['WhereAmI.py'].as_string())
                decmdecmax = AP.dclat
                
                # Convert the declination range to arcminutes
                fov = abs(decmdecmax-decmdecmin)*60.0
        
        
        # Note that in the above we convert RA to decimal time (if using equatorial coordinates), leaving Dec in units of arc.
        # Galactic coordinates remain in their default values of arc. This means the coordinates are already in the correct
        # units we need to feed to NED.               
 
        # Set URL based on user's options and coordinate type 
        
        # A : CLASSIC NED
        if AP.ned_mode == 'classic':
            # 1) No flags
            if AP.ned_galaxies == False and AP.ned_redshifts == False:
                # Equatorial coordinates
                if coordtype == 'equatorial':
                    url = 'http://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Equatorial&in_equinox=J2000.0&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&search_type=Near+Position+Search'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Galactic&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&search_type=Near+Position+Search'                            
            
            # 2) Only galaxies, redshifts unconstrained
            if AP.ned_galaxies == True and AP.ned_redshifts == False:
                if coordtype == 'equatorial':
                    url = 'http://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Equatorial&in_equinox=J2000.0&lon='+str(decmra)+str('&lat=')+str(decmdec)+str('&radius=')+str(fov)+'&search_type=Near+Position+Search+&ot_include=ANY&in_objtypes1=Galaxies&in_objtypes1=GPairs&in_objtypes1=GTriples&in_objtypes1=GGroups&in_objtypes1=GClusters&nmp_op=ANY&out_csys=Equatorial&out_equinox=J2000.0&obj_sort=Distance+to+search+center&of=pre_text&zv_breaker=30000.0&list_limit=5&img_stamp=YES'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Galactic&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&in_objtypes1=Galaxies&in_objtypes1=GPairs&in_objtypes1=GTriples&in_objtypes1=GGroups&in_objtypes1=GClusters&search_type=Near+Position+Search'                            
                      
            # 3) Any object with redshift measurement
            if AP.ned_galaxies == False and AP.ned_redshifts == True:
                if coordtype == 'equatorial':
                    url = 'http://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Equatorial&in_equinox=J2000.0&lon='+str(decmra)+str('&lat=')+str(decmdec)+str('&radius=')+str(fov)+'&hconst=73&omegam=0.27&omegav=0.73&corr_z=1&z_constraint=Available&z_value1=&z_value2=&z_unit=z&search_type=Near+Position+Search'   
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Galactic&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&z_constraint=Available&search_type=Near+Position+Search'                                                                            
            
            # 4) Only galaxies with redshift measurements
            if AP.ned_galaxies == True and AP.ned_redshifts == True:
                if coordtype == 'equatorial':                    
                    url = 'http://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Equatorial&in_equinox=J2000.0&lon='+str(decmra)+str('&lat=')+str(decmdec)+str('&radius=')+str(fov)+'&hconst=73&omegam=0.27&omegav=0.73&corr_z=1&z_constraint=Available&z_value1=&z_value2=&z_unit=z&search_type=Near+Position+Search&ot_include=ANY&in_objtypes1=Galaxies&in_objtypes1=GPairs&in_objtypes1=GTriples&in_objtypes1=GGroups&in_objtypes1=GClusters&nmp_op=ANY&out_csys=Equatorial&out_equinox=J2000.0&obj_sort=Distance+to+search+center&of=pre_text&zv_breaker=30000.0&list_limit=5&img_stamp=YES'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/cgi-bin/objsearch?in_csys=Galactic&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&in_objtypes1=Galaxies&in_objtypes1=GPairs&in_objtypes1=GTriples&in_objtypes1=GGroups&in_objtypes1=GClusters&z_constraint=Available&search_type=Near+Position+Search'                                                                            


        # A : MODERN NED
        # *** IMPORTANT NOTE ! *** Modern interface used to allow filters for object type, redshift etc., but at present
        # (20250522) this feature seems to have been removed. These queries are retained here in full hoping they will be
        # brought back to NED's URLs, but currently NED truncates everything in the address after the radius parameter !
        if AP.ned_mode == 'modern':
            # Slight difference from classic interface, need to round the coordinates otherwise NED gives a "possible loss of
            # precision error". Have rounded to 12 dp, which is something like a microarcsecond.
            decmra = round(decmra, 12)
            decmdec = round(decmdec, 12)
            
            # 1) - No flags
            if AP.ned_galaxies == False and AP.ned_redshifts == False:
                # Equatorial coordinates
                if coordtype == 'equatorial':
                    url =  'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Equatorial&in_equinox=J2000&ra='+str(decmra)+'h&dec='+str(decmdec)+'d&radius='+str(fov)
 
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Galactic&in_equinox=J2000&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)
 
            # 2) Only galaxies, redshifts unconstrained
            if AP.ned_galaxies == True and AP.ned_redshifts == False:
                # Equatorial coordinates
                if coordtype == 'equatorial':
                    url =  'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Equatorial&in_equinox=J2000&ra='+str(decmra)+'h&dec='+str(decmdec)+'d&radius='+str(fov)+'&in_objtypes1%5BGalaxies%5D=Galaxies&in_objtypes1%5BGPairs%5D=GPairs&in_objtypes1%5BGTriples%5D=GTriples&in_objtypes1%5BGGroups%5D=GGroups&in_objtypes1%5BGClusters%5D=GClusters'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Galactic&in_equinox=J2000&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&in_objtypes1%5BGalaxies%5D=Galaxies&in_objtypes1%5BGPairs%5D=GPairs&in_objtypes1%5BGTriples%5D=GTriples&in_objtypes1%5BGGroups%5D=GGroups&in_objtypes1%5BGClusters%5D=GClusters'

            # 3) Any object with redshift measurement
            if AP.ned_galaxies == False and AP.ned_redshifts == True:
                # Equatorial coordinates
                if coordtype == 'equatorial':
                    url =  'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Equatorial&in_equinox=J2000&ra='+str(decmra)+'h&dec='+str(decmdec)+'d&radius='+str(fov)+'&z_constraint=Available'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Galactic&in_equinox=J2000&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&z_constraint=Available'

            # 4) Only galaxies with redshift measurements
            if AP.ned_galaxies == True and AP.ned_redshifts == True:
                # Equatorial coordinates
                if coordtype == 'equatorial':
                    url = 'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Equatorial&in_equinox=J2000&ra='+str(decmra)+'h&dec='+str(decmdec)+'d&radius='+str(fov)+'&in_objtypes1%5BGalaxies%5D=Galaxies&in_objtypes1%5BGPairs%5D=GPairs&in_objtypes1%5BGTriples%5D=GTriples&in_objtypes1%5BGGroups%5D=GGroups&in_objtypes1%5BGClusters%5D=GClusters&z_constraint=Available'
                if coordtype == 'galactic':
                    url = 'https://ned.ipac.caltech.edu/conesearch?search_type=Near%20Position%20Search&in_csys=Galactic&in_equinox=J2000&lon='+str(decmra)+'&lat='+str(decmdec)+'&radius='+str(fov)+'&in_objtypes1%5BGalaxies%5D=Galaxies&in_objtypes1%5BGPairs%5D=GPairs&in_objtypes1%5BGTriples%5D=GTriples&in_objtypes1%5BGGroups%5D=GGroups&in_objtypes1%5BGClusters%5D=GClusters&z_constraint=Available'
        
        # If we have a single object (or none) we just open a web browser
        if len(reglist) == 1 or useregions == False:
            webbrowser.open(url)
            
        # If we have multiple objects, generate an HTML list
        if len(reglist) > 1:
            htmllines.append(str('<a href="')+str(url)+str('">')+str(reglist[i].name)+str('  </a>  <br/>'))
   
    # Ideally, order the list so the regions are sequential by name !         
    
    # If we created an HTML array, write it to a file
    if len(htmllines) > 1:
        nedfile = open('NEDQuery.html','w')
        for thing in htmllines:
            nedfile.write(thing+'\n')
        nedfile.close()
        
        # Open the file in the default browser
        webbrowser.open('file://' + os.path.realpath('NEDQuery.html')) 
 
 
    # Restore cursor position
    space.spaces[0].cursor_location[0] = ocx
    space.spaces[0].cursor_location[1] = ocy
    space.spaces[0].cursor_location[2] = ocz
    
    # Print finished message if using multiple regions
    if nregs > 1:
        print('Done !')