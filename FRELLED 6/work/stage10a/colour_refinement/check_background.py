"""Session palette and restoration checks, without changing saved preferences."""
from pathlib import Path
import ast
import json
import sys
import bpy

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(ROOT))
import viewer
from viewer import runtime
from bl_ui.space_topbar import TOPBAR_HT_upper_bar

interface = bpy.context.preferences.themes[0].user_interface
original = {k: tuple(getattr(interface.wcol_tool, k))
            for k in ('inner', 'inner_sel', 'text', 'text_sel')}
menu_inner = tuple(interface.wcol_menu_item.inner)
slider_inner = tuple(interface.wcol_numslider.inner)
toggle_inner = tuple(interface.wcol_toggle.inner)
autosave = bpy.context.preferences.use_preferences_save
header_draw = TOPBAR_HT_upper_bar.draw
viewer.register()
runtime.configure_action_colours()
for key, rgb in (('inner', (.141, .341, .204)), ('inner_sel', (.220, .533, .325))):
    assert all(abs(a - b) <= 1 / 255 for a, b in zip(getattr(interface.wcol_tool, key), rgb))
assert tuple(interface.wcol_menu_item.inner) == original['inner']
assert tuple(interface.wcol_numslider.inner) == slider_inner
assert tuple(interface.wcol_toggle.inner) == toggle_inner
report = {'tool': {k: list(getattr(interface.wcol_tool, k)) for k in original},
          'menu_inner': list(interface.wcol_menu_item.inner), 'native_property_styles_unchanged': True}
viewer.unregister()
assert all(tuple(getattr(interface.wcol_tool, k)) == value for k, value in original.items())
assert tuple(interface.wcol_menu_item.inner) == menu_inner
assert bpy.context.preferences.use_preferences_save == autosave
assert TOPBAR_HT_upper_bar.draw is header_draw
assert not viewer.ui_style._draws
for name in ('runtime.py', 'ui_style.py', '__init__.py'):
    ast.parse((ROOT / 'viewer' / name).read_text(encoding='utf-8'))
report['restoration_and_syntax'] = True
(OUT / 'background.json').write_text(json.dumps(report, indent=2))
print('COLOUR_REFINEMENT_BACKGROUND_OK')
