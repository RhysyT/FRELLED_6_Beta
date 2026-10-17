"""Read-only check that the existing trusted master discovers M6 external code."""
from pathlib import Path
import json
import bpy

scene = bpy.context.scene
assert hasattr(scene, 'frelled_spectrum'), 'Saved viewer did not register the spectral controls'
assert hasattr(bpy.types, 'FRELLED_PT_spectra')
assert scene.frelled_spectrum.weighting == 'point'
path = Path(__file__).resolve().parents[1]/'work/spectral-controls/saved-viewer.json'
path.write_text(json.dumps(dict(file=bpy.data.filepath, external_source_registered=True,
                                default_weighting=scene.frelled_spectrum.weighting), indent=2))
print('Existing trusted master registered M6 controls without a blend migration.')
