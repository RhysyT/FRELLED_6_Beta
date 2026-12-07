"""Finite masks for decoded projection samples, retained with immutable images."""
import base64
import json
from pathlib import Path
import zlib

import bpy
import numpy as np
from . import cache, spectral

MASK='frelled_projection_finite_v1'


def store_mask(image, valid):
    shape=tuple(valid.shape)
    packed=np.packbits(np.asarray(valid,dtype=bool).ravel(),bitorder='little')
    image[MASK]=json.dumps([list(shape),base64.b64encode(zlib.compress(packed.tobytes())).decode('ascii')])


def read_mask(image, shape):
    if MASK not in image: return None
    stored,encoded=json.loads(image[MASK])
    if tuple(stored)!=tuple(shape): return None
    values=np.frombuffer(zlib.decompress(base64.b64decode(encoded)),dtype=np.uint8)
    return np.unpackbits(values,bitorder='little',count=int(np.prod(shape))).reshape(shape).astype(bool)


def slices(ob, item, projection):
    """Use encoded pixels, with FITS needed once only to distinguish invalid zeroes."""
    from . import slice_mesh
    with slice_mesh.source(ob) as mesh:
        return mesh_slices(ob, mesh, item, projection)


def mesh_slices(ob, mesh, item, projection):
    manifest=item['manifest']
    records=[]
    for polygon in mesh.polygons:
        if len(polygon.vertices)!=4:
            raise ValueError('Intensity shading needs the original FITS slice geometry')
        material=mesh.materials[polygon.material_index]
        if material.get('frelled_volume_id',item['id'])!=item['id']: continue
        image=next(n.image for n in material.node_tree.nodes if n.type=='TEX_IMAGE')
        width,height=image.size
        data=np.empty(width*height*image.channels,np.float32); image.pixels.foreach_get(data)
        scalar=data.reshape(height,width,image.channels)[:,:,0].copy()
        points=[tuple(mesh.vertices[v].co) for v in polygon.vertices]
        index=int(round(points[0][spectral.AXES[projection]]))
        if 'frelled_frame' in ob:
            index=manifest['indices'][projection][int(ob['frelled_frame'])-1]
        records.append([index,scalar,points,image,read_mask(image,scalar.shape)])
    if not records: raise ValueError('The selected FITS volume has no displayed slices')
    if any(record[4] is None for record in records):
        source=Path(bpy.path.abspath(manifest['source']))
        if not source.is_file():
            raise ValueError('The original FITS file is needed once to prepare this intensity view')
        expected=item.get('source_identity')
        if expected and cache.identity(source)!=expected:
            raise ValueError('The original FITS file has changed. Reload the data before preparing this intensity view')
        from astropy.io import fits
        # Contiguous section reads apply FITS scaling without a full-cube copy.
        # Reading ZY one column at a time would require millions of tiny seeks.
        with fits.open(source,mode='readonly',memmap=False) as hdus:
            hdu=hdus[manifest.get('hdu',0)]
            original=tuple(hdu.shape)
            axes=list(range(3)) if len(original)==3 else [i for i,n in enumerate(original) if n!=1]
            if tuple(original[i] for i in axes)!=tuple(manifest['shape']):
                raise ValueError('The original FITS cube does not match the displayed images')
            missing=[record for record in records if record[4] is None]
            nz,ny,nx=manifest['shape']
            expected=(ny,nx) if projection=='XY' else ((nz,nx) if projection=='XZ' else (nz,ny))
            if any(record[1].shape!=expected for record in missing):
                raise ValueError('FITS validity does not match the displayed image')
            for record in missing: record[4]=np.empty(expected,dtype=bool)
            channels=sorted({record[0] for record in missing}) if projection=='XY' else range(nz)
            rows=max(1,(16*1024**2)//(nx*8))
            for z in channels:
                for start in range(0,ny,rows):
                    end=min(ny,start+rows)
                    selected={axes[0]:z,axes[1]:slice(start,end),axes[2]:slice(None)}
                    section=tuple(selected.get(i,0) for i in range(len(original)))
                    finite=np.isfinite(hdu.section[section])
                    for record in missing:
                        index=record[0]
                        if projection=='XY' and index==z: record[4][start:end,:]=finite
                        elif projection=='XZ' and start<=index<end: record[4][z,:]=finite[index-start,:]
                        elif projection=='ZY': record[4][z,start:end]=finite[:,index]
            for record in missing:store_mask(record[3],record[4])
    records.sort(key=lambda record:record[0])
    for record in records:
        record[1][~record[4] | ~np.isfinite(record[1])]=-1.
    return ([r[1] for r in records],[r[2] for r in records])
