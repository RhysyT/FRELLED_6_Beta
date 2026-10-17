"""Check the requested GUI-only labels and tooltip text."""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import viewer
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene['frelled_dataset'] = 'tooltip-check'
scene['frelled_manifest'] = json.dumps({'source': 'example.fits',
                                        'settings': {'low': 1.0, 'high': 5.0, 'log': False}})
viewer.geometry.reset_live_range(scene)
viewer.geometry.set_appearance(scene)

expected = {
    'filepath': 'Select the FITS file to view. Use "Load data" to actually load the file',
    'log_scale': 'Use a logarithmic colour transfer function instead of linear scaling',
    'lower_cut': 'Lowest percentile used by "Get data levels"',
    'upper_cut': 'Highest percentile used by "Get data levels"',
    'data_min': 'Lowest data value: below this the data will typically be black and transparent',
    'data_max': 'Highest data value: above this the data will reach the maximum colour and opacity values (e.g. white and opaque)',
    'base_colour': 'Base colour of the data',
    'clip_alpha': 'Hide all values below this opacity level',
    'opacity': 'Maximum opacity level of the data (0 = transparent, 1 = opaque)',
    'brightness': 'Adjust the displayed brightness of the data',
    'contrast': 'Adjust the displayed contrast of the data',
}
actual = {name: viewer.ui.FRELLED_Settings.bl_rna.properties[name].description for name in expected}
assert actual == expected, actual
operators = {
    'file': viewer.ui.FRELLED_OT_file.bl_description,
    'levels': viewer.ui.FRELLED_OT_job.description(None, SimpleNamespace(operation='levels')),
    'load': viewer.ui.FRELLED_OT_job.description(None, SimpleNamespace(operation='export')),
}
assert operators == {
    'file': expected['filepath'],
    'levels': 'Determine the data range from the Lower and Upper percentile cuts',
    'load': 'Load the selected FITS cube',
}, operators
live = {key: scene.frelled.id_properties_ui(key).as_dict()['description']
        for key in ('live_low', 'live_high')}
assert live['live_low'].startswith('Minimum level of the data')
assert live['live_high'].startswith('Maximum level of the data')
assert all(not value.endswith('.') for value in (*actual.values(), *operators.values(), *live.values()))
assert scene.frelled.bl_rna.properties['status'].default == 'Choose a FITS cube, set its range, then press "Load data"'
result = {'success': True, 'properties': actual, 'operators': operators,
          'live_range': live, 'labels': ['Data min', 'Data max'],
          'guidance': 'Choose a FITS cube, set its range, then press "Load data". Reload the data after altering any values in this panel to apply changes'}
(ROOT/'work/viewer-checks/tooltip-revision.json').write_text(json.dumps(result, indent=2) + '\n')
print('TOOLTIP_REVISION_OK', flush=True)
