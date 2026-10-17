"""Run relevant earlier checks with outputs rebased to Stage 10b evidence."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'tools/check_axes_refinements.py'
text = source.read_text().replace("OUT = ROOT/'work/viewer-checks/axes-refinements-followup'",
                                  "OUT = ROOT/'work/stage10b/axes-regression'")
exec(compile(text, str(source), 'exec'), {'__file__': str(source), '__name__': '__main__'})
