"""Run with ordinary Python from the FRELLED installation, or add that folder to PYTHONPATH.

Set FRELLED_BLENDER if Blender is installed elsewhere. The process creates its own
rendering window and closes it when finished. No manual Blender interaction is needed.
"""
from pathlib import Path
import sys

INSTALLATION = Path(__file__).resolve().parents[1]
if (INSTALLATION/'frelled_animation').is_dir(): sys.path.insert(0,str(INSTALLATION))
from frelled_animation import prepare, run

FITS_FILE = r'C:\Simulations\density_001.fits'
PROJECT_FOLDER = r'C:\Simulations\FRELLED results'
START_FRAME = 1
END_FRAME = 100
ANIMATE_FITS = True
START_OPACITY = 0.1
END_OPACITY = 0.8
CAMERA_ALTITUDE = 25.0
CAMERA_AZIMUTH = 30.0
CAMERA_DISTANCE = 200.0
CAMERA_TARGET = (50.0, 50.0, 50.0)  # Blender world X, Y, Z, as in the GUI.
CAMERA_FOV = 120.0
OUTPUT_FILE = str(Path(PROJECT_FOLDER)/'Movies/density.png')

CONFIG = {
    'fits': FITS_FILE,
    'project': PROJECT_FOLDER,
    # To begin with a saved viewer instead, replace 'fits' with 'viewer': r'C:\...\viewer.blend'.
    'product': None,  # Or FLUX, PEAK, MOMENT1, MOMENT2, FLUX_CONTOURS, PEAK_CONTOURS, RENZOGRAM, ISOSURFACES.
    'animate_fits': ANIMATE_FITS,
    'animate_camera': True,
    'image': {'width': 1000, 'height': 800},
    'camera': {
        'altitude': CAMERA_ALTITUDE, 'azimuth': CAMERA_AZIMUTH, 'distance': CAMERA_DISTANCE,
        'target_x': CAMERA_TARGET[0], 'target_y': CAMERA_TARGET[1], 'target_z': CAMERA_TARGET[2],
        'fov': CAMERA_FOV, 'projection': 'ORTHO', 'turn_frames': 0,
    },
    'start': {'frame': START_FRAME, 'display': {'opacity': START_OPACITY}},
    'end': {'frame': END_FRAME, 'display': {'opacity': END_OPACITY}},
    'output': {'path': OUTPUT_FILE, 'format': 'PNG'},
    # Optional: 'sequences': {'active': {'1': r'C:\...\first.fits', '2': r'C:\...\second.fits', ...}}
    # Optional nonlinear values: 'overrides': {'2': {'volumes': {'active': {'display': {'opacity': 0.15}}}}}
}

if __name__ == '__main__':
    package = prepare(CONFIG,Path(PROJECT_FOLDER)/'Animations/Density')
    job = run(package)  # Use overwrite=True only when replacement is intended.
    try:
        result = job.wait()
    except KeyboardInterrupt:
        result = job.cancel()
    print(result)
    raise SystemExit(result.get('exit_code',0 if result.get('success') else 1))
