"""Custom display animation, in the style of the FRELLED 5 template.

1. Either use an animation.json prepared in the GUI, or set SETUP_ANIMATION
   to None and fill in the FITS-only settings below. FITS-only mode creates a
   WholeCube region and camera automatically, without manual Blender interaction.
2. Set the paths and parameter assignments below. Run this script with ordinary
   Python and ACTION = 'write'. It writes one readable display file per frame.
3. Inspect/edit those files, then set ACTION = 'render' and run this script again.
   It prepares a separate animation and renders the values from your files.

Use Blender's bundled Python if you have no other Python installation. Set
FRELLED_BLENDER if Blender is installed elsewhere. See docs/FIGURES_STAGE16.md
for command-line examples. The endpoint-only example is animate_display_endpoints.py.
"""
from pathlib import Path
import json
import sys

INSTALLATION = Path(__file__).resolve().parents[1]
if (INSTALLATION/'frelled_animation').is_dir(): sys.path.insert(0, str(INSTALLATION))
from frelled_animation import (prepare, export_display_files, read_display_file,
                               write_display_file, prepare_display_files, run)

# *** USER SETTINGS ***

# The animation prepared in the GUI, or None to start directly from FITS.
# A prepared animation supplies all setup settings. FITS-only settings below
# are used only when this is None.
SETUP_ANIMATION = r'C:\My Project\Animations\animation-12345678\animation.json'

# A NEW folder for your individual display files. These are ordinary text files.
DISPLAY_FOLDER = r'C:\My Project\Animations\MyDisplayFiles'

# A NEW package folder, inside the project's "Animations" folder.
CUSTOM_ANIMATION = r'C:\My Project\Animations\MyCustomAnimation'

# 'write': create the display files. 'render': read them, prepare, then render.
# Writing refuses an existing folder, so earlier files can be edited and kept.
ACTION = 'write'

# FITS-ONLY SETTINGS (ignored when SETUP_ANIMATION points to an existing animation)
# The first input FITS file and the project directory to create/use.
# FITS_FILE inside custom_values() can optionally select a different input per frame.
FITS_FILE = r'C:\Data\cube.fits'
PROJECT_FOLDER = r'C:\My Project'
# Inclusive animation frame interval. End must exceed start.
START_FRAME = 1
END_FRAME = 100
# True uses numbered FITS files, e.g. cube_001.fits, cube_002.fits, ...
# False uses the same file throughout, unless your display files select others.
ANIMATE_FITS = False
# '3D' or '2D'. In 2D, choose 'XY', 'XZ' or 'ZY' for the displayed projection.
VIEW_MODE = '3D'
SLICE_PROJECTION = 'XY'
# None, 'FLUX', 'PEAK', 'MOMENT1', 'MOMENT2', 'FLUX_CONTOURS',
# 'PEAK_CONTOURS', 'RENZOGRAM' or 'ISOSURFACES'.
MAP_FAMILY = None
IMAGE_WIDTH = 1000
IMAGE_HEIGHT = 800
OUTPUT_FORMAT = 'PNG'  # 'PNG' or 'JPEG'.
# None writes to PROJECT_FOLDER/Movies/custom.png (or .jpg for JPEG).
OUTPUT_FILE = None

# Initial appearance. Omitted settings use the normal FITS-load defaults.
# None values inside custom_values() retain these prepared settings.
# You can add other display settings from docs/ANIMATION_ENDPOINT_PARAMETERS.md.
INITIAL_DISPLAY = {'scheme': 'GREY', 'log_scale': False}
# Optional map settings, e.g. {'scaling': 'ACTUAL', 'minimum': 1, 'maximum': 1}.
# Colour schemes, level spacing and other fixed choices are also set here.
INITIAL_MAP = {}
# Empty means use the automatically centred camera and region framing.
# Optional settings include projection ('ORTHO'/'PERSP'), altitude and azimuth.
INITIAL_CAMERA = {}


