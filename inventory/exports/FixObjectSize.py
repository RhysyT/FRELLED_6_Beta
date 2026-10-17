# Ensures supplied object has positive scaling values (some routines use this for determining size)

# Script imported as function(s) in FRELLEDAnalysis.py

import bpy

def fixobsize(object):                       
    object.scale[0] = abs(object.scale[0])
    object.scale[1] = abs(object.scale[1])
    object.scale[2] = abs(object.scale[2])