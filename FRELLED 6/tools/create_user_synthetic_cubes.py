"""Create four deterministic, structured FITS samples; never read source pixel data."""
from pathlib import Path
import json
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Synthetic FITS samples'


def field(x, y, z, recipe):
    def cloud(cx, cy, cz, sx, sy, sz):
        return np.exp(-.5*((x-cx)**2/sx**2+(y-cy)**2/sy**2+(z-cz)**2/sz**2))
    if recipe == 0:
        radius = np.sqrt(((x+.18)/.68)**2+((y-.05)/.52)**2+((z+.12)/.65)**2)
        shell = .7*np.exp(-.5*((radius-1)/.075)**2)*(1+.25*np.sin(5*x+3*y+z))
        stream = .5*np.exp(-.5*(((y-.38*np.sin(3*x))/.07)**2+((z-.5*x)/.11)**2))*np.exp(-(x/.85)**8)
        return shell+stream+.9*cloud(.42,-.35,.34,.1,.13,.12)+.08*cloud(-.4,.3,.45,.28,.3,.3)
    if recipe == 1:
        tube = .85*np.exp(-.5*(((x-.44*np.cos(4*z))/.075)**2+((y-.34*np.sin(4*z))/.09)**2))*np.exp(-(z/.87)**8)
        diagonal = .5*np.exp(-.5*(((y+.6*x+.15)/.085)**2+((z+.25-.18*x)/.13)**2))*np.exp(-(x/.8)**8)
        return tube+diagonal+.8*cloud(-.5,.42,-.45,.12,.1,.16)+.12*cloud(.25,.1,-.1,.35,.3,.4)
    if recipe == 2:
        radius = np.sqrt((x/.72)**2+(y/.55)**2)
        layer = .65*np.exp(-.5*((z-.45*x+.25*y-.1*np.sin(4*y))/.075)**2)*np.exp(-(radius/1.05)**8)
        hole = 1-.95*np.exp(-.5*(((x+.18)/.16)**2+((y-.05)/.18)**2))
        knots = .9*cloud(.4,.35,-.42,.12,.1,.1)+.7*cloud(-.48,-.3,.38,.1,.13,.17)
        return layer*hole+knots+.06*cloud(-.1,.1,.05,.55,.45,.4)
    radius = np.sqrt(((x+.05)/.62)**2+((y-.05)/.48)**2)
    ring = .8*np.exp(-.5*((radius-1)/.1)**2)*np.exp(-.5*((z-.5*x+.2*y)/.14)**2)
    plume = .55*np.exp(-.5*(((x-.22*np.sin(3*z))/.12)**2+((y+.12-.4*z)/.1)**2))*np.exp(-(z/.85)**8)
    shell_r = np.sqrt(((x-.4)/.24)**2+((y+.32)/.25)**2+((z+.4)/.3)**2)
    shell = .4*np.exp(-.5*((shell_r-1)/.12)**2)
    return ring+plume+shell+.9*cloud(-.42,.35,.5,.1,.12,.12)+.06*cloud(.15,-.1,.25,.4,.3,.4)