def custom_values(frame, t):
    # frame is the actual animation frame number.
    # t runs from 0 at the first frame to 1 at the last frame, inclusive.
    # Enter one value per parameter. Use any formula you like, or read a table.
    # None means retain the prepared value (GUI animation or FITS-only setup).
    # Below, t*t gives an example of a nonlinear change in opacity.

    # ACTIVE FITS VOLUME
    # Data value at the transparent end of the opacity range (GUI units).
    OPACITY_MINIMUM = None
    # Data value at the opaque end of the opacity range (GUI units).
    OPACITY_MAXIMUM = None
    # Overall opacity, 0 (transparent) to 1 (opaque). Change this formula freely.
    OPACITY = 0.1 + 0.7*t*t
    # Hide samples with opacity below this threshold, from 0 to 1.
    CLIP_ALPHA = None
    # Base [red, green, blue] colour, each component from 0 to 1, e.g. [1, 1, 1].
    BASE_RGB = None
    # Data range for colours, used with "Independent colours".
    COLOUR_MINIMUM = None
    COLOUR_MAXIMUM = None
    # Brightness from -1 to 1. Contrast from 0 to 4.
    BRIGHTNESS = None
    CONTRAST = None
    # Bounds encoded in the exported images. Maximum must exceed minimum.
    # Changing these may require a fresh FITS export for each frame.
    EXPORT_MINIMUM = None
    EXPORT_MAXIMUM = None
    # Optional FITS filename for this frame, e.g. rf'C:\Data\cube_{frame:03d}.fits'.
    # Grids, calibration and sampling must match the original volume.
    FITS_FILE = None

    # GENERAL DISPLAY
    # Spectral-axis stretch, at least 0. 0 flattens the displayed cube.
    SPECTRAL_STRETCH = None
    # Heightfield scale, used when heightfield display is enabled.
    HEIGHTFIELD_SCALE = None
    # Background [red, green, blue], each from 0 to 1.
    BACKGROUND_RGB = None
    # Slice in 2D, starting at 1. Separate from the animation frame number.
    SLICE = None

    # CAMERA
    # Explicit camera values use the managed camera controls and replace
    # "Frames/turn" with the per-frame poses. Omit all camera values to retain
    # a fixed camera. Exported files already contain poses for animated cameras.
    # Altitude is in degrees, from -90 to 90. Azimuth may pass through 360.
    CAMERA_ALTITUDE = None
    CAMERA_AZIMUTH = None
    # Camera target X/Y/Z and distance use Blender world coordinates, as in GUI.
    CAMERA_TARGET_X = None
    CAMERA_TARGET_Y = None
    CAMERA_TARGET_Z = None
    CAMERA_DISTANCE = None
    # Orthographic FOV in world units (0 uses the region fit).
    CAMERA_FOV = None
    # Perspective FOV in degrees, from 1 to 175. Projection comes from the setup.
    CAMERA_PERSPECTIVE_FOV = None

    # SELECTED MAP FAMILY (leave inapplicable parameters as None)
    # Map limits, or first/last contour or surface levels. Values use the setup's
    # scaling: 0..1 for "Normalised", otherwise the map's physical units.
    MAP_MINIMUM = None
    MAP_MAXIMUM = None
    # Renzogram level, using the setup's scaling.
    MAP_LEVEL = None
    # Contour/surface level interval for "Linear" (positive), or ratio for "Multiply".
    MAP_STEP = None
    MAP_FACTOR = None
    # Contour/renzogram thickness, at least 0.001.
    MAP_THICKNESS = None
    # Contour/renzogram/surface single colour, [red, green, blue], each from 0 to 1.
    MAP_RGB = None
    # Flux/moment/surface opacity, 0..1. Flux/moment brightness and contrast >= 0.
    MAP_OPACITY = None
    MAP_BRIGHTNESS = None
    MAP_CONTRAST = None

    # *** END OF USER PARAMETERS ***
    # Collect the assignments above. FRELLED translates their names internally.
    return {name: value for name, value in locals().items()
            if name.isupper() and value is not None}


