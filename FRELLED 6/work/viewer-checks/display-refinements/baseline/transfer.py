"""Fixed-offset live transfers, shared by shader constants and colour export."""
import math


def log_span(settings):
    a, b = settings['low'], settings['high']
    boost = abs(a) + 1e-10 if a <= 0 else 0.0
    start = a + boost
    if not all(math.isfinite(v) for v in (a, b, start)) or a >= b or start <= 0:
        raise ValueError('The logarithmic range is not representable; adjust the export bounds.')
    ratio = (b - a) / start
    span = math.log1p(ratio) if math.isfinite(ratio) else math.log(b + boost) - math.log(start)
    if not math.isfinite(span) or span <= 0:
        raise ValueError('The logarithmic range is not representable; adjust the export bounds.')
    return span


def coordinates(settings, low, high, logarithmic=None):
    a, b = settings['low'], settings['high']
    logarithmic = settings['log'] if logarithmic is None else logarithmic
    if not logarithmic:
        return (low-a)/(b-a), (high-a)/(b-a)
    boost = abs(a) + 1e-10 if a <= 0 else 0.0
    start = a + boost
    span = log_span(settings)
    return tuple(math.log1p((v-a)/start)/span for v in (low, high))


def convert(scalar, settings, logarithmic):
    import numpy as np
    s = np.clip(np.asarray(scalar, dtype=np.float64), 0, 1)
    if bool(settings['log']) == bool(logarithmic):
        return s
    span = log_span(settings)
    if settings['log']:
        return np.exp((s-1)*span) * (-np.expm1(-s*span)) / (-math.expm1(-span))
    if span <= 1:
        return np.log1p(s*math.expm1(span))/span
    # This form never constructs exp(span), even for extreme dynamic ranges.
    with np.errstate(divide='ignore'):
        t = (np.log(math.exp(-span)+s*(-math.expm1(-span)))+span)/span
    return np.where(s == 0, 0, np.where(s == 1, 1, t))


def remap(scalar, settings, low, high, logarithmic):
    import numpy as np
    lo, hi = coordinates(settings, low, high, logarithmic)
    if not hi > lo:
        raise ValueError('Live minimum must be smaller than maximum.')
    return np.clip((convert(scalar, settings, logarithmic)-lo)/(hi-lo), 0, 1)


def colourize(scalar, settings, appearance):
    import numpy as np
    try:
        from .palettes import table
    except ImportError:
        from palettes import table
    s = remap(scalar, settings, appearance['low'], appearance['high'], appearance['log'])
    s = np.clip((s-.5)*appearance['contrast']+.5+appearance['brightness'], 0, 1)
    s = np.where(np.asarray(scalar) > 0, s, 0)  # Opaque palette-minimum convention.
    rgb = (np.repeat(s[..., None], 3, axis=-1) if appearance['scheme'] == 'GREY'
           else table(appearance['scheme'])[np.minimum((s*256).astype(int), 255), :3])
    rgb = np.clip(rgb*np.asarray(appearance['tint']), 0, 1)
    srgb = np.where(rgb <= .0031308, rgb*12.92, 1.055*np.power(rgb, 1/2.4)-.055)
    return np.rint(np.clip(srgb, 0, 1)*255).astype(np.uint8)


def export_colours(request):
    """External-only companion job; no FITS read and no scalar cache mutation."""
    from pathlib import Path
    import numpy as np
    from PIL import Image
    manifest = request['manifest']
    directory = Path(request['directory']) / 'colours'
    directory.mkdir(parents=True)
    output = {}
    for projection, paths in manifest['projections'].items():
        output[projection] = []
        for index, path in zip(manifest['indices'][projection], paths):
            with Image.open(path) as im:
                scalar = np.asarray(im, dtype=np.float64)/65535
            destination = directory / f'{projection}_{index:05d}.png'
            Image.fromarray(colourize(scalar, manifest['settings'], request['appearance'])).save(destination)
            output[projection].append(str(destination.resolve()))
        print('Coloured PNGs: ' + projection, flush=True)
    return dict(version=2, success=True, source=request['source'], colour_directory=str(directory.resolve()),
                projections=output, indices=manifest['indices'], appearance=request['appearance'])
