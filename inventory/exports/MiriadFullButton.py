# Operation of the Miriad Full button, which produces a complete output file from mbspect including the input and measured
# parameters, plus a postscript copy of the spectrum if the user enabled it

# Script executed by : FRELLEDAnalysis.py

import bpy
import warnings
import platform

# Internal scripts imported as functions
import TestMiriad
imp.reload(TestMiriad) 
from TestMiriad import testmiriad

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import AngularSeparation
imp.reload(AngularSeparation) 
from AngularSeparation import angular_separation

# Unfortunately there are unavoidable slight differences in the commands we need on Windows and Linux/Mac
thisos = platform.system()

# Suppress the stupid message about Data Value
warnings.filterwarnings("ignore", message="Could not parse unit Data Value")

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Disable printing the coordinates
AP.wcsprint = False

# Disable interactive miriad, so we can run it without showing the display for every source
AP.miriad_interact = False

# Test if it's possible to run miriad, and if necessary convert the FITS file. Also retrieve the mbspect command
fitscom, mbspcom = testmiriad()

# Get list of all the objects to parameterise
reglist = selectedregions()
       
# Call MiriadQuick. This will generate the input parameter files (for all selected region) but nothing else, since we've 
# disabled interactive mode
bpy.ops.miriadquick.button()


