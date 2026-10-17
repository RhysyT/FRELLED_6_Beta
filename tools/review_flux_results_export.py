"""Native result-popup footer and file-browser check, with isolated preferences."""
from pathlib import Path
import json
import sys
import traceback
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/flux-sum/gui-results-export-popover'
sys.path.insert(0,str(ROOT/'FRELLED 6'))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(ROOT/'FRELLED 6/work/flux-sum/gui-results-export-menu/config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import flux_sum as flux, regions, region_history
    for module in (viewer.ui,viewer.analysis,viewer.navigation,viewer.regions,
                   viewer.queries,viewer.catalogue_queries,viewer.spectrum_ui):
        for cls in module.CLASSES:
            if issubclass(cls,bpy.types.Panel): cls.poll=classmethod(lambda cls,context:False)
    calls=[]
    original=flux.FRELLED_OT_flux_results_save.invoke
    def record_save(self,context,event):
        calls.append(dict(filepath=self.filepath,snapshot=self.snapshot))
        return original(self,context,event)
    flux.FRELLED_OT_flux_results_save.invoke=record_save
    viewer.register()
    # Keep generated histories separate, while preserving the real default export location.
    history_root=region_history.ROOT
    window=bpy.context.window
    state=dict(step=0)
    checks=[]
    def check(value,name):
        assert value,name
        checks.append(name)
    def click(x,y,target=None):
        target=target or window
        target.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
        target.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
        target.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
    def browser():
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type=='FILE_BROWSER':return w,a
        return None,None
    def tick():
        try:
            area=next((a for a in window.screen.areas if a.type=='VIEW_3D'),window.screen.areas[0])
            region=next(r for r in area.regions if r.type=='WINDOW')
            scene=window.scene
            with bpy.context.temp_override(window=window,area=area,region=region):
                step=state['step']
                if step==0:
                    owner=scene.objects['Flux_001']
                    for ob in bpy.context.selected_objects:ob.select_set(False)
                    owner.hide_set(False);owner.select_set(True)
                    bpy.context.view_layer.objects.active=owner
                    result=json.loads(owner['frelled_flux_result'])
                    result['warnings']=['BUNIT is not a recognised unit. Beam-normalised values retain the declared data unit, with no Jy assumption.']
                    owner['frelled_flux_result']=json.dumps(result)
                    scene.frelled_mapping.product='VOXELS'
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                    window.cursor_warp(area.x+area.width//2,area.y+area.height//2)
                    check(bpy.ops.frelled.flux_results('INVOKE_DEFAULT',regions_only=True)=={'FINISHED'},'custom results popup opens')
                    state['step']=1;return 2
                if step==1:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'results-footer.png'))
                    state['step']=2
                    (OUT/'state.json').write_text(json.dumps(state))
                    return .5
                if step==2:
                    action_path=OUT/'click-save.json'
                    if not action_path.exists():return .5
                    action=json.loads(action_path.read_text())
                    click(action['x'],action['y']);state['step']=3;return 2
                if step==3:
                    check(len(calls)==1,'native Save results button invokes export')
                    check(Path(calls[0]['filepath'])==history_root/'Flux_001_SumFlux.txt','file browser receives default region filename and directory')
                    browser_window,browser_area=browser()
                    check(browser_window is not None,'native file browser window opens')
                    params=browser_area.spaces.active.params
                    check(params.filename=='Flux_001_SumFlux.txt' and Path(params.directory.decode())==history_root,'native browser displays default filename and Regions directory')
                    with bpy.context.temp_override(window=browser_window,area=browser_area,region=next(r for r in browser_area.regions if r.type=='WINDOW')):
                        bpy.ops.screen.screenshot(filepath=str(OUT/'save-browser.png'))
                    params.directory=str(OUT).encode()
                    params.filename='Flux_001_SumFlux_GUI.txt'
                    state['step']=4;return 2
                if step==4:
                    browser_window,browser_area=browser()
                    with bpy.context.temp_override(window=browser_window,area=browser_area,region=next(r for r in browser_area.regions if r.type=='WINDOW')):
                        bpy.ops.screen.screenshot(filepath=str(OUT/'save-target.png'))
                    action_path=OUT/'click-export.json'
                    if not action_path.exists():return .5
                    action=json.loads(action_path.read_text());click(action['x'],action['y'],browser_window)
                    state['step']=5;return 2
                if step==5:
                    check(browser()[0] is None,'native save closes file browser')
                    destination=OUT/'Flux_001_SumFlux_GUI.txt'
                    check(destination.exists(),'native file-browser save writes ASCII file')
                    check(destination.read_text(encoding='ascii')==flux.results_text(json.loads(calls[0]['snapshot'])),'native export matches exact displayed snapshot')
                    window.cursor_warp(area.x+area.width//2,area.y+area.height//2)
                    bpy.ops.frelled.flux_results('INVOKE_DEFAULT',regions_only=True)
                    state['step']=8;return 1
                if step==8:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'results-ok.png'))
                    state['step']=6;(OUT/'state.json').write_text(json.dumps(state));return .5
                if step==6:
                    action_path=OUT/'click-ok.json'
                    if not action_path.exists():return .5
                    action=json.loads(action_path.read_text());click(action['x'],action['y'])
                    state['step']=7;return 2
                if step==7:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'after-ok.png'))
                    from PIL import Image
                    import numpy as np
                    screenshot=np.asarray(Image.open(OUT/'after-ok.png'))
                    # This observed patch is the report background while open,
                    # and the black viewport when OK has dismissed the popup.
                    check(float(screenshot[115:130,1050:1150,:3].mean())<10,'native OK dismisses popup without reopening')
                    (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
                    bpy.ops.wm.quit_blender();return None
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            with bpy.context.temp_override(window=window):bpy.ops.wm.quit_blender()
            return None
        return .5
    bpy.app.timers.register(tick,first_interval=4)
