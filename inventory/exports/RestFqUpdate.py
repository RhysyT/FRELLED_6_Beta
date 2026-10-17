# Script that's run whenever the user presses the rest frequency dropdown menu

# Script executed by : FRELLEDAnalysis.py

import bpy
import webbrowser

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

if bpy.data.scenes['Blender Data'].analysis_props.restfreq_menu == 'hi':
    bpy.data.scenes['Blender Data'].analysis_props.restfreq_string = '1420.40575 MHz'
if bpy.data.scenes['Blender Data'].analysis_props.restfreq_menu == 'co10':
    bpy.data.scenes['Blender Data'].analysis_props.restfreq_string = '115.27120180 GHz'
if bpy.data.scenes['Blender Data'].analysis_props.restfreq_menu == 'co21':
    bpy.data.scenes['Blender Data'].analysis_props.restfreq_string = '230.53800000 GHz'
if bpy.data.scenes['Blender Data'].analysis_props.restfreq_menu == 'splat':
    webbrowser.open('https://splatalogue.online//')