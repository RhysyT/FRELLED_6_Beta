"""Header-only preflight; keep the established scalar exporter/cache identity unchanged."""
from astropy.io import fits
from . import fits_warnings


def _cube_metadata(hdus):
    # Mirror fits_data.select_cube: primary preferred, otherwise one image;
    # squeeze singleton dimensions only for images with more than three axes.
    candidates = []
    for index, hdu in enumerate(hdus):
        if not isinstance(hdu, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)):
            continue
        original = tuple(hdu.shape)
        shape = tuple(n for n in original if n != 1) if len(original) > 3 else original
        if len(shape) == 3 and all(n > 0 for n in shape):
            candidates.append(dict(hdu=index, original_shape=list(original), shape=list(shape)))
            if index == 0:
                break
    if len(candidates) != 1:
        raise ValueError('Select a FITS file with one unambiguous 3D image cube (primary HDU preferred).')
    return candidates[0]


def cube_metadata(path):
    with fits.open(path, mode='readonly', memmap=True, do_not_scale_image_data=True) as hdus:
        return _cube_metadata(hdus)
