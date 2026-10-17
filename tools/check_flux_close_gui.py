"""Short, automatic native OK-button check. Uses only an isolated test viewer."""
from pathlib import Path
import json,sys,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/flux-sum/gui-results-close'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'FRELLED 6'))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(ROOT/'FRELLED 6/work/flux-sum/gui-results-export-menu/config').resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import flux_sum as flux
for module in (viewer.ui,viewer.analysis,viewer.navigation,viewer.regions,viewer.queries,viewer.catalogue_queries,viewer.spectrum_ui):
    for cls in module.CLASSES:
        if issubclass(cls,bpy.types.Panel):cls.poll=classmethod(lambda cls,context:False)
calls=[]
original=flux.FRELLED_OT_flux_results_close.execute
def record(self,context):
    result=original(self,context);calls.append(list(result));return result
flux.FRELLED_OT_flux_results_close.execute=record
viewer.register()
w=bpy.context.window
state={'step':0}
def tick():
    try:
        a=next(a for a in w.screen.areas if a.type=='VIEW_3D');r=next(r for r in a.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=w,area=a,region=r):
            step=state['step']
            if step==0:
                for ob in bpy.context.selected_objects:ob.select_set(False)
                owner=w.scene.objects['Flux_001'];owner.hide_set(False);owner.select_set(True)
                result=json.loads(owner['frelled_flux_result']);result['warnings']=['BUNIT is not a recognised unit. Beam-normalised values retain the declared data unit, with no Jy assumption.']
                owner['frelled_flux_result']=json.dumps(result)
                w.cursor_warp(a.x+a.width//2,a.y+a.height//2)
                bpy.ops.frelled.flux_results('INVOKE_DEFAULT',regions_only=True)
                state['step']=1;return 1
            if step==1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'before.png'))
                bpy.ops.frelled.flux_results_close('INVOKE_DEFAULT')
                state['step']=2;return 1
            if step==2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'after.png'))
                from PIL import Image
                import numpy as np
                before=np.asarray(Image.open(OUT/'before.png'));after=np.asarray(Image.open(OUT/'after.png'))
                assert calls==[['FINISHED']],calls
                assert float(before[115:130,1050:1150,:3].mean())>15
                assert float(after[115:130,1050:1150,:3].mean())<10
                (OUT/'checks.json').write_text(json.dumps({'native_button_invoked':True,'popup_dismissed':True,'calls':calls},indent=2))
                bpy.ops.wm.quit_blender();return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        with bpy.context.temp_override(window=w):bpy.ops.wm.quit_blender()
        return None
bpy.app.timers.register(tick,first_interval=3)
