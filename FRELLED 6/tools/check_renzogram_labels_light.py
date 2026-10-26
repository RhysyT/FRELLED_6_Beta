"""Synthetic FITS only: no volumetric import, viewport render or large cube."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from types import SimpleNamespace
import sys,json
import bpy
import numpy as np
from astropy.io import fits
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/renzogram-label-fix');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import axes,coordinates,region_axes,regions,renzograms,renzogram_legend,mapping
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True
report={}
def check(name,condition):
    assert condition,name
    report[name]=True
check('no_volumetric_import',not scene.get('frelled_dataset'))
path=OUT/'tiny.fits'
data=np.broadcast_to(np.linspace(0,1,10,dtype=np.float32),(4,10,10)).copy()
fits.writeto(path,data,overwrite=True)
scene.frelled_analysis.filepath=str(path);scene.frelled_analysis.convention='PIXELS'
science=coordinates.build_model(str(path),convention='PIXELS')
axes.commit(scene,science)
owner=regions.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(5,2,5),np.diag((10,4,10)))
region_axes.generate(bpy.context)
main=axes.collection(scene);local=region_axes.collections(scene)[0]
def right_labels(coll):
    science=axes.model(scene) if coll==main else json.loads(coll['frelled_region_axes_model'])
    entries=axes.layout(science,'XY',True,'XY')
    return [ob for ob in coll.objects if 'axes_label' in ob and ob['axes_label']<len(entries)
            and entries[ob['axes_label']]['axis']==1 and entries[ob['axes_label']]['outward'][0]>.5]
right_main,right_region=right_labels(main),right_labels(local)
check('main_right_exist',bool(right_main) and all(not ob.hide_get() for ob in right_main))
check('region_right_exist',bool(right_region) and all(not ob.hide_get() for ob in right_region))
scene.frelled_mapping.product='RENZOGRAM';p=scene.frelled_mapping.renzogram;p.level=.5
check('generated',renzograms.generate(bpy.context)==1)
check('both_right_axes_replaced',all(ob.hide_get() for ob in right_main+right_region))
check('other_axis_labels_still_visible',any(not ob.hide_get() for ob in main.objects if 'axes_label' in ob))
check('new_contours_opaque',all(ob.data.materials[0].surface_render_method!='BLENDED' and
    'Opacity' not in ob.data.materials[0].node_tree.nodes and
    ob.data.materials[0].node_tree.nodes.get('Colour') is not None for ob in renzograms.objects(scene)))
check('hide_button',bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='RENZOGRAM',target='Renzogram')=={'FINISHED'})
check('hide_restores_both',all(not ob.hide_get() for ob in right_main+right_region))
check('show_button',bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='RENZOGRAM',target='Renzogram')=={'FINISHED'})
check('show_replaces_both',all(ob.hide_get() for ob in right_main+right_region))
renzograms.action(bpy.context,'DELETE')
check('delete_restores_both',all(not ob.hide_get() for ob in right_main+right_region))
axes.dispose(local)
renzograms.generate(bpy.context)
check('main_axes_without_region_axes',all(ob.hide_get() for ob in right_main))
renzograms.action(bpy.context,'VISIBILITY')
check('main_axes_hide_restores',all(not ob.hide_get() for ob in right_main))
renzograms.action(bpy.context,'VISIBILITY')
# Old saved transparent materials upgrade in place without rebuilding the curve.
ob=renzograms.objects(scene)[0];mat=ob.data.materials[0];nodes=mat.node_tree.nodes;links=mat.node_tree.links
transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader');mix.name='Opacity'
links.new(transparent.outputs[0],mix.inputs[1]);links.new(nodes['Colour'].outputs[0],mix.inputs[2])
output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL');links.new(mix.outputs[0],output.inputs['Surface'])
mat.surface_render_method='BLENDED';curve=ob.data.as_pointer()
renzograms.update(scene)
check('old_transparent_upgrade',ob.data.as_pointer()==curve and 'Opacity' not in nodes and
      mat.surface_render_method!='BLENDED' and output.inputs['Surface'].links[0].from_node==nodes['Colour'])
class Layout:
    def __init__(self):self.fields=[]
    def row(self,**kwargs):return self
    column=split=grid_flow=row
    def label(self,**kwargs):pass
    def separator(self,*args,**kwargs):pass
    def popover(self,*args,**kwargs):pass
    def prop(self,props,name,**kwargs):self.fields.append(name)
    def prop_enum(self,props,name,value,**kwargs):self.fields.append(name)
    def operator(self,*args,**kwargs):return SimpleNamespace()
for product in ('RENZOGRAM','FLUX_CONTOURS','PEAK_CONTOURS','ISOSURFACES'):
    scene.frelled_mapping.product=product
    getattr(scene.frelled_mapping,product.lower()).display='TRANSPARENT'
    lay=Layout();context=SimpleNamespace(scene=scene,region=SimpleNamespace(width=460),
        preferences=bpy.context.preferences,selected_objects=bpy.context.selected_objects,
        view_layer=bpy.context.view_layer)
    mapping.FRELLED_PT_mapping.draw(SimpleNamespace(layout=lay),context)
    names=set(lay.fields)
    check('display_controls_'+product,('iso_display' in names)==(product=='ISOSURFACES') and
          ('iso_opacity' in names)==(product=='ISOSURFACES') and
          'renzo_display' not in names and 'renzo_opacity' not in names)
check('still_no_volumetric_import',not scene.get('frelled_dataset'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('LIGHT_RENZOGRAM_CHECKS',len(report))
