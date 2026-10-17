# Script to check for common problems with FITS files as soon as the user selects them. Unfortunately it can't fix the problems
# on the fly as there is something about the Blender environment that prevents it from directly writing files with astropy, but
# it can at least warn the user and direct them to a script which can fix the files for them.

import bpy
import numpy
import astropy
from astropy.io import fits as pyfits
import imp

# Internal script imported as a function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Set which file to check (set in the GUI and Analysis scripts at the point this script is called)
if CP.filecheck == 'Main':
    thisfile = CP.fullfilename
if CP.filecheck == 'Secondary':
    thisfile = CP.secondfullfilename
if CP.filecheck == 'Analysis':
    thisfile = AP.analysis_fullfilename
    
basename = thisfile.split('.')[0]
	
fitsfile = pyfits.open(thisfile)
header = fitsfile[0].header
image  = fitsfile[0].data

# Check the header for a compatibility flag. If it has this, we can assume it's safe to use and no further actions are needed
compatiblefile = False
for i in range(len(header['HISTORY'])):
    if 'FRELLED-compatible file' in header['HISTORY'][i]:
        compatiblefile = True
        

# If the file does not have the compatibility flag, it doesn't necessarily need adjusting. We only need to do anything if there
# are excessive HISTORY entries or there are four axes instead of three
if compatiblefile == False:
    if len(header['HISTORY']) < 100 and header['NAXIS'] == 3:
        compatiblefile = True
        

# Now if the file is still not deemed compatible, then we need to find out what's wrong with it
message = None
if compatiblefile == False:    
    # First, remove all HISTORY entries from the header. Long HISTORY entries can cause extremely inconvenient slowdowns with 
    # both astropy and spectral_cube, which can be extremely irritating when running operations in a loop (e.g. plotting axes,
    # importing and exporting multiple regions).
    if len(header['HISTORY']) >= 100:
        message = 'Lengthy HISTORY ! File may be slow'+'\n'
        
    if header['NAXIS'] == 4:
        message = message+'Data has four axes, not allowed !'
    
    popup(message, "File problems !")

if message is not None:
    if 'Lengthy' in message:
        print('WARNING : FITS header contains a long sequence of HISTORY entries. This is not')
        print('fatal, but may cause the file to be slow for some operations, e.g. finding world')
        print('coordinates, importing and exporting regions.')
    if 'four' in message:
        print('FATAL ERROR : File has four axes, data needs to be reshaped to have only three !')
    print('See the ./ExtraScripts/FixCommonProblems.py script for a simple way to fix common')
    print('problems with FITS compatibility.')