"""Declared scalar file formats and numerical precision checks (no Blender)."""
import numpy as np

FORMATS = {
    'PNG8': ('frelled-uint8-normalized-v1', '.png', np.uint8),
    'PNG16': ('frelled-uint16-normalized-v1', '.png', np.uint16),
    'TIFF32': ('frelled-tiff-float32-normalized-v1', '.tif', np.float32),
    'EXR32': ('frelled-exr-float32-normalized-v1', '.exr', np.float32),
}


def format_for(manifest):
    encoding = manifest.get('encoding', FORMATS['PNG16'][0])
    for name, (code, _suffix, _dtype) in FORMATS.items():
        if encoding == code:
            if manifest.get('storage', name) != name:
                raise ValueError('Scalar format and encoding disagree.')
            return name
    raise ValueError('Unsupported scalar image encoding.')


def normalize_values(values, low, high, logarithmic):
    values = np.asarray(values, dtype=np.float64)
    finite = np.isfinite(values)
    result = np.zeros(values.shape, dtype=np.float64)
    inside = finite & (values > low) & (values < high)
    if logarithmic:
        boost = abs(low) + 1e-10 if low <= 0 else 0.
        a, b = np.log10([low + boost, high + boost])
        if not np.isfinite([a, b]).all() or a >= b:
            raise ValueError('The logarithmic range is not representable; adjust the bounds.')
        result[inside] = (np.log10(values[inside] + boost) - a) / (b - a)
    else:
        result[inside] = (values[inside] - low) / (high - low)
    result[finite & (values >= high)] = 1.
    return np.clip(result, 0., 1.)


def quantize(values, storage):
    dtype = FORMATS[storage][2]
    if storage.startswith('PNG'):
        return np.rint(values * np.iinfo(dtype).max).astype(dtype)
    return values.astype(dtype)


def precision_warnings(intervals, settings, storage='PNG16', half=False):
    """Warn only for complete collapse of a nonconstant representative interval.

    Adjacent voxel mergers and the ordinary maximum mapping to one are expected.
    Test file quantization, GPU storage and the float32 linear decoder used by
    display controls. Intervals outside the export range are intentional clipping.
    This is a catastrophic-loss guard, not a general quality guarantee.
    """
    messages = []
    for label, left, right in intervals:
        left = max(float(left), settings['low'])
        right = min(float(right), settings['high'])
        if left >= right:
            continue
        encoded = normalize_values([left, right], **dict(low=settings['low'], high=settings['high'],
                                                        logarithmic=settings['log']))
        stored = quantize(encoded, storage).astype(np.float64)
        if storage.startswith('PNG'):
            stored /= np.iinfo(FORMATS[storage][2]).max
        # PNG8 stays a normalized byte texture. Other admitted formats use float
        # textures in Blender, as checked by the native GPU acceptance script.
        gpu = stored.astype(np.float16 if half and storage != 'PNG8' else np.float32).astype(np.float32)
        decoded = gpu
        if settings['log']:
            from math import log1p
            low, high = settings['low'], settings['high']
            start = low if low > 0 else 1e-10
            span = np.float32(log1p((high-low)/start))
            with np.errstate(over='ignore', under='ignore', invalid='ignore'):
                decoded = np.exp((gpu-np.float32(1))*span) * (-np.expm1(-gpu*span)) / (-np.expm1(-span))
        if gpu[0] == gpu[1] or decoded[0] == decoded[1]:
            messages.append(f'{label} ({left:.6g} to {right:.6g}) loses all distinction at {storage}'
                            + (' with half precision textures' if half else ''))
    return messages
