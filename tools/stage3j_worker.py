"""Small managed-worker import probe, not a scientific regression test."""
import json
from pathlib import Path
import sys
import astropy
import scipy
import matplotlib

Path(sys.argv[1]).write_text(json.dumps(dict(origins={m.__name__:m.__file__ for m in (astropy,scipy,matplotlib)},
    no_qt=not any(n.startswith(('PySide6','shiboken6')) for n in sys.modules)),indent=2)+'\n',encoding='ascii')
