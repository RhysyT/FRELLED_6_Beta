"""Summarise the second particle study and verify its sparse screenshots."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

parser=argparse.ArgumentParser(); parser.add_argument('folder',type=Path); args=parser.parse_args()
folder=args.folder
report=json.loads((folder/'round2.json').read_text())
assert report.get('complete') and 'error' not in report
extra_path=folder/'round2-extra.json'
if extra_path.exists():
    extra=json.loads(extra_path.read_text()); assert extra.get('complete') and 'error' not in extra
    report['playback'].extend(extra['playback'])
groups={}
for row in report['switches']:
    key=(row['count'],row['policy'],row['to'])
    groups.setdefault(key,[]).append(row)
switches=[]
for (n,policy,target),rows in groups.items():
    switches.append({'count':n,'policy':policy,'to':target,'trials':len(rows),
                     **{key:float(np.median([r[key] for r in rows])) for key in ('cpu_ms','first_draw_ms','total_ms')},
                     'max_total_ms':max(r['total_ms'] for r in rows)})
checks={}
def image(name): return np.asarray(Image.open(folder/(name+'.png')).convert('RGB'))
# Calibrated fixture locations in the actual 1400x1000 screenshot. Restrict to
# the content area so coloured toolbar icons cannot satisfy these checks.
def component_widths(name):
    pixels=image(name)[300:650,80:1120]
    blue=(pixels[:,:,2]>150)&(pixels[:,:,0]<60)&(pixels[:,:,1]>50)
    row=blue[np.argmax(blue.sum(axis=1))]
    starts=np.flatnonzero(np.diff(np.r_[False,row].astype(int))==1)
    ends=np.flatnonzero(np.diff(np.r_[row,False].astype(int))==-1)
    return (ends-starts+1).tolist()
widths=component_widths('hard-depth-order')
assert len(widths)==3 and all(abs(w-64)<3 for w in widths),widths
checks['hard_disc_nearest_blue_in_both_input_orders']=True
checks['hard_disc_widths_px']=widths
base=component_widths('hard-world-size'); zoom=component_widths('hard-world-size-zoom')
fixed=component_widths('hard-pixel-size-zoom')
assert len(base)==len(zoom)==len(fixed)==3,(base,zoom,fixed)
assert np.allclose(np.array(zoom)/base,2,atol=.08),(base,zoom)
assert all(abs(w-64)<3 for w in fixed),fixed
checks['world_size_widths_px']=base; checks['world_size_zoom_widths_px']=zoom
checks['fixed_pixel_zoom_widths_px']=fixed
mixed=image('mixed-hard-native-depth')
for x in (426,625):
    rgb=mixed[458,x]; assert rgb[0]>180 and rgb[2]<80,rgb
for x in (526,725):
    rgb=mixed[458,x]; assert rgb[2]>180 and rgb[0]<60,rgb
checks['native_and_hard_gpu_nearest_centres']=True
summary={'playback':report['playback'],'switches':switches,'preparations':report['preparations'],
         'pixel_checks':checks,'initial_use':[json.loads(f.read_text()) for f in folder.glob('initial-*.json')]}
(folder/'summary.json').write_text(json.dumps(summary,indent=2))
for row in report['playback']:
    print('FPS',row['count'],row['mode'],row['policy'],row['native_fraction'],round(row['drawn_fps'],1))
for row in switches: print('SWITCH',row['count'],row['policy'],row['to'],round(row['total_ms'],2))
print('PIXEL_CHECKS',json.dumps(checks))
