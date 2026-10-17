# Automatically determine which projection should be visible in the 3D view. Unlike ThreeDViewAuto, this is run as a 
# conventional function rather than modally in the background. Useful for the ScriptedAnimation script

# Script imported as function(s) in ScriptedAnimation.py; TakeMeThere.py

import bpy

def getprojection():
    # Set a default projection
    projection = None

    # Can only operate the 3D view is visible
    space = None

    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing
            
    if space is not None:
        viewmatrix = space.spaces[0].region_3d.view_matrix
                 
        viewvector1 = viewmatrix[0]
        viewvector2 = viewmatrix[2]

        # XY, FRONT VIEW
        if viewvector2[1] <= -0.7071:          # Close to XY
            if viewvector2[2] < 0.7071:        # Not close to XZ
                if viewvector2[0] < 0.7071:    # Not close to ZY
                    projection = 'XY'
        
        # XY, REVERESE VIEW    
        if viewvector2[1] >= 0.7071:
            if  viewvector2[2] < 0.7071:
                if viewvector2[0] < 0.7071:
                    projection = 'XY'
        
        
        # XZ, FRONT VIEW            
        if viewvector2[1] > -0.7071:           # Not close to XY     
            if viewvector2[2] < -0.7071:       # Close to XZ
                if viewvector2[0] < 0.7071:    # Not close to ZY
                    projection = 'XZ'  

        # XZ, REVERSE VIEW
        if viewvector2[1] > -0.7071:
            if viewvector2[2] > 0.7071:
                if viewvector2[0] < 0.7071:
                    projection = 'XZ'
         
                    
        # ZY FRONT VIEW            
        if viewvector2[1] > -0.7071:           # Not close to XY     
            if viewvector2[2] < 0.7071:        # Not close to XZ
                if viewvector2[0] < -0.7071:   # Close to ZY
                    projection = 'ZY'  

        # ZY REVERSE VIEW            
        if viewvector2[1] > -0.7071:
            if viewvector2[2] < 0.7071:
                if viewvector2[0] > 0.7071:
                    projection = 'ZY'  
            
                    
        # If still no projection has been set, we're in a dead zone. Arbitrarily use the XY projection case, since all will
        # give equally good results here
        if projection == None:
            projection = 'XY'                  
                     
                    
    # Testing statements, used for mapping dead zone 
    #print('ViewVector2[1] =',viewvector2[1])
    #print('ViewVector2[2] =',viewvector2[2])
    #print('Viewvector2[0] =',viewvector2[0])
    
    #print(projection)
    
    return projection

#getprojection()