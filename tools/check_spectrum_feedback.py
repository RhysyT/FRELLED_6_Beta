"""Native properties, WCS transfers, fitted positions and unlocked preview."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch
import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import modes, operations, project_folder, regions, spectrum_ui as ui
from viewer.spectrum_controls import build_request
from viewer.spectrum_coordinates import CubeTransform

OUT = Path(os.environ['FRELLED_FEEDBACK_OUT'])
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
viewer.register()
scene = bpy.context.scene
checks = {}


def check(name, condition):
    assert condition, name
    checks[name] = True


def close(name, actual, expected, atol=1e-4):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=atol, err_msg=name)
    checks[name] = True


try:
    header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
        CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=7., CRPIX2=7., CRPIX3=1.,
        CRVAL1=30., CRVAL2=20., CRVAL3=0., CDELT1=-.01, CDELT2=.01, CDELT3=10000.,
        RESTFRQ=1420405750., BMAJ=.03, BMIN=.03, BUNIT='Jy/beam'))
    z, y, x = np.indices((201, 13, 13))
    data = (np.exp(-.5*((z-125)/5)**2)*np.exp(-.5*(((x-6)/1.4)**2+((y-6)/1.4)**2))).astype('float32')
    full, crop = OUT/'full.fits', OUT/'crop.fits'
    fits.writeto(full, data, header)
    cut = header.copy(); cut['CRPIX3'] -= 100
    fits.writeto(crop, data[100:151], cut)
    transform = CubeTransform(crop, full, '1420.40575 MHz')
    close('cropped channel maps to full channel', transform.pixels([[6,6,25]]), [[6,6,125]])
    close('inverse transfer', CubeTransform(full,crop,'1420.40575 MHz').pixels([[6,6,125]]), [[6,6,25]])
    for name, changed, cube, expected in [
            ('descending', dict(CRVAL3=2000000., CDELT3=-10000.), data[::-1], [6,6,75]),
            ('spatial', dict(CRPIX1=10., CDELT2=.02), data, [9,6,125])]:
        h = header.copy(); h.update(changed); path = OUT/(name+'.fits'); fits.writeto(path,cube,h)
        close(name+' WCS transfer', CubeTransform(crop,path,'1420.40575 MHz').pixels([[6,6,25]]), [expected])
    h = WCS(header); h.wcs.sptr('FREQ-???'); h.wcs.set()
    frequency = OUT/'frequency.fits'; fits.writeto(frequency,data,h.to_header())
    close('radio-to-frequency transfer', CubeTransform(crop,frequency,'1420.40575 MHz').pixels([[6,6,25]]), [[6,6,125]])
    h = header.copy(); h['CTYPE4']='STOKES'; h['CRPIX4']=1.; h['CRVAL4']=1.; h['CDELT4']=1.
    singleton = OUT/'singleton.fits'; fits.writeto(singleton,data[None],h)
    close('singleton WCS axis transfer', CubeTransform(crop,singleton,'1420.40575 MHz').pixels([[6,6,25]]), [[6,6,125]])
    invalid = OUT/'no-wcs.fits'; fits.writeto(invalid,data)
    try: CubeTransform(crop,invalid,'1420.40575 MHz')
    except ValueError: check('missing WCS rejected', True)
    else: raise AssertionError('Missing WCS accepted')
    project_folder.set_directory(scene, str(OUT/'project'), adopt=False)
    scene.frelled_analysis.filepath = str(crop)
    p = scene.frelled_spectrum
    check('Analysis selection copies to spectra', p.filepath == str(crop))
    check('independent file chooser executes', bpy.ops.frelled.spectrum_file(filepath=str(full)) == {'FINISHED'})
    check('spectral chooser preserves Analysis', scene.frelled_analysis.filepath == str(crop))
    check('spectral chooser preserves Display', not scene.frelled.filepath)
    check('project records spectral input', 'Spectral analysis' in project_folder.sources(scene)[str(full)])
    scene.frelled_analysis.filepath = str(crop)
    check('later Analysis selection replaces override', p.filepath == str(crop))
    p.filepath = str(full)
    for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
    target = regions.create(bpy.context,'Target_001','CUBOID',(6.5,25,6.5),np.diag([9,20,9]))
    target.select_set(True); bpy.context.view_layer.objects.active=target
    p.weighting='average'; p.baseline_selection='NONE'; p.mask_auto=False
    payload = ui.snapshot(bpy.context,'quick')
    request, _ = build_request(payload, payload['targets'][0])
    close('automatic xrange centred on source world velocity', request['spectral_range'], [-750,3250], .001)
    close('automatic profile in full-cube world coordinates', request['profile'], [1150,1350], .001)
    close('sky position transferred', request['position'], [6,6])
    check('automatic width retains footprint', request['widths'] == [9,9])
    other=regions.create(bpy.context,'Other_002','CUBOID',(6.5,5,6.5),np.diag([9,4,9]))
    other.select_set(False); target.select_set(True); bpy.context.view_layer.objects.active=target
    p.mask_auto=True
    payload=ui.snapshot(bpy.context,'quick'); request,adapter=build_request(payload,payload['targets'][0])
    close('automatic mask transferred to full-cube world coordinates',request['masks'][0],[1030,1070],.001)
    check('automatic mask retains region identity',adapter['automatic_mask_regions']==['Other_002'])
    whole=regions.create(bpy.context,'WholeCube_003','WHOLE_CUBE',(6.5,25,6.5),np.diag([13,51,13]))
    whole.name='RenamedFullRegion'
    whole.select_set(False); target.select_set(True); bpy.context.view_layer.objects.active=target
    payload=ui.snapshot(bpy.context,'quick'); request,adapter=build_request(payload,payload['targets'][0])
    check('unselected Whole Cube omitted from mask snapshot',all(r['id']!=whole.get('frelled_spectrum_id') for r in payload['all_regions']))
    check('Whole Cube does not replace ordinary masks',adapter['automatic_mask_regions']==['Other_002'])
    whole.select_set(True)
    payload=ui.snapshot(bpy.context,'quick')
    target_record=next(r for r in payload['targets'] if r['id']==target['frelled_spectrum_id'])
    whole_record=next(r for r in payload['targets'] if r['id']==whole['frelled_spectrum_id'])
    request,adapter=build_request(payload,target_record)
    check('selected Whole Cube remains an analysis target',whole_record['shape']=='WHOLE_CUBE')
    check('selected Whole Cube also ignored as mask',adapter['automatic_mask_regions']==['Other_002'])
    whole.select_set(False)
    with patch('webbrowser.open') as browser:
        check('Manual operator opens reference manual',bpy.ops.frelled.spectrum_manual()=={'FINISHED'})
        check('Manual operator retains existing URL',browser.call_args.args[0]=='https://www.atnf.csiro.au/computing/software/miriad/userguide/')
    check('Manual tooltip matches requested wording',bpy.ops.frelled.spectrum_manual.get_rna_type().description=='Open the MIRIAD/mbspect reference manual in a web browser.')
    p.mask_auto=False
    # Different spatial sampling changes automatic widths, but not explicit widths.
    p.filepath=str(OUT/'spatial.fits')
    payload=ui.snapshot(bpy.context,'quick'); request,_=build_request(payload,payload['targets'][0])
    check('automatic width follows spectral-cube sampling',request['widths']==[9,3])
    p.filepath=str(full)
    p.width=5
    payload=ui.snapshot(bpy.context,'quick'); request,_=build_request(payload,payload['targets'][0])
    check('explicit width in spectral pixels', request['widths']==[5,5])
    p.x_auto=False; p.symmetric=True; p.x_half=100
    payload=ui.snapshot(bpy.context,'quick'); request,_=build_request(payload,payload['targets'][0])
    close('symmetric xrange centred on source',request['spectral_range'],[1150,1350],.001)
    p.symmetric=False; p.x_min=1000; p.x_max=1500; p.profile_auto=False; p.profile_min=1200; p.profile_max=1300
    payload=ui.snapshot(bpy.context,'quick'); request,_=build_request(payload,payload['targets'][0])
    check('manual ranges retain world limits',request['spectral_range']==[1000,1500] and request['profile']==[1200,1300])
    # A full Analysis cube must not redefine a loaded cropped display's channels.
    scene.frelled_analysis.filepath=str(full)
    scene['frelled_dataset']='feedback'; modes._manifests['feedback']=dict(source=str(crop),shape=[51,13,13])
    p.x_auto=True; p.profile_auto=True
    payload=ui.snapshot(bpy.context,'quick'); request,_=build_request(payload,payload['targets'][0])
    close('full Analysis still uses displayed source position',request['spectral_range'],[-750,3250],.001)
    del scene['frelled_dataset']; modes.forget('feedback'); scene.frelled_analysis.filepath=str(crop); p.filepath=str(full)
    check('Range tooltip explains second press','Press again to manually specify the exact range.' in p.bl_rna.properties['symmetric'].description)
    # Exercise the result-position operator with a deliberately exact fit record.
    record=dict(status='complete',id=target['frelled_spectrum_id'],request=request,
        source_size=payload['source_size'],source_mtime_ns=payload['source_mtime_ns'],coordinate_reference=payload['coordinate_reference'],
        position_fit=dict(accepted=True,attempted_position_zero_based=[6,6]),
        measurements=dict(widths=dict(maximised={'50':dict(available=True,centre=1250.)})))
    item=p.results.add(); item.name=target.name; item.status='complete'; item.details=json.dumps(record)
    check('fitted cursor operator succeeds',bpy.ops.frelled.spectrum_position()=={'FINISHED'})
    close('fitted cursor uses displayed channel',scene.cursor.location,[6.5,25,6.5],.001)
    check('fitted region operator succeeds',bpy.ops.frelled.spectrum_position(move_region=True)=={'FINISHED'})
    close('fitted region uses displayed channel',target.location,[6.5,25,6.5],.001)
    # Keep only this panel open so that its new file field can be inspected.
    for name in dir(bpy.types):
        cls=getattr(bpy.types,name)
        if isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and name.startswith('FRELLED_PT') and getattr(cls,'bl_category','')=='FITS Analysis' and cls.is_registered:
            bpy.utils.unregister_class(cls)
    cls=ui.FRELLED_PT_spectra; cls.bl_options=set(); cls.bl_idname='FRELLED_PT_spectra_feedback'; bpy.utils.register_class(cls)
    original_command=ui.runtime_locations.worker_command
    def command(script,*args,**kwargs):
        return original_command(REPO/'tools/check_spectrum_feedback_plot.py',*args,**kwargs)
    ui.runtime_locations.worker_command=command
    p.plot_mode='graphical'; p.width=5
    ui.start(bpy.context,'quick')
    check('extracting job keeps busy state',operations.busy() and ui.busy())
    deadline=time.monotonic()+70
except Exception:
    (OUT/'error.txt').write_text(traceback.format_exc()); raise


def tick():
    try:
        assert time.monotonic()<deadline,'Preview timeout'
        assert ui.active is not None, 'Spectral worker exited before preview'
        if not (OUT/'plot-visible.txt').exists(): return .25
        ui.poll_job()
        check('plot process remains alive',ui.active is not None and ui.active['process'].poll() is None)
        check('preview releases FRELLED busy state',not operations.busy() and not ui.busy())
        check('completed spectral result available',p.results[0].status=='complete')
        result=json.loads(p.results[0].details)
        close('worker retains correct world xrange',result['request']['spectral_range'],[-750,3250],.001)
        scene.frelled_navigation.spectral=1250
        check('other Analysis controls remain editable',scene.frelled_navigation.spectral==1250)
        window=bpy.context.window_manager.windows[0]
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        area.spaces.active.show_region_ui=True
        next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
        with bpy.context.temp_override(window=window,area=area):
            bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
            bpy.ops.screen.screenshot(filepath=str(OUT/'blender-preview.png'))
        ui.cancel()
        check('close preview releases process ownership',ui.active is None)
        # The normal project save path must retain the independent source.
        from viewer.saving import save_project
        saved=OUT/'project/feedback.blend'
        save_project(str(saved))
        bpy.ops.wm.open_mainfile(filepath=str(saved))
        check('independent spectral source survives save/reopen',bpy.context.scene.frelled_spectrum.filepath==str(full) and bpy.context.scene.frelled_analysis.filepath==str(crop))
        (OUT/'checks.json').write_text(json.dumps(checks,indent=2))
        bpy.ops.wm.quit_blender(); return None
    except Exception:
        ui.cancel(); (OUT/'error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender(); return None


bpy.app.timers.register(tick,first_interval=.5)