def create(name, shape, recipe, description):
    path = OUT / name
    if path.exists():
        raise FileExistsError('Sample already exists; preserve it: '+str(path))
    nz, ny, nx = shape
    x = np.linspace(-1,1,nx,dtype=np.float32)[None,:]
    y = np.linspace(-1,1,ny,dtype=np.float32)[:,None]
    header = fits.Header()
    for key,value in [('SIMPLE',True),('BITPIX',-32),('NAXIS',3),('NAXIS1',nx),('NAXIS2',ny),('NAXIS3',nz),
                      ('EXTEND',True),('OBJECT','SYNTHETIC TEST DATA'),('BUNIT','arbitrary'),('DATAMIN',0.),('DATAMAX',1.)]:
        header[key] = value
    for axis in (1,2,3):
        header[f'CTYPE{axis}']='LINEAR';header[f'CRPIX{axis}']=1.;header[f'CRVAL{axis}']=0.;header[f'CDELT{axis}']=1.
    header['HISTORY']='Completely artificial structures; not an astronomical observation.'
    header['HISTORY']='Dimensions match a supplied cube; coordinates are zero-based pixels.'
    header['HISTORY']=description
    encoded_header = header.tostring().encode('ascii')
    peak = 0.
    with path.open('xb') as stream:
        stream.write(encoded_header)
        for z in np.linspace(-1,1,nz):
            plane = field(x,y,float(z),recipe).astype(np.float32)
            plane[plane < .012] = 0
            peak = max(peak,float(plane.max()))
            stream.write(plane.astype('>f4').tobytes())
        stream.write(b'\0' * (-(nz*ny*nx*4) % 2880))
    pixels = np.memmap(path,mode='r+',dtype='>f4',offset=len(encoded_header),shape=shape)
    zero = 0;total = 0.;maximum = 0.
    xy=np.zeros((ny,nx),np.float32);xz=np.zeros((nz,nx),np.float32);zy=np.zeros((nz,ny),np.float32)
    for i in range(nz):
        plane = np.asarray(pixels[i],dtype=np.float32)/peak
        assert np.isfinite(plane).all() and plane.min() >= 0 and plane.max() <= 1
        pixels[i] = plane
        zero += int(np.count_nonzero(plane==0));total += float(plane.sum(dtype=np.float64));maximum=max(maximum,float(plane.max()))
        np.maximum(xy,plane,out=xy);xz[i]=plane.max(axis=0);zy[i]=plane.max(axis=1)
    pixels.flush();del pixels
    with fits.open(path,memmap=True) as hdus:
        assert hdus[0].data.shape==tuple(shape) and hdus[0].data.dtype==np.dtype('>f4')
        hdus.verify('exception')
    report=dict(file=name,shape_zyx=list(shape),range=[0,maximum],zero_fraction=zero/(nz*ny*nx),mean=total/(nz*ny*nx),bytes=path.stat().st_size,features=description)
    print(json.dumps(report),flush=True)
    return report,(xy,xz,zy)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with fits.open(ROOT/'FRELLED_v5.0.2_reference/M33.fits',do_not_scale_image_data=True) as hdus:m33=hdus[0].shape
    with fits.open(ROOT/'NGC2903_CO_21_p2_SN.fits',do_not_scale_image_data=True) as hdus:ngc=hdus[0].shape
    recipes=[('Synthetic_M33_shells.fits',m33,0,'Ellipsoidal shell, curved stream, bright knot and faint cloud'),
             ('Synthetic_M33_filaments.fits',m33,1,'Helical filament, diagonal ribbon, compact cloud and faint envelope'),
             ('Synthetic_M33_layers.fits',m33,2,'Tilted warped layer with a cavity, separate knots and faint diffuse cloud'),
             ('Synthetic_NGC2903_ring.fits',ngc,3,'Tilted ring, curved plume, small shell, bright knot and faint envelope')]
    reports=[];previews=[]
    for spec in recipes:
        report,preview=create(*spec);reports.append(report);previews.append(preview)
    (OUT/'samples.json').write_text(json.dumps(reports,indent=2)+'\n')
    import os
    os.environ['MPLCONFIGDIR']=str(OUT/'.matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,3,figsize=(11,11),layout='constrained')
    for row,(report,projections) in enumerate(zip(reports,previews)):
        for col,(projection,title) in enumerate(zip(projections,('XY','XZ','ZY'))):
            ax=axes[row,col];ax.imshow(projection,origin='lower',vmin=0,vmax=1,cmap='magma',aspect='auto')
            ax.set_title(report['file'].replace('Synthetic_','').replace('.fits','')+' — '+title,fontsize=9)
            ax.set_xlabel('X pixel' if col<2 else 'Y pixel');ax.set_ylabel('Y pixel' if col==0 else 'Channel')
    fig.suptitle('Artificial FITS samples • maximum intensity projections • common 0–1 scale')
    fig.savefig(OUT/'Preview.png',dpi=130);plt.close(fig)