# We now need to go through each parameter file and feed them into mbspect. However, we only want to do so for the ones we've
# just produced, so we retrieve each file based on the region name:
for reg in reglist:
    # Blank line just to make it easier to read (especially useful if have multiple regions)
    print('')
    regname = reg.name.split('_Region')[0]
    print('Analysing source,',regname+'...')            
    mbspectfilename = regname+'_mbspect.txt'
    logfilename = regname+'_log.txt'
    mbspoutfilename = 'MbspectOutputTemp.txt'
    logspecfilename = regname+'_logspec.txt'
    postsctfilename = regname+'.ps'
    
    # Remove any of the files which might already exist (except the input parameter file) in order to prevent conflicts (e.g. 
    # files not properly closed in the event of an error)
    try:
        os.remove(logfilename)
        os.remove(mbspoutfilename)
        os.remove(logspecfilename)
    except:
        pass
           
    # Now we feed the input parameter file into mbspect, writing the output to a temporary file
    mbspectcommands = ''
    mbspectfile = open(blenddir+'/Mbspect/'+mbspectfilename,'r')
    for line in mbspectfile:
        if '#' in line:
            continue
        if '#' not in line and '=' in line:
            # Some parameters have been left unset by using a space after the equals sign. Only write commands to the text 
            # file if they actually do have a value set. Not critical, but this prevents warnings as miriad  doesn't like 
            # keywords to be set to blank values, it prefers them to be completely ignored.
            # First remove the line break, then split
            linesection = line.replace('\n','').split('=')[1]
            if linesection != ' ':
                # Don't set the mask here, just get the string. Add it at the end.
                if 'mask=' in line:
                    maskrange = line.split('mask=')[1].replace(' ','')
                    maskstring =' mask='+maskrange.replace('\n','')
                    continue
                # If the user has set device to be XSERVE but multiple regions are selected, skip the device keyword by just
                # adding an empty string. No need to do anything regarding device in other situations : it's okay if they
                # want XSERVE for a single region, or postscript for any number
                elif 'device=/XSERVE' in line and len(reglist) > 1:
                    mbspectcommands = mbspectcommands+''
                # Enclose the comment itself in a single-quote block, and remove any single/double quotes present within it
                elif 'comment=' in line:
                    mbspectcommands = mbspectcommands+' comment=\''+linesection.replace('\'','').replace('\"','')+'\'' 
                else:
                    # For all other lines just remove line breaks
                    mbspectcommands = mbspectcommands+' '+line.replace('\n','')
       
    # Add the mask command 
    mbspectcommands = mbspectcommands+maskstring
    
    # As with the interactive version, it's necessary to first create the output file, as the redirect sometimes refuses to
    # work otherwise
    tempmirfile = open('MbspectOutputTemp.txt','w')
    tempmirfile.close()                           
        
    # Run miriad and save its output to a temporary file. Ampersand ensures that any fatal errors are included in the file for
    # debugging. Windows requires the enclosing double quote, Linux does not. Linux must also omit the ampersand to ensure the
    # output is redirected correctly.
    # REFERENCE NOTE : if the ampersand is included, on Linux this manifests very strangle as a claim that the log file can't
    # be found, even though it does still get created.
    if thisos == 'Windows':
        os.system(mbspcom+mbspectcommands+' &> MbspectOutputTemp.txt"')
    if thisos == 'Linux' or thisos == 'Darwin':
        os.system(mbspcom+mbspectcommands+' > MbspectOutputTemp.txt')      

    # First check the logfile and measurement files exist, as if there's a serious position fitting problem, they won't be 
    # created
    filecheck = True
    if os.path.isfile(logfilename) == False:
        filecheck = False
    if os.path.isfile(mbspoutfilename) == False:
        filecheck = False
        
    if filecheck == False:
        print('ERROR ! Something prevented miriad from producing the measurement and/or spectra file.')
        print('The most common reason is a serious position fitting error - disable this and try again.')
    
    # Now combine the input parameter file, the measurement file, and the log file, to produce the final logspec file  
    if filecheck == True: 
        # Open a new logspec file             
        logpsecfile = open(logspecfilename,'w')
        # Open the existing log file (contains the spectrum)
        logfile = open(logfilename,'r')
        # Open the existing measurement file
        measfle = open(mbspoutfilename,'r')
        # Rewind the input parameter file (already open)
        mbspectfile.seek(0)
        
        # Get the input parameters and comment them if necessary
        for line in mbspectfile:
            if line.startswith('#') == True:
                commentedline = line
            if line.startswith('#') == False:
                 commentedline = '#'+line
            logpsecfile.write(commentedline)
        
        # Get the measurement parameters and comment them if necessary
        print('Reading measurement file...')
        for line in measfle:
            # Check for warning messages
            if ('Unable' in line) or ('seems large') in line:
                print('WARNING ! Error in measurements ! Check the logspec files to see what went wrong')
             
            # Extra check for position fitting errors. Occasionally, miriad is oblivious even to very large errors, so it's 
            # useful to have a manual check on the fitted postition (same code as in the MakeAGESTable script)
            if (AP.psft == True) and ('P4' in line):
                RApfit = line.split('ion:')[1]
                HHp = str(int(RApfit.split(':')[0]))
                MMp = str(RApfit.split(':')[1])
                SSp = str(RApfit.split(':')[2]).rstrip('\n')
						
            if (AP.psft == True) and('P5' in line):
                Decpfit = line.split('ion:')[1]
                DDp = str(int(Decpfit.split(':')[0]))
                MMdp = str(Decpfit.split(':')[1])
                SSdp = str(Decpfit.split(':')[2]).rstrip('\n')
            
            # 'minimiser' is a check that we've gone past the positing fitted parameter lines. Can't use P6 since this occurs 
            # twice, and this check is carried out for every line
            # [Used to have 'File' instead of 'minimiser' here but that was a mistake. Not sure about the claim that P6 occurs
            # twice, but 'minimiser' should definitely only appear after all the coordinates have been reported]
            if (AP.psft == True) and ('minimiser' in line):  
                # Decimalise fitted position
                decRAp = (float(HHp)+(float(MMp)/60.0)+(float(SSp)/3600.0))*15.0	# Posfit RA
                # RA can only be positive. If Dec is positive, procedure is the same :
                if '-' not in DDp:
                    decDecp = float(DDp)+(float(MMdp)/60.0)+(float(SSdp)/3600.0)	# Posfit Dec
                if '-' in DDp:
                    decDecp = float(DDp)-(float(MMdp)/60.0)-(float(SSdp)/3600.0)
                
                # Decimilise user input position (set in the GUI so we can just use the usual function)
                decmra = (float(AP.rahh) + (float(AP.ramm)/60.0) + (float(AP.rass)/3600.0))*15.0
                decmdec= float(AP.dchh) + (float(AP.dcmm)/60.0) + float(AP.dcss)/3600.0
                
                decmra, decmdec = decmconvert()
		
                # Get angular separation in degrees
                #angsep1 = math.sqrt((decRAp-decmra)**2.0 + (decDecp-decmdec)**2.0)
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
				
                # If the angular separation exceeds some multiple of the pixel scale, warn the user 
                if (angsep / pixscl) > 3.0:
                    print('Input coordinates :',decmra,decmdec)
                    print('Fitted coordinates:',decRAp,decDecp)
                    print('WARNING ! Fitted position more than 3 pixels away from input coordinates !')
            
            # Ensure all lines written as comments                      
            if line.startswith('#') == True:
                commentedline = line
            if line.startswith('#') == False:
                 commentedline = '#'+line
            logpsecfile.write(commentedline)            
        
        # Get the spectrum (already commented correctly by default)    
        for line in logfile:
            logpsecfile.write(line)
        
        # These files only exist if measurements were successful, so close them here                      
        measfle.close()
        logfile.close()
        logpsecfile.close()
        
        # Delete the measurement and log files
        os.remove(mbspoutfilename)
        os.remove(logfilename)
        # Move the logpsec and postscript files to the mbspect subdirectory
        shutil.move(blenddir+'/'+logspecfilename, blenddir+'/Mbspect/'+logspecfilename)
        # Postscript output optional as of 5.0.1, so have to check the file actually exists first
        if os.path.isfile(postsctfilename) == True:
            shutil.move(blenddir+'/'+postsctfilename, blenddir+'/Mbspect/'+postsctfilename)
    
    # The input parameter file always exists, so close it outside the loop    
    mbspectfile.close()


# When done, reset the interactivity check so that MiriadQuick will function again
AP.miriad_interact = True

# Restore printing the coordinates
AP.wcsprint = True

print('Done ! Input and measurment parameter files stored in the Mbspect subdirectory, together with a postscript')
print('output of the spectrum.')