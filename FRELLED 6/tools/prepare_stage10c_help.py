"""Create the first Stage 10c help templates without overwriting edited files."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    'display-main': ('Main data controls', ['FITS files and viewing modes', 'Data levels and export range', 'Loading and previews']),
    'display-volumes': ('Multi-volume display', ['Adding and managing volumes', 'Multi-volume and multi-component modes', 'Active volume and appearance']),
    'display-controls': ('Display controls', ['Colour scheme and opacity', 'Opacity and colour ranges', 'Logarithmic display and shading']),
    'display-import': ('Advanced import options', ['Export and import projections', 'Sparse sampling']),
    'display-advanced': ('Advanced display controls', ['Brightness, contrast and transparency', 'Spectral stretching']),
    'display-velocity': ('Velocity colour map', ['Spectral colours', 'Colour schemes and visibility']),
    'display-heightfields': ('Heightfield display', ['Height function and scale', 'Mesh detail and viewing direction']),
    'analysis-files': ('Analysis files', ['Selecting the Analysis FITS file', 'Analysis and Display dimensions']),
    'analysis-coordinates': ('Coordinates', ['Spectral coordinate system and rest frequency', 'Main axes appearance', 'Sky coordinates and redraw']),
    'analysis-navigation': ('Navigation', ['Cursor coordinates and automatic updates', 'Sky, spectral and pixel coordinates', 'Source lookup', 'Centre, peak and viewing direction']),
    'analysis-regions': ('Region setup', ['Creating and selecting regions', 'Region names and visibility', 'Importing and exporting regions']),
    'analysis-queries': ('Query external databases', ['Query area and selected regions', 'Source types and spectral limits', 'External database links']),
    'analysis-fits': ('FITS operations', ['Region masks', 'Making FITS cubes and output files']),
    'analysis-spectra': ('Spectral analysis', ['Regions and spectral extraction', 'Fitting and smoothing', 'Plots, results and fitted positions']),
}
for filename, (title, sections) in PAGES.items():
    path = ROOT/'docs/help'/f'{filename}.md'
    if path.exists(): continue
    text = f'# {title} help\n\nPLACEHOLDER: Add an overview of this panel here.\n'
    for section in sections:
        text += f'\n## {section}\n\nPLACEHOLDER: Add help for this group of controls here.\n'
    path.write_text(text, encoding='utf-8')
print(f'Help templates available: {len(PAGES)}')