def setup_animation():
    """Use the selected package, or create/reuse this script's FITS-only setup."""
    if SETUP_ANIMATION is not None:
        return Path(SETUP_ANIMATION).expanduser().resolve()
    source = Path(FITS_FILE).expanduser().resolve()
    project = Path(PROJECT_FOLDER).expanduser().resolve()
    custom = Path(CUSTOM_ANIMATION).expanduser().resolve()
    if custom == project/'Animations' or not custom.is_relative_to(project/'Animations'):
        raise ValueError('CUSTOM_ANIMATION must be a package folder inside PROJECT_FOLDER/Animations.')
    # A sibling package persists between the separate write and render runs.
    destination = custom.with_name(custom.name+'Setup')
    output = str(Path(OUTPUT_FILE).expanduser().resolve()) if OUTPUT_FILE is not None else str(project/'Movies/custom.png')
    if OUTPUT_FORMAT not in ('PNG', 'JPEG'):
        raise ValueError('OUTPUT_FORMAT must be "PNG" or "JPEG".')
    if VIEW_MODE not in ('3D', '2D') or SLICE_PROJECTION not in ('XY', 'XZ', 'ZY'):
        raise ValueError('Choose VIEW_MODE "3D"/"2D" and SLICE_PROJECTION "XY"/"XZ"/"ZY".')
    endpoint = dict(display=INITIAL_DISPLAY, projection=SLICE_PROJECTION)
    if INITIAL_MAP:
        if MAP_FAMILY is None: raise ValueError('Choose MAP_FAMILY before supplying INITIAL_MAP settings.')
        endpoint['map'] = INITIAL_MAP
    config = dict(fits=str(source), project=str(project), mode=VIEW_MODE, product=MAP_FAMILY,
        animate_fits=ANIMATE_FITS, animate_camera=True,
        image=dict(width=IMAGE_WIDTH, height=IMAGE_HEIGHT), camera=INITIAL_CAMERA,
        start=dict(endpoint, frame=START_FRAME), end=dict(endpoint, frame=END_FRAME),
        output=dict(path=output, format=OUTPUT_FORMAT))
    stat = source.stat()
    signature = dict(config=config, source=dict(size=stat.st_size, mtime_ns=stat.st_mtime_ns))
    # Normalise tuples/lists in optional user dictionaries to their saved JSON form.
    signature = json.loads(json.dumps(signature, allow_nan=False))
    marker = destination/'template_setup.json'
    package = destination/'animation.json'
    if destination.exists():
        try: previous = json.loads(marker.read_text(encoding='utf-8'))
        except (OSError, ValueError): previous = None
        if previous != signature or not package.is_file() or not (destination/'setup.blend').is_file():
            raise FileExistsError('The generated setup is incomplete, belongs to another run, or its settings/FITS input have changed: '
                +str(destination)+'. Choose a new CUSTOM_ANIMATION name for a fresh setup.')
        print('Using generated FITS setup: '+str(package))
        return package
    print('Preparing WholeCube and camera from FITS: '+str(source))
    package = prepare(config, destination)
    marker.write_text(json.dumps(signature, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return package


def main():
    if ACTION == 'write':
        # Check first, before starting Blender for a new FITS-only setup.
        if Path(DISPLAY_FOLDER).expanduser().exists():
            raise FileExistsError('Choose a new DISPLAY_FOLDER. This folder already exists: '+str(DISPLAY_FOLDER))
        folder = export_display_files(setup_animation(), Path(DISPLAY_FOLDER).expanduser())
        files = [(path, read_display_file(path)) for path in folder.glob('display_*.txt')]
        first = min(values['FRAME'] for _, values in files)
        last = max(values['FRAME'] for _, values in files)
        for path, values in files:
            frame = values['FRAME']
            values.update(custom_values(frame, (frame-first)/(last-first)))
            # Replacement here affects only the new files just exported above.
            write_display_file(path, values, overwrite=True)
        print(f'Wrote {len(files)} display files to {folder}. Inspect them, then use ACTION = "render".')
    elif ACTION == 'render':
        package = prepare_display_files(setup_animation(), Path(DISPLAY_FOLDER).expanduser(), Path(CUSTOM_ANIMATION).expanduser())
        job = run(package)  # Existing output images are refused.
        try: result = job.wait()
        except KeyboardInterrupt: result = job.cancel()
        print(result)
        raise SystemExit(result.get('exit_code', 0 if result.get('success') else 1))
    else:
        raise ValueError('ACTION must be "write" or "render".')


if __name__ == '__main__': main()
