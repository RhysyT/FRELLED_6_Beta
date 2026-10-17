# Generic code to slightly simplify raising a popup error/info message

# Script imported as function(s) in AnimatecamFunc.py; CameraControl.py; CheckMapLimits.py; FRELLEDAnalysis.py;
# FRELLEDDeveloper.py; FRELLEDGUI.py; MakeFITSButton.py; MakeMap_PeakFluxContours.py; PeakCursorButton.py; ResolveNameButton.py;
# RestoreObsVisButton.py; RestoreSelectableButton.py; WhereAmI.py

import bpy

def popup(message, title, icon = 'ERROR'):
    def draw(self, context):
        self.layout.label(message)

    bpy.context.window_manager.popup_menu(draw, title = title, icon = icon)
    

def popupinfo(message, title, icon = 'INFO'):
    def draw(self, context):
        self.layout.label(message)

    bpy.context.window_manager.popup_menu(draw, title = title, icon = icon)
   
