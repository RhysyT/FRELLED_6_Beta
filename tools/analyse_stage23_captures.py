"""Make labelled comparison sheets and red-signal measurements from GUI captures."""
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
work_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work_paths)
OUT = work_paths.directory('Stage23 FITS particles')
info = json.loads((OUT/'gui-checks.json').read_text())


def viewport(record):
    im = Image.open(OUT/(record['name']+'.png')).convert('RGB')
    x, y, w, h = record['viewport']
    return im.crop((x, im.height-y-h, x+w, im.height-y))


metrics = []
for record in info['captures']:
    rgb = np.asarray(viewport(record), dtype=float)/255
    red = np.maximum(0, rgb[:, :, 0]-np.maximum(rgb[:, :, 1], rgb[:, :, 2]))
    metrics.append(dict(**record, red_excess_sum=float(red.sum()), red_pixels=int((red > .1).sum())))
controls = {r['method']: r['red_excess_sum'] for r in metrics if not r['fits']}
for r in metrics:
    if r['stride'] == 3 and r['view'] in ('low', 'high'):
        r['relative_to_no_fits'] = r['red_excess_sum']/controls[r['method']]
(OUT/'pixel-measurements.json').write_text(json.dumps(metrics, indent=2)+'\n')

for view in ('low', 'high', 'oblique'):
    for stride in (3, 1):
        rows = sorted({r['channel'] for r in metrics if r['view']==view and r['stride']==stride and r['fits']})
        if not rows:
            continue
        sheet = Image.new('RGB', (1000, 45+len(rows)*480), '#202020')
        draw = ImageDraw.Draw(sheet)
        draw.text((12, 10), f'M33 + particles | view: {view} channels | grid spacing: {stride} pixels | radius: 0.45', fill='white')
        for row, channel in enumerate(rows):
            for col, method in enumerate(('NATIVE', 'GPU')):
                record = next(r for r in metrics if r['fits'] and r['view']==view and r['stride']==stride and r['channel']==channel and r['method']==method)
                im = viewport(record)
                cx, cy = im.width//2, im.height//2
                im = im.crop((cx-410, cy-380, cx+410, cy+360))
                im.thumbnail((490, 440), Image.Resampling.LANCZOS)
                x, y = col*500+5, 45+row*480
                draw.text((x, y), f'channel {channel} | {method}', fill='white')
                sheet.paste(im, (x, y+25))
        sheet.save(OUT/f'comparison-{view}-step{stride}.jpg', quality=94)
sheet = Image.new('RGB', (1000, 1005), '#202020')
draw = ImageDraw.Draw(sheet)
draw.text((12, 10), 'Channel 25, every third pixel | top: M33 visible | bottom: M33 hidden', fill='white')
for row, fits_visible in enumerate((True, False)):
    for col, method in enumerate(('NATIVE', 'GPU')):
        record = next(r for r in metrics if r['view']=='low' and r['stride']==3 and r['channel']==25
                      and r['method']==method and r['fits']==fits_visible)
        im = viewport(record)
        cx, cy = im.width//2, im.height//2
        im = im.crop((cx-410, cy-380, cx+410, cy+360))
        im.thumbnail((490, 440), Image.Resampling.LANCZOS)
        x, y = col*500+5, 45+row*480
        draw.text((x, y), method, fill='white')
        sheet.paste(im, (x, y+25))
sheet.save(OUT/'comparison-controls.jpg', quality=94)
print(json.dumps(dict(captures=len(metrics), orthographic_sparse_ratios={
    method: [round(min(values), 5), round(max(values), 5)]
    for method in ('NATIVE', 'GPU')
    if (values := [r['relative_to_no_fits'] for r in metrics if r['fits'] and r['method']==method
                   and 'relative_to_no_fits' in r])}), indent=2))
