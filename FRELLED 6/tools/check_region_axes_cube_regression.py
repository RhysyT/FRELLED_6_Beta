"""Reuse Stage 5 checks, preserving their original evidence output directory."""
from pathlib import Path
script = Path(__file__).with_name('check_axes_refinements.py')
source = script.read_text().replace('work/viewer-checks/axes-refinements-followup',
                                   'work/viewer-checks/region-axes/cube-regression')
exec(compile(source, str(script), 'exec'))
