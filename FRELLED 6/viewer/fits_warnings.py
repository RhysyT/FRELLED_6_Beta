"""Quiet routine Astropy header repairs while retaining other diagnostics."""
import warnings
import os
import json
import sys
from astropy.wcs import FITSFixedWarning
from astropy.io.fits.verify import VerifyWarning


def suppress_repairs():
    # While diagnostics is active, observe every new warning before deciding
    # whether to print it. This also records warnings hidden by quiet mode.
    try:
        from . import diagnostics
    except ImportError:  # Standalone scientific worker.
        import diagnostics
    worker = os.environ.get('FRELLED_DIAGNOSTIC_WORKER') == '1'
    action = 'always' if diagnostics._showwarning is not None or worker else 'ignore'
    warnings.filterwarnings(action, category=FITSFixedWarning)
    warnings.filterwarnings(action, message="Invalid 'BLANK' keyword.*", category=VerifyWarning)
    if worker and not getattr(warnings.showwarning, '_frelled_worker', False):
        previous = warnings.showwarning
        def worker_warning(message, category, filename, lineno, file=None, line=None):
            if diagnostics._quiet(message, category):
                text = f'{category.__name__}: {message}'
                print(diagnostics.WORKER_WARNING + json.dumps(text), file=sys.stderr, flush=True)
            else:
                previous(message, category, filename, lineno, file, line)
        worker_warning._frelled_worker = True
        warnings.showwarning = worker_warning


suppress_repairs()
