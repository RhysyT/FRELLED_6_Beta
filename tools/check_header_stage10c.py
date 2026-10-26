"""Bounded header-editing checks. All writes stay in a new evidence directory."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, python_executable as check_python, save_project as check_save
from pathlib import Path
import hashlib
import json
import sys
import types
import subprocess
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('stage10c/header-2026-10-13')/datetime.now().strftime('%H%M%S-%f')
OUT.mkdir(parents=True)
sys.path.insert(0, str(ROOT/'FRELLED 6'))
try:
    import bpy
except ImportError:
    bpy = None
    package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'FRELLED 6/viewer')]
    sys.modules['viewer'] = package

from astropy.io import fits
import numpy as np
from viewer import fits_headers as h, coordinates, maps_science, spectrum_science

checks = []
def check(value, name):
    assert value, name
    checks.append(name)

def fails(call, name):
    try: call()
    except (ValueError, FileExistsError): check(True, name)
    else: raise AssertionError(name)

data = np.arange(5*4*6, dtype=np.int16).reshape(5,4,6)
header = fits.Header()
for key, value in dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='FREQ',
                       CRPIX1=3., CRPIX2=2., CRPIX3=1., CRVAL1=23., CRVAL2=31., CRVAL3=1.42e9,
                       CDELT1=-.01, CDELT2=.01, CDELT3=1.e4, CUNIT1='deg', CUNIT2='deg', CUNIT3='Hz',
                       BUNIT='Data Value', RESTFRQ=1.42040575e9, BMAJ=.02, BMIN=.02).items():
    header[key] = value
header.add_history('first history'); header.add_history('second history')
header.add_comment('test comment')
path = OUT/'source.fits'
fits.HDUList([fits.PrimaryHDU(data, header), fits.ImageHDU(np.arange(6), name='EXTRA')]).writeto(path, checksum=True)
before = path.read_bytes(); base = h.original(path)
edited = fits.Header.fromstring(base['header']); edited['BUNIT'] = ('Jy/beam', 'corrected units')
edited['CRVAL1'] = 24.
edited['NEWKEY'] = (42, 'new integer')
record = h.edited_record(base, edited)
h.provider = lambda name: record if name == str(path) else None
with h.open_analysis(path, memmap=True) as hdus:
    check(hdus[0].header['BUNIT'] == 'Jy/beam', 'overlay units')
    check(np.array_equal(hdus[0].data, data), 'overlay unchanged data')
    check(np.array_equal(hdus[1].data, np.arange(6)), 'overlay extension preservation')
    check(list(hdus[0].header['HISTORY']) == ['first history', 'second history'], 'duplicate commentary preserved')
check(coordinates.read_header(path)[0]['CRVAL1'] == 24., 'coordinate overlay')
check(coordinates.read_header(path, use_edits=False)[0]['CRVAL1'] == 23., 'display bypass')
model = coordinates.build_model(path)
check(model['header_token'] == record['header'], 'axes cache token')
product = maps_science.extract(path, [[.5,.5,0],[5.5,3.5,4]], 'PEAK')
check(product['units'] == 'Jy/beam', 'map units overlay')
check(np.array_equal(product['data'], data.max(axis=0)), 'map values retained')
from viewer import renzogram_science, isosurface_science, fits_operations
bounds=[[.5,.5,0],[5.5,3.5,4]]
contours=renzogram_science.extract(path,bounds,'NORMALISED',.5,lambda counts:None)
check(contours['units']=='Jy/beam' and contours['vertices']>0,'renzogram header overlay')
props=types.SimpleNamespace(scaling='NORMALISED',minimum=.5,maximum=.5,spacing='ADD',step=.1)
surface=isosurface_science.extract(path,bounds,props,lambda counts:None)
check(surface['units']=='Jy/beam' and surface['vertices']>0,'isosurface header overlay')
cubelets=OUT/'cubelets';cubelets.mkdir()
exports=fits_operations.make_fits(path,[dict(name='Test region',bounds=bounds)],cubelets)
check(not exports['failed'] and fits.getheader(exports['completed'][0])['BUNIT']=='Jy/beam','Make FITS uses edited header')
region=dict(name='Test mask',shape='CUBOID',centre=[3,2,2],basis=np.diag([2,2,2]).tolist())
masked=OUT/'masked.fits';fits_operations.mask_fits(path,[region],masked)
check(fits.getheader(masked)['BUNIT']=='Jy/beam' and np.isnan(fits.getdata(masked)).any(),'Mask FITS uses edited header')
result = spectrum_science.extract_spectrum(dict(source=str(path), position=(2,1), widths=(1,1), weighting='average', measure=False))
check(result.metadata['intensity_unit'] == 'Jy/beam', 'spectrum units overlay')
saved_provider=h.provider;h.provider=None
result=spectrum_science.extract_spectrum(dict(source=str(path),header_override=record,position=(2,1),widths=(1,1),weighting='average',measure=False))
check(result.metadata['intensity_unit']=='Jy/beam','spectrum serialized snapshot')
check(h.current(path) is None,'spectrum snapshot scope restored')
h.provider=saved_provider
check(path.read_bytes() == before, 'analysis never writes original')
out = OUT/'modified.fits'; h.save(path, out, record)
with fits.open(out) as hdus:
    check(hdus[0].header['BUNIT'] == 'Jy/beam' and hdus[0].header['NEWKEY'] == 42, 'saved values')
    check('CHECKSUM' not in hdus[0].header, 'stale checksum removed')
    check(hdus[1].verify_checksum() == 1, 'other HDU checksum retained')
    check(np.array_equal(hdus[0].data,data), 'saved data preserved')
check(out.read_bytes()[len(record['header']):] == before[base['stop']:], 'payload and all extensions byte exact')
fails(lambda: h.save(path,out,record), 'exclusive new filename')
large = edited.copy()
for i in range(100): large['TEST'+str(i)] = 'long header growth'
large_record=h.edited_record(base,large)
h.save(path, OUT/'grown.fits',large_record)
with fits.open(OUT/'grown.fits') as hdus:
    check(np.array_equal(hdus[0].data,data) and np.array_equal(hdus[1].data,np.arange(6)), 'header block growth offsets')
bad = edited.copy(); bad['NAXIS1'] = 7; bad['NAXIS'] = 4; bad['NAXIS4'] = 1
check(h.protected_changes(edited,bad) == ['NAXIS','NAXIS1','NAXIS4'], 'protected keyword detection')
bad_record=h.edited_record(base,bad)
h.save(path,OUT/'deliberately-invalid.fits',bad_record)
raw= fits.Header.fromfile(OUT/'deliberately-invalid.fits')
check(raw['NAXIS1']==7 and raw['NAXIS']==4, 'incorrect dimensions survive saving')
check((OUT/'deliberately-invalid.fits').read_bytes()[len(bad_record['header']):] == before[base['stop']:], 'invalid header retains raw payload')
scaled = edited.copy(); scaled['BSCALE']=2; scaled['BZERO']=10
record=h.edited_record(base,scaled)
with h.open_analysis(path) as hdus:
    check(np.array_equal(hdus[0].data,data*2+10), 'scaling edits affect physical values')
record=h.edited_record(base,edited)
h.save(path,OUT/'compressed.fits.gz',record)
gzbase=h.original(OUT/'compressed.fits.gz')
gzhdr=fits.Header.fromstring(gzbase['header']); gzhdr['BUNIT']='K'
gzrecord=h.edited_record(gzbase,gzhdr)
h.save(OUT/'compressed.fits.gz',OUT/'decompressed.fits',gzrecord)
with fits.open(OUT/'decompressed.fits') as hdus:
    check(hdus[0].header['BUNIT']=='K' and np.array_equal(hdus[0].data,data), 'gzip header editing')
for key,value,expected in [('FOO','42',42),('FOO','1.2D3',1200.),('FOO','T',True),
                           ('FOO',"'123'",'123'),('FOO',"'O''Brien'","O'Brien"),('FOO','Jy/beam','Jy/beam'),
                           ('FOO','(1.0, 2.0)',complex(1,2))]:
    check(h.make_card(key,value,'a comment').value == expected, 'typed value '+value)
fails(lambda: h.make_card('FOO',"'unclosed",''), 'invalid quoted input rejected')
fails(lambda: h.make_card('END','',''), 'terminator editing rejected')
fails(lambda: h.make_card('HISTORY','x','y'), 'commentary comments rejected without data loss')
ext=OUT/'extension.fits'
fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(data,header),fits.ImageHDU(np.arange(4))]).writeto(ext)
extbase=h.original(ext); exth=fits.Header.fromstring(extbase['header']);exth['BUNIT']='K'
extrec=h.edited_record(extbase,exth)
h.save(ext,OUT/'extension-modified.fits',extrec)
with fits.open(OUT/'extension-modified.fits') as hdus:
    check(extbase['hdu']==1 and hdus[1].header['BUNIT']=='K', 'image extension selected')
    check(np.array_equal(hdus[2].data,np.arange(4)), 'trailing extension retained')
overwrite=OUT/'overwrite.fits'; overwrite.write_bytes(before)
obase=h.original(overwrite); oheader=fits.Header.fromstring(obase['header']); oheader['BUNIT']='K'
h.save(overwrite,overwrite,h.edited_record(obase,oheader),overwrite=True)
check(fits.getheader(overwrite)['BUNIT']=='K','atomic source replacement')
stale=dict(record,identity=[str(path),0,0])
h.provider=lambda name:stale
fails(lambda: h.current(path),'stale override fails explicitly')
h.provider=None
check(coordinates.read_header(path)[0]['BUNIT']=='Data Value','revert original header')
check(hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(before).digest(),'source digest unchanged')
payload=dict(source=str(path),header_override=record,position=[2,1],widths=[1,1],weighting='average',measure=False)
(OUT/'worker-request.json').write_text(json.dumps(payload))
worker=subprocess.run([str(check_python()),
                      str(ROOT/'FRELLED 6/viewer/spectrum_worker.py'),'--request',str(OUT/'worker-request.json'),
                      '--output',str(OUT/'worker-output')],capture_output=True,text=True)
(OUT/'worker.log').write_text(worker.stdout+worker.stderr)
check(worker.returncode==0,'separate spectrum worker completes')
check(json.loads((OUT/'worker-output/metadata.json').read_text())['intensity_unit']=='Jy/beam','separate worker uses accepted units')

tiled=OUT/'tiled.fits'
fits.HDUList([fits.PrimaryHDU(),fits.CompImageHDU(data,header)]).writeto(tiled)
tbase=h.original(tiled); th=fits.Header.fromstring(tbase['header']); th['BUNIT']='K'
trec=h.edited_record(tbase,th)
h.provider=lambda name:trec if name==str(tiled) else None
with h.open_analysis(tiled) as hdus:
    check(hdus[1].header['BUNIT']=='K' and np.array_equal(hdus[1].data,data),'tiled image overlay')
h.save(tiled,OUT/'tiled-modified.fits',trec)
with fits.open(OUT/'tiled-modified.fits') as hdus:
    check(hdus[1].header['BUNIT']=='K' and np.array_equal(hdus[1].data,data),'tiled image saved metadata')
th['ZNAXIS1']=7
h.save(tiled,OUT/'tiled-invalid.fits',h.edited_record(tbase,th))
with fits.open(OUT/'tiled-invalid.fits',disable_image_compression=True) as hdus:
    check(hdus[1].header['ZNAXIS1']==7,'tiled dimensions saved exactly')
h.provider=None

if bpy:
    import viewer
    viewer.register();check_setup_project()
    from viewer import header_editor as ui, analysis, navigation
    scene=bpy.context.scene
    scene['frelled_viewer']=True
    scene.frelled_analysis.filepath=str(path)
    p=bpy.context.screen.frelled_header_editor
    p.base=json.dumps(base);ui.populate(p,base)
    check(ui.draft(p).tostring()==base['header'],'UI lossless untouched draft')
    row=next(r for r in p.rows if r.keyword=='BUNIT');row.value="'K'"
    check(ui.draft(p)['BUNIT']=='K','UI edited value')
    new=p.rows.add();new.keyword='ADDED';new.value='13';new.comment='test'
    check(ui.draft(p)['ADDED']==13,'UI new keyword')
    oldnav=navigation.source(scene)
    scene.frelled_analysis.rest_frequency='1400 MHz'
    ui.store(scene,str(path),record)
    check(scene.frelled_analysis.rest_frequency=='1400 MHz','unit edit preserves manual rest frequency')
    check(h.current(path)==record,'scene override provider')
    check(navigation.source(scene) is not oldnav,'navigation cache invalidation')
    check(navigation.source(scene).header['BUNIT']=='Jy/beam','navigation new header')
    second=bpy.data.scenes.new('Other scene')
    with bpy.context.temp_override(scene=second):
        check(h.current(path) is None,'scene isolation')
    ui.store(scene,str(path),None)
    check(h.current(path) is None,'UI revert accepted edits')
    check(analysis.FRELLED_PT_analysis_coordinates.bl_label=='Coordinate configuration','renamed panel')
    ui.store(scene,str(path),record)
    check_save(filepath=str(OUT/'saved-overlay.blend'))
    ui.store(scene,str(path),None)
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'saved-overlay.blend'),use_scripts=False,load_ui=False)
    check(h.current(path)==record,'accepted header survives blend reopen')
    viewer.unregister();viewer.register();viewer.unregister()
    check(h.provider is None,'registration cleanup')

(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
(OUT.parent/'latest-run.txt').write_text(str(OUT))
print(f'PASS: {len(checks)} header assertions. Evidence: {OUT}')
