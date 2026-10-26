"""Numerical interpolation checks and real standalone CLI rendering in a disposable project."""
from copy import deepcopy
import json
import math
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from frelled_animation import client, recipe, standalone
out = (client.helper('work_paths').directory('s16-log') if os.environ.get('FRELLED_REGRESSION_RUN')
       else client.helper('work_paths').job('stage16-log-interpolation'))
print('OUTPUT: '+str(out),flush=True)
checks = []


def check(name, value):
    assert value, name
    checks.append(name)
    print('PASS: '+name,flush=True)


def close(a,b):
    return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-14)


try:
    check('Constant ratio gives exact endpoints', recipe.interpolate(.001,.1,0,True) == .001 and recipe.interpolate(.001,.1,1,True) == .1)
    values = [recipe.interpolate(.001,.1,i/9,True) for i in range(10)]
    check('Ten frames contain nine equal multiplicative intervals', all(close(b/a,100**(1/9)) for a,b in zip(values,values[1:])))
    check('Positive midpoint is the geometric mean', close(recipe.interpolate(.001,.1,.5,True),.01))
    check('Negative endpoints use a signed geometric mean', close(recipe.interpolate(-.001,-.1,.5,True),-.01))
    check('Decreasing paths retain constant ratios', close(recipe.interpolate(.1,.001,.5,True),.01))
    check('Zero endpoints remain linear', recipe.interpolate(0,.1,.5,True) == .05 and recipe.interpolate(.1,0,.5,True) == .05)
    check('Crossing zero remains linear', recipe.interpolate(-.1,.3,.5,True) == .1)
    check('Unchanging values are exact', recipe.interpolate(-.001,-.001,.4,True) == -.001)
    check('Extreme dynamic range avoids forming an overflowing ratio', close(recipe.interpolate(1e-300,1e300,.5,True),1.))

    # Prepare a small real viewer, independently of any running preparation viewer.
    import numpy as np
    from astropy.io import fits
    from PIL import Image
    z,y,x = np.mgrid[:6,:10,:12]
    data = (10*np.exp(-((x-5.5)**2/10+(y-4.5)**2/8+(z-2.5)**2/3))).astype('f4')
    source = out/'cube.fits'
    fits.writeto(source,data,fits.Header({'CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CTYPE3':'VRAD',
        'CUNIT1':'deg','CUNIT2':'deg','CUNIT3':'m/s','CRPIX1':6.,'CRPIX2':5.,'CRPIX3':1.,
        'CRVAL1':12.,'CRVAL2':30.,'CRVAL3':1000.,'CDELT1':-.01,'CDELT2':.01,'CDELT3':100.,
        'BUNIT':'Jy/beam','BMAJ':.02,'BMIN':.02,'RESTFRQ':1420405750.}))
    project = out/"Project 'standalone' $literal"
    config = dict(fits=str(source),project=str(project),product=None,image=dict(width=160,height=120),
        start=dict(frame=1,display=dict(live_low=.001,live_high=1.,colour_low=.002,colour_high=2.)),
        end=dict(frame=3,display=dict(log_scale=True,independent_colours=True,colour_log=True,
            live_low=.1,live_high=9.,colour_low=.2,colour_high=8.)),
        output=dict(path=str(project/'Movies/log.png'),format='PNG'))
    package = client.prepare(config,project/'Animations/Log')
    record,_,root = recipe.read(package)
    instruction_files = list((project/'Animations').glob('RunStandaloneAnimation_*.txt'))
    check('Prepare writes one instruction file directly in Animations', len(instruction_files) == 1)
    instructions = instruction_files[0].read_text(encoding='utf-8')
    check('Instruction filename contains a unique ID and ISO date', bool(re.fullmatch(r'RunStandaloneAnimation_[0-9a-f]{8}_\d{4}-\d{2}-\d{2}\.txt',instruction_files[0].name)))
    check('Instructions contain the preparation date and time', bool(re.search(r'# Animation file for \d{4}-\d{2}-\d{2}, \d{2}:\d{2}:\d{2} [+-]\d{4}',instructions)))
    check('Instructions contain actual Python, Blender and recipe paths', all(standalone.powershell_quote(p) in instructions for p in (sys.executable,client.blender_binary(),package)))
    check('Instructions list animated parameters with start and end values', 'Opacity minimum = [0.001, 0.1]' in instructions and 'Colour maximum = [2, 8]' in instructions)
    check('All descriptive lines are comments', all(line.startswith(('#','Push-Location ','$env:FRELLED_BLENDER = ','& ','Pop-Location')) for line in instructions.splitlines()))
    check('Instructions explain closing the preparation viewer and output replacement', 'close the preparation viewer first' in instructions and '--overwrite' in instructions)
    check('New packages record interpolation version 2', record['version'] == 2)
    vid = record['end']['active_volume']
    def mid(r): return recipe.evaluate(r,2)
    display = mid(record)['volumes'][vid]['display']
    check('Log opacity animates both data endpoints geometrically', close(display['live_low'],.01) and close(display['live_high'],3.))
    check('Independent log colours animate their own endpoints', close(display['colour_low'],.02) and close(display['colour_high'],4.))
    altered = deepcopy(record)
    altered['end']['volumes'][vid]['display'].update(log_scale=False,colour_log=False)
    check('Linear selections retain arithmetic midpoints', close(mid(altered)['volumes'][vid]['display']['live_low'],.0505))
    altered['end']['volumes'][vid]['display'].update(log_scale=True,colour_log=False,independent_colours=False)
    check('Linked colour limits follow the effective opacity log choice', close(mid(altered)['volumes'][vid]['display']['colour_low'],.02))
    altered['end']['volumes'][vid]['display']['independent_colours'] = True
    check('Independent linear colours remain linear beside log opacity', close(mid(altered)['volumes'][vid]['display']['colour_low'],.101))
    altered = deepcopy(record)
    altered['version'] = 1
    recipe.validate(altered)
    check('Version 1 packages retain their original linear trajectories', close(mid(altered)['volumes'][vid]['display']['live_low'],.0505))
    altered = deepcopy(record)
    altered['start']['volumes'][vid]['display']['live_low'] = -.001
    altered['end']['volumes'][vid]['display']['live_low'] = -.1
    check('Negative volume ranges preserve their signs', close(mid(altered)['volumes'][vid]['display']['live_low'],-.01))
    altered['start']['volumes'][vid]['display']['live_low'] = 0.
    check('Zero volume endpoint uses the accepted linear fallback', close(mid(altered)['volumes'][vid]['display']['live_low'],-.05))
    altered = deepcopy(record)
    altered['start']['volumes'][vid]['display']['opacity'] = .1
    altered['end']['volumes'][vid]['display']['opacity'] = .9
    altered['overrides'] = {'2':dict(volumes={vid:dict(display=dict(live_low=.123))})}
    check('Explicit per-frame overrides take priority', mid(altered)['volumes'][vid]['display']['live_low'] == .123)
    check('Overall opacity remains linear without its own log selector', close(mid(altered)['volumes'][vid]['display']['opacity'],.5))
    altered = deepcopy(record)
    altered['end']['camera'].update(turn_frames=10,base_azimuth=7.)
    rotation = next(row for row in standalone.parameters(altered) if 'Turntable azimuth' in row[0])
    check('Instruction summary includes rotation when endpoint controls match', rotation[1:] == (7.,79.))
    altered['sequences'] = {vid:{'1':'one.fits','2':'two.fits','3':'three.fits'}}
    sequence = next(row for row in standalone.parameters(altered) if row[0].endswith('FITS file'))
    check('Instruction summary includes the actual FITS sequence endpoints', sequence[1:] == ('one.fits','three.fits'))
    for product in ('FLUX','PEAK','MOMENT1','MOMENT2','FLUX_CONTOURS','PEAK_CONTOURS','ISOSURFACES'):
        altered = deepcopy(record)
        altered['start']['product'] = altered['end']['product'] = product
        a,b = altered['start']['maps'][product],altered['end']['maps'][product]
        a.update(minimum=.001,maximum=.01,factor=2.,thickness=.1)
        b.update(minimum=.1,maximum=1.,factor=8.,thickness=.9,stretch='LOG',spacing='MULTIPLY')
        recipe.validate(altered)
        state = mid(altered)['map']
        check(product+' uses geometric data limits', close(state['minimum'],.01) and close(state['maximum'],.1))
        if product.endswith('CONTOURS') or product == 'ISOSURFACES':
            check(product+' interpolates Multiply factors geometrically', close(state['factor'],4.))
            if 'thickness' in recipe.MAP_FIELDS[product]:
                check(product+' keeps line thickness linear', close(state['thickness'],.5))
            b['spacing'] = 'ADD'
        else: b['stretch'] = 'LINEAR'
        check(product+' retains linear interpolation when selected', close(mid(altered)['map']['minimum'],.0505))

    # Paste the entire generated text into PowerShell, including paths with quotes and dollar signs.
    command = [shutil.which('powershell.exe') or shutil.which('pwsh'),'-NoLogo','-NoProfile','-NonInteractive','-Command',instructions]
    log = out/'standalone.log'
    with log.open('w',encoding='utf-8') as stream:
        process = subprocess.run(command,cwd=REPO/'FRELLED 6',env=os.environ.copy(),stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    check('Generated instructions render without a preparation viewer', process.returncode == 0 and 'bpy' not in sys.modules)
    paths = recipe.frame_paths(record)
    check('Standalone output contains all three requested frames', all(p.is_file() for p in paths))
    images = [np.asarray(Image.open(p).convert('RGB')).astype(float) for p in paths]
    check('Standalone images have the requested size and changing appearance', images[0].shape == (120,160,3) and np.abs(images[0]-images[-1]).mean() > .1)
    job_roots = list((client.helper('work_paths').directory('Jobs')/'display-animation').glob('*/result.json'))
    rendered = [json.loads(p.read_text()) for p in job_roots if p.stat().st_mtime >= log.stat().st_mtime-120]
    check('Standalone per-frame messages contain only file and total time', any(r.get('frames') == 3 and all(t.get('message') == f'{t["path"]}: {t["total"]:.3f} s' for t in r.get('timings',[])) for r in rendered))
    recipe.write_json(out/'results.json',dict(success=True,checks=checks,package=str(package),instructions=str(instruction_files[0]),example_ten_frames=values))
except BaseException:
    import traceback
    recipe.write_json(out/'results.json',dict(success=False,checks=checks,error=traceback.format_exc()))
    raise
