"""Quiet routine Astropy header repairs while retaining other diagnostics."""
import warnings
from astropy.wcs import FITSFixedWarning
from astropy.io.fits.verify import VerifyWarning


def suppress_repairs():
    warnings.filterwarnings('ignore', category=FITSFixedWarning)
    warnings.filterwarnings('ignore', message="Invalid 'BLANK' keyword.*", category=VerifyWarning)


suppress_repairs()
