"""Inspect colour roles and native operator clicks in an isolated viewer copy."""
from pathlib import Path
import sys,json,traceback
import bpy
import numpy as np
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(ROOT))
import viewer
from viewer import ui,runtime,regions,mapping,catalogue_queries as q,spectrum_ui
for cls in (viewer.analysis.FRELLED_PT_analysis_files,viewer.navigation.FRELLED_PT_navigation,
            regions.FRELLED_PT_regions,mapping.FRELLED_PT_mapping,spectrum_ui.FRELLED_PT_spectra):
    cls.bl_options=set()
mode_execute=ui.FRELLED_OT_mode.execute
mode_calls=[]
def recorded_mode(self,context):
    mode_calls.append(self.target)
    return mode_execute(self,context)
ui.FRELLED_OT_mode.execute=recorded_mode
viewer.register()
scene=bpy.context.scene; scene['frelled_viewer']=True
report={}; phase=0
original_style=viewer.ui_style.Layout.operator
roles=[]
def observed(self,operator,**kwargs):
    kind='NEUTRAL' if self._neutral else viewer.ui_style.role(operator,kwargs)
    roles.append((operator,kwargs.get('text'),kind))
    return original_style(self,operator,**kwargs)
viewer.ui_style.Layout.operator=observed
def capture(name): bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
def click(x,y):
    w=bpy.context.window
    w.cursor_warp(x,y)
    w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
    w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
def step():
    global phase
    try:
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        sidebar=next(r for r in area.regions if r.type=='UI')
        if phase==0:
            runtime.setup(); sidebar.active_panel_category='FITS Display'
        elif phase==1:
            capture('display')
            click(150,window.height-150)
        elif phase==2:
            capture('display-2d-click')
            report['mode_2d_click']=scene.get('frelled_mode')=='2D'
            assert report['mode_2d_click']
            window.cursor_warp(379,window.height-150)
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=379,y=window.height-150)
            phase=22; return 1
        elif phase==22:
            click(379,window.height-150)
            phase=3; return 1
        elif phase==3:
            report['mode_calls']=mode_calls
            capture('display-3d-click')
            report['mode_3d_click']=scene.get('frelled_mode')=='3D'
            assert report['mode_3d_click']
            sidebar.active_panel_category='FITS Analysis'
            regions.create(bpy.context,'Colour_001','CUBOID',(0,0,0),np.diag((4,4,4)))
        elif phase==4:
            capture('analysis-top')
            # Collapse Files and Coordinates to expose region buttons and map controls.
            click(60,window.height-50)
        elif phase==5:
            click(60,window.height-84)
        elif phase==6:
            click(60,window.height-118)  # Collapse Navigation.
        elif phase==7:
            capture('regions-maps')
            click(325,window.height-279)
            phase=70; return 1
        elif phase==70:
            report['wire_click']=scene.frelled_regions.display=='WIRE'
            assert report['wire_click']
            capture('regions-wire')
            window.cursor_warp(435,window.height-279)
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=435,y=window.height-279)
            phase=700; return 1
        elif phase==700:
            click(435,window.height-279)
            phase=71; return 1
        elif phase==71:
            report['solid_click']=scene.frelled_regions.display=='SOLID'
            assert report['solid_click']
            # Scroll to the lower panels without triggering actions.
            for _ in range(12):
                window.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=250,y=300)
            phase=8; return 1
        elif phase==8:
            capture('analysis-lower')
            with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
        elif phase==9:
            capture('query')
            window.event_simulate(type='RET',value='PRESS')
            window.event_simulate(type='RET',value='RELEASE')
        elif phase==10:
            assert not q._DIALOG_REGIONS
            report['query_enter_close']=True
            sidebar.active_panel_category='FITS Display'
            phase=11; return 1
        elif phase==11:
            for _ in range(20):
                window.event_simulate(type='WHEELUPMOUSE',value='PRESS',x=250,y=300)
            phase=12; return 1
        elif phase==12:
            scene.frelled.additional_filepath=str(ROOT.parent/'AGESM33_Smaller.fits')
            click(60,window.height-323)
            phase=13; return 1
        elif phase==13:
            capture('multi-volume')
            report['roles']=sorted(set(roles),key=str)
            report['theme']={k:list(getattr(bpy.context.preferences.themes[0].user_interface.wcol_tool,k))
                             for k in ('inner','inner_sel','text','text_sel')}
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            print('COLOUR_GUI_OK',report['mode_2d_click'],report['mode_3d_click'],flush=True)
            bpy.ops.wm.quit_blender(); return None
        phase+=1; return 1
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        print(report['failure'],flush=True)
        bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(step,first_interval=2)
