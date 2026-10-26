"""M33: Centre/Peak preserve every coordinate entry for a subsequent return."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import sys,json
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import viewer
from viewer import navigation as nav
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
s.frelled.filepath=str(check_input('M33.fits'))
s.frelled.spectral_stretch=3.75
p=s.frelled_navigation
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
def entries():
    return tuple(getattr(p,k) for k in ('longitude','latitude','spectral','lon_major','lon_minute',
        'lon_second','lat_negative','lat_major','lat_minute','lat_second'))+tuple(p.pixels)
report={}
with bpy.context.temp_override(area=area,region=region):
    bpy.ops.frelled.navigate(action='XY')
    p.pixels=(100,110,20)
    bpy.ops.frelled.navigate(action='WHERE')
    original=tuple(s.cursor.location);saved=entries()
    for action in ('CENTRE','PEAK'):
        assert bpy.ops.frelled.navigate(action=action)=={'FINISHED'}
        assert entries()==saved
        assert not np.allclose(s.cursor.location,original)
        assert bpy.ops.frelled.navigate(action='TAKE')=={'FINISHED'}
        assert np.allclose(s.cursor.location,original,atol=.003,rtol=0)
        # Take can slightly round pixel readouts; preserve that updated state.
        saved=entries()
        report[action+'_preserves_fields_and_allows_return']=True
out=check_work('viewer-checks/navigation-return');out.mkdir(parents=True,exist_ok=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
print(report)
