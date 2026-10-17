from pathlib import Path
import bpy
OUT=Path(__file__).resolve().parent
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
ui=bpy.context.preferences.themes[0].user_interface
ui.wcol_menu_item.inner=tuple(ui.wcol_tool.inner)
ui.wcol_tool.inner=(.141,.341,.204,1)
ui.wcol_tool.text=(1,1,1)
ui.wcol_tool.inner_sel=(.220,.533,.325,1)
ui.wcol_tool.text_sel=(1,1,1)
class Probe(bpy.types.Panel):
    bl_idname='FRELLED_PT_colour_probe'
    bl_label='Native button colour probe'
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category='Colours'
    def draw(self,context):
        l=self.layout
        l.operator('wm.redraw_timer',text='Primary embossed selected',depress=True)
        l.operator('wm.redraw_timer',text='Secondary action')
        l.operator('wm.redraw_timer',text='Neutral selected toggle',emboss=True,depress=True)
        l.operator('wm.redraw_timer',text='Neutral unselected toggle',emboss=True,depress=False)
        row=l.row(align=True); row.emboss='PULLDOWN_MENU'
        row.operator('wm.redraw_timer',text='Menu selected',depress=True)
        row.operator('wm.redraw_timer',text='Menu unselected',depress=False)
        row=l.row(); row.emboss='PULLDOWN_MENU'; row.operator('wm.redraw_timer',text='',icon='FILE_FOLDER')
        row=l.row(); row.enabled=False; row.emboss='PULLDOWN_MENU'; row.operator('wm.redraw_timer',text='Disabled placeholder')
        l.prop(context.space_data,'show_gizmo',toggle=True,text='Native toggle')
        row=l.row(align=True)
        row.prop_enum(context.space_data.shading,'type','SOLID')
        row.prop_enum(context.space_data.shading,'type','MATERIAL')
        l.prop(context.space_data,'clip_end',slider=True)
bpy.utils.register_class(Probe)
from bl_ui.space_topbar import TOPBAR_HT_upper_bar
original=TOPBAR_HT_upper_bar.draw_right
def header(self,context):
    layout=self.layout; saved=layout.emboss; layout.emboss='PULLDOWN_MENU'
    try: original(self,context)
    finally: layout.emboss=saved
TOPBAR_HT_upper_bar.draw_right=header
phase=0
def setup():
    global phase
    a=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    a.spaces.active.show_region_ui=True
    if phase==0:
        phase=1; return .5
    r=next(r for r in a.regions if r.type=='UI')
    r.active_panel_category='Colours'
    return None
def capture():
    bpy.ops.screen.screenshot(filepath=str(OUT/'probe.png'))
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(setup,first_interval=1)
bpy.app.timers.register(capture,first_interval=4)

