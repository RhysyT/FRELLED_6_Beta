"""Legacy colour definitions shared by live 3D and opaque 2D materials.

Custom colourbar section copied from FRELLED 5.0.2 External_RenderImages.py.
The scalar PNGs carry no palette: colour application now happens in Blender.
"""
from functools import lru_cache

# Order follows the original select_colour() and colour-scheme reference.
NAMES = ('gray', 'hot', 'cold', 'fire', 'red', 'yellow', 'green', 'cyan',
         'purple', 'highcont', 'jet', 'RdBu', 'cool', 'RdYlBu', 'RdYlGn',
         'Spectral', 'viridis', 'plasma', 'hsv', 'brg', 'gist_rainbow',
         'rainbow', 'nipy_spectral', 'prism', 'Accent', 'PuOr', 'autumn')
LABELS = ('Grey', 'Hot', 'Cold', 'Fire', 'Red', 'Yellow', 'Green', 'Cyan',
          'Purple', 'High contrast', 'Jet', 'Red-blue', 'Cool', 'Red-yellow-blue',
          'Red-yellow-green', 'Spectral', 'Viridis', 'Plasma', 'HSV', 'Blue-red-green',
          'Bright rainbow', 'Rainbow', 'Nipy spectral', 'Prism', 'Accent',
          'Purple-orange', 'Autumn')
# Keep GREY at numeric value zero for older saved Blender enum properties.
ITEMS = [('GREY' if name == 'gray' else name, label, 'Live ' + label + ' colour scheme', i)
         for i, (name, label) in enumerate(zip(NAMES, LABELS))]
CUSTOM = {}

# Define custom colourbars
# COLD
cdict = {'red': ((0.0, 0.0, 0.0),
                 (0.75, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.25, 0.0,0.0),
                 (0.75, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.25, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['cold'] = cdict

# FIRE
cdict2 = {'red': ((0.0, 0.0, 0.0),
                 (0.25, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                   (0.25,0.0, 0.0),
                 (0.75, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.75, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['fire'] = cdict2

# RED
cdict3 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['red'] = cdict3

# YELLOW
cdict4 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['yellow'] = cdict4

# GREEN
cdict5 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['green'] = cdict5

# CYAN
cdict6 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['cyan'] = cdict6

# PURPLE
cdict7 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.5, 0.5),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

CUSTOM['purple'] = cdict7

# HIGH CONTRAST
x = 5.0
cdict8 = {'red': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x))),
        'green': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x))),
         'blue': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x)))}

CUSTOM['highcont'] = cdict8



@lru_cache(maxsize=54)
def table(scheme, reverse=False):
    """Return 256 scene-linear RGBA entries; no global colormap registration."""
    if reverse:
        return table(scheme)[::-1]
    import numpy as np
    import matplotlib
    from matplotlib.colors import LinearSegmentedColormap
    name = 'gray' if scheme == 'GREY' else scheme
    if name not in NAMES:
        raise ValueError('Unknown colour scheme: ' + name)
    cmap = (LinearSegmentedColormap(name, CUSTOM[name], N=256)
            if name in CUSTOM else matplotlib.colormaps[name])
    rgba = np.array(cmap(np.linspace(0, 1, 256)), dtype=np.float32)
    rgb = rgba[:, :3]
    rgba[:, :3] = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    rgba[:, 3] = 1
    rgba.setflags(write=False)
    return rgba
