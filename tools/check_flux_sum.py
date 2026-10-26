"""Numerical and Blender checks for Sum flux. All outputs use a new run folder."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save, input_fits as check_input
from pathlib import Path
import json
import math
import sys
from datetime import datetime

import bpy
import bmesh
import numpy as np
from astropy.io import fits
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('flux-sum')/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
OUT.mkdir(parents=True)
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import flux_sum as flux, flux_sum_science as science, regions, mapping, region_history, fits_headers

checks = []
def check(value, name):
    assert value, name
    checks.append(name)
def close(value, expected, name): check(np.isclose(value, expected, rtol=1e-9, atol=1e-10), name)
def fails(call, name):
    try: call()
    except ValueError: check(True, name)
    else: raise AssertionError(name)

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
from viewer import project_folder
project_folder.set_directory(bpy.context.scene,str(OUT),adopt=False)
scene.frelled.spectral_stretch = 2.5
data = np.arange(5*4*6, dtype=np.float64).reshape(5,4,6)-40
data[0,0,0] = np.nan
data[1,0,0] = np.inf
header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
    CRPIX1=3., CRPIX2=2., CRPIX3=1., CRVAL1=23., CRVAL2=31., CRVAL3=20000.,
    CDELT1=-.01, CDELT2=.02, CDELT3=-2000., CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s',
    BUNIT='Jy/beam', RESTFRQ=1.42040575e9, BMAJ=.04, BMIN=.02))
path = OUT/'source.fits'
fits.PrimaryHDU(data, header).writeto(path)
scene.frelled_analysis.filepath = str(path)
bounds = [[.5,.5,0],[5.5,3.5,4]]
expected = float(data[np.isfinite(data)].sum())
beam_pixels = math.pi*.04*.02/(4*math.log(2)*.01*.02)
r = science.extract(path, bounds)
close(r['raw_sum'], expected, 'signed raw sum skips NaN and infinity')
close(r['spectral_integral'], expected*2, 'negative m/s increment becomes positive km/s width')
close(r['gaussian_integral'], expected*2/beam_pixels, 'elliptical beam and rectangular pixels')
close(r['tophat_integral'], expected*2/(math.pi), 'legacy top-hat correction')
check(r['voxel_count']==120 and r['finite_voxels']==118, 'finite and geometric counts')
check(r['normalised_unit']=='Jy km / s', 'beam removed from corrected unit')
check(science.extract(path, bounds, convention='PIXELS')['beam'] is not None, 'pixel spectral mode retains beam correction')
indices=np.array([(x,y,z) for z in range(5) for y in range(4) for x in range(6)])
close(science.extract(path, indices=indices)['gaussian_integral'],r['gaussian_integral'],'point selection agrees with cuboid')
limited=science.extract(path,[[-500,-500,-500],[1.5,1.5,1]])
check(limited['voxel_count']==8,'bounds clipped to cube with inclusive centres')
fails(lambda:science.extract(path,[[800,800,800],[810,810,810]]),'no overlapping voxels rejected')
unique, edits = science.cloud_indices([[0,0,0],[.1,.1,.1],[-1,0,0],[6,0,0],[np.nan,0,0],[1.1,1,1]],data.shape)
check(len(unique)==2 and edits['skipped_vertices']==3 and edits['duplicate_vertices']==1,'duplicate/outside/nonfinite cloud coordinates')

def fixture(name, changes=None, singleton=False, compressed=False):
    h=header.copy()
    for key,value in (changes or {}).items():
        if value is None: del h[key]
        else: h[key]=value
    p=OUT/(name+'.fits')
    d=data[None] if singleton else data
    if compressed: fits.HDUList([fits.PrimaryHDU(),fits.CompImageHDU(data=d,header=h)]).writeto(p)
    else: fits.PrimaryHDU(d,h).writeto(p)
    return p

for changes in ({'BMAJ':None},{'BMIN':0},{'BMAJ':-1},{'BMIN':'bad'}):
    rr=science.extract(fixture('badbeam'+str(len(checks)),changes),bounds)
    check(rr['gaussian_integral'] is None and rr['warnings'],'invalid beam never substitutes a default')
for name,changes in [('kelvin',{'BUNIT':'K'}),('unknown',{'BUNIT':'Data Value'}),('mjy',{'BUNIT':'mJy/beam'}),('upper',{'BUNIT':'JY/BEAM'})]:
    rr=science.extract(fixture(name,changes),bounds)
    close(rr['gaussian_integral'],r['gaussian_integral'],name+' numerical beam correction')
    check('beam' not in rr['normalised_unit'],name+' corrected unit')
rr=science.extract(fixture('jy',{'BUNIT':'Jy'}),bounds)
check(rr['total_flux']==expected*2 and rr['gaussian_integral'] is None,'per-pixel Jy avoids double correction')
rr=science.extract(fixture('jypixel',{'BUNIT':'Jy/pix'}),bounds)
check(rr['total_flux']==expected*2,'explicit per-pixel Jy')
rr=science.extract(fixture('kms',{'CUNIT3':'km/s','CDELT3':-2.,'CRVAL3':20.}),bounds)
close(rr['spectral_integral'],expected*2,'declared km/s stays km/s')
freq=fixture('frequency',{'CTYPE3':'FREQ','CUNIT3':'Hz','CDELT3':10000.,'CRVAL3':1.42e9})
rr=science.extract(freq,bounds,convention='VELO')
close(rr['spectral_integral'],expected*299792.458*10000/1.42040575e9,'radio conversion of frequency widths')
rr=science.extract(freq,bounds,convention='FELO')
expected_optical=0.
for z in range(5):
    channel=data[z];channel=channel[np.isfinite(channel)]
    width=299792.458*1.42040575e9*abs(1/(1.42e9+(z+.5)*10000)-1/(1.42e9+(z-.5)*10000))
    expected_optical+=float(channel.sum())*width
close(rr['spectral_integral'],expected_optical,'nonlinear optical channel-edge widths')
variable=OUT/'variable-beam.fits'
fits.HDUList([fits.PrimaryHDU(data,header),fits.BinTableHDU.from_columns([
    fits.Column(name='BMAJ',format='E',array=np.ones(5)*.04),
    fits.Column(name='BMIN',format='E',array=np.ones(5)*.02)],name='BEAMS')]).writeto(variable)
check(science.extract(variable,bounds)['gaussian_integral'] is None,'per-channel beam table never treated as constant')
empty=OUT/'nonfinite.fits';fits.PrimaryHDU(np.full(data.shape,np.nan),header).writeto(empty)
fails(lambda:science.extract(empty,bounds),'all nonfinite cube rejected')
rr=science.extract(fixture('cd',{'CDELT1':None,'CDELT2':None,'CD1_1':-.01,'CD1_2':.005,'CD2_1':.003,'CD2_2':.02,'CD3_3':-2000.}),bounds)
close(rr['beam']['pixel_area_deg2'],.000215,'CD matrix determinant supports skew')
for p in (fixture('singleton',singleton=True),fixture('tiled',compressed=True)):
    close(science.extract(p,bounds)['raw_sum'],expected,p.stem+' cube reading')
base=fits_headers.original(path)
h=fits.Header.fromstring(base['header']);h['BMAJ']=.08;h['BUNIT']='mJy/beam'
record=fits_headers.edited_record(base,h)
old_provider=fits_headers.provider
fits_headers.provider=lambda value:record if value==str(path) else None
rr=science.extract(path,bounds)
close(rr['gaussian_integral'],r['gaussian_integral']/2,'accepted header changes beam normalisation')
check(rr['input_unit']=='mJy/beam','accepted header changes units')
fits_headers.provider=old_provider
check(fits.getheader(path)['BMAJ']==.04,'source FITS unchanged')

def select(*objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.hide_set(False);ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[-1]
owner=regions.create(bpy.context,'Flux_001','CUBOID',[3,5,2],np.diag([5,10,3]))
select(owner)
check(bpy.ops.frelled.mapping_placeholder(action='CUBES')=={'FINISHED'},'Cubes operator dispatched before current map product')
check(json.loads(owner['frelled_flux_result'])['voxel_count']==120,'world stretch and half-pixel spatial centres')
check(bpy.ops.frelled.mapping_placeholder(action='ARBITRARY')=={'FINISHED'},'Arbitrary operator')
cloud=flux.objects(scene)[0]
check(len(cloud.data.vertices)==120 and not len(cloud.data.polygons),'editable vertex-only cloud')
close(json.loads(cloud['frelled_flux_result'])['raw_sum'],expected,'closed cuboid geometry agrees including surface centres')
check(bpy.context.selected_objects==[owner],'selection preserved')
check(any(key=='VOXELS' for key,_,_ in mapping.visibility_products(bpy.context)),'voxel visibility button registered')
flux.action(bpy.context,'VISIBILITY');check(cloud.hide_get(),'voxel map hidden')
flux.action(bpy.context,'VISIBILITY');check(not cloud.hide_get(),'voxel map revealed')
flux.action(bpy.context,'SELECT');check(cloud.select_get() and bpy.context.object==cloud,'voxel map selection control')
select(cloud)
original_world=regions.vertices(cloud.data).copy()
scene.frelled.spectral_stretch=4
updated=regions.vertices(cloud.data)
check(np.allclose(updated[:,1],original_world[:,1]*4/2.5),'stretch follows existing cloud')
check(bpy.ops.frelled.mapping_placeholder(action='RECALCULATE')=={'FINISHED'},'recalculate directly selected cloud')
close(json.loads(cloud['frelled_flux_result'])['raw_sum'],expected,'recalculation invariant under stretch')
scene.frelled.spectral_stretch=0
check(np.allclose(regions.vertices(cloud.data)[:,1],0),'cloud flattening')
scene.frelled.spectral_stretch=4
check(np.allclose(regions.vertices(cloud.data),updated),'cloud restoration from zero')

bm=bmesh.new();bm.from_mesh(cloud.data);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[-1]],context='VERTS');bm.to_mesh(cloud.data);bm.free()
cloud.data.update()
flux.calculate(bpy.context,'RECALCULATE')
close(json.loads(cloud['frelled_flux_result'])['raw_sum'],expected-data[-1,-1,-1],'manually deleted vertex affects sum')
from viewer import header_editor
header_editor.store(scene,str(path),record)
flux.calculate(bpy.context,'RECALCULATE')
close(json.loads(cloud['frelled_flux_result'])['gaussian_integral'],(expected-data[-1,-1,-1])*2/beam_pixels/2,'Recalculate operator uses accepted header beam')
header_editor.store(scene,str(path),None)
bm=bmesh.new();bm.from_mesh(cloud.data);bm.verts.ensure_lookup_table()
bm.verts.new(bm.verts[5].co);bm.verts.new((1000,1000,1000))
bm.to_mesh(cloud.data);bm.free();cloud.data.update()
flux.calculate(bpy.context,'RECALCULATE')
rr=json.loads(cloud['frelled_flux_result'])
check(rr['cloud_edits']['skipped_vertices']==1 and rr['cloud_edits']['duplicate_vertices']==1,'Recalculate reports manual duplicate and outside vertices')
close(rr['raw_sum'],expected-data[-1,-1,-1],'manual duplicate cannot inflate flux')
cloud.location.x=1000
bpy.context.view_layer.update()
fails(lambda:flux.calculate(bpy.context,'RECALCULATE'),'moved cloud outside cube rejected')
cloud.location.x=0
bpy.context.view_layer.update()

# Rotation and a genuinely non-cuboid closed tetrahedron.
points=np.array([[.5,.5,0],[4.5,.5,0],[.5,3.5,0],[.5,.5,4]])
faces=[(0,2,1),(0,1,3),(0,3,2),(1,2,3)]
vi,_,opened=flux.voxel_indices(points,faces,data.shape)
expected_vi=np.array([(x,y,z) for z in range(5) for y in range(4) for x in range(5) if x/4+y/3+z/4<=1+1e-6])
check(set(map(tuple,vi))==set(map(tuple,expected_vi)) and not opened,'tetrahedron analytical volume')
large_vi,_,_=flux.voxel_indices(points+1000,faces,[1100,1100,1100])
check(set(map(tuple,large_vi-1000))==set(map(tuple,expected_vi)),'large pixel indices advance BVH rays without duplicate face hits')
pts,faces=flux.evaluated(bpy.context,owner)
pts=(pts-np.array([3,2,2]))*1.1+np.array([3,2,2])
vi,_,opened=flux.voxel_indices(pts,faces[:-1],data.shape)
check(opened and len(vi)==120,'one open cuboid face tolerated by majority rays')
owner.rotation_euler.z=.4;bpy.context.view_layer.update()
select(owner)
flux.calculate(bpy.context,'CUBES');box_count=json.loads(owner['frelled_flux_result'])['voxel_count']
flux.calculate(bpy.context,'ARBITRARY');cloud=flux.objects(scene)[0]
check(len(cloud.data.vertices)<box_count,'rotated region differs from bounding box')
old_cloud=cloud
modifier=owner.modifiers.new('Evaluation','SUBSURF');modifier.levels=1
flux.calculate(bpy.context,'ARBITRARY')
check(len(flux.objects(scene))==1 and flux.objects(scene)[0]!=old_cloud,'evaluated modifiers and replacement lifecycle')
owner.modifiers.remove(modifier)
secondary=regions.create(bpy.context,'Flux_002','CUBOID',[1000,1000,1000],np.diag([3,4,3]))
cloud=flux.objects(scene)[0]
previous=owner['frelled_flux_result']
select(owner,secondary)
fails(lambda:flux.calculate(bpy.context,'ARBITRARY'),'multi-region generation failure')
check(flux.objects(scene)==[cloud] and owner['frelled_flux_result']==previous,'failed batch preserves previous cloud and result')
secondary.location=(2,8,2);bpy.context.view_layer.update()
check(flux.calculate(bpy.context,'ARBITRARY')==2,'successful multi-region flux')
check(len(flux.objects(scene))==2,'separate point clouds for multiple regions')
regions.remove(secondary)
check(len(flux.objects(scene))==1,'secondary region deletion removes only its cloud')
fails(lambda:mapping.check_mesh_budget([1000001]),'point cloud vertex limit')
select(owner)
saved=OUT/'viewer.blend'
check_save(filepath=str(saved))
cloud_count=len(flux.objects(scene)[0].data.vertices)
bpy.ops.wm.open_mainfile(filepath=str(saved),use_scripts=False,load_ui=False)
scene=bpy.context.scene
check(len(flux.objects(scene)[0].data.vertices)==cloud_count,'cloud saved and reopened')
check(flux.objects(scene)[0].get('frelled_mapping_region') in regions.regions(scene),'saved owner pointer')
check(scene.objects['Flux_001'].get('frelled_flux_result') is not None,'saved result survives reopening')
histories=list((OUT/'Regions').glob('*_maps.json'))
check(histories and len(json.loads((OUT/'Regions/Flux_001_maps.json').read_text())['history'])==10,'region operation histories include sums')
owner=scene.objects['Flux_001'];regions.remove(owner)
check(not flux.objects(scene),'owner deletion cleans up voxel mesh')
viewer.unregister();viewer.register();viewer.unregister()
check(flux.changed not in bpy.app.handlers.depsgraph_update_post,'registration cleanup')

# Real supplied cubes: small direct NumPy reference sums, no files modified.
for filename in ('AGESM33_Smaller.fits','NGC2903_CO_21_p2_SN.fits'):
    p=check_input(filename)
    with fits.open(p,memmap=False) as hdus:
        shape=tuple(n for n in hdus[0].shape if n!=1)
        z,y,x=(n//2 for n in shape)
        ranges=iter((slice(z,z+4),slice(y,y+4),slice(x,x+4)))
        selection=tuple(0 if len(hdus[0].shape)>3 and n==1 else next(ranges) for n in hdus[0].shape)
        cube=hdus[0].section[selection]
        direct=float(cube[np.isfinite(cube)].sum(dtype=np.float64))
    box=[[x+.5,y+.5,z],[x+3.5,y+3.5,z+3]]
    rr=science.extract(p,box)
    close(rr['raw_sum'],direct,filename+' direct small-cube sum')
    check(rr['beam'] is not None,filename+' header beam available')
    (OUT/(p.stem+'-result.json')).write_text(json.dumps(rr,indent=2),encoding='utf8')
(OUT/'summary.json').write_text(json.dumps(dict(checks=checks,count=len(checks)),indent=2),encoding='utf8')
(check_work('flux-sum/latest-run.txt')).write_text(str(OUT),encoding='utf8')
print('FLUX CHECKS PASSED:',len(checks),'Evidence:',OUT)

