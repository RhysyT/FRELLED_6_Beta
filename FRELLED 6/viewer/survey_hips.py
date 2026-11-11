"""Sample ESA's existing DSS colour HiPS, without a remote cutout service.

This reads the provider's precomputed RGB pyramid. It does not combine survey
exposures or scalar bands. HEALPix geometry is supplied by astropy-healpix.
"""
from functools import lru_cache
import math

import numpy as np
from astropy.wcs import WCS
from astropy_healpix import HEALPix
from PIL import Image

BASE = 'https://skies.esac.esa.int/DSSColor'
TILE_WIDTH = 512


def tile_pixels(indices):
    """Nested pixel indices -> HiPS JPEG tile, row and column.

JPEG rows carry the even nested bits, columns the odd bits. The corresponding
FITS tile has the opposite row direction (IVOA HiPS pixel orientation).
"""
    local = np.asarray(indices,dtype=np.int64) % (TILE_WIDTH*TILE_WIDTH)
    row = np.zeros(local.shape,dtype=np.int64); column = row.copy()
    for bit in range(9):
        row |= ((local >> (2*bit)) & 1) << bit
        column |= ((local >> (2*bit+1)) & 1) << bit
    return indices // (TILE_WIDTH*TILE_WIDTH), row, column


def rgb(grid, directory, fetch):
    properties = directory/'properties'
    fetch(BASE+'/properties',properties,limit=2*1024*1024)
    record = dict(line.split('=',1) for line in properties.read_text(encoding='utf-8').splitlines()
                  if '=' in line and not line.lstrip().startswith('#'))
    record = {k.strip():v.strip() for k,v in record.items()}
    if (record.get('creator_did') != 'ivo://CDS/P/DSS2/color' or
        record.get('hips_frame') != 'equatorial' or record.get('hips_tile_width') != '512' or
        'jpeg' not in record.get('hips_tile_format','').split() or
        record.get('hips_release_date') != '2019-05-07T10:55Z'):
        raise ValueError('ESA returned an unexpected DSS colour HiPS product or release.')
    highest = int(record['hips_order'])
    if not 0 <= highest <= 9:
        raise ValueError('Unexpected ESA DSS colour HiPS order.')
    base_resolution = math.degrees(math.sqrt(math.pi/3))/TILE_WIDTH*3600
    order = max(0,min(highest,math.ceil(math.log2(base_resolution/min(grid['pixel_arcsec'])))))
    target = WCS(grid['wcs'])
    def blocks(level):
        hp = HEALPix(nside=2**(level+9),order='nested')
        for row in range(0,grid['height'],64):
            x,y = np.meshgrid(np.arange(grid['width']),np.arange(row,min(row+64,grid['height'])))
            sky = target.pixel_to_world(x,y).icrs
            with np.errstate(invalid='ignore',divide='ignore'):
                indices,weights = hp.bilinear_interpolation_weights(sky.ra.ravel(),sky.dec.ravel())
            yield row,x.shape,indices,weights
    # Very elongated/distorted grids can touch many tiles. Use a coarser level
    # of the same RGB pyramid instead of failing or expanding the footprint.
    while True:
        needed = set()
        for _,_,indices,_ in blocks(order):
            needed.update(np.unique(indices[indices >= 0]//(TILE_WIDTH*TILE_WIDTH)).tolist())
            if len(needed)>256: break
        if len(needed)<=256 or order==0: break
        order -= 1
    urls = [BASE+'/properties']
    @lru_cache(maxsize=32)
    def tile(index):
        path = directory/f'tile-{index}.jpg'
        if not path.is_file():
            url = BASE+f'/Norder{order}/Dir{index//10000*10000}/Npix{index}.jpg'
            fetch(url,path,limit=4*1024*1024)
            urls.append(url)
        with Image.open(path) as image:
            if image.mode != 'RGB' or image.size != (512,512):
                raise ValueError('ESA HiPS response is not a 512-pixel RGB tile.')
            return np.array(image)
    output = np.zeros((grid['height'],grid['width'],4),dtype=np.uint8)
    covered = 0
    for row,shape,indices,weights in blocks(order):
        good = (indices>=0).all(axis=0) & np.isfinite(weights).all(axis=0)
        values = np.zeros((indices.shape[1],3),dtype=np.float64)
        for neighbour in range(4):
            tiles,rr,cc = tile_pixels(np.maximum(indices[neighbour],0))
            for index in np.unique(tiles[good]):
                use = good & (tiles==index)
                values[use] += tile(int(index))[rr[use],cc[use]]*weights[neighbour,use,None]
        block = output[row:row+shape[0]]
        block[:,:,:3] = np.clip(np.rint(values),0,255).astype('u1').reshape(*shape,3)
        block[:,:,3] = good.reshape(shape)*255
        covered += int(good.sum())
    if not covered:
        raise ValueError('ESA DSS colour HiPS has no usable coverage on this grid.')
    coverage = dict(covered_pixels=covered,total_pixels=grid['width']*grid['height'],
                    partial_coverage=covered<grid['width']*grid['height'])
    details = dict(urls=urls,hips_order=order,provider_pixel_arcsec=base_resolution/2**order,
                   returned_wcs=grid['wcs'],properties=record,
                   coverage_mask='valid HEALPix interpolation neighbours')
    return output,coverage,details
