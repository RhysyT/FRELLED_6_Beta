"""Existing independent-volume lifecycle, with separate shortcut-era evidence."""
from pathlib import Path
path=Path(__file__).with_name('check_multivolume.py')
source=path.read_text().replace("OUT=ROOT/'work/viewer-checks/multi-volume-implementation'",
                               "OUT=ROOT/'work/viewer-checks/loading-shortcuts/multivolume-regression'")
exec(compile(source,str(path),'exec'))
