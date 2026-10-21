"""Custom display animation, in the style of the FRELLED 5 template.

1. In FRELLED, set up your data, region, map, camera and image output. Use
   "Prepare animation" for the required frame interval. The two endpoint
   displays can be identical. Keep the resulting animation.json as your setup.
2. Set the paths and parameter assignments below. Run this script with ordinary
   Python and ACTION = 'write'. It writes one readable display file per frame.
3. Inspect/edit those files, then set ACTION = 'render' and run this script again.
   It prepares a separate animation and renders the values from your files.

Use Blender's bundled Python if you have no other Python installation. Set
FRELLED_BLENDER if Blender is installed elsewhere. See docs/FIGURES_STAGE16.md
for command-line examples. The endpoint-only example is animate_display_endpoints.py.
"""
from pathlib import Path
import sys

INSTALLATION = Path(__file__).resolve().parents[1]
if (INSTALLATION/'frelled_animation').is_dir(): sys.path.insert(0, str(INSTALLATION))
from frelled_animation import (export_display_files, read_display_file,
                               write_display_file, prepare_display_files, run)

# *** USER SETTINGS ***

# The animation prepared in the GUI. This file supplies the loaded volumes,
# region, map family, colour schemes, log choices, 2D/3D mode and image settings.
SETUP_ANIMATION = r'C:\My Project\Animations\animation-12345678\animation.json'

# A NEW folder for your individual display files. These are ordinary text files.
DISPLAY_FOLDER = r'C:\My Project\Animations\MyDisplayFiles'

# A NEW package folder, inside this same project's "Animations" folder.
CUSTOM_ANIMATION = r'C:\My Project\Animations\MyCustomAnimation'

# 'write': create the display files. 'render': read them, prepare, then render.
# Writing refuses an existing folder, so earlier files can be edited and kept.
ACTION = 'write'


def custom_values(frame, t):
    # frame is the actual animation frame number.
    # t runs from 0 at the first frame to 1 at the last frame, inclusive.
    # Enter one value per parameter. Use any formula you like, or read a table.
    # None means retain the value exported from your prepared GUI animation.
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


def main():
    if ACTION == 'write':
        folder = export_display_files(SETUP_ANIMATION, DISPLAY_FOLDER)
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
        package = prepare_display_files(SETUP_ANIMATION, DISPLAY_FOLDER, CUSTOM_ANIMATION)
        job = run(package)  # Existing output images are refused.
        try: result = job.wait()
        except KeyboardInterrupt: result = job.cancel()
        print(result)
        raise SystemExit(result.get('exit_code', 0 if result.get('success') else 1))
    else:
        raise ValueError('ACTION must be "write" or "render".')


if __name__ == '__main__': main()
