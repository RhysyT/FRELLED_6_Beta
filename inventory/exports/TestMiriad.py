# Test if the system can run miriad, and if it can, whether the specified miriad file already exists. It it does not, and the
# filename specified is the same as the FITS cube except for the extension, then it will create it using miriad. Also tests
# which OS we're running, returning the correct system commands Python needs to run the two miriad tasks

# Script imported as function(s) in FRELLEDAnalysis.py; MiriadFullButton.py; MiriadQuickButton.py

import bpy
import os
import platform

def testmiriad():
    # Simplify syntax
    AP = bpy.data.scenes['Blender Data'].analysis_props
    
    # First test we can actually run the miriad commands needed
    runfits = False
    runmbspect = False
    realfitscom = None
    realmbspcom = None
    
    # Set the commands to try and run the fits and mbspect tasks, depending on operating system. The "command -v" prints the
    # location of the command (e.g. the binary file) if it exists, in a more reliable way than using "which"
    # https://stackoverflow.com/questions/592620/how-can-i-check-if-a-program-exists-from-a-bash-script
    
    # On Windows we must try and use WSL
    thisos = platform.system()
    
    if thisos == 'Windows':
        bashtestfitscom = 'wsl bash -c -i "command -v fits > TestFits.txt"'
        bashtestmbspcom = 'wsl bash -c -i "command -v mbspect > TestMbspect.txt"'
        # Start of fits and mbspect commands. Note we open the double quote as the whole command (completed later) must be
        # encased in speech marks when using bash in this way
        realfitscom = 'wsl bash -c -i "fits' 
        realmbspcom = 'wsl bash -c -i "mbspect'

    # Linux and Mac are simpler, we just run the command directly :
    if thisos == 'Linux' or thisos == 'Darwin':        
        bashtestfitscom = 'bash -c -i "command -v fits > TestFits.txt"'
        bashtestmbspcom = 'bash -c -i "command -v mbspect > TestMbspect.txt"'
        realfitscom = 'fits' 
        realmbspcom = 'mbspect'
    
   
    # Now we can execute the test commands     
    try:
        os.system(bashtestfitscom)
        os.system(bashtestmbspcom)
    except:
        pass
        
    # Two possible failures. The text files may not exist at all (e.g. if a Windows user doesn't have WSL), or they may be
    # empty because the command is unavailable for some reason. So first check the file exists and then if it contains any
    # content
    fitstestfile = os.path.isfile('TestFits.txt')
    # If the file does exist, we just need to check if it's empty or not (if it contains anything at all, the command can be 
    # executed, which is all we need to know)
    if fitstestfile == True:
        if os.stat('TestFits.txt').st_size != 0:
            runfits = True
                
    # Same procedure for mbspect file
    mbsptestfile = os.path.isfile('TestMbspect.txt')
    if mbsptestfile == True:
        if os.stat('TestMbspect.txt').st_size != 0:
            runmbspect = True      
        
    # If either of the commands can't be run, inform the user
    if runfits == False or runmbspect == False:
        print('Warning,  miriad commands unavailable ! The msbpect command will now only produce the input parameter files')
        print('and won\'t run interactively')
    
    # Remove the test files as they're no longer needed
    try:
        os.remove('TestFits.txt')
        os.remove('TestMbspect.txt')
    except:
        pass   
        
    
    # If the fits task can be run, there are several options :
    # 1) The user provides a FITS file. Check if there is a corresponding miriad file already :
    # 1a) If a miriad file of identical name (except for the extension) already exists, do nothing - just change the file name
    # to use the existing file
    # 1b) If no corresponding miriad file exists, convert the supplied FITS file and use that
    # 2) The user provides a miriad file directly. If it exists, use it. If it doesn't, insult the user for being a twit.

    # A check that the miriad file to use actually exits
    miriadfileexists = False
    
    # Find what extension the user's file has
    extype = None
    # Order of checking is important since, e.g. .fits contains the string .fit
    if '.fit' in AP.miriad_fullfilename:
        ext = '.fit'
        extype = 'fits' 
    if '.fits' in AP.miriad_fullfilename:
        ext = '.fits'
        extype = 'fits'
    if '.FIT' in AP.miriad_fullfilename:
        ext = '.FIT'
        extype = 'fits'
    if '.FITS' in AP.miriad_fullfilename:
        ext = '.FITS'
        extype = 'fits'   
    if '.mir' in AP.miriad_fullfilename:
        ext = '.mir'
        extype = 'mir'
        
    # If no valid extension provided, moan at the user
    if extype == None:
        print('Not a valid file ! Must have a .fits, .fit, .FIT, .FITS or .mir extension !')                
    
    # 1) The user provided a FITS file
    if extype == 'fits':
        print('FITS file provided...')
        # Check if the equivalent miriad file exists
        miriadfilename = AP.miriad_fullfilename.split(ext)[0]+'.mir'
        print('Checking for miriad file',miriadfilename)
        # 1a) The miriad file already exists
        if os.path.exists(miriadfilename) == True:
            miriadfileexists = True
            print('Miriad file found with identical name, using this one. If you want to use a different file,')
            print('please ensure the miriad and FITS files have different names.') 
            AP.miriad_fullfilename = miriadfilename
            AP.miriad_file = os.path.basename(AP.miriad_fullfilename)
            
        # 1b) The miriad file does not already exist
        if os.path.exists(miriadfilename) == False:
            miriadfileexists = False
            print('No equivalent miriad file found, attempting to convert...')
            basename = os.path.basename(AP.miriad_fullfilename).split(ext)[0]
            
            try:
                # Do the conversion using miriad. The command differs slightly from Unix to Windows - the former doesn't need
                # the closing double quote, the latter does
                if thisos == 'Windows':
                    os.system(realfitscom+' in='+basename+ext+' op=xyin out='+basename+'.mir'+'"')
                if thisos == 'Linux' or thisos == 'Darwin':
                    os.system(realfitscom+' in='+basename+ext+' op=xyin out='+basename+'.mir')
                # Alter the filename Blender uses, so subsequent operations will run correctly. Again, slight difference for
                # different operating systems
                if thisos == 'Windows':
                    AP.miriad_fullfilename = os.path.dirname(AP.miriad_fullfilename)+'\\'+basename+'.mir'
                if thisos == 'Linux' or thisos == 'Darwin':
                    AP.miriad_fullfilename = os.path.dirname(AP.miriad_fullfilename)+'/'+basename+'.mir'
                AP.miriad_file = os.path.basename(AP.miriad_fullfilename)
            except:
                print('Conversion failure, oh noes !')
                
    # 2) The user provided a miriad file
    if extype == 'mir':
        # No need to do anything if the file is found
        if os.path.exists(AP.miriad_fullfilename) == False:  
            print('Miriad file not found ! Please provide a file with a .mir extension or a FITS file to convert.')  
   
    bpy.context.scene.update()   
                                                   
    return realfitscom, realmbspcom