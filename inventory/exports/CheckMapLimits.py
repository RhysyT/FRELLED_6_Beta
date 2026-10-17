# Ensure the user has set sensible limits for the maps and contours, and if necessary, correct them

# Script executed by : FRELLEDAnalysis.py 

import bpy

# Internal script imported as a function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

maperror = None

AP = bpy.data.scenes['Blender Data'].analysis_props

# Different requirements for maps and contours so do each separately
# If using maps :
if AP.map_type == 'flux' or AP.map_type == 'pflux' or AP.map_type == 'velocity':
    # Cmin can be > Cmax, but print a message to the user to remind them that this will reverse the colour scheme
    if AP.cmin > AP.cmax:
        print('Minimum map value set to exceed the maximum - colour scheme will be reversed.')
    
    # If logs are used, both cmin and cmax must be > 0 (but not necessarily cstp)
    if AP.log_maps == True and (AP.map_type == 'flux' or AP.map_type == 'pflux'):
        if AP.cmin <= 0.0 and AP.cmax > 0.0:
            maperror = 'Warning - min and max values must be positive when using logarithmic flux ! Setting a safe value.'
            print('When using a logarithmic colour scale for the maps, both the minimum and maximum values must be positive.')
            print('Velocities are allowed to be negative as they are automatically corrected for display.')
            AP.cmin = AP.cmax/10.0
            
        if AP.cmin > 0.0 and AP.cmax <= 0.0:
            maperror = 'Warning - min and max values must be positive when using logs ! Setting a safe value.'
            print('When using a logarithmic colour scale for the maps, both the minimum and maximum values must be positive.')
            print('Velocities are allowed to be negative as they are automatically corrected for display.')
            AP.cmax = AP.cmin*10.0 
            
        if AP.cmin < 0.0 and AP.cmax < 0.0:
            maperror = 'Warning - min and max values must be positive when using logs ! Reverting to defaults.'
            print('When using a logarithmic colour scale for the maps, both the minimum and maximum values must be positive.')
            print('Velocities are allowed to be negative as they are automatically corrected for display.')
            AP.cmax = 1.0
            AP.cmin = 0.001 
            
            # No need to do anything if they're both above zero
    
    # Hard to check general case of equalities (since we may well want tiny differences) but can check particular case of zero        
    if AP.cmin == 0.0 and AP.cmax == 0.0:
        maperror = 'Warning - min and max cannot both be zero ! Reverting to defaults.'
        print('Not a good idea to set both map values identical.')
        AP.cmax = 1.0
        AP.cmin = 0.0
  
  
# If using contours :
if AP.map_type == 'fluxcont':
    maxconts = 100
    
    # Unlike flux maps, contours are constrained to have min < max. This makes it much easier to deal with geometric 
    # progression
    if AP.cmin > AP.cmax:
        maperror = 'Warning - for contours the minimum value must be below the maximum ! Trying to set a sensible value but it might not be any good'
        print('When for contours the minimum value must be below the maximum.')
        AP.cmin = AP.cmax - (AP.cmax/10.0)
    
    # If min < max, have problems with infinite loops (though step size constrained to be +ve)
    if AP.cmin < AP.cmax:
        # Infinite loop if step is <= 0
        if AP.cstp == 0.0:
            maperror = 'Warning - contour step cannot be zero, this would give an infinite number of contours ! Setting value to give ten contours. Ten is a nice number'
            print('Warning - contour step cannot be zero, this would give an infinite number of contours !')
            AP.cstp = (AP.cmax - AP.cmin) / 10.0
            
        # Also want to avoid memory issues by having too many contours. This will depend on whether we used a geometric 
        # progression or not
        # If linear :
        if AP.log_maps == False:
            nconts = int( (AP.cmax - AP.cmin) / AP.cstp)
            if nconts >= maxconts:
                maperror = 'Warning - contour size too small ! This could create a dangerous large number of contours. Resetting to a smaller value'
                print('Contour step size too small ! Too many contours risks memory overload. Attempting to set a smaller interval...')
                AP.cstp = int( (AP.cmax - AP.cmin) / float(maxconts))
            
        # If using a geometrical progression :
        if AP.log_maps == True:
            stepokay = True
            # Step size must be greater than 1
            if AP.cstp <= 1.0:
                maperror = 'Warning - with a geomtrical progression, contour increment is a multiplier and must be greater than 1. Setting value to give about ten contours. Ten is a nice number'
                print('Warning - with a logarithmic progression, successive contours are set at levels by multiplying the previous value, hence the step must be greater than 1.0.') 
                stepokay = False
        
            # Step size must also be such that the number of contours won't be exceeded. Check this by seeing if using the
            # maximum number of contours would be less than the upper level requested
            if AP.cmin*(AP.cstp**float(maxconts)) < AP.cmax:
                maperror = 'Warning - contour increment is too small. Setting value to give about ten contours. Ten is a nice number'
                print('Warning - with a logarithmic progression, successive contours are set at levels by multiplying the previous value, hence the step must be greater than 1.0. It must also be large enough to prevent having too many contours, which could cause memory problems') 
                stepokay = False
        
            # If the step size was too small, calculate a better value to give ten contours
            if stepokay == False:
                # Not possible if user is an arse who gives a negative minimum contour level !
                if AP.cmin < 0.0 and AP.cmax > 0.0:
                    maperror = 'Cannot calculate step size for geometric increase if the minimum values is below zero, you twit !'
                    print('Geometric increases MUST begin from a minimum level above zero.')
                    AP.cmin = AP.cmax / 10.0
                if AP.cmin < 0.0 and AP.cmax < 0.0:
                    maperror = 'Cannot calculate step size for geometric increase if the minimum values is below zero, you twit !'
                    print('Geometric increases MUST begin from a minimum level above zero.')
                    print('You bloody twit. You set both minimim and maximum levels to be below zero ! This leaves no option but')
                    print(' to reset them both to defaults.')
                    AP.cmin = 0.001
                    AP.cmax = 1.0
                if AP.cmin > 0.0 and AP.cmax < 0.0:
                    maperror = 'For geomtric progression, both maximum and minimum vales must be positive !'
                    print('What the hell is it with you ? You need both minimum and maximum values to be positive for a geometric progression !')
                    AP.cmax = AP.cmin*10.0
                # If both min and max are +ve, we can calculate a sensible step size
                if AP.cmin > 0.0 and AP.cmax > 0.0:
                    AP.cstp = 10.0**( (numpy.log10(AP.cmax/AP.cmin))/10.0 )
                
   
# Syntax : message, title, error icon
if maperror is not None:
    popup(maperror, "Map value error !", 'ERROR')