"""Live reversed schemes, negative survey images, legends and saved settings."""
import copy
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector
from PIL import Image
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import (animation_setup, flux_contours, isosurfaces, isosurface_legend,
                    map_legend, mapping, maps, palettes, project_folder, regions,
                    saving, survey_catalog, surveys, work_paths)
OUT=work_paths.directory('Stage29 colours');checks=[]
# Keep even standalone saves inside this fixture's disposable repository/settings.
os.environ['FRELLED_IMAGE_REPOSITORY']=str(OUT/'Image Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(OUT/'management.json')
def check(label, condition):
    assert condition,label
    checks.append(label)
def choose(*owners):
    for ob in bpy.context.selected_objects:ob.select_set(False)
    for ob in owners:ob.select_set(True)
    bpy.context.view_layer.objects.active=owners[0]
def pixels(image):return np.array(image.pixels[:]).reshape(-1,4)
def bar(coll):return next(o for o in coll.objects if o.get('frelled_legend_part')=='bar').data.materials[0].node_tree.nodes['Ramp'].image
def reversed_colours(colours):
    table=palettes.table('viridis')
    indices=[np.argmin(np.sum((table-np.asarray(c))**2,axis=1)) for c in colours]
    return table[255-np.asarray(indices)]
viewer.register();bpy.context.preferences.use_preferences_save=False
s=bpy.context.scene;s['frelled_viewer']=True
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
project_folder.set_directory(s,str(OUT/'Project'),adopt=False)
s.frelled.spectral_stretch=1.
z,y,x=np.indices((8,20,24))
cube=np.exp(-((x-12)**2/25+(y-10)**2/18+(z-3.5)**2/10)).astype('f4')
source=OUT/'source.fits'
fits.writeto(source,cube,fits.Header({'CTYPE3':'VRAD','CUNIT3':'m/s','CDELT3':1000.,'BUNIT':'Jy/beam'}),overwrite=True)
s.frelled_analysis.filepath=str(source)
owner=regions.create(bpy.context,'Colour_001','CUBOID',(12,3.5,10),np.diag((24,8,20)))
for key,_,family,*_ in mapping.PRODUCTS:
    if family=='vectors':continue
    p=getattr(s.frelled_mapping,key.lower())
    check(key+' starts unchecked',not p.reverse and not p.invert)
p=s.frelled_mapping.peak
check('Exact Reverse tooltip',p.bl_rna.properties['reverse'].description=='Reverse the order of the colour scheme.')
check('Exact Invert tooltip',p.bl_rna.properties['invert'].description=='Show negative image.')
for scheme,*_ in palettes.ITEMS:
    check('Exact immutable reversal '+scheme,np.array_equal(palettes.table(scheme,True),palettes.table(scheme)[::-1]) and not palettes.table(scheme,True).flags.writeable)

for key in maps.KEYS:
    p=getattr(s.frelled_mapping,key.lower());p.image_palette='viridis';p.scaling='NORMALISED'
    p.minimum=0.;p.maximum=1.;p.display='TRANSPARENT';p.opacity=.4
    maps.generate(bpy.context,key)
    ob=maps.objects(s,key)[0];mat=ob.data.materials[0];mesh=ob.data
    texture=mat.node_tree.nodes['Map'].image;snapshot=pixels(texture)
    legend=next(c for c in map_legend.collections(s) if c.get('frelled_map_token')==ob['frelled_map_token'])
    before=pixels(bar(legend));alpha_link=mat.node_tree.nodes['Surface mix'].inputs[0].links[0].from_socket
    p.reverse=True
    check(key+' live colour reversal',np.allclose(pixels(mat.node_tree.nodes['Palette'].image),palettes.table('viridis')[::-1]))
    check(key+' colour bar follows',np.allclose(pixels(bar(legend)),before[::-1]))
    check(key+' keeps geometry, scalar texture and opacity',ob.data==mesh and np.array_equal(snapshot,pixels(texture)) and
          mat.node_tree.nodes['Surface mix'].inputs[0].links[0].from_socket==alpha_link and abs(mat.node_tree.nodes['Opacity'].inputs[1].default_value-.4)<1e-6)
    p.reverse=False;check(key+' round trip',np.allclose(pixels(bar(legend)),before))
    p.reverse=True

for key in flux_contours.KEYS:
    p=getattr(s.frelled_mapping,key.lower());p.palette='viridis';p.colour_by='LEVEL'
    p.scaling='NORMALISED';p.minimum=.2;p.maximum=.8;p.step=.3
    flux_contours.generate(bpy.context,key)
    ob=flux_contours.objects(s,key)[0];geometry=ob.data
    before=np.array([m.diffuse_color[:] for m in ob.data.materials])
    legend=next(c for c in map_legend.collections(s) if c.get('frelled_map_token')==ob['frelled_map_token'])
    ramp=pixels(bar(legend))
    p.reverse=True
    check(key+' successive levels reverse',np.allclose([m.diffuse_color[:] for m in ob.data.materials],reversed_colours(before)))
    check(key+' level bar reverses',np.allclose(pixels(bar(legend)),ramp[::-1]))
    check(key+' retains contour geometry',ob.data==geometry)
    p.colour_by='SPECTRAL';p.reverse=False
    before=np.array([m.diffuse_color[:] for m in ob.data.materials]);identity=map_legend.spectral_identity(ob);p.reverse=True
    check(key+' spectral colours reverse',np.allclose([m.diffuse_color[:] for m in ob.data.materials],reversed_colours(before)))
    check(key+' reversal distinguishes shared spectral legends',map_legend.spectral_identity(ob)!=identity)
    p.palette='SINGLE';p.colour=(.1,.3,.7)
    check(key+' single colour ignores reversal',all(np.allclose(m.diffuse_color,(.1,.3,.7,1)) for m in ob.data.materials))
    p.palette='viridis'

p=s.frelled_mapping.isosurfaces;p.palette='viridis';p.scaling='NORMALISED'
p.minimum=.2;p.maximum=.8;p.step=.3;p.display='OPAQUE'
isosurfaces.generate(bpy.context)
surfaces=sorted(isosurfaces.objects(s),key=lambda o:o['frelled_isosurface_level'])
before=np.array([o.color[:] for o in surfaces]);legend=isosurface_legend.collections(s)[0];ramp=pixels(bar(legend))
p.reverse=True
check('Isosurface level colours reverse',np.allclose([o.color[:] for o in surfaces],reversed_colours(before)))
check('Isosurface legend reverses',np.allclose(pixels(bar(legend)),ramp[::-1]))
p.palette='SINGLE';p.colour=(.7,.2,.1)
check('Single-colour isosurfaces ignore reversal',all(np.allclose(o.color,(.7,.2,.1,1)) for o in surfaces))
p.palette='viridis'

# A different region must retain its own appearance.
other=regions.create(bpy.context,'Colour_002','CUBOID',(12,3.5,10),np.diag((24,8,20)))
p=s.frelled_mapping.peak;p.reverse=False;maps.generate(bpy.context,'PEAK')
other_map=next(o for o in maps.objects(s,'PEAK') if o.get('frelled_mapping_region')==other)
choose(owner);p.reverse=True
check('Reverse applies only to selected regions',not json.loads(other_map['frelled_map_appearance'])['reverse'])

# Synthetic local cutouts avoid network/download dependencies.
p=s.frelled_mapping.survey;p.survey='DSS2';p.survey_format='BAND';p.survey_band='red';p.image_palette='viridis'
scalar=(x[0]/23).astype('f4');scalar[0,0]=np.nan
band_path=OUT/'band.fits';fits.writeto(band_path,scalar,overwrite=True)
result=dict(path=str(band_path),product=survey_catalog.product(p),
            grid=dict(width=24,height=20,bounds=[[0,0,0],[24,20,1]]),stats=dict(low=0.,high=1.),cache_hit=True,attribution={})
band=surveys.build(s,owner,result,surveys.settings(p));surveys.update(s)
mat=band.data.materials[0];nodes=mat.node_tree.nodes
raw=pixels(nodes['Survey'].image);p.reverse=True
check('Single-band survey palette reverses',np.allclose(pixels(nodes['Palette'].image),palettes.table('viridis')[::-1]))
p.invert=True
check('Single-band survey inversion is live',nodes['Invert'].inputs['Fac'].default_value==1.)
check('Inversion keeps raw cutout and blank alpha',np.array_equal(raw,pixels(nodes['Survey'].image)) and raw[0,3]==0)
check('Inversion precedes emission and excludes alpha',next(n for n in nodes if n.type=='EMISSION').inputs['Color'].links[0].from_node==nodes['Invert'] and
      nodes['Opacity'].inputs[0].links[0].from_node==nodes['Survey'])

# Simulate a saved material and appearance record from before these controls.
emission=next(n for n in nodes if n.type=='EMISSION');upstream=nodes['Invert'].inputs['Color'].links[0].from_socket
nodes.remove(nodes['Invert']);mat.node_tree.links.new(upstream,emission.inputs['Color'])
legacy=surveys.settings(p);legacy.pop('reverse');legacy.pop('invert');surveys.apply_appearance(band,legacy)
check('Old survey material upgrades to unchecked defaults',nodes['Invert'].inputs['Fac'].default_value==0 and np.allclose(pixels(nodes['Palette'].image),palettes.table('viridis')))
surveys.apply_appearance(band,surveys.settings(p))
old=maps.settings(s.frelled_mapping.peak);old.pop('reverse')
peak=next(o for o in maps.objects(s,'PEAK') if o.get('frelled_mapping_region')==owner)
maps.apply_appearance(peak,old)
check('Old map appearance defaults to forward scheme',np.allclose(pixels(peak.data.materials[0].node_tree.nodes['Palette'].image),palettes.table('viridis')))
s.frelled_mapping.peak.reverse=False;s.frelled_mapping.peak.reverse=True

# Render both colour and alpha, independently of material-node assertions.
cam_data=bpy.data.cameras.new('Colour check camera');camera=bpy.data.objects.new('Colour check camera',cam_data)
s.collection.objects.link(camera);s.camera=camera;camera.location=(12,-35,10)
camera.rotation_euler=(Vector((12,1,10))-camera.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO';cam_data.ortho_scale=26
render_scene=bpy.data.scenes.new('Isolated colour render');render_scene.collection.objects.link(camera);render_scene.camera=camera
render_scene.render.engine='CYCLES';render_scene.cycles.device='CPU';render_scene.cycles.samples=16
render_scene.cycles.seed=0;render_scene.cycles.use_denoising=False;render_scene.render.film_transparent=True
render_scene.render.resolution_x=144;render_scene.render.resolution_y=144;render_scene.render.resolution_percentage=100
render_scene.view_settings.view_transform='Standard'
def render(ob,name):
    for item in list(render_scene.collection.objects):
        if item!=camera:render_scene.collection.objects.unlink(item)
    render_scene.collection.objects.link(ob);ob.hide_render=False
    settings=render_scene.render
    settings.image_settings.file_format='OPEN_EXR';settings.image_settings.color_mode='RGBA'
    settings.image_settings.color_depth='32';settings.filepath=str(OUT/(name+'.exr'))
    bpy.ops.render.render(write_still=True,scene=render_scene.name)
    image=bpy.data.images.load(settings.filepath,check_existing=False)
    values=pixels(image);bpy.data.images.remove(image)
    settings.image_settings.file_format='PNG';settings.image_settings.color_depth='8'
    bpy.data.images['Render Result'].save_render(str(OUT/(name+'.png')),scene=render_scene)
    return values
for kind in ('band','rgb'):
    if kind=='rgb':
        p.survey_format='RGB'
        rgba=np.empty((20,24,4),dtype='u1');rgba[:,:,:3]=np.stack((x[0]/23,y[0]/19,np.full((20,24),.3)),axis=2)*255;rgba[:,:,3]=255;rgba[0,0,3]=0
        rgb_path=OUT/'rgb.png';Image.fromarray(rgba).save(rgb_path)
        result=copy.deepcopy(result);result['path']=str(rgb_path);result['product']=survey_catalog.product(p)
        ob=surveys.build(s,owner,result,surveys.settings(p));surveys.update(s)
    else:ob=band
    choose(owner);p.invert=False;positive=render(ob,kind+'-positive')
    p.invert=True;negative=render(ob,kind+'-negative')
    valid=(positive[:,3]>.999)&(negative[:,3]>.999)
    check(kind+' rendered negative complements RGB',np.count_nonzero(valid)>500 and np.max(abs(positive[valid,:3]+negative[valid,:3]-1))<.003)
    check(kind+' rendered coverage unchanged',np.allclose(positive[:,3],negative[:,3],atol=1e-6))
bpy.data.scenes.remove(render_scene)

# Draw every relevant branch at both ordinary and narrow widths.
class Layout:
    def __init__(self):self.props=[]
    def row(self,*a,**k):return self
    column=split=grid_flow=box=row
    def prop(self,obj,name,**kw):getattr(obj,name);self.props.append(name)
    def prop_enum(self,obj,name,value,**kw):getattr(obj,name);self.props.append(name)
    def operator(self,*a,**k):return SimpleNamespace()
    def __getattr__(self,name):return lambda *a,**k:None
for width in (280,460):
    for key,_,family,*_ in mapping.PRODUCTS:
        if family=='vectors':continue
        s.frelled_mapping.product=key;p=getattr(s.frelled_mapping,key.lower())
        for single in (False,True):
            p.palette='SINGLE' if single else 'viridis'
            for rgb in ((False,True) if family=='survey' else (False,)):
                p.survey_format='RGB' if rgb else 'BAND'
                layout=Layout();ctx=SimpleNamespace(scene=s,region=SimpleNamespace(width=width),preferences=bpy.context.preferences,
                                                    selected_objects=bpy.context.selected_objects,view_layer=bpy.context.view_layer)
                mapping.FRELLED_PT_mapping.draw(SimpleNamespace(layout=layout),ctx)
                expected=family=='map' or family=='survey' and not rgb or family in ('contour','surface') and not single
                check(f'{width} {key} single={single} rgb={rgb} Reverse visibility',('reverse' in layout.props)==expected)
                check(f'{width} {key} single={single} rgb={rgb} Invert visibility',('invert' in layout.props)==(family=='survey'))
                if expected:
                    field='survey_palette' if family=='survey' else 'map_image_palette' if family=='map' else 'iso_palette' if family=='surface' else 'contour_palette'
                    check(f'{width} {key} reverse is to the right',layout.props.index(field)<layout.props.index('reverse'))

check('Animation capture retains the fixed reverse choice','reverse' in animation_setup.MAP_SETTINGS)
for item in s.objects:item.hide_render=False
for key in maps.KEYS:getattr(s.frelled_mapping,key.lower()).reverse=True
p=s.frelled_mapping.survey;p.survey_format='RGB';p.invert=True;p.reverse=True
s.frelled_mapping.product='SURVEY'
path=OUT/'Project/Animations/Display/colours.blend';path.parent.mkdir(parents=True,exist_ok=True)
saving.save_project(filepath=str(path));bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene
check('Reverse checkboxes persist',all(getattr(s.frelled_mapping,key.lower()).reverse for key in maps.KEYS))
check('Survey settings and negative shaders persist',s.frelled_mapping.survey.invert and s.frelled_mapping.survey.reverse and
      all(o.data.materials[0].node_tree.nodes['Invert'].inputs['Fac'].default_value==1 for o in surveys.objects(s)))
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
print('STAGE29_COLOUR_CHECKS',len(checks))
