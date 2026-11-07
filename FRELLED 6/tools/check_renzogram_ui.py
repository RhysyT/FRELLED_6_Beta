"""Background panel RNA validation and orphan/restoration checks on saved M33."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from types import SimpleNamespace
import sys,json
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/renzograms')
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import mapping,regions,renzograms as r
viewer.register();check_setup_project();bpy.ops.wm.open_mainfile(filepath=str(OUT/'renzograms.blend'))
s=bpy.context.scene;p=s.frelled_mapping.renzogram;report={}
def check(name,value):
    assert value,name
    report[name]=True
class Layout:
    def row(self,**kwargs):return self
    column=split=grid_flow=row
    def label(self,**kwargs):pass
    def separator(self,*args,**kwargs):pass
    def popover(self,*args,**kwargs):pass
    def prop(self,props,name,**kwargs):
        assert name in props.bl_rna.properties,name
        if name.startswith('renzo_'):assert 'PLACEHOLDER' not in props.bl_rna.properties[name].description
    def prop_enum(self,props,name,value,**kwargs):
        assert value in props.bl_rna.properties[name].enum_items.keys()
    def operator(self,*args,**kwargs):return SimpleNamespace()
for width in (280,460):
    for palette in ('jet','SINGLE'):
        for display in ('OPAQUE','TRANSPARENT'):
            p.palette=palette;p.display=display
            context=SimpleNamespace(scene=s,region=SimpleNamespace(width=width),preferences=bpy.context.preferences,
                selected_objects=bpy.context.selected_objects,view_layer=bpy.context.view_layer)
            mapping.FRELLED_PT_mapping.draw(SimpleNamespace(layout=Layout()),context)
            check(f'panel_{width}_{palette}_{display}',True)
owner=regions.regions(s)[0];coll=owner.users_collection[0]
obs=r.objects(s)
coll.objects.unlink(owner);r.update(s)
check('orphan_hide',all(o.hide_get() and o.hide_render for o in obs))
coll.objects.link(owner);bpy.context.view_layer.update();r.update(s)
check('owner_restore',all(not o.hide_get() and not o.hide_render for o in obs))
owner.select_set(True);bpy.context.view_layer.objects.active=owner
# Dispatch follows the dropdown despite stale hidden operator parameters.
check('stale_target_select',bpy.ops.frelled.mapping_placeholder(action='SELECT',product_key='SURVEY',target='Axes')=={'FINISHED'})
check('selected_all',all(o.select_get() for o in obs))
p.renzo_thickness=.85
from viewer import renzogram_geometry as rg
check('reopened_live_thickness',all(abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-.85)<1e-6 for o in obs))
s.frelled_mapping.product='SURVEY'
check('visibility_uses_button',bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='RENZOGRAM',target='Renzogram')=={'FINISHED'})
check('renzo_hidden_from_other_dropdown',all(o.hide_get() for o in obs))
(OUT/'ui-checks.json').write_text(json.dumps(report,indent=2))
print('RENZO_UI_CHECKS',len(report))
