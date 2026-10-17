"""Recalculate tables and scientific comparison figures from saved evidence."""
from pathlib import Path
import json,sys,ctypes,os
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'work/viewer-checks/multivolume-step1'
os.environ['MPLCONFIGDIR']=str(OUT/'matplotlib-cache')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'work/viewer-checks/multivolume-step1';METHODS=('separate','interleaved','shared')
LABELS=dict(separate='Separate stacks',interleaved='Interleaved planes',shared='Shared planes')
def read(name):return json.loads((OUT/name).read_text())
rows=[];tables=[]
for name in ('benchmark','m33-benchmark'):
    if not (OUT/(name+'.json')).exists():continue
    report=read(name+'.json')
    for mode in ('3D','2D'):
        tables.extend([f'## {name}: {mode}','', '| Method | Volumes | Cached ready, s | Construction / upload / first views, s | Orbit FPS | Orbit p95, ms | Live range, ms | Palette edit, ms | First / warm playback FPS |','| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |'])
        for n in sorted({r['count'] for r in report['cases']}):
            for method in METHODS:
                cases=[r for r in report['cases'] if r['count']==n and r['mode']==mode and r['method']==method]
                if not cases:continue
                if method=='shared' and n==8:
                    tables.append(f'| {LABELS[method]} | 8 | Failed | Sampler limit 34/32 | Excluded | — | — | — | — |');continue
                median=lambda key:float(np.median([c[key] for c in cases]))
                samples=np.concatenate([c['orbit']['samples_ms'] for c in cases]);control=np.concatenate([c['live_range']['samples_ms'] for c in cases]);palette=np.concatenate([c['palette_change']['samples_ms'] for c in cases])
                row=dict(dataset=name,mode=mode,method=method,count=n,load=median('cached_load_seconds'),construction=median('construction_seconds'),upload=median('upload_seconds'),prime=median('prime_draw_seconds'),fps=1000/float(samples.mean()),fps_range=[min(c['orbit']['fps'] for c in cases),max(c['orbit']['fps'] for c in cases)],p95=float(np.percentile(samples,95)),range_ms=float(control.mean()),palette_ms=float(palette.mean()),resources=cases[0]['resources'])
                playback='—'
                if mode=='2D':
                    row['playback_first_fps']=1000/float(np.mean([x for c in cases for x in c['playback_first']['samples_ms']]))
                    row['playback_warm_fps']=1000/float(np.mean([x for c in cases for x in c['playback_warm']['samples_ms']]))
                    playback=f"{row['playback_first_fps']:.1f} / {row['playback_warm_fps']:.1f}"
                rows.append(row);tables.append(f"| {LABELS[method]} | {n} | {row['load']:.2f} | {row['construction']:.2f} / {row['upload']:.2f} / {row['prime']:.2f} | {row['fps']:.1f} | {row['p95']:.1f} | {row['range_ms']:.1f} | {row['palette_ms']:.0f} | {playback} |")
        tables.append('')
(OUT/'summary.json').write_text(json.dumps(rows,indent=2));(OUT/'tables.md').write_text('\n'.join(tables),encoding='utf-8')

fig,axs=plt.subplots(1,2,figsize=(10,4),layout='constrained')
for m in METHODS:
    rr=[r for r in rows if r['dataset']=='benchmark' and r['mode']=='3D' and r['method']==m]
    for ax,key in zip(axs,('load','fps')):ax.plot([r['count'] for r in rr],[r[key] for r in rr],'o-',label=LABELS[m]);ax.set_xticks([1,2,4,8]);ax.set_xlabel('Volumes (each 100³)');ax.grid(alpha=.2)
axs[0].set_ylabel('Cached construction + GPU preparation (s)');axs[1].set_ylabel('Warm orbit throughput (frames/s)');axs[1].legend(fontsize=8);fig.suptitle('Structured multi-volume comparison • RTX 2060\nShared planes fail at 8; separate stacks have incorrect depth order',fontsize=11);fig.savefig(OUT/'performance.png',dpi=160);plt.close(fig)

def srgb(rgb):return np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055).clip(0,1)
paths=[OUT/'accuracy'/f'{m}-2-3D-XY-1.npz' for m in METHODS]
if all(p.exists() for p in paths):
    records=[np.load(p) for p in paths];fig,axs=plt.subplots(2,4,figsize=(12,6),layout='constrained')
    images=[records[0]['expected']]+[r['actual'] for r in records]
    for ax,data,title in zip(axs[0],images,['Float64 reference']+[LABELS[m] for m in METHODS]):ax.imshow(srgb(data[:,:,:3]),origin='lower',interpolation='nearest');ax.set_title(title,fontsize=11);ax.axis('off')
    axs[1,0].text(.5,.5,'Two structured volumes\nXY, positive side\n\nTop: displayed colour over black\nBottom: absolute RGB error\n(all use the same error scale)',ha='center',va='center',fontsize=10);axs[1,0].axis('off')
    for ax,r in zip(axs[1,1:],records):im=ax.imshow(abs(r['actual'][:,:,:3]-r['expected'][:,:,:3]).max(axis=2),origin='lower',vmin=0,vmax=.4,cmap='magma',interpolation='nearest');ax.axis('off')
    fig.colorbar(im,ax=list(axs[1,1:]),shrink=.8,label='Maximum RGB error (scene-linear)');fig.savefig(OUT/'accuracy-comparison.png',dpi=160);plt.close(fig)

if (OUT/'accuracy.json').exists():
    a=read('accuracy.json');summary=[]
    for mode in ('3D','2D'):
        for n in (1,2,4,8):
            for m in METHODS:
                rr=[r for r in a['cases'] if r.get('mode')==mode and r.get('count')==n and r.get('method')==m and r.get('label','').startswith(f'{m}-{n}-{mode}-')]
                if rr:summary.append(dict(method=m,count=n,mode=mode,renders=len(rr),max_rgb=max(r['max_rgb'] for r in rr),mean_rgb=float(np.mean([r['mean_rgb'] for r in rr])),max_alpha=max(r['max_alpha'] for r in rr)))
    (OUT/'accuracy-summary.json').write_text(json.dumps(summary,indent=2))
print('\n'.join(tables),flush=True)
