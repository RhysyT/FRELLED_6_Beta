# Operation of the "miriad quick" button, that produces a spectrum in an X-window for the current region

# Script executed by : FRELLEDAnalysis.py

import bpy
import platform

# Internal scripts imported as functions
import TestMiriad
imp.reload(TestMiriad) 
from TestMiriad import testmiriad

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import AngularSeparation
imp.reload(AngularSeparation) 
from AngularSeparation import angular_separation

# Unfortunately there are unavoidable slight differences in the commands we need on Windows and Linux/Mac
thisos = platform.system()

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Disable printing the coordinates
AP.wcsprint = False

# Test if it's possible to run miriad, and if necessary convert the FITS file. Also retrieve the mbspect command
fitscom, mbspcom = testmiriad()

# Access the 3D viewport properties
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 
        
# Get the current cursor position
cx = space.spaces[0].cursor_location[0]
cy = space.spaces[0].cursor_location[1]
cz = space.spaces[0].cursor_location[2]

# Set cursor to the centre of the cube (updating GUI values automatically updates cursor)
cubesizex, cubesizey, cubesizez, stretchfac = getstretch('allcubesize')
AP.xx = cubesizex / 2.0
AP.yy = cubesizey / 2.0
AP.zz = cubesizez / 2.0

# Get list of all the objects to parameterise
reglist = selectedregions()

# Create a subdirectory to hold the file
if os.path.isdir('Mbspect') == False:
    os.mkdir('Mbspect')          
subdir = '/Mbspect/'


# Get the min,max spectral values. We'll need these to ensure that our xrange/profile values don't go outside the cube
# First get the current position so we can reset it later
curz = AP.zz

fitesheadername = getheadername()
fitsheader = open(fitesheadername,'r')
for line in fitsheader:
    if 'NAXIS3' in line:
        sizez = float(line.split('=')[1])
fitsheader.close()

# Update the GUI (automatically accounts for stretching and set the cursor position)
AP.zz = 0
# Run the WhereAmI script to convert z pixel into velocity
exec(bpy.data.texts['WhereAmI.py'].as_string())
maxvel = float(AP.wcvel)
# And repeat for the other end of the cube :
AP.zz = sizez
exec(bpy.data.texts['WhereAmI.py'].as_string())
minvel = float(AP.wcvel)

# Reset to original position
AP.zz = curz
exec(bpy.data.texts['WhereAmI.py'].as_string())

    
print('Writing input parameter files for miriad\'s "mbspect" task in the Mbspect subdirectory...')

