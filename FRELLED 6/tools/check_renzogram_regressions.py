"""Run existing axes tests while preserving their previous evidence."""
from pathlib import Path
import sys
name = sys.argv[sys.argv.index('--')+1]
script = Path(__file__).with_name('check_'+name+'.py')
source = script.read_text()
for old in ('work/viewer-checks/axes-refinements-followup', 'work/viewer-checks/region-axes', 'work/viewer-checks/renzograms'):
    source = source.replace(old, 'work/viewer-checks/renzogram-legend/regression-'+name)
exec(compile(source, str(script), 'exec'))
