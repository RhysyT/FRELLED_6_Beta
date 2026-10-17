"""Update only the accepted render defaults in the existing development blend."""
from pathlib import Path
import json
import sys
import bpy
DEV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DEV))
import viewer
viewer.register()
path=DEV/'FRELLED_v6.0.0_dev.blend'
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
scene=bpy.context.scene
assert scene.get('frelled_viewer')
viewer.runtime.configure_render_defaults(scene)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
# Reopen to check persistence, then exercise the normal startup preference.
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
viewer.runtime.setup()
scene=bpy.context.scene
actual=dict(temporal_reprojection=scene.eevee.use_taa_reprojection,
            viewport_samples=scene.eevee.taa_samples,render_samples=scene.eevee.taa_render_samples,
            shadows=scene.eevee.use_shadows,anisotropic_filter=scene.render.anisotropic_filter,
            session_texture_timeout=bpy.context.preferences.system.texture_time_out)
assert actual==dict(temporal_reprojection=False,viewport_samples=0,render_samples=1,
                    shadows=False,anisotropic_filter='FILTER_0',session_texture_timeout=0),actual
(DEV/'work/viewer-checks/render-defaults.json').write_text(json.dumps(actual,indent=2))
print('RENDER_DEFAULTS_VERIFIED',actual,flush=True)