for thisob in reglist:
    # Ensure each object is within the boundaries of the data cube, and if not, correct it
    safetycheck(thisob)            
    
    # Create the parameter file          
    mbspectfilename = thisob.name.split('_Region')[0]+'_mbspect.txt'
		
    # Remove any existing file first (just in case something goes wrong, which could leave the user confused as to whether it
    # worked on not) 
    if os.path.exists(blenddir+subdir+str(mbspectfilename)):
        os.remove(blenddir+subdir+str(mbspectfilename))
        
    mbspectfile = open(blenddir+subdir+mbspectfilename,'w')
    
    # 1) Basics - header and file. Note that whenever a parameter is not used we set a space after the equals. This is so that
    # when convered to an input for miriad, the command can be ignored
    mbspectfile.write('#INPUT PARAMETERS'+'\n')
    mbspectfile.write('in='+str(AP.miriad_file)+'\n')  # For interactive version we may need the full version here
    mbspectfile.write('out= '+'\n')  # For the sake of completeness. Not needed.
    
    # Ensure the object has positive scaling, then get the object coordinates
    fixobsize(thisob)
    ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)
    
    # Get the world coordinates of the current object. First the spatial coordinates. Set the cursor to the object position.
    space.spaces[0].cursor_location[0] = ox
    space.spaces[0].cursor_location[1] = oy
    space.spaces[0].cursor_location[2] = oz
        
    # We can now use WhereAmI to find the world coordinates of the cursor, i.e. the current object. This also handles velocity,
    # accounting for whether or not stretching was used
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    
    # Get the systemic velocity of the source as well. We'll use this later for the xrange.
    sysvel = float(AP.wcvel)
        
    # 2) Spatial coordinates - miriad can use sexigesimal coordinates, so no need to do any conversion. 
    # Need to check that we don't have the special case of -0.0 in the declination degrees box :
    if AP.dchh != -0.0:
        mbspectfile.write('coord='+str(AP.rahh)+':'+str(AP.ramm)+':'+str(round(AP.rass,2))+','+str(round(AP.dchh))+':'+str(AP.dcmm)+':'+str(round(AP.dcss,2))+'\n')
    # All other values, both positive and negative, should work fine. But -0.0 itself would be rounded to 0.0, which
    # would not be correct :
    if AP.dchh == -0.0:
        mbspectfile.write('coord='+str(AP.rahh)+':'+str(AP.ramm)+':'+str(round(AP.rass,2))+',-00:'+str(AP.dcmm)+':'+str(round(AP.dcss,2))+'\n')
        
    
    # 3) Width of box for position fitting
    # If width is 0, use size of box, rounded down to nearest odd integer. Use absolute values in case the box has negative
    # scaling
    if AP.wdth == 0:
        # I don't really understand the syntax. Found on the internet, but it works.
        oosx = int(numpy.ceil(osx) // 2 * 2 - 1)
        oosz = int(numpy.ceil(osz) // 2 * 2 - 1)
        width = str(abs(oosx))+","+str(abs(oosz))             
    # Otherwise use the user value, rounded down to nearest odd
    if AP.wdth != 0:
        # Special exception for width = 1, which miriad does not allow
        if AP.wdth == 1:
            width = 3
        elif (AP.wdth % 2) == 0:
            width = str(int(numpy.ceil(AP.wdth) // 2 * 2 - 1))
        else:
            width = str(AP.wdth)      
    mbspectfile.write('width='+str(width)+'\n')

    # 4) X-axis type
    if AP.xmenu == 'default':
        xaxis = ' '
    if AP.xmenu == 'chann':
        xaxis = 'channel'    
    if AP.xmenu == 'velo':
        xaxis = 'VELO'
    if AP.xmenu == 'felo':
        xaxis = 'FELO'
    if AP.xmenu == 'freq':
        xaxis = 'FREQ'
    mbspectfile.write('xaxis='+str(xaxis)+'\n')
    
    # 5) Y-axis type
    mbspectfile.write('yaxis='+str(AP.ymenu)+'\n')
    
    # 6) Range of the x-axis, either using an automatic range based on the systemic velocity of the source or the user's 
    # choice
    # This is a rather crude, assuming that a range of +/- 2000 units is fine. Needs to adapt to the size of the cube as well
    # as the units used !
    if AP.xauto == True:
        xmin = sysvel - 2000.0
        xmax = sysvel + 2000.0
        
        # No need to restrict xrange to be inside the cube. Miriad only fails if it avoids the data completely                
                      
        xrvals = str(round(xmin,2))+','+str(round(xmax,2))
        
    if AP.xauto == False:
        xrvals = str(AP.xrmin)+','+str(AP.xrmax)
    mbspectfile.write('xrange='+xrvals+'\n')
    
    # 7) Y-range (only set if specified, otherwise left blank)
    if AP.yauto == True:
        yrange = ' '
    if AP.yauto == False:
        # Round range to 5 significant figures
        yrange = str(format(AP.yrmin,'.5g'))+','+str(format(AP.yrmax,'.5g'))
    mbspectfile.write('yrange='+yrange+'\n')
    
    # 8) Hanning smoothing, if > 1
    if AP.hann == 0:
        mbspectfile.write('hann= '+'\n')
    if AP.hann >= 1:
        # If it's an even number, then lower it by one
        if (AP.hann % 2) == 0:
            AP.hann = AP.hann - 1
        mbspectfile.write('hann='+str(AP.hann)+'\n')
   
    # 9) Order of the polynomial fit for the baseline                               
    mbspectfile.write('order='+str(AP.ordr)+'\n')
    
    # 10) Whether to use position fitting or only measure the parameters
    if AP.psft == False:
        options = 'measure'
    if AP.psft == True:
        options = 'posfit,measure'
    mbspectfile.write('options='+options+'\n')
    
    # 11) Profile spectral range for measuring the source
    if AP.pauto == False:
        pmin = AP.pwmin
        pmax = AP.pwmax           
        profile = str(AP.pwmin)+','+str(AP.pwmax)
    # If the user wants the profile determined automatically, we'll need to find the velocity range by checking both ends of
    # the object
    if AP.pauto == True:
        space.spaces[0].cursor_location[1] = thisob.location[1] + (thisob.dimensions[1]/2.0)
        exec(bpy.data.texts['WhereAmI.py'].as_string())
        pmin = float(AP.wcvel)
        space.spaces[0].cursor_location[1] = thisob.location[1] - (thisob.dimensions[1]/2.0)
        exec(bpy.data.texts['WhereAmI.py'].as_string())
        pmax = float(AP.wcvel)
        
        # Ensure profile velocity range does not exceed cube size (unlike xrange, this matters !)
        if pmin < minvel:
            pmin = minvel
        if pmax > maxvel:
            pmax = maxvel              
        
        profile = str(round(pmin,2))+','+str(round(pmax,2))  
                
    mbspectfile.write('profile='+profile+'\n')
    
    # 12) Masking. In addition to the user's option, mask the profile plus a bit more :
    profmask = str(round(pmin-50.0,2))+','+str(round(pmax+50,2))
    # CRUDE ! As for xrange, doesn't account for spectral axis types or resolution or size of cube
    # User's masking options
    if AP.mauto == False:
        maskmin = str(round(AP.mwmin,2))
        maskmax = str(round(AP.mwmax,2))
        maskstring = maskmin+','+maskmax
    # If auto enabled, mask every region which intersects the current one
    if AP.mauto == True:
        # Get list of all regions, not just selected
        allreglist = []
        # String to hold the mask pairs
        maskstring = ''
        for ob in bpy.data.objects:
            if '_RegionWire' in ob.name:
                allreglist.append(ob)
        # Go through the list and mask them if they're not the current region
        for thisreg in allreglist:
            if thisreg.name != thisob.name:     # Can't check Blender object equality directly, use names instead
                oxr, oyr, ozr, osxr, osyr, oszr, wxr, wyr, wzr = getregcoordsize(thisreg)
                # Must intersect along x (RA) and y (Dec) axes :
                if (abs(oxr - ox) <= max(osx/2.0, osxr/2.0)) and (abs(ozr - oz) <= max(osz/2.0, oszr/2.0)):
                    # Get velocity range of the region :
                    space.spaces[0].cursor_location[1] = thisreg.location[1] + (thisreg.dimensions[1]/2.0)
                    exec(bpy.data.texts['WhereAmI.py'].as_string())
                    thismin = float(AP.wcvel)
                    space.spaces[0].cursor_location[1] = thisreg.location[1] - (thisreg.dimensions[1]/2.0)
                    exec(bpy.data.texts['WhereAmI.py'].as_string())
                    thismax = float(AP.wcvel)
                    
                    # Ensure velocity range lies within the cube
                    if thismin < minvel:
                        thismin = minvel
                    if thismax > maxvel:
                        thismax = maxvel
                    
                    # If masks have already been set, add the new pair of values with a comma to separate them from the other
                    # pairs (this is the non-interactive file, so we can have a space between pairs of values)
                    if maskstring != '':
                        maskstring = maskstring+', '+str(round(thismin,2))+','+str(round(thismax,2)) 
                    # If no masks have been set yet, just set this to be the mask :
                    if maskstring == '':
                        maskstring = str(round(thismin,2))+','+str(round(thismax,2))
                    # (Have to do the two conditions this way round, as the second would invalidate the first)
    
    # If there are other masks already set :  
    if maskstring != '':                               
        mbspectfile.write('mask='+profmask+','+maskstring+'\n')
    # Note that it might seem nicer to have a space between mask pairs but this is difficult to make work in practise, see
    # notes

    # If only the profile is used for the mask :
    if maskstring == '':
        mbspectfile.write('mask='+profmask+'\n')
               
    # 13) Plotting device
    if AP.dvce == 'none':
        device = None
    if AP.dvce == 'xserve':
        device = '/XSERVE'
    if AP.dvce == 'ps':       
        device = thisob.name.split('_Region')[0]+'.ps/PS'
    # Only write the device keyword if it was set to a valid entry, otherwise just don't include it at all
    if device is not None:
        mbspectfile.write('device='+device+'\n')
    
    # 14) Log file that holds the spectrum itself   
    logfilename = thisob.name.split('_Region')[0]+'_log.txt'
    mbspectfile.write('log='+logfilename+'\n')
    
    # 15) Comments added to the plotted image. Always begin with the source name.
    commentprelim = thisob.name.split('_Region')[0]
    # If the user has the default in place, just write the source name :
    if AP.cmmt == 'Comments ?':
        mbspectfile.write('comment='+commentprelim+'\n')
    # If the user has changed the default, write the souce name plus their comment. Do not enclose anything in quotes here,
    # that is not necessary for the text file and is done below when converting to a direct input command
    if AP.cmmt != 'Comments ?':
        mbspectfile.write('comment='+commentprelim+' : '+AP.cmmt+'\n')               
        
    
    mbspectfile.close()
    
    # If only a single region selected, and interactive mode enabled, run interactive miriad. Use all the same parameters as
    # above except:
    # - Disable the log file
    # - Remove spaces in the pairs of velocity values for the mask parameter.
    # (5.0 used to change the device keyword to XSERVE, but this was found to be silly)
    # Interactive mode is disabled by the MiriadFull button, which has identical functionality to MiriadQuick apart from this
    # bit !
    if len(reglist) == 1 and AP.miriad_interact == True:
        mbspectcommands = ''
        mbspectfile = open(blenddir+subdir+mbspectfilename,'r')
        for line in mbspectfile:
            # Ignore all comments, and don't set a log file
            if '#' in line or 'log=' in line:
                continue                                    
            # Some parameters have been left unset by using a space after the equals sign. Only write commands to the text
            # file if they actually do have a value set. Not critical, but this prevents warnings as miriad doesn't like 
            # keywords to be set to blank values, it prefers them to be completely ignored.                    
            if '#' not in line and '=' in line:
                # First remove the line break, then split (otherwise the value after the equals will have a space AND a break)
                linesection = line.replace('\n','').split('=')[1]
                if linesection != ' ': 
                    # We need to do if/elif/else here, otherwise the mask command gets duplicated. Not fatal, but causes
                    # miriad to generate annoying warning messages                 
                    if 'mask=' in line:
                        maskrange = line.split('mask=')[1].replace(' ','')
                        mbspectcommands = mbspectcommands+' mask='+maskrange.replace('\n','')
                    # Enclose the comment itself in a single-quote block, and remove any single/double quotes present 
                    # within it
                    elif 'comment=' in line:
                        mbspectcommands = mbspectcommands+' comment=\''+linesection.replace('\'','').replace('\"','')+'\''
                    else:
                        # For all other lines, just remove line breaks
                        mbspectcommands = mbspectcommands+' '+line.replace('\n','')
       
        mbspectfile.close()                
        
        
        # There are two major ways the commands generated can fail.
        # 1) There might be some channels with zero weight. Run the commands and check for this.
        weightfail = False
        
        # Below we'll use the standard redirect output to create the miriad output file. However, weirdly, it seems that
        # sometimes the redirect output doesn't play nicely unless the file already exists. It gets removed later on anyway,
        # so there's no harm in pre-emptively creating it here
        tempmirfile = open('MbspectOutputTemp.txt','w')
        tempmirfile.close()
        
        # On Windows, the mbspect command includes an opening " so we need to close the quote here. Linux/Mac do not have the
        # double quote at all.
        # Using the ampersand ensures fatal errors are written to the file (without this, fatal errors prevent any output from
        # being written, as Linux handles them differently to regular output). As with MiriadFull, Linux must also omit the
        # ampersand or this interferes with the output.
        if thisos == 'Windows':
            os.system(mbspcom+mbspectcommands+' &> MbspectOutputTemp.txt"')
        if thisos == 'Linux' or thisos == 'Darwin':
            os.system(mbspcom+mbspectcommands+' > MbspectOutputTemp.txt')
        
        # If a postscript file should have been produced, try and move it to the Mbspect subdirectory
        if AP.dvce == 'ps':
            try:
                psfilename = device.split('/')[0]
                shutil.move(blenddir+'/'+psfilename, blenddir+'/Mbspect/'+psfilename)
            except:
                print('Problem with the poscript file !') 
                     
        
        # With the output now written to a file and not displayed to the screen, we now run a few different checks to decide
        # if we can display its contents or if there were failures. Weight failures mean we're screwed so we can't do anything
        # except warn the user, while posfit errors can be remedied.
            
        # First check the file for weight errors
        miriadfilecheck = open('MbspectOutputTemp.txt','r')
        for line in miriadfilecheck:
            if 'zero weight' in line:
                weightfail = True
        miriadfilecheck.close()
        
        # If the zero weight error was found, give a popup warning and a more detailed message in the terminal.
        # Do not continue to try and run the task.
        if weightfail == True:
            popup('ZERO WEIGHT ERROR', 'Warning - some channels have zero weight, see console for details !') 
            print('FATAL ERROR : SOME CHANNELS HAVE ZERO WEIGHT')
            print('Ignore any spectra displayed, they are wrong ! Try using a different velocity range,')
            print('and/or try using different position fitting parameters.')

            # Delete the temporary file - if we have a weight error it will contain nothing of any importance anyway, so we
            # won't use it again
            os.remove('MbspectOutputTemp.txt')                    
        
        # If there are no errors with weights and we don't want position fitting, we can just print the contents of the
        # file to the screen (no need to re-run anything)  
        if weightfail == False and AP.psft == False:
            miriadfilecheck = open('MbspectOutputTemp.txt','r')
            for line in miriadfilecheck:
                # Remove line breaks
                print(line.replace('\n',''))
            miriadfilecheck.close()

            # Remove the file - we won't need it again
            os.remove('MbspectOutputTemp.txt') 
                                
        # 2) If there are no weight errors, we can still have errors with position fitting if it's used. In this case we
        # re-run with positing fitting disabled and print a great big comment.
        if weightfail == False and AP.psft == True:
            # First check the output file for the various different possible position fitting errors
            posfitfail = False
            
            # Set default values for the position variables
            HHp, MMp, SSp, DDp, MMdp, SSdp = None, None, None, None, None, None, 
            
            miriadfilecheck = open('MbspectOutputTemp.txt','r')
            for line in miriadfilecheck:
                if 'Position fitting failed' in line or 'Position error seems large' in line or 'width parameter too small' in line or 'Position error determination failed' in line:
                    posfitfail = True
                    
                # There can also be the case where no error is reported by mbspect but the fitting position is far from the
                # input request. We can't evaluate this until we've gone through the whole file to get all the position values
                # so do this here :
                if 'P4' in line:
                    RApfit = line.split('ion:')[1]
                    HHp = str(int(RApfit.split(':')[0]))
                    MMp = str(RApfit.split(':')[1])
                    SSp = str(RApfit.split(':')[2]).rstrip('\n')
						
                if 'P5' in line:
                    Decpfit = line.split('ion:')[1]
                    DDp = str(int(Decpfit.split(':')[0]))
                    MMdp = str(Decpfit.split(':')[1])
                    SSdp = str(Decpfit.split(':')[2]).rstrip('\n')
            
            miriadfilecheck.close()
            
            # Now we have the position values, we can evaluate if the position-fitted coordinates are sensible. Only do this
            # check if the variables have been set
            if HHp != None and MMp != None and SSp != None and DDp != None and MMdp != None and SSdp:  
                # Decimalise fitted position
                decRAp = (float(HHp)+(float(MMp)/60.0)+(float(SSp)/3600.0))*15.0	# Posfit RA
                # RA can only be positive. If Dec is positive, procedure is the same :
                if '-' not in DDp:
                    decDecp = float(DDp)+(float(MMdp)/60.0)+(float(SSdp)/3600.0)	# Posfit Dec
                if '-' in DDp:
                    decDecp = float(DDp)-(float(MMdp)/60.0)-(float(SSdp)/3600.0)
                    
                # Similarly, decimalise user input position (these were set in the GUI so we can just use the usual function -
                # - actually a bit redundant now we have the decimalised boxes anyway but never mind !)
                decmra = (float(AP.rahh) + (float(AP.ramm)/60.0) + (float(AP.rass)/3600.0))*15.0
                decmdec= float(AP.dchh) + (float(AP.dcmm)/60.0) + float(AP.dcss)/3600.0
                
                decmra, decmdec = decmconvert()
		
                # Get angular separation in degrees
                angsep = angular_separation(decmra, decmdec, decRAp, decDecp)
                
                # Get the pixel scale from the FITS header
                fitsheadname = getheadername()
                fitshead = open(fitsheadname,'r')
                # Get the absolute value of both axes (can be negative due to coordinate conventions; shouldn't be different,
                # but can be)
                for line in fitshead:
                    if 'CDELT1' in line:
                        xpixscl = abs(float(line.split('=')[1]))
                    if 'CDELT2' in line:
                        ypixscl = abs(float(line.split('=')[1]))
                fitshead.close()
                
                # Take the average of both axes
                pixscl = (xpixscl + ypixscl) / 2.0
                
                # Test statement but this is quite nice to have so let's keep it !
                print('Angular separation of input / mbspect-fitted coordinates, in pixels :', angsep / pixscl)
				
                # If the angular separation exceeds some multiple of the pixel scale, warn the user  
                if (angsep / pixscl) > 3:
                    print('Input coordinates :',decmra,decmdec)
                    print('Fitted coordinates:',decRAp,decDecp)
                    print('WARNING ! Fitted position more than 3 pixels away from input coordinates !')
                    print('Exception not caught by miriad - sometimes poor position fitting doesn\'t cause an error !')
                    posfitfail = True
                                
        
            # If position fitting was successful, we can print the file contents to the screen
            if posfitfail == False:
                miriadfilecheck = open('MbspectOutputTemp.txt','r')
                for line in miriadfilecheck:
                    # Remove line breaks
                    print(line.replace('\n',''))
                miriadfilecheck.close()                   
            
            # Now we can delete the temporary file, regardless of whether posit worked - if it did, we've already printed the
            # file to the screen, if if didn't, we need to modify and re-run the commands anyway
            os.remove('MbspectOutputTemp.txt')
            
            # If position fitting failed, modify the command and run it again
            if posfitfail == True:
                # First disable position fitting
                newmbspectcommands = mbspectcommands.replace('options=posfit,measure', 'options=measure')
                # Now replace the comment. This is going to depend on whether the user set a comment or not
                # 1) Default comment :
                if AP.cmmt == 'Comments ?':
                    oldcomment = 'comment=\''+commentprelim+'\''
                # 2) Not the default :
                if AP.cmmt != 'Comments ?':
                    oldcomment = 'comment=\''+commentprelim+' : '+AP.cmmt+'\''
                # Now we can replace it   
                newmbspectcommands = newmbspectcommands.replace(oldcomment, 'comment=\'POSITION FITTING FAILED !\'')
                
                # Run the new command. THEORETICALLY we have already accounted for all possible fatal errors at this point so
                # we don't need to do the ampersand error trapping, we can just send it directly to the
                # screen
                # As before, only need the closing double quote on Windows
                if thisos == 'Windows':
                    os.system(mbspcom+newmbspectcommands+'"')
                if thisos == 'Linux' or thisos == 'Darwin':
                    os.system(mbspcom+newmbspectcommands)
                
                
# Restore the cursor position
space.spaces[0].cursor_location[0] = cx
space.spaces[0].cursor_location[1] = cy
space.spaces[0].cursor_location[2] = cz

# Re-enable printing the coordinates
AP.wcsprint = True

# PARAMETER REFERENCE
#miriad_file (miriad_fullfilename)
#xrmin (xrange, float)
#xrmax (xrange, float)
#yrmin (yrange, float)
#yrmax (yrange, float)
#xauto (True or False)
#yauto (True or False)
#mauto (auto masks, True or False)
#mwmin (float)
#mwmax (float)
#pauto (auto profile from region, True or False)
#pwmin (float)
#pwmax (float)
#xmenu (axis type, default, velo, felo, freq)
#ymenu (point, sum)
#hann (integer)
#ordr (integer)
#wdth (odd integer)
#psft (True or False)
#dvce (xserve, ps)
#cmmt (string)

        
# INPUT PARAMETERS - EXAMPLE
# in=AGESVC2_full_hann3_final
# out=AGESVC2_18
# coord=12:41:11.2,11:53:42
# width=5
# xaxis=FELO
# yaxis=point
# xrange=200,4200
# order=1
# options=posfit,measure
# mask=2000,2500
# profile=2075,2425
# device=/XSERVE
# log=AGESVC2_18.txt
        
print('Done !')